"""Unit tests of the calico generator (docs/specs/calico.md); command in the spec's implementation inventory."""

from ..resources import _rules


def test_ports_must_not_be_a_string():
    for ports in ("8080", 8080, {"8080": "TCP"}, "", {}):
        try:
            _rules([{"action": "Allow", "ports": ports}], "NetworkPolicy web: ingress")
        except ValueError as e:
            assert str(e) == f"NetworkPolicy web: ingress[0]: ports takes a list, not {ports!r}", e
        else:
            raise AssertionError(f"no ValueError for {ports!r}")
    for rule in ("Allow", 8080):
        try:
            _rules([rule], "NetworkPolicy web: ingress")
        except ValueError as e:
            assert str(e) == f"NetworkPolicy web: ingress[0]: a rule takes a mapping, not {rule!r}", e
        else:
            raise AssertionError(f"no ValueError for {rule!r}")
    for rules in ("Allow", {"action": "Allow"}):
        try:
            _rules(rules, "NetworkPolicy web: ingress")
        except ValueError as e:
            assert str(e) == f"NetworkPolicy web: ingress takes a list, not {rules!r}", e
        else:
            raise AssertionError(f"no ValueError for {rules!r}")
    rules = _rules([{"action": "Allow", "ports": [8080]}], "NetworkPolicy web: ingress")
    assert rules == [{"action": "Allow", "protocol": "TCP", "destination": {"ports": [8080]}}], rules
