import hashlib
import json
import tempfile
import textwrap
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import ops
import retention


class OpsTests(unittest.TestCase):
    def test_route_change_only_updates_one_live_directive(self):
        before = ("other.example {\n  reverse_proxy 127.0.0.1:4191\n}\n"
                  "craft.emmm2315.com {\n  # reverse_proxy 127.0.0.1:4192 {\n"
                  "  reverse_proxy 127.0.0.1:4191 {\n  }\n}\n")
        after = ops.reroute(before, "4191", "4192")
        self.assertEqual(after, before.replace(":4191 {", ":4192 {"))
        self.assertEqual(ops.reroute(after, "4192", "4191"), before)
        for invalid in [before * 2, before.replace("# ", ""), before.replace(":4191", ":4190")]:
            with self.assertRaises(ValueError):
                ops.reroute(invalid, "4191", "4192")
        with self.assertRaises(ValueError):
            ops.reroute(before, "4192", "4191")

    def test_damaged_state_recovers_without_public_data_leak(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(ops, "OPS", Path(temp)):
            path = Path(temp) / "status.json"
            for bad in ["{", "[]", '{"faults": ["private detail"]}',
                        '{"faults": [], "last_failure": {"backup": "unknown"}}']:
                ops.atomic(path, bad)
                faults = set()
                self.assertEqual(ops.prior_state(path, faults), {})
                self.assertEqual(faults, {"runtime"})
                with self.assertRaises(ValueError):
                    ops.saved_heartbeat()
            clean = dict(checked=100, faults=[], last_failure={"disk": 90}, metrics={"private": 1})
            ops.atomic(path, json.dumps(clean))
            self.assertEqual(json.loads(ops.saved_heartbeat()), {"checked": 100, "faults": ["disk"]})

    def test_memory_without_limit_is_still_measurable(self):
        self.assertIsNone(ops.memory_limit("max\n"))
        self.assertEqual(ops.memory_limit("402653184\n"), 402653184)

    def test_corrupt_restart_counter_is_replaced_even_when_it_raises_an_alarm(self):
        stats = {}
        with patch.object(ops, "inspect", return_value="a"*64 + " 3"), \
                patch.object(Path, "read_text", side_effect=["100", "max", "inactive_file 10"] * 2):
            previous = {"id": "a"*12, "restarts": "broken"}
            with self.assertRaisesRegex(ValueError, "restart counter"):
                ops.sample_container("craft-db", previous, stats)
            self.assertEqual(stats["craft-db"]["restarts"], 3)
            self.assertEqual(stats["craft-db"]["working_bytes"], 90)
            ops.sample_container("craft-db", stats["craft-db"], stats)

    def test_missing_memory_does_not_lose_the_restart_baseline(self):
        stats = {}
        with patch.object(ops, "inspect", return_value="a"*64 + " 2"), \
                patch.object(Path, "read_text", side_effect=[FileNotFoundError(), "10", "max", ""]):
            with self.assertRaises(FileNotFoundError):
                ops.sample_container("craft-db", {"id": "a"*12, "restarts": 2}, stats)
            self.assertEqual(stats["craft-db"], {"id": "a"*12, "restarts": 2})
            ops.sample_container("craft-db", stats["craft-db"], stats)
            self.assertEqual(stats["craft-db"]["working_bytes"], 10)

    def test_invalid_calendar_dates_are_never_cleanup_targets(self):
        junk = ["craft-20270230T010000Z", "craft-20270101T250000Z", "craft-2027011T120000Z"]
        now = datetime(2027, 5, 1, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            for name in junk:
                (Path(tmp) / name).mkdir()
            self.assertEqual(retention.folders(Path(tmp)), [])
            self.assertEqual(list(retention.expired(junk, now)), [])

    def test_busy_or_paused_release_defers_without_marking_cleanup_done(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(ops, "STATE", Path(tmp)), \
                patch.object(ops, "OPS", Path(tmp)), patch.object(ops, "docker") as docker, \
                patch.object(ops.time, "sleep"), redirect_stdout(StringIO()):
            with patch.object(ops, "sync_lock", return_value=None):
                ops.cleanup(True)
            (Path(tmp) / "paused").touch()
            with tempfile.TemporaryFile() as lock, patch.object(ops, "sync_lock", return_value=lock):
                ops.cleanup(True)
            docker.assert_not_called()
            self.assertFalse((Path(tmp) / "cleanup.ok").exists())

    def test_backup_retention(self):
        now = datetime(2027, 1, 31, 12, tzinfo=timezone.utc)
        names = [(now - timedelta(hours=6 * i)).strftime(retention.STAMP) for i in range(141)]
        expired = set(retention.expired(names, now))
        self.assertFalse(expired.intersection(names[:29]))
        self.assertIn(names[-1], expired)
        same_day = [s for s in names if s.startswith("craft-20270112")]
        self.assertEqual(set(same_day) - expired, {max(same_day)})
        self.assertEqual(list(retention.expired(names[-2:], now)), [])

    def test_bad_and_stale_dumps(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(ops, "STORE", Path(temp)):
            root = Path(temp) / "craft-20270101T000000Z"
            root.mkdir()
            (root / "created").write_text("100")
            (root / "db.dump.gpg").write_bytes(b"encrypted example")
            sha = hashlib.sha256(b"encrypted example").hexdigest()
            (root / "config.tar.gpg").write_bytes(b"encrypted example")
            (root / "SHA256SUMS").write_text(sha + "  db.dump.gpg\n" + sha + "  config.tar.gpg")
            self.assertEqual(ops.verified_backup(101), 1)
            with self.assertRaisesRegex(ValueError, "age"):
                ops.verified_backup(100 + 28800)
            (root / "config.tar.gpg").write_bytes(b"")
            with self.assertRaisesRegex(ValueError, "empty archive"):
                ops.verified_backup(101)
            (root / "config.tar.gpg").write_bytes(b"encrypted example")
            (root / "db.dump.gpg").write_bytes(b"damaged")
            with self.assertRaisesRegex(ValueError, "checksum"):
                ops.verified_backup(101)

    def test_retain_current_rollback_and_any_container_reference(self):
        groups = {str(i): {"created": i, "tags": {p: (p + str(i), p + str(i))
                  for p in ["api", "web"]}} for i in range(8)}
        del groups["3"]["tags"]["web"]
        groups["8"] = {"created": 8, "tags": {"api": ("api8", "api8")}}
        plan = list(ops.eligible(groups, {"0", "1"}, {"api2"}))
        self.assertEqual({tag for tag, _ in plan}, {"api4", "web4"})
        for tag in ["postgres:17-alpine", "other/campuscraft-api:" + "f"*40,
                    "campuscraft-api:latest", "craft-db", "other:abc"]:
            self.assertIsNone(ops.TAG.fullmatch(tag))

    def test_cleanup_aborts_before_any_deletion_if_standby_is_unavailable(self):
        with tempfile.TemporaryFile() as lock, patch.object(ops, "sync_lock", return_value=lock), \
                patch.object(ops, "slots", return_value=[("4191", "a"*40), ("4192", "b"*40)]), \
                patch.object(ops, "pair"), patch.object(ops, "fetch", side_effect=["a"*40, "wrong"]), \
                patch.object(ops, "docker") as docker:
            with self.assertRaisesRegex(ValueError, "slot not ready"):
                ops.cleanup(True)
            docker.assert_not_called()

    def test_retention_ignores_foreign_or_extra_files(self):
        with tempfile.TemporaryDirectory() as parent:
            path = Path(parent) / "craft-20270101T000000Z"
            path.mkdir()
            for name in retention.FILES | {"config.tar.gpg"}:
                (path / name).touch()
            self.assertTrue(retention.complete(path))
            (path / "unrelated").touch()
            self.assertFalse(retention.complete(path))
            self.assertFalse(retention.complete(Path(parent)))

    def test_fault_transitions(self):
        self.assertEqual(ops.transitions({}, {"disk"}), (["disk"], []))
        self.assertEqual(ops.transitions({"faults":["disk"]}, {"disk"}), ([], []))
        self.assertEqual(ops.transitions({"faults":["disk"]}, set()), ([], ["disk"]))

    def test_short_incidents_survive_until_next_external_probe(self):
        seen = ops.latch_faults({}, {"disk"}, 1000)
        self.assertEqual(ops.latch_faults(seen, set(), 1900), {"disk": 1000})
        self.assertEqual(ops.latch_faults(seen, set(), 2200), {})
        self.assertEqual(ops.latch_faults(seen, {"disk"}, 2200), {"disk": 2200})

    def test_external_probe(self):
        # Execute the real workflow code with no network activity or notifications.
        workflow = Path(__file__).resolve().parents[2] / ".github/workflows/campus-health.yml"
        code = textwrap.dedent(workflow.read_text().split("python3 - <<'PY'\n")[1].rsplit("          PY", 1)[0])
        class Response:
            status = 200
            def __init__(self, req):
                self.url = req.full_url
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, n):
                if "/login" in self.url:
                    return b'<div id="app"></div>'
                if "revision.txt" in self.url:
                    return b"f"*40
                if "/categories" in self.url:
                    return b"[]"
                if "/session" in self.url:
                    return b'{"siteKey":"configured"}'
                return json.dumps(payload).encode()
        for payload, failure in [
            ({"checked":1000,"faults":[]}, None),
            ({"checked":100,"faults":[]}, "heartbeat expired"),
            ({"checked":1000,"faults":["backup"]}, "Server alarms: backup"),
        ]:
            log = StringIO()
            with patch("urllib.request.urlopen", side_effect=lambda req,timeout:Response(req)), \
                    patch("time.time", return_value=1001), patch("time.sleep"), redirect_stdout(log):
                if failure:
                    with self.assertRaises(SystemExit) as err:
                        exec(code, {})
                    self.assertEqual(err.exception.code, 1)
                    self.assertIn(failure, log.getvalue())
                else:
                    exec(code, {})
                    self.assertIn("healthy", log.getvalue())


if __name__ == "__main__":
    unittest.main()
