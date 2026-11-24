import os
import tempfile
import threading
import unittest

from nexus.store import ContextStore


class ContextStoreTests(unittest.TestCase):
    def setUp(self):
        self._temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self._temp_dir.name, "context.sqlite3")
        self._stores = []
        self.store = self._new_store()

    def tearDown(self):
        for store in reversed(self._stores):
            store.close()
        self._temp_dir.cleanup()

    def _new_store(self):
        store = ContextStore(self.db_path)
        self._stores.append(store)
        return store

    def _put(self, **overrides):
        values = {
            "record_id": "person-1",
            "operation_id": "op-1",
            "expected_version": 0,
            "field": "display_name",
            "value": "Alice",
            "kind": "user_declared",
            "source_ref": "fixture:seed",
            "reason": "initial synthetic value",
        }
        values.update(overrides)
        return self.store.put(**values)

    def test_initial_read_is_empty(self):
        result = self.store.read("person-1")
        self.assertEqual(
            result,
            {
                "ok": True,
                "record_id": "person-1",
                "version": 0,
                "current": None,
            },
        )

    def test_successful_write_is_readable_from_new_instance(self):
        written = self._put()
        self.assertTrue(written["ok"])
        self.assertFalse(written["replayed"])
        self.assertEqual(written["version"], 1)
        self.assertEqual(written["previous_version"], 0)
        self.assertIsNone(written["before"])
        self.assertEqual(
            set(written["current"]["display_name"]),
            {
                "value",
                "kind",
                "source_ref",
                "reason",
                "operation_id",
                "observed_at",
            },
        )
        self.assertEqual(written["current"]["display_name"]["value"], "Alice")

        self.store.close()
        reopened = self._new_store()
        result = reopened.read("person-1")
        self.assertEqual(result["version"], 1)
        self.assertEqual(result["current"], written["current"])
        self.assertNotIn("before", result)
        self.assertNotIn("after", result)

    def test_replay_is_stable_and_does_not_write_again(self):
        first = self._put()
        snapshot = self.store.read("person-1")
        replay = self._put()
        expected = dict(first)
        expected["replayed"] = True
        self.assertEqual(replay, expected)
        self.assertEqual(self.store.read("person-1"), snapshot)
        self.assertEqual(self.store.read("person-1")["version"], 1)

        second = self._put(
            operation_id="op-2",
            expected_version=1,
            field="role",
            value="engineer",
            kind="observed",
            source_ref="fixture:role",
            reason="second synthetic value",
        )
        self.assertTrue(second["ok"])
        self.assertEqual(second["version"], 2)

        self.store.close()
        reopened = self._new_store()
        old_replay = reopened.put(
            "person-1",
            "op-1",
            0,
            "display_name",
            "Alice",
            "user_declared",
            "fixture:seed",
            "initial synthetic value",
        )
        self.assertTrue(old_replay["ok"])
        self.assertTrue(old_replay["replayed"])
        self.assertEqual(old_replay["version"], 1)
        self.assertEqual(old_replay["current"], first["current"])
        self.assertEqual(reopened.read("person-1")["version"], 2)
        self.assertEqual(reopened.read("person-1")["current"]["role"]["value"], "engineer")

    def test_operation_id_with_changed_content_conflicts(self):
        first = self._put()
        before = self.store.read("person-1")
        changed = self._put(value="Mallory")
        self.assertFalse(changed["ok"])
        self.assertEqual(changed["code"], "OPERATION_ID_CONFLICT")
        self.assertEqual(changed["current_version"], 1)

        changed_reason = self._put(reason="a different reason")
        self.assertFalse(changed_reason["ok"])
        self.assertEqual(changed_reason["code"], "OPERATION_ID_CONFLICT")
        self.assertEqual(self.store.read("person-1"), before)

        other_record = self._put(record_id="person-2")
        self.assertFalse(other_record["ok"])
        self.assertEqual(other_record["code"], "OPERATION_ID_CONFLICT")
        self.assertEqual(self.store.read("person-2")["version"], 0)
        self.assertEqual(first["version"], 1)

    def test_version_conflict_for_new_operation(self):
        self._put()
        before = self.store.read("person-1")
        conflict = self._put(
            operation_id="op-2",
            expected_version=0,
            field="role",
            value="writer",
        )
        self.assertFalse(conflict["ok"])
        self.assertEqual(conflict["code"], "VERSION_CONFLICT")
        self.assertEqual(conflict["current_version"], 1)
        self.assertEqual(conflict["expected_version"], 0)
        self.assertEqual(self.store.read("person-1"), before)

    def test_concurrent_same_version_has_exactly_one_winner(self):
        other_store = self._new_store()
        barrier = threading.Barrier(2)
        results = []
        results_lock = threading.Lock()

        def worker(store, operation_id, field, value):
            barrier.wait(timeout=5)
            result = store.put(
                "person-1",
                operation_id,
                0,
                field,
                value,
                "observed",
                "fixture:concurrency",
                "concurrent synthetic update",
            )
            with results_lock:
                results.append(result)

        threads = [
            threading.Thread(
                target=worker,
                args=(self.store, "op-a", "display_name", "Alice"),
            ),
            threading.Thread(
                target=worker,
                args=(other_store, "op-b", "role", "engineer"),
            ),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
            self.assertFalse(thread.is_alive())

        self.assertEqual(len(results), 2)
        winners = [result for result in results if result["ok"]]
        losers = [result for result in results if not result["ok"]]
        self.assertEqual(len(winners), 1)
        self.assertEqual(len(losers), 1)
        self.assertEqual(losers[0]["code"], "VERSION_CONFLICT")
        self.assertEqual(losers[0]["current_version"], 1)

        current = self.store.read("person-1")
        self.assertEqual(current["version"], 1)
        self.assertEqual(len(current["current"]), 1)
        self.assertIn(winners[0]["field"], current["current"])

    def test_correction_and_receipt_trace_previous_value(self):
        initial = self._put(
            operation_id="op-initial",
            value="old name",
            kind="observed",
            source_ref="fixture:initial",
            reason="initial observation",
        )
        self.assertEqual(self.store.read("person-1")["current"]["display_name"]["value"], "old name")

        corrected = self._put(
            operation_id="op-correction",
            expected_version=1,
            value="new name",
            kind="user_declared",
            source_ref="fixture:correction",
            reason="user corrected the earlier value",
        )
        self.assertTrue(corrected["ok"])
        self.assertEqual(corrected["version"], 2)
        self.assertEqual(corrected["previous_version"], 1)
        self.assertEqual(corrected["before"]["value"], "old name")
        self.assertEqual(corrected["before"]["operation_id"], "op-initial")
        self.assertEqual(corrected["after"]["value"], "new name")
        self.assertEqual(
            self.store.read("person-1")["current"]["display_name"]["value"],
            "new name",
        )

        old_receipt = self.store.receipt("op-initial")
        self.assertTrue(old_receipt["replayed"])
        self.assertIsNone(old_receipt["before"])
        self.assertEqual(old_receipt["after"]["value"], "old name")
        self.assertEqual(old_receipt["current"]["display_name"]["value"], "old name")
        self.assertEqual(old_receipt["version"], 1)

        new_receipt = self.store.receipt("op-correction")
        self.assertTrue(new_receipt["replayed"])
        expected = dict(corrected)
        expected["replayed"] = True
        self.assertEqual(new_receipt, expected)
        self.assertEqual(new_receipt["before"]["value"], "old name")

        missing = self.store.receipt("missing-operation")
        self.assertFalse(missing["ok"])
        self.assertEqual(missing["code"], "MISSING_OPERATION")
        self.assertEqual(missing["operation_id"], "missing-operation")

    def test_bad_shapes_do_not_change_the_store(self):
        invalid_calls = [
            (
                "INVALID_EXPECTED_VERSION",
                lambda: self._put(expected_version=True),
            ),
            (
                "INVALID_EXPECTED_VERSION",
                lambda: self._put(expected_version=-1),
            ),
            (
                "INVALID_KIND",
                lambda: self._put(kind="guessed"),
            ),
            (
                "INVALID_SOURCE_REF",
                lambda: self._put(source_ref=""),
            ),
            (
                "INVALID_REASON",
                lambda: self._put(reason="   "),
            ),
            (
                "INVALID_FIELD",
                lambda: self._put(field=""),
            ),
            (
                "INVALID_VALUE",
                lambda: self._put(value=""),
            ),
            (
                "INVALID_VALUE",
                lambda: self._put(value=["not", "a", "scalar"]),
            ),
            (
                "INVALID_RECORD_ID",
                lambda: self._put(record_id="r" * 129),
            ),
            (
                "INVALID_OPERATION_ID",
                lambda: self._put(operation_id="o" * 129),
            ),
            (
                "INVALID_FIELD",
                lambda: self._put(field="f" * 129),
            ),
            (
                "INVALID_VALUE",
                lambda: self._put(value="v" * 4097),
            ),
            (
                "INVALID_SOURCE_REF",
                lambda: self._put(source_ref="s" * 513),
            ),
            (
                "INVALID_REASON",
                lambda: self._put(reason="r" * 2001),
            ),
            (
                "INVALID_RECORD_ID",
                lambda: self._put(record_id="bad\x00id"),
            ),
            (
                "UNEXPECTED_FIELDS",
                lambda: self._put(command="do-something"),
            ),
        ]
        for index, (expected_code, call) in enumerate(invalid_calls):
            result = call()
            self.assertFalse(result["ok"], msg="case %d unexpectedly succeeded" % index)
            self.assertEqual(result["code"], expected_code)
            self.assertEqual(self.store.read("person-1")["version"], 0)
            self.assertIsNone(self.store.read("person-1")["current"])

        self.assertFalse(self.store.read("person-1", extra=True)["ok"])
        self.assertEqual(
            self.store.read("person-1", extra=True)["code"], "UNEXPECTED_FIELDS"
        )
        self.assertEqual(self.store.read("person-1")["version"], 0)

    def test_failed_store_does_not_leak_path_or_sqlite_error(self):
        self.store.close()
        result = self.store.read("person-1")
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "STORE_ERROR")
        self.assertNotIn(self.db_path, str(result))
        self.assertNotIn("sqlite", str(result).lower())


if __name__ == "__main__":
    unittest.main()
