# kyverno generator

Status: As-built
Code: `kyverno/`, `conftest.py`
Verified against: main @ ebd30f5

## Problem and decision

The kyverno generator had no spec. Its behaviour is described in
`kyverno/README.md` and the CHANGELOG. This spec starts with the resource
names. Other behaviour moves in here when a change touches it.

## Resource names

Every entry renders one policy, exception or cleanup policy, named after
its `name` or else its key.

- KYV-1: Two entries that render the same output file MUST fail the compile,
  naming the file.

  The file name holds the name, the kind and, for a namespaced kind, the
  namespace, so such entries are one object in the cluster. Before, the
  later entry replaced the earlier one, and its policy was missing from the
  cluster.

  - Test: `kyverno/tests/test_names.py::test_same_name_fails`,
    `::test_same_name_in_every_section`,
    `::test_same_name_in_two_namespaces`
  - Since: #272

## Open questions

None.

## Implementation inventory

| Item | Value |
|---|---|
| Resource names | `kyverno/__init__.py` (`_new_output`) |
| Unit tests | `kyverno/tests/test_names.py` and `kyverno/tests/test_match_kinds.py` with `conftest.py`, run from the repository root with `PYTHONDONTWRITEBYTECODE=1 uv run -p 3.12 --with pytest --with 'kapitan==0.36.3' --with 'omegaconf==2.4.0.dev4' python3 -m pytest -q -p no:cacheprovider kyverno/tests` (bytecode in the tree fails SEC-5) |
