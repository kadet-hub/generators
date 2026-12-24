"""Unit tests of the linkerd generator (docs/specs/linkerd.md); command in the spec's implementation inventory."""

from .. import LinkerdAuthorizationPolicy, LinkerdMeshTLSAuthentication, LinkerdNetworkAuthentication


def test_lists_must_not_be_strings():
    for resource, key, value in (
        (LinkerdMeshTLSAuthentication, "identity_refs", "web"),
        (LinkerdMeshTLSAuthentication, "identities", "web.example.com"),
        (LinkerdNetworkAuthentication, "networks", "192.0.2.0/24"),
        (LinkerdNetworkAuthentication, "networks", {"cidr": "192.0.2.0/24"}),
        (LinkerdNetworkAuthentication, "networks", 10.5),
        (LinkerdAuthorizationPolicy, "required_authentication_refs", "meshtls"),
    ):
        try:
            resource(name="auth", config={key: value})
        except ValueError as e:
            assert str(e).startswith(f"linkerd: {key} of auth takes a list, not "), e
        else:
            raise AssertionError(f"no ValueError for {key}")
    try:
        LinkerdAuthorizationPolicy(name="auth", config={"spec": {"requiredAuthenticationRefs": "meshtls"}})
    except ValueError as e:
        assert str(e) == "linkerd: spec.requiredAuthenticationRefs of auth takes a list, not 'meshtls'", e
    else:
        raise AssertionError("no ValueError for spec.requiredAuthenticationRefs")
    spec = LinkerdMeshTLSAuthentication(name="auth", config={"identity_refs": ["web"]}).root.spec
    assert spec.identityRefs == [{"kind": "ServiceAccount", "name": "web"}], spec
    spec = LinkerdNetworkAuthentication(name="auth", config={"networks": ["192.0.2.0/24"]}).root.spec
    assert spec.networks == [{"cidr": "192.0.2.0/24"}], spec
