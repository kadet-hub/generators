"""Unit tests of the cilium generator (docs/specs/cilium.md); command in the spec's implementation inventory."""

from .. import CiliumNetworkPolicy


def spec(**config):
    return CiliumNetworkPolicy(name="web", config={"endpoint_selector": {"app": "web"}, **config}).root.spec


def test_lists_must_not_be_strings():
    for fragment, config in (
        ("allow_dns of web takes a list, not '*.example.com'", {"allow_dns": "*.example.com"}),
        ("allow_dns of web takes a list, not 5", {"allow_dns": 5}),
        ("allow_dns of web takes a list", {"allow_dns": {"a.example.com": 1}}),
        ("ports in egress of web takes a list, not '443'", {"egress": [{"ports": "443"}]}),
        ("ports in egress of web takes a list", {"egress": [{"ports": {"443": "TCP"}}]}),
        ("egress of web takes mappings, not '443'", {"egress": ["443"]}),
        ("egress of web takes mappings, not 443", {"egress": [443]}),
    ):
        try:
            spec(**config)
        except ValueError as e:
            assert fragment in str(e), e
        else:
            raise AssertionError(f"no ValueError for {config}")
    egress = spec(allow_dns=["*.example.com"], egress=[{"ports": [443, "53/UDP"]}]).egress
    assert egress[0]["toPorts"] == [{"ports": [{"port": "443"}, {"port": "53", "protocol": "UDP"}]}], egress
    assert egress[1]["toPorts"][0]["rules"] == {"dns": [{"matchPattern": "*.example.com"}]}, egress
    assert spec(allow_dns=True).egress[0]["toPorts"][0]["rules"] == {"dns": [{"matchPattern": "*"}]}
