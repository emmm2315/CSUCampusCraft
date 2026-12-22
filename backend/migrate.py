"""One-time offline import from a consistent MySQL snapshot into an empty PostgreSQL database."""
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent
schema = (ROOT / "schema.sql").read_text(encoding="utf-8")
columns = {}
queries = ["SET SESSION time_zone='+00:00';",
           "SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;",
           "START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY;"]
for table, body in re.findall(r"CREATE TABLE (\w+) \((.*?)\n\);", schema, re.S):
    fields = re.findall(r"^    ([a-z_]+) (?:BIGINT|INTEGER|SMALLINT|VARCHAR|TIMESTAMPTZ|TEXT|DECIMAL)", body, re.M)
    fields = [f for f in fields if f != "parent_key"]
    columns[table] = fields
    args = ", ".join(f"'{f}', `{f}`" for f in fields)
    queries.append(f"SELECT '{table}', JSON_OBJECT({args}) FROM `{table}` ORDER BY id;")
queries.append("COMMIT;")
if len(columns) != 10:
    raise SystemExit("Unexpected database schema")
mysql = [os.getenv("MYSQL_BIN", "mysql")]
if os.getenv("MYSQL_CONFIG"):
    mysql.append("--defaults-file=" + os.environ["MYSQL_CONFIG"])
mysql += ["--batch", "--raw", "--skip-column-names", "--default-character-set=utf8mb4",
          "--host=" + os.environ["MYSQL_HOST"], "--port=" + os.getenv("MYSQL_PORT", "3306"),
          "--user=" + os.environ["MYSQL_USER"], "--database=" + os.environ["MYSQL_DATABASE"]]
snapshot = subprocess.run(mysql, input="\n".join(queries).encode(), stdout=subprocess.PIPE, check=True)
records = {table: [] for table in columns}
for line in snapshot.stdout.decode("utf-8").split("\n"):
    if not line.strip():
        continue
    table, payload = line.split("\t", 1)
    row = json.loads(payload)
    if set(row) != set(columns[table]):
        raise SystemExit("Column mismatch in " + table)
    records[table].append(payload.strip())
# DDL and rows commit together. An existing business table aborts the transaction.
sql = ["BEGIN;", "SET LOCAL TIME ZONE 'UTC';", schema.removeprefix("BEGIN;").rstrip().removesuffix("COMMIT;"),
       (ROOT / "sessions.sql").read_text(encoding="utf-8")]
for table, fields in columns.items():
    names = ",".join(fields)
    if records[table]:
        raw = ("[" + ",".join(records[table]) + "]").encode().hex()
        sql.append(f"INSERT INTO {table} ({names}) SELECT {names} FROM jsonb_populate_recordset(NULL::{table}, convert_from(decode('{raw}','hex'),'UTF8')::jsonb);")
        sql.append(f"SELECT setval(pg_get_serial_sequence('{table}','id'),max(id)) FROM {table};")
    sql.append(f"DO $$ BEGIN IF (SELECT count(*) FROM {table}) <> {len(records[table])} THEN RAISE EXCEPTION 'Count mismatch: {table}'; END IF; END $$;")
sql.append("COMMIT;")
result = subprocess.run([os.getenv("PSQL_BIN", "psql"), "-X", "-q", "-v", "ON_ERROR_STOP=1",
                         "--dbname=" + os.environ["PGDATABASE"]], input="\n".join(sql).encode(),
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={**os.environ, "PGCLIENTENCODING":"UTF8"})
if result.returncode:
    # Never echo statements containing private row data.
    raise SystemExit("Import failed. Check PostgreSQL connectivity, constraints and that the target is empty.")
print({name: len(rows) for name, rows in records.items()})
