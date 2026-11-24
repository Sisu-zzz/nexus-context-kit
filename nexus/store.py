"""Small transactional SQLite store for versioned, single-field context records.

The store only persists what a caller explicitly provides.  It does not infer
professional abilities, authenticate a user, read files, or execute commands.
"""

import json
import math
import os
import sqlite3
import threading
import unicodedata
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path

_ALLOWED_KINDS = ("observed", "user_declared", "inference")
_LIMITS = {
    "record_id": 128,
    "operation_id": 128,
    "field": 128,
    "value": 4096,
    "source_ref": 512,
    "reason": 2000,
}
_MAX_VERSION = 2**63 - 1
_DATABASE_ID = 0x4E585553  # NXUS
_SCHEMA_VERSION = 1


def _check_identity(connection):
    app_id = connection.execute("PRAGMA application_id").fetchone()[0]
    schema = connection.execute("PRAGMA user_version").fetchone()[0]
    if (app_id, schema) != (_DATABASE_ID, _SCHEMA_VERSION):
        raise ValueError("not a supported NEXUS database")


def _create_private_if_missing(path):
    if path == ":memory:":
        return
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return
    os.close(fd)


def _error(code, message, **details):
    result = {"ok": False, "code": code, "message": message}
    result.update(details)
    return result


def _unexpected_fields(extra_fields):
    return _error(
        "UNEXPECTED_FIELDS",
        "unexpected keyword argument(s)",
        unexpected_fields=sorted(extra_fields),
    )


def _text_error(value, code, label, max_length, allow_multiline=False):
    if type(value) is not str:
        return _error(code, "%s must be a string" % label, field=label)
    if not value or value != value.strip():
        return _error(
            code,
            "%s must be non-empty without surrounding whitespace" % label,
            field=label,
        )
    if len(value) > max_length:
        return _error(
            code,
            "%s exceeds the maximum length of %d" % (label, max_length),
            field=label,
        )
    for char in value:
        if allow_multiline and char in ("\n", "\t"):
            continue
        if char == "\x00" or unicodedata.category(char).startswith("C"):
            return _error(code, "%s contains control characters" % label, field=label)
    return None


def _value_error(value):
    if type(value) is str:
        if not value.strip():
            return _error("INVALID_VALUE", "value must not be empty")
        if len(value) > _LIMITS["value"]:
            return _error(
                "INVALID_VALUE",
                "value exceeds the maximum length of %d" % _LIMITS["value"],
            )
        for char in value:
            if char in ("\n", "\t"):
                continue
            if char == "\x00" or unicodedata.category(char).startswith("C"):
                return _error("INVALID_VALUE", "value contains control characters")
        return None
    if type(value) is bool:
        return None
    if type(value) is int:
        if value < -_MAX_VERSION or value > _MAX_VERSION:
            return _error("INVALID_VALUE", "integer value is out of range")
        return None
    if type(value) is float:
        if not math.isfinite(value):
            return _error("INVALID_VALUE", "value must be finite")
        return None
    return _error(
        "INVALID_VALUE",
        "value must be a non-empty string, boolean, or finite number",
    )


def _validate_put_args(
    record_id,
    operation_id,
    expected_version,
    field,
    value,
    kind,
    source_ref,
    reason,
    extra_fields,
):
    if extra_fields:
        return _unexpected_fields(extra_fields)

    error = _text_error(
        record_id, "INVALID_RECORD_ID", "record_id", _LIMITS["record_id"]
    )
    if error:
        return error
    error = _text_error(
        operation_id, "INVALID_OPERATION_ID", "operation_id", _LIMITS["operation_id"]
    )
    if error:
        return error
    if type(expected_version) is not int:
        return _error(
            "INVALID_EXPECTED_VERSION",
            "expected_version must be an integer",
            field="expected_version",
        )
    if expected_version < 0 or expected_version > _MAX_VERSION:
        return _error(
            "INVALID_EXPECTED_VERSION",
            "expected_version must be between 0 and %d" % _MAX_VERSION,
            field="expected_version",
        )
    error = _text_error(field, "INVALID_FIELD", "field", _LIMITS["field"])
    if error:
        return error
    error = _value_error(value)
    if error:
        return error
    if type(kind) is not str or kind not in _ALLOWED_KINDS:
        return _error(
            "INVALID_KIND",
            "kind must be one of observed, user_declared, inference",
            field="kind",
        )
    error = _text_error(
        source_ref, "INVALID_SOURCE_REF", "source_ref", _LIMITS["source_ref"]
    )
    if error:
        return error
    error = _text_error(
        reason,
        "INVALID_REASON",
        "reason",
        _LIMITS["reason"],
        allow_multiline=True,
    )
    if error:
        return error
    return None


def _request_digest(
    record_id, operation_id, expected_version, field, value, kind, source_ref, reason
):
    payload = [
        record_id,
        operation_id,
        expected_version,
        field,
        value,
        kind,
        source_ref,
        reason,
    ]
    encoded = json.dumps(
        payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    return sha256(encoded.encode("utf-8")).hexdigest()


def _now():
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def _entry_from_row(row):
    return {
        "value": json.loads(row[1]),
        "kind": row[2],
        "source_ref": row[3],
        "reason": row[4],
        "operation_id": row[5],
        "observed_at": row[6],
    }


class ContextStore:
    """A versioned context store bound to one caller-supplied SQLite file."""

    def __init__(self, db_path, *, read_only=False):
        try:
            path = os.fspath(db_path)
        except TypeError:
            raise TypeError("db_path must be a filesystem path") from None
        if isinstance(path, bytes):
            path = os.fsdecode(path)
        if not path:
            raise ValueError("db_path must not be empty")

        self._lock = threading.RLock()
        self._conn = None
        self._read_only = read_only
        connection = None
        try:
            if not read_only:
                _create_private_if_missing(path)
            sqlite_path = Path(path).absolute().as_uri() + "?mode=ro" if read_only else path
            connection = sqlite3.connect(
                sqlite_path,
                uri=read_only,
                timeout=10.0,
                isolation_level=None,
                check_same_thread=False,
            )
            connection.execute("PRAGMA busy_timeout = 10000")
            connection.execute("PRAGMA foreign_keys = ON")
            if read_only:
                _check_identity(connection)
                connection.execute("SELECT version FROM context_records LIMIT 0")
                self._conn = connection
                return
            connection.execute("BEGIN IMMEDIATE")
            try:
                app_id = connection.execute("PRAGMA application_id").fetchone()[0]
                schema = connection.execute("PRAGMA user_version").fetchone()[0]
                has_objects = connection.execute(
                    "SELECT 1 FROM sqlite_master LIMIT 1"
                ).fetchone() is not None
                if app_id or schema or has_objects:
                    _check_identity(connection)
                else:
                    connection.execute(f"PRAGMA application_id = {_DATABASE_ID}")
                    connection.execute(f"PRAGMA user_version = {_SCHEMA_VERSION}")
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS context_records (
                        record_id TEXT PRIMARY KEY,
                        version INTEGER NOT NULL CHECK (version >= 1),
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS context_fields (
                        record_id TEXT NOT NULL,
                        field TEXT NOT NULL,
                        value_json TEXT NOT NULL,
                        kind TEXT NOT NULL,
                        source_ref TEXT NOT NULL,
                        reason TEXT NOT NULL,
                        operation_id TEXT NOT NULL,
                        observed_at TEXT NOT NULL,
                        PRIMARY KEY (record_id, field),
                        FOREIGN KEY (record_id)
                            REFERENCES context_records(record_id)
                            ON DELETE CASCADE
                    )
                    """
                )
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS context_operations (
                        operation_id TEXT PRIMARY KEY,
                        request_hash TEXT NOT NULL,
                        record_id TEXT NOT NULL,
                        version INTEGER NOT NULL,
                        receipt_json TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                    """
                )
                connection.execute("COMMIT")
            except Exception:
                try:
                    connection.execute("ROLLBACK")
                except Exception:
                    pass
                raise
        except Exception:
            if connection is not None:
                try:
                    connection.close()
                except Exception:
                    pass
            raise RuntimeError("CONTEXT_STORE_INIT_FAILED") from None

        self._conn = connection

    def close(self):
        """Close the store's SQLite connection, if it is still open."""
        with self._lock:
            if self._conn is not None:
                try:
                    self._conn.close()
                finally:
                    self._conn = None

    def _run(self, immediate, action):
        with self._lock:
            connection = self._conn
            if connection is None:
                return _error("STORE_ERROR", "storage operation failed")
            try:
                connection.execute("BEGIN IMMEDIATE" if immediate else "BEGIN")
            except Exception:
                return _error("STORE_ERROR", "storage operation failed")
            try:
                result = action(connection)
                if result.get("ok"):
                    connection.execute("COMMIT")
                else:
                    connection.execute("ROLLBACK")
                return result
            except Exception:
                try:
                    connection.execute("ROLLBACK")
                except Exception:
                    pass
                return _error("STORE_ERROR", "storage operation failed")

    @staticmethod
    def _load_version(connection, record_id):
        row = connection.execute(
            "SELECT version FROM context_records WHERE record_id = ?",
            (record_id,),
        ).fetchone()
        return 0 if row is None else int(row[0])

    @staticmethod
    def _load_current(connection, record_id):
        rows = connection.execute(
            """
            SELECT field, value_json, kind, source_ref, reason,
                   operation_id, observed_at
            FROM context_fields
            WHERE record_id = ?
            ORDER BY field
            """,
            (record_id,),
        ).fetchall()
        return {row[0]: _entry_from_row(row) for row in rows}

    def read(self, record_id, **extra_fields):
        """Read the current version and field map, never historical values."""
        if extra_fields:
            return _unexpected_fields(extra_fields)
        error = _text_error(
            record_id, "INVALID_RECORD_ID", "record_id", _LIMITS["record_id"]
        )
        if error:
            return error

        def action(connection):
            version = self._load_version(connection, record_id)
            if version == 0:
                return {
                    "ok": True,
                    "record_id": record_id,
                    "version": 0,
                    "current": None,
                }
            return {
                "ok": True,
                "record_id": record_id,
                "version": version,
                "current": self._load_current(connection, record_id),
            }

        return self._run(False, action)

    def put(
        self,
        record_id,
        operation_id,
        expected_version,
        field,
        value,
        kind,
        source_ref,
        reason,
        **extra_fields
    ):
        """Commit one field change or replay a previously committed operation."""
        if self._read_only:
            return _error("READ_ONLY", "the store was opened without write access")
        error = _validate_put_args(
            record_id,
            operation_id,
            expected_version,
            field,
            value,
            kind,
            source_ref,
            reason,
            extra_fields,
        )
        if error:
            return error
        request_hash = _request_digest(
            record_id,
            operation_id,
            expected_version,
            field,
            value,
            kind,
            source_ref,
            reason,
        )

        def action(connection):
            row = connection.execute(
                "SELECT request_hash, receipt_json FROM context_operations "
                "WHERE operation_id = ?",
                (operation_id,),
            ).fetchone()
            if row is not None:
                if row[0] == request_hash:
                    receipt = json.loads(row[1])
                    receipt["replayed"] = True
                    return receipt
                return _error(
                    "OPERATION_ID_CONFLICT",
                    "operation_id was already committed with different input",
                    record_id=record_id,
                    operation_id=operation_id,
                    current_version=self._load_version(connection, record_id),
                )

            current_version = self._load_version(connection, record_id)
            if current_version != expected_version:
                return _error(
                    "VERSION_CONFLICT",
                    "expected_version does not match the current version",
                    record_id=record_id,
                    operation_id=operation_id,
                    expected_version=expected_version,
                    current_version=current_version,
                )

            if current_version == _MAX_VERSION:
                return _error("VERSION_EXHAUSTED", "the record cannot be incremented",
                              record_id=record_id, current_version=current_version)
            current_before = self._load_current(connection, record_id)
            before = current_before.get(field)
            observed_at = _now()
            after = {
                "value": value,
                "kind": kind,
                "source_ref": source_ref,
                "reason": reason,
                "operation_id": operation_id,
                "observed_at": observed_at,
            }
            new_version = current_version + 1

            connection.execute(
                """
                INSERT INTO context_records(record_id, version, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(record_id) DO UPDATE SET
                    version = excluded.version,
                    updated_at = excluded.updated_at
                """,
                (record_id, new_version, observed_at),
            )
            connection.execute(
                """
                INSERT INTO context_fields(
                    record_id, field, value_json, kind, source_ref, reason,
                    operation_id, observed_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(record_id, field) DO UPDATE SET
                    value_json = excluded.value_json,
                    kind = excluded.kind,
                    source_ref = excluded.source_ref,
                    reason = excluded.reason,
                    operation_id = excluded.operation_id,
                    observed_at = excluded.observed_at
                """,
                (
                    record_id,
                    field,
                    json.dumps(
                        value, ensure_ascii=False, allow_nan=False, separators=(",", ":")
                    ),
                    kind,
                    source_ref,
                    reason,
                    operation_id,
                    observed_at,
                ),
            )

            receipt = {
                "ok": True,
                "record_id": record_id,
                "operation_id": operation_id,
                "field": field,
                "version": new_version,
                "previous_version": current_version,
                "current": self._load_current(connection, record_id),
                "before": before,
                "after": after,
                "replayed": False,
            }
            receipt_json = json.dumps(
                receipt,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            )
            connection.execute(
                """
                INSERT INTO context_operations(
                    operation_id, request_hash, record_id, version,
                    receipt_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    operation_id,
                    request_hash,
                    record_id,
                    new_version,
                    receipt_json,
                    observed_at,
                ),
            )
            return receipt

        return self._run(True, action)

    def receipt(self, operation_id, **extra_fields):
        """Return the immutable committed receipt for an operation."""
        if extra_fields:
            return _unexpected_fields(extra_fields)
        error = _text_error(
            operation_id,
            "INVALID_OPERATION_ID",
            "operation_id",
            _LIMITS["operation_id"],
        )
        if error:
            return error

        def action(connection):
            row = connection.execute(
                "SELECT receipt_json FROM context_operations WHERE operation_id = ?",
                (operation_id,),
            ).fetchone()
            if row is None:
                return _error(
                    "MISSING_OPERATION",
                    "operation not found",
                    operation_id=operation_id,
                )
            receipt = json.loads(row[0])
            receipt["replayed"] = True
            return receipt

        return self._run(False, action)
