"""One small, attributable next step per topic."""

FIELD = "next_step"
KINDS = ("observed", "user_declared", "inference")


def update_next(store, topic, version, operation, next_step, kind, source, reason):
    return store.put(
        record_id=topic,
        operation_id=operation,
        expected_version=version,
        field=FIELD,
        value=next_step,
        kind=kind,
        source_ref=source,
        reason=reason,
    )
