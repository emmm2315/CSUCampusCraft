from pathlib import Path
from collections import Counter
from contextlib import contextmanager
import datetime, hashlib, json, os, queue, re, secrets, shutil, socket, subprocess, sys, threading, time
import requests
from lxml import html

ROOT=Path("D:/Github Projects/CSUCampusCraft")
ST=Path(__file__).resolve().parent
JDK=Path("C:/Users/Starmetor/.jdks/ms-21.0.12.1")
MYSQL=Path("D:/MySQL/bin")
NO_WINDOW=subprocess.CREATE_NO_WINDOW
TABLES="store_user category product product_image cart_item sales_order sales_order_item user_address product_favorite product_review".split()
COUNTS=[4,15,60,100,10,10,20,4,5,4]
seed_password=re.search(r"教学密码为\s*\x60([^\x60]+)\x60",(ROOT/"README.md").read_text(encoding="utf-8"))[1]
write_lock=threading.Lock()

def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def write_json(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def mysql_args(tool,port,user="root"):
    return [str(MYSQL/(tool+".exe")),"--no-defaults","--protocol=tcp","-h127.0.0.1",
            f"-P{port}","-u"+user,"--default-character-set=utf8mb4"]

def command_sql(port,password,query,db=None):
    args=mysql_args("mysql",port)+["--batch","--skip-column-names"]
    if db:
        args.append(db)
    if isinstance(query,str):
        query=query.encode()
    proc=subprocess.run(args,input=b"SET time_zone='+00:00';\n"+query,stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,env=dict(os.environ,MYSQL_PWD=password),timeout=65,creationflags=NO_WINDOW)
    if proc.returncode:
        issues=re.findall(rb"ERROR\s+(\d+)\s+\((\w+)\)",proc.stderr)
        raise RuntimeError(f"MySQL exit {proc.returncode} SQL errors {issues}")
    return [tuple(line.split("\t")) for line in proc.stdout.decode("utf-8").splitlines()]

def free_port(preferred=0):
    with socket.socket() as s:
        s.bind(("127.0.0.1",preferred))
        return s.getsockname()[1]

def parsed(response):
    doc=html.fromstring(response.content,parser=html.HTMLParser(encoding="utf-8")) if response.content else None
    return doc

class Browser:
    def __init__(self,ctx,app):
        self.ctx=ctx
        self.app=app
        self.session=requests.Session()
        self.session.trust_env=False
        self.token=None
        self.base=getattr(ctx,app)

    def _request(self,method,path,expect,data=None):
        begin=now()
        response=self.session.request(method,self.base+path,allow_redirects=False,data=data,timeout=40)
        ended=now()
        doc=parsed(response)
        codes=[]
        page=[]
        if doc is not None:
            tokens=doc.xpath('//input[@name="_csrf"]/@value')
            if tokens and tokens[0]:
                self.token=tokens[0]
            codes=doc.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," error-code ")]/span/text()')
            codes=codes or doc.xpath('//*[@data-error-code]/@data-error-code')
            page=doc.xpath('//*[@data-page-id]/@data-page-id')
        self.ctx.event("http",app=self.app,method=method,path=path,status=response.status_code,expected=expect,
                       location=response.headers.get("Location"),errorCode=codes[0] if codes else None,page=page,
                       start=begin,end=ended,thread=threading.current_thread().name)
        if expect is not None:
            self.ctx.check(f"{self.app} {method} {path} status", response.status_code in (
                expect if isinstance(expect,(tuple,list,set)) else [expect]), actual=response.status_code, expected=expect)
        return response

    def get(self,path,expect=200):
        return self._request("GET",path,expect)

    def post(self,path,data=None,expect=303,csrf=True):
        values=data.copy() if isinstance(data,(dict,list)) else {}
        if csrf:
            if self.token is None:
                self.get("/login")
            if isinstance(values,dict):
                values.setdefault("_csrf",self.token)
            elif not any(k=="_csrf" for k,v in values):
                values.append(("_csrf",self.token))
        return self._request("POST",path,expect,values)

class SqlConnection:
    def __init__(self,ctx):
        self.ctx=ctx
        cfg=ctx.config
        self.proc=subprocess.Popen(mysql_args("mysql",cfg["port"]) + ["--batch","--skip-column-names","--unbuffered",cfg["schema"]],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding="utf-8",
                env=dict(os.environ,MYSQL_PWD=cfg["password"]),creationflags=NO_WINDOW)
        self.lines=queue.Queue()
        def capture():
            for line in self.proc.stdout:
                self.lines.put(line.rstrip("\r\n"))
            self.lines.put(None)
        threading.Thread(target=capture,daemon=True).start()
        self.execute("SET time_zone='+00:00'")

    def execute(self,query,label=None):
        finish="__d4_"+secrets.token_hex(8)
        self.proc.stdin.write(query.strip().rstrip(";") + f";\nSELECT '{finish}';\n")
        self.proc.stdin.flush()
        rows=[]
        while True:
            line=self.lines.get(timeout=50)
            if line is None or line.startswith("ERROR "):
                raise RuntimeError("SQL transaction connection failed")
            if line==finish:
                break
            rows.append(tuple(line.split("\t")))
        self.ctx.event("sql",query=label or query, rows=rows,transaction=True)
        return rows

    def __enter__(self):
        return self

    def __exit__(self,*error):
        if self.proc.poll() is None:
            self.proc.stdin.close()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.terminate()
                self.proc.wait(10)

class Context:
    def __init__(self,suite=None):
        self.suite=suite or os.environ["D4_SUITE"]
        self.phase=os.environ.get("D4_PHASE","final")
        stage=ST/"runtime"/self.phase
        self.config=json.loads((stage/(self.suite+".json")).read_text(encoding="utf-8"))
        self.user=f"http://127.0.0.1:{self.config['user']}"
        self.admin=f"http://127.0.0.1:{self.config['admin']}" if self.config.get("admin") else None
        self.out=ST/"evidence"/self.phase/self.suite
        self.out.mkdir(parents=True,exist_ok=True)
    def event(self,file,**facts):
        with write_lock, (self.out/(file.removesuffix(".jsonl")+".jsonl")).open("a",encoding="utf-8") as f:
            f.write(json.dumps({"at":now(),**facts},ensure_ascii=False,default=str)+"\n")
    def check(self,label,condition,**facts):
        self.event("checks",case=label,passed=bool(condition),facts=facts)
        assert condition,label
    def sql(self,query,label=None):
        rows=command_sql(self.config["port"],self.config["password"],query,self.config["schema"])
        self.event("sql",query=label or query,rows=rows,thread=threading.current_thread().name)
        return rows
    def snapshot(self,label,tables=TABLES):
        state={}
        for table in tables:
            assert table in TABLES
            cfg=self.config
            args=(cfg["port"],cfg["password"])
            cols=command_sql(*args,f"SELECT COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='{table}' ORDER BY ORDINAL_POSITION",cfg["schema"])
            quoted=",".join(chr(96)+col[0]+chr(96) for col in cols)
            hashes=command_sql(*args,f"SELECT SHA2(CAST(JSON_ARRAY({quoted}) AS CHAR CHARACTER SET utf8mb4),256) FROM {table} ORDER BY id",cfg["schema"])
            state[table]={"rows":len(hashes),"sha256":digest(("\n".join(row[0] for row in hashes)+"\n").encode())}
        self.event("sql",query=label,tables=state,method="full-column JSON hashes ordered by primary key")
        return state
    def sql_connection(self):
        return SqlConnection(self)
    def session(self,app="user"):
        return Browser(self,app)
    def login(self,username,app="user",password=None):
        browser=self.session(app)
        browser.get("/login")
        browser.post("/login",{"username":username, "password":seed_password if password is None else password})
        return browser

def listen(port):
    with socket.socket() as s:
        s.settimeout(.25)
        return s.connect_ex(("127.0.0.1",port))==0

def run_server(phase,suites,input_sha):
    runtime=ST/"runtime"/phase
    out=ST/"evidence"/phase
    runtime.mkdir(parents=True,exist_ok=False)
    out.mkdir(parents=True,exist_ok=False)
    datadir=runtime/"datadir"
    datadir.mkdir()
    processes=[]
    open_logs=[]
    ports={}
    root_secret=secrets.token_hex(20)
    app_secret=secrets.token_hex(20)
    private_script=runtime/"mysql-auth.sql"
    git_sha=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT).decode().strip()
    if not git_sha.startswith("9344c9f"):
        raise RuntimeError("wrong D4 baseline")
    jdbc=(ROOT/("database/01-schema.sql" if phase=="empty" else "database/02-schema-with-demo.sql")).read_bytes()
    seed_counts=([0]*len(TABLES) if phase=="empty" else COUNTS)
    jar_paths={end:ST/"jars"/f"csucampuscraft-{end}-0.0.1-SNAPSHOT.jar" for end in ("user","admin")}
    jars={end:digest(path.read_bytes()) for end,path in jar_paths.items()}
    ports["database"]=free_port()
    pids={}
    db_id=None
    def root(query,db=None):
        return command_sql(ports["database"],root_secret,query,db)
    def launch(label,args,env=None):
        log=(runtime/(label+".log")).open("wb")
        open_logs.append(log)
        p=subprocess.Popen(args,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,env=env,creationflags=NO_WINDOW)
        processes.append((label,p))
        pids[label]=p.pid
        return p
    try:
        baseargs=[str(MYSQL/"mysqld.exe"),"--no-defaults","--basedir=D:/MySQL",f"--datadir={datadir}"]
        subprocess.run(baseargs+["--initialize-insecure",f"--log-error={runtime/'init.log'}"],
                       cwd=ROOT,check=True,capture_output=True,timeout=90,creationflags=NO_WINDOW)
        private_script.write_text(f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{root_secret}';",encoding="ascii")
        p=launch("mysql",baseargs+[f"--port={ports['database']}","--bind-address=127.0.0.1","--mysqlx=OFF",
                               f"--init-file={private_script}","--console"])
        for _ in range(100):
            try:
                db_id,version,data_directory=root("SELECT @@server_uuid,@@version,@@datadir")[0]
                break
            except RuntimeError:
                if p.poll() is not None:
                    raise
                time.sleep(.25)
        else:
            raise TimeoutError("MySQL startup")
        assert Path(data_directory).resolve()==datadir.resolve()
        private_script.unlink()
        root(f"CREATE USER 'd4app'@'localhost' IDENTIFIED BY '{app_secret}'")
        allocated=set(ports.values())
        for suite in suites:
            schema=f"d4_{suite}"
            assert re.fullmatch(r"d4_[a-z0-9_]+",schema)
            root(f"CREATE DATABASE {schema} CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_as_ci")
            root(f"GRANT SELECT,INSERT,UPDATE,DELETE ON {schema}.* TO 'd4app'@'localhost'")
            root(jdbc,schema)
            counts=[int(root(f"SELECT COUNT(*) FROM {t}",schema)[0][0]) for t in TABLES]
            assert counts==seed_counts, counts
            assert root("SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS WHERE CONSTRAINT_SCHEMA=DATABASE() AND CONSTRAINT_TYPE='CHECK' AND ENFORCED='YES'",schema)==[("42",)]
            cfg={"schema":schema,"port":ports["database"],"password":root_secret}
            for end,path in jar_paths.items():
                if phase in ("baseline","empty") and end=="admin":
                    continue
                port=free_port()
                while port in allocated: port=free_port()
                allocated.add(port)
                cfg[end]=port
                ports[f"{suite}-{end}"]=port
                env=dict(os.environ,CSUCAMPUSCRAFT_DB_URL=f"jdbc:mysql://127.0.0.1:{ports['database']}/{schema}",
                         CSUCAMPUSCRAFT_DB_USER="d4app",CSUCAMPUSCRAFT_DB_PASSWORD=app_secret)
                launch(f"{suite}-{end}",[str(JDK/"bin/java.exe"),"-Xmx256m","-jar",str(path),f"--server.port={port}",
                                        "--server.address=127.0.0.1"],env)
            write_json(runtime/(suite+".json"),cfg)
        env=requests.Session()
        env.trust_env=False
        import concurrent.futures
        def wait_app(label,port):
            app_proc=dict(processes)[label]
            for _ in range(120):
                if app_proc.poll() is not None:
                    raise RuntimeError(label+" exited at startup")
                try:
                    if env.get(f"http://127.0.0.1:{port}/login",timeout=2).status_code==200:
                        return
                except requests.RequestException:
                    pass
                time.sleep(.25)
            raise TimeoutError(label+" HTTP startup")
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(ports)) as pool:
            list(pool.map(lambda args: wait_app(*args),[(label,p) for label,p in ports.items() if label!="database"]))
        write_json(out/"environment.json",{"baseGitSha":git_sha,"changedSourceSha256":input_sha,"jarsSha256":jars,
                    "schemaSQLSha256":digest(jdbc),"database":{"uuid":db_id,"version":version,"privateDataDir":str(datadir)},
                    "ports":ports,"pids":pids,"seedCountByTable":dict(zip(TABLES,seed_counts)),"enforcedChecksExpected":42,
                    "tools":{"mavenWrapper":"3.9.16","jdk":"21.0.12.1"},"builtAtAndFixtureStarted":now(),
                    "sqlSessionZone":"UTC"})
        (runtime/"ready").touch()
        print("READY", phase, db_id, ports, flush=True)
        while not (runtime/"stop").exists():
            time.sleep(.35)
    finally:
        stopped=[]
        for label,proc in reversed(processes):
            if proc.poll() is None:
                if label=="mysql" and db_id:
                    try:
                        root("SHUTDOWN")
                    except RuntimeError:
                        pass
                else:
                    proc.terminate()
                try:
                    proc.wait(15)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(10)
            stopped.append({"role":label,"pid":proc.pid,"exited":proc.poll() is not None})
        for f in open_logs: f.close()
        assert runtime.resolve().parent== (ST/"runtime").resolve()
        for attempt in range(8):
            try:
                shutil.rmtree(runtime)
                break
            except PermissionError:
                if attempt==7: raise
                time.sleep(.25)
        write_json(out/"cleanup.json",{"at":now(),"uuid":db_id,"processes":stopped,"privateDataRemoved":not runtime.exists(),
                                       "portsStillListening":[p for p in ports.values() if listen(p)]})
if __name__=="__main__":
    phase=sys.argv[1]
    suite_names=sys.argv[2].split(",")
    changed={}
    for name in sys.argv[3:]:
        changed[name]=digest((ROOT/name).read_bytes())
    run_server(phase,suite_names,changed)

