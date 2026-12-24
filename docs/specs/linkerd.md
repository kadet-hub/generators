# linkerd generator

Status: As-built
Code: `linkerd/`, `conftest.py`
Verified against: main @ 8dc4fe9

## Problem and decision

The generator has shipped without a spec. Its behaviour is described in
`linkerd/README.md`. This spec starts with the list-valued keys of the authentication resources, and gets further
requirements when a change touches them.

`identity_refs` of a MeshTLSAuthentication and `networks` of a
NetworkAuthentication take a list and were looped without a check. Python
loops a string character by character, so `identity_refs: web` rendered
the ServiceAccounts `w`, `e` and `b` as trusted identities. It compiled
without a warning.

## List-valued keys

- LNK-1: The compile MUST fail, naming the resource and the key, when
  `identity_refs` or `networks`, or `required_authentication_refs` of an
  AuthorizationPolicy, is not a list.

  This holds for `spec.requiredAuthenticationRefs` too, which rendered
  one reference per character. A mapping would be looped by its keys, so
  `networks: {cidr: 192.0.2.0/24}` rendered the network `cidr`.

  - Test: `linkerd/tests/test_authentications.py::test_lists_must_not_be_strings`
  - Since: #294

## Open questions

None.

## Implementation inventory

| Item | Value |
|---|---|
| Check | `linkerd/__init__.py` (`_list`, called from `LinkerdMeshTLSAuthentication.body` and `LinkerdNetworkAuthentication.body`) |
| Unit tests | `linkerd/tests/test_authentications.py` with `conftest.py`, run from the repository root with `PYTHONDONTWRITEBYTECODE=1 uv run -p 3.12 --with pytest --with 'kapitan==0.36.3' --with 'omegaconf==2.4.0.dev4' python3 -m pytest -q -p no:cacheprovider linkerd/tests` |
