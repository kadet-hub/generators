"""Data sources of the rabbitmq generator's Secrets and ConfigMaps (docs/specs/rabbitmq.md, RMQ-4)."""

from .test_names import render


def test_entry_without_source_fails():
    for section, field in (("secrets", "data"), ("secrets", "string_data"), ("configs", "data")):
        entries = {"password": {"value": "hunter2"}, "username": {"vaule": "app"}}
        try:
            render(**{section: {"app": {field: entries}}})
        except ValueError as e:
            assert str(e) == f"rabbitmq: {field} entry 'username' of 'app' needs one of 'value', 'template' or 'file'"
        else:
            raise AssertionError(f"{section} {field}: an entry without a source compiled")


def test_sources():
    out = render(secrets={"app": {"string_data": {"a": {"value": "x"}, "b": {"file": __file__}}}})
    data = out["messaging/app-secret"]["stringData"]
    assert data["a"] == "x"
    assert data["b"].startswith('"""Data sources')
