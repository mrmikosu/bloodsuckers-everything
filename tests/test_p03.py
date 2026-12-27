import hashlib
import os
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "bse"
BLOOD = ROOT / ".bse-dev/blood/blood"


def blood_env(db: Path) -> dict:
    env = os.environ.copy()
    env["BLOOD_DB"] = str(db)
    env["PATH"] = str(BLOOD.parent) + os.pathsep + str(ROOT / ".bse-dev/zword") + os.pathsep + env.get("PATH", "")
    env["BLOOD_CC"] = env.get("BLOOD_CC") or "clang"
    return env


class P03(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not BLOOD.is_file():
            raise unittest.SkipTest("pinned Blood compiler is not installed")
        cls.db_dir = tempfile.TemporaryDirectory()
        cls.db = Path(cls.db_dir.name) / "blood-db"
        cls.db.mkdir()
        cls.bin_dir = tempfile.TemporaryDirectory()
        cls.bse = Path(cls.bin_dir.name) / "bse"
        fetch = subprocess.run(
            [str(BLOOD), "pkg", "fetch"],
            cwd=APP,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=blood_env(cls.db),
        )
        if fetch.returncode != 0:
            raise AssertionError(fetch.stdout)
        build = subprocess.run(
            [str(BLOOD), "build", "cli.main", "-o", str(cls.bse)],
            cwd=APP,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=blood_env(cls.db),
        )
        if build.returncode != 0:
            raise AssertionError(build.stdout)

    @classmethod
    def tearDownClass(cls):
        cls.bin_dir.cleanup()
        cls.db_dir.cleanup()

    def run_bse(self, *args, cwd=None, extra_env=None):
        env = blood_env(self.db)
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [str(self.bse), *args],
            cwd=cwd or ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=env,
        )

    def test_init_applies_schema_001(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            init = self.run_bse("init", str(project))
            self.assertEqual(init.returncode, 0, init.stdout)
            db = project / ".bse" / "state.sqlite"
            con = sqlite3.connect(db)
            try:
                version = con.execute("SELECT value FROM bse_meta WHERE key='schema_version'").fetchone()
                tables = {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            finally:
                con.close()
            self.assertEqual(version, ("1",))
            for name in ("projects", "objects", "events", "snapshots", "evidence"):
                self.assertIn(name, tables)

    def test_reimport_same_content_keeps_one_object(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            init = self.run_bse("init", str(project))
            self.assertEqual(init.returncode, 0, init.stdout)
            payload = b"same-bytes-for-bse-005\n"
            first = Path(tmp) / "one.bin"
            second = Path(tmp) / "two.bin"
            first.write_bytes(payload)
            second.write_bytes(payload)
            digest = hashlib.sha256(payload).hexdigest()
            put_a = self.run_bse("--project", str(project), "object", "put", str(first))
            self.assertEqual(put_a.returncode, 0, put_a.stdout)
            self.assertIn(digest, put_a.stdout)
            put_b = self.run_bse("--project", str(project), "object", "put", str(second))
            self.assertEqual(put_b.returncode, 0, put_b.stdout)
            stored = project / ".bse" / "objects" / digest[:2] / digest
            self.assertTrue(stored.is_file())
            self.assertEqual(stored.read_bytes(), payload)
            con = sqlite3.connect(project / ".bse" / "state.sqlite")
            try:
                count = con.execute("SELECT COUNT(*) FROM objects").fetchone()[0]
                row = con.execute("SELECT digest, size FROM objects").fetchone()
            finally:
                con.close()
            self.assertEqual(count, 1)
            self.assertEqual(row, (digest, len(payload)))

    def test_different_content_creates_a_second_object(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
            a = Path(tmp) / "a.bin"
            b = Path(tmp) / "b.bin"
            a.write_bytes(b"alpha")
            b.write_bytes(b"beta")
            self.assertEqual(self.run_bse("--project", str(project), "object", "put", str(a)).returncode, 0)
            self.assertEqual(self.run_bse("--project", str(project), "object", "put", str(b)).returncode, 0)
            con = sqlite3.connect(project / ".bse" / "state.sqlite")
            try:
                count = con.execute("SELECT COUNT(*) FROM objects").fetchone()[0]
            finally:
                con.close()
            self.assertEqual(count, 2)

    def test_object_put_records_event_with_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
            payload = b"event-payload\n"
            source = Path(tmp) / "payload.bin"
            source.write_bytes(payload)
            digest = hashlib.sha256(payload).hexdigest()
            put = self.run_bse("--project", str(project), "object", "put", str(source))
            self.assertEqual(put.returncode, 0, put.stdout)
            con = sqlite3.connect(project / ".bse" / "state.sqlite")
            try:
                events = con.execute("SELECT seq, kind, payload_ref FROM events ORDER BY seq").fetchall()
            finally:
                con.close()
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0][1], "object.put")
            self.assertEqual(events[0][2], digest)
            log = self.run_bse("--project", str(project), "--format", "jsonl", "log")
            self.assertEqual(log.returncode, 0, log.stdout)
            self.assertIn(digest, log.stdout)

    def test_crash_between_file_and_db_leaves_no_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
            payload = b"crash-between-file-and-db\n"
            source = Path(tmp) / "payload.bin"
            source.write_bytes(payload)
            digest = hashlib.sha256(payload).hexdigest()
            crashed = self.run_bse(
                "--project",
                str(project),
                "object",
                "put",
                str(source),
                extra_env={"BSE_CRASH_AFTER_PUBLISH": "1"},
            )
            self.assertNotEqual(crashed.returncode, 0, crashed.stdout)
            stored = project / ".bse" / "objects" / digest[:2] / digest
            self.assertTrue(stored.is_file())
            con = sqlite3.connect(project / ".bse" / "state.sqlite")
            try:
                objects = con.execute("SELECT COUNT(*) FROM objects").fetchone()[0]
                events = con.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            finally:
                con.close()
            self.assertEqual(objects, 0)
            self.assertEqual(events, 0)
            recovered = self.run_bse("--project", str(project), "object", "put", str(source))
            self.assertEqual(recovered.returncode, 0, recovered.stdout)
            con = sqlite3.connect(project / ".bse" / "state.sqlite")
            try:
                objects = con.execute("SELECT COUNT(*) FROM objects").fetchone()[0]
                events = con.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            finally:
                con.close()
            self.assertEqual(objects, 1)
            self.assertEqual(events, 1)

    def test_missing_referenced_object_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
            source = Path(tmp) / "payload.bin"
            source.write_bytes(b"to-be-deleted\n")
            put = self.run_bse("--project", str(project), "object", "put", str(source))
            self.assertEqual(put.returncode, 0, put.stdout)
            digest = put.stdout.strip()
            stored = project / ".bse" / "objects" / digest[:2] / digest
            stored.unlink()
            proc = self.run_bse("--project", str(project), "doctor")
            self.assertNotEqual(proc.returncode, 0, proc.stdout)
            self.assertIn("STORE_ERROR", proc.stdout)
            self.assertIn(digest, proc.stdout)

    def test_changed_adapter_invalidates_cache_for_identical_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
            source = Path(tmp) / "gain.py"
            source.write_text("def gain(x):\n    return x\n")
            stored = self.run_bse(
                "--project", str(project), "cache", "put", "--adapter", "python-1", str(source)
            )
            self.assertEqual(stored.returncode, 0, stored.stdout)
            hit = self.run_bse(
                "--project", str(project), "cache", "get", "--adapter", "python-1", str(source)
            )
            self.assertEqual(hit.returncode, 0, hit.stdout)
            self.assertIn("hit", hit.stdout)
            miss = self.run_bse(
                "--project", str(project), "cache", "get", "--adapter", "python-2", str(source)
            )
            self.assertEqual(miss.returncode, 0, miss.stdout)
            self.assertIn("miss", miss.stdout)
            still = self.run_bse(
                "--project", str(project), "cache", "get", "--adapter", "python-1", str(source)
            )
            self.assertEqual(still.returncode, 0, still.stdout)
            self.assertIn("hit", still.stdout)

    def test_backup_restore_recovers_objects_and_journal(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
            source = Path(tmp) / "payload.bin"
            payload = b"restore-me\n"
            source.write_bytes(payload)
            digest = hashlib.sha256(payload).hexdigest()
            put = self.run_bse("--project", str(project), "object", "put", str(source))
            self.assertEqual(put.returncode, 0, put.stdout)
            backup = Path(tmp) / "backup"
            made = self.run_bse("--project", str(project), "backup", str(backup))
            self.assertEqual(made.returncode, 0, made.stdout)
            stored = project / ".bse" / "objects" / digest[:2] / digest
            stored.unlink()
            (project / ".bse" / "state.sqlite").unlink()
            broken = self.run_bse("--project", str(project), "doctor")
            self.assertNotEqual(broken.returncode, 0, broken.stdout)
            restored = self.run_bse("--project", str(project), "restore", str(backup))
            self.assertEqual(restored.returncode, 0, restored.stdout)
            self.assertTrue(stored.is_file())
            self.assertEqual(stored.read_bytes(), payload)
            log = self.run_bse("--project", str(project), "--format", "jsonl", "log")
            self.assertEqual(log.returncode, 0, log.stdout)
            self.assertIn(digest, log.stdout)
            doctor = self.run_bse("--project", str(project), "doctor")
            self.assertEqual(doctor.returncode, 0, doctor.stdout)

    def test_missing_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "gain-demo"
            self.assertEqual(self.run_bse("init", str(project)).returncode, 0)
            missing = Path(tmp) / "absent.bin"
            proc = self.run_bse("--project", str(project), "object", "put", str(missing))
            self.assertNotEqual(proc.returncode, 0, proc.stdout)
            self.assertIn("STORE_ERROR", proc.stdout)


if __name__ == "__main__":
    unittest.main()
