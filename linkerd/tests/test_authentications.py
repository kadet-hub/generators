"""Unit tests of the linkerd generator (docs/specs/linkerd.md); command in the spec's implementation inventory."""

from .. import LinkerdMeshTLSAuthentication, LinkerdNetworkAuthentication


def test_lists_must_not_be_strings():
    for resource, key, value in ((LinkerdMeshTLSAuthentication, "identity_refs", "web"), (LinkerdNetworkAuthentication, "networks", "192.0.2.0/24")):
        try:
            resource(name="auth", config={key: value})
        except ValueError as e:
            assert f"{key} of auth" in str(e), e
        else:
            raise AssertionError(f"no ValueError for {key}")
    spec = LinkerdMeshTLSAuthentication(name="auth", config={"identity_refs": ["web"]}).root.spec
    assert spec.identityRefs == [{"kind": "ServiceAccount", "name": "web"}], spec
    spec = LinkerdNetworkAuthentication(name="auth", config={"networks": ["192.0.2.0/24"]}).root.spec
    assert spec.networks == [{"cidr": "192.0.2.0/24"}], spec
