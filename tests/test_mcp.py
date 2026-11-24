import asyncio
from contextlib import closing
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

from nexus.records import update_next
from nexus.store import ContextStore


@unittest.skipUnless(importlib.util.find_spec("mcp"), "optional: install .[mcp]")
class MCPStdio(unittest.TestCase):
    def test_two_real_stdio_connections_see_the_same_database_and_check_version(self):
        async def scenario(db):
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client

            root = Path(__file__).resolve().parents[1]

            def params(allow_write=False):
                args = ["-B", "-m", "nexus.mcp_server", "--db", str(db)]
                if allow_write:
                    args.append("--allow-write")
                return StdioServerParameters(command=sys.executable, args=args, cwd=str(root))

            async def fetch(client):
                result = await client.call_tool("latest_next_step", {"topic": "lamp"})
                self.assertFalse(result.isError)
                return result.structuredContent

            async with stdio_client(params()) as (read, write):
                async with ClientSession(read, write) as a:
                    await a.initialize()
                    self.assertEqual([t.name for t in (await a.list_tools()).tools], ["latest_next_step"])
                    initial = await fetch(a)
                    self.assertEqual(initial["version"], 1)
                    self.assertEqual(initial["current"]["next_step"]["value"], "Inspect connector.")
                    denied = await a.call_tool("record_next_step", {})
                    self.assertTrue(denied.isError)

            with closing(ContextStore(db)) as store:
                self.assertTrue(update_next(store, "lamp", 1, "mcp-2", "Cold-start the lamp.",
                                           "observed", "synthetic:lamp", "test update")["ok"])

            async with stdio_client(params(True)) as (read, write):
                async with ClientSession(read, write) as b:
                    await b.initialize()
                    self.assertEqual({t.name for t in (await b.list_tools()).tools},
                                     {"latest_next_step", "record_next_step"})
                    verified = await fetch(b)
                    self.assertEqual(verified["version"], 2)
                    self.assertEqual(verified["current"]["next_step"]["value"], "Cold-start the lamp.")
                    payload = {"topic": "lamp", "expected_version": initial["version"], "operation_id": "mcp-3",
                               "next_step": "Old proposed step.", "kind": "inference",
                               "source": "synthetic:lamp", "reason": "stale write"}
                    denied = await b.call_tool("record_next_step", payload)
                    self.assertEqual(denied.structuredContent["code"], "VERSION_CONFLICT")
                    self.assertEqual(await fetch(b), verified)
                    payload.update(expected_version=2, next_step="Log the flash pattern.",
                                   kind="user_declared", reason="new step")
                    sent = await b.call_tool("record_next_step", payload)
                    self.assertEqual(sent.structuredContent["version"], 3)
                    replay = await b.call_tool("record_next_step", payload)
                    self.assertTrue(replay.structuredContent["replayed"])

        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "context.sqlite3"
            with closing(ContextStore(db)) as setup:
                self.assertTrue(update_next(setup, "lamp", 0, "mcp-1", "Inspect connector.",
                                            "user_declared", "synthetic:lamp", "setup")["ok"])
            asyncio.run(asyncio.wait_for(scenario(db), 35))
