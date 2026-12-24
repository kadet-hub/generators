"""Data sources of the rabbitmq generator's Secrets and ConfigMaps (docs/specs/rabbitmq.md, RMQ-4)."""

from .test_names import render


def error(section, field):
    """The message of a compile with an entry that has no source."""
    entries = {"password": {"value": "hunter2"}, "username": {"vaule": "app"}}
    try:
        render(**{section: {"app": {field: entries}}})
    except ValueError as e:
        return str(e)
    raise AssertionError(f"{section} {field}: an entry without a source compiled")


def test_entry_without_source_fails():
    reason = "of 'app' needs one of 'value', 'template' or 'file'"
    assert error("secrets", "data") == f"rabbitmq: data entry 'username' {reason}"
    assert error("secrets", "string_data") == f"rabbitmq: string_data entry 'username' {reason}"
    assert error("configs", "data") == f"rabbitmq: data entry 'username' {reason}"


def test_sources():
    out = render(secrets={"app": {"string_data": {"a": {"value": "x"}, "b": {"file": __file__}}}})
    data = out["messaging/app-secret"]["stringData"]
    assert data["a"] == "x"
    assert data["b"].startswith('"""Data sources')


def test_directory_must_exist():  # RMQ-6
    missing = f"{__file__}/typo"
    for section in ("secrets", "configs"):
        try:
            out = render(**{section: {"app": {"directory": missing}}})
        except ValueError as e:
            assert str(e) == f"rabbitmq: directory '{missing}' of 'app' is not a directory"
        else:
            raise AssertionError(f"{section}: a missing directory compiled: {out}")
