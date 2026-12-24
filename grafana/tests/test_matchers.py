"""Unit tests of the grafana generator's route matchers (docs/specs/grafana.md); command in the spec's implementation inventory."""

from .. import GrafanaNotificationPolicyRoute


def matchers(*entries):
    route = GrafanaNotificationPolicyRoute(name="critical", config={"receiver": "oncall", "matchers": [{"name": "severity", "value": "info", **e} for e in entries]})
    return [(m.get("isEqual"), m.get("isRegex")) for m in route.root.to_dict()["spec"]["matchers"]]


def test_matcher_flags_render_without_type():  # GRF-1
    assert matchers({}, {"type": None}) == [(True, False), (True, False)]
    assert matchers({"isEqual": False}, {"isRegex": True}, {"isEqual": False, "isRegex": True}) == [(False, False), (True, True), (False, True)]
    # with a type, the type decides
    assert matchers({"type": "!="}, {"type": "not_regex"}, {"type": "=~", "isEqual": False}) == [(False, False), (False, True), (True, True)]


def test_unknown_matcher_type_fails():  # GRF-2
    for wrong in ("!=~", "==", ""):
        try:
            out = matchers({"type": wrong})
        except ValueError as e:
            assert str(e) == f"grafana: notification policy route 'critical': matcher type {wrong!r} is unknown, use =, !=, =~, !~, equal, not_equal, regex or not_regex"
        else:
            raise AssertionError(f"no ValueError: {out}")
