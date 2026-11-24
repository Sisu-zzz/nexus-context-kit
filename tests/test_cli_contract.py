from contextlib import closing
import json
from pathlib import Path
import sqlite3
import stat
import subprocess
import sys
import tempfile
import unittest

from nexus.store import ContextStore

ROOT = Path(__file__).resolve().parents[1]


class CLIContract(unittest.TestCase):
    def run_cli(self, *args, code=0):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "nexus.py"), *map(str, args)],
                                cwd=ROOT, text=True, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, code, result.stderr)
        return json.loads(result.stdout)

    def test_standalone_demo_checks_the_final_state(self):
        evidence = self.run_cli("demo", "--json")
        self.assertTrue(evidence["verified"])
        history = {item["id"]: item for item in evidence["steps"]}
        self.assertEqual(history["first_read"]["version"], 1)
        self.assertEqual(history["fresh_read"]["version"], 2)
        self.assertEqual(history["stale_write"]["refusal"], "VERSION_CONFLICT")
        self.assertTrue(history["retry"]["replayed"])

    def test_missing_database_read_is_non_creating(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "no database?.sqlite3"
            self.assertEqual(self.run_cli("--db", db, "get", "lamp", code=2)["code"], "DB_UNAVAILABLE")
            self.assertFalse(db.exists())

    def test_other_application_database_is_never_changed(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "other.sqlite3"
            with closing(sqlite3.connect(db)) as conn:
                conn.execute("create table other (row integer)")
                conn.commit()
            before = db.read_bytes()
            result = self.run_cli("--db", db, "set", "lamp", "next", "--base", "0", "--op", "lamp-init",
                                  "--kind", "observed", "--source", "test", "--reason", "test", code=2)
            self.assertEqual(result["code"], "DB_UNAVAILABLE")
            self.assertEqual(db.read_bytes(), before)

    def test_readonly_connection_and_filename_encoding(self):
        with tempfile.TemporaryDirectory() as d:
            name = "测试 #% path.sqlite3" if sys.platform == "win32" else "测试 ?#% path.sqlite3"
            db = Path(d) / name
            args = ("lamp", "lamp-init", 0, "next_step", "Use the safe fixture",
                    "inference", "test", "to verify")
            with closing(ContextStore(db)) as writer:
                self.assertTrue(writer.put(*args)["ok"])
            before = db.read_bytes()
            with closing(ContextStore(db, read_only=True)) as reader:
                self.assertEqual(reader.read("lamp")["version"], 1)
                self.assertEqual(reader.put(*args)["code"], "READ_ONLY")
            self.assertEqual(db.read_bytes(), before)
            if sys.platform != "win32":
                self.assertEqual(stat.S_IMODE(db.stat().st_mode) & 0o077, 0)
