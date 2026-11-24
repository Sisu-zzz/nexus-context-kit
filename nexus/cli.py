"""Offline demo and explicitly scoped local database commands."""

import argparse
from contextlib import closing
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from .records import FIELD, KINDS, update_next
from .store import ContextStore


def _demo(json_output):
    # Each operation uses an independent program. No host, AI, or account is involved.
    topic = "lamp"
    old = "Recheck the loose connector."
    new = "Run a cold start and record the result."
    with TemporaryDirectory(prefix="nexus-demo-") as directory:
        database = Path(directory) / "demo.sqlite3"

        def run(*words, expect=0):
            args = [sys.executable, "-B", "-m", "nexus", "--db", database, *words]
            result = subprocess.run(args, cwd=Path(__file__).resolve().parent.parent,
                                    text=True, encoding="utf-8", capture_output=True, timeout=20)
            if result.returncode != expect:
                raise RuntimeError(f"unexpected demo command exit ({result.returncode})")
            return json.loads(result.stdout)

        def put(version, operation, text, kind):
            return ("set", topic, text, "--base", str(version), "--op", operation, "--kind", kind,
                    "--source", "synthetic:lamp", "--reason", "Fictional demo")

        run(*put(0, "demo-start", old, "user_declared"))
        a = run("get", topic)
        change = put(1, "demo-update", new, "observed")
        committed = run(*change)
        b = run("get", topic)
        stale = run(*put(a["version"], "demo-stale", old, "inference"), expect=2)
        retry = run(*change)
        final = run("get", topic)
        steps = [
            {"id": "first_read", "version": a["version"], "next_step": a["current"][FIELD]["value"]},
            {"id": "committed", "version": committed["version"]},
            {"id": "fresh_read", "version": b["version"], "next_step": b["current"][FIELD]["value"]},
            {"id": "stale_write", "refusal": stale["code"], "current_version": stale["current_version"]},
            {"id": "retry", "replayed": retry["replayed"], "version": retry["version"]},
        ]
        wanted = [a["version"] == 1, a["current"][FIELD]["value"] == old,
                  committed["version"] == b["version"] == 2, b["current"][FIELD]["value"] == new,
                  stale["code"] == "VERSION_CONFLICT" and stale["current_version"] == 2,
                  retry["replayed"] and retry["version"] == 2, b == final]
        if not all(wanted):
            raise RuntimeError("demo state or revision did not match; see the contract tests")
        if json_output:
            print(json.dumps({"case": "synthetic:lamp", "steps": steps, "verified": True}, indent=2))
        else:
            print("NEXUS / offline demo (fictional lamp project)")
            print(f"A / read v1: {old}")
            print("A / verified update committed as v2")
            print(f"B / fresh process, read v2: {new}")
            print("A / write based on v1 blocked: VERSION_CONFLICT (current v2)")
            print("A / same operation retried: original receipt; still v2")
            print("OK / Model-free and no state left behind.")
    return 0


def _parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, help="explicit SQLite file for get, set and receipt")
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="run the offline fixture in temporary storage")
    demo.add_argument("--json", action="store_true")
    get = commands.add_parser("get", help="read the latest next step and evidence")
    get.add_argument("topic")
    put = commands.add_parser("set", help="commit an update based on a known version")
    put.add_argument("topic")
    put.add_argument("next_step")
    put.add_argument("--base", type=int, required=True, help="version from get; 0 to create")
    put.add_argument("--op", required=True, help="unique operation ID; use the same ID for an exact retry")
    put.add_argument("--kind", choices=KINDS, required=True)
    put.add_argument("--source", required=True)
    put.add_argument("--reason", required=True)
    receipt = commands.add_parser("receipt", help="retrieve a committed receipt by operation ID")
    receipt.add_argument("operation_id")
    return parser


def main(argv=None):
    parser = _parser()
    args = parser.parse_args(argv)
    if args.command == "demo":
        if args.db is not None:
            parser.error("demo always uses an isolated temporary database; omit --db")
        try:
            return _demo(args.json)
        except (OSError, ValueError, KeyError, RuntimeError, subprocess.TimeoutExpired) as error:
            print(f"Demo failed: {error}", file=sys.stderr)
            return 1
    if args.db is None:
        parser.error("--db is required before the command")
    try:
        with closing(ContextStore(args.db, read_only=args.command != "set")) as store:
            if args.command == "get":
                result = store.read(args.topic)
            elif args.command == "receipt":
                result = store.receipt(args.operation_id)
            else:
                result = update_next(store, args.topic, args.base, args.op,
                                     args.next_step, args.kind, args.source, args.reason)
    except (RuntimeError, OSError):
        result = {"ok": False, "code": "DB_UNAVAILABLE",
                  "message": "Use an existing Nexus database, or initialize one with set --base 0."}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2
