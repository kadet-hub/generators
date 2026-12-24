# cilium generator

Status: As-built
Code: `cilium/`, `conftest.py`
Verified against: main @ 8dc4fe9

## Problem and decision

The generator has shipped without a spec. Its behaviour is described in
`cilium/README.md`. This spec starts with the list-valued shorthands of a policy, and gets further
requirements when a change touches them.

`allow_dns` and a rule's `ports` take a list and were looped without a
check. Python loops a string character by character, so
`allow_dns: "*.example.com"` rendered one `matchPattern` per character.
The first one is `*`, which allows every DNS name. `ports: "443"`
rendered the ports 4, 4 and 3. Both compiled without a warning.

## List-valued shorthands

- CIL-1: The compile MUST fail, naming the policy and the key, when
  `allow_dns` or a rule's `ports` is not a list.

  A mapping would be looped by its keys, so `ports: {"443": TCP}` lost
  its protocol. `allow_dns: true` still allows every name. A rule that is
  no mapping fails the same way.

  - Test: `cilium/tests/test_policies.py::test_lists_must_not_be_strings`
  - Since: #294

## Open questions

None.

## Implementation inventory

| Item | Value |
|---|---|
| Check | `cilium/__init__.py` (`_list`, called from `_build_spec` and `_expand_ports`) |
| Unit tests | `cilium/tests/test_policies.py` with `conftest.py`, run from the repository root with `PYTHONDONTWRITEBYTECODE=1 uv run -p 3.12 --with pytest --with 'kapitan==0.36.3' --with 'omegaconf==2.4.0.dev4' python3 -m pytest -q -p no:cacheprovider cilium/tests` |
