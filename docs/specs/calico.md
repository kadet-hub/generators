# calico generator

Status: As-built
Code: `calico/`, `conftest.py`
Verified against: main @ 8dc4fe9

## Problem and decision

The generator has shipped without a spec. Its behaviour is described in
`calico/README.md`. This spec starts with the `ports` shorthand of a policy rule, and gets further
requirements when a change touches them.

A rule's `ports` takes a list and was looped without a check. Python
loops a string character by character, so `ports: "8080"` rendered the
ports 8, 0, 8 and 0. It compiled without a warning.

## Rule ports

- CAL-1: The compile MUST fail, naming the policy and the rule, when a
  rule's `ports` is not a list.

  A rule that is no mapping fails the same way, and so does `ingress` or
  `egress` that is no list.

  - Test: `calico/tests/test_rules.py::test_ports_must_not_be_a_string`
  - Since: #294

## Open questions

None.

## Implementation inventory

| Item | Value |
|---|---|
| Check | `calico/resources.py` (`_rules`) |
| Unit tests | `calico/tests/test_rules.py` with `conftest.py`, run from the repository root with `PYTHONDONTWRITEBYTECODE=1 uv run -p 3.12 --with pytest --with 'kapitan==0.36.3' --with 'omegaconf==2.4.0.dev4' python3 -m pytest -q -p no:cacheprovider calico/tests` |
