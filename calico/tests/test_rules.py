"""Unit tests of the calico generator (docs/specs/calico.md); command in the spec's implementation inventory."""

from ..resources import _rules


def test_ports_must_not_be_a_string():
    try:
        _rules([{"action": "Allow", "ports": "8080"}], "NetworkPolicy web: ingress")
    except ValueError as e:
        assert "NetworkPolicy web: ingress[0]: ports takes a list" in str(e), e
    else:
        raise AssertionError("no ValueError")
    rules = _rules([{"action": "Allow", "ports": [8080]}], "NetworkPolicy web: ingress")
    assert rules == [{"action": "Allow", "protocol": "TCP", "destination": {"ports": [8080]}}], rules
