# rook-ceph generator

Status: As-built
Code: `rook-ceph/`, `conftest.py`
Verified against: main @ ebd30f5

## Problem and decision

The rook-ceph generator had no spec. Its behaviour is described in
`rook-ceph/README.md` and the CHANGELOG. This spec starts with the resource
names. Other behaviour moves in here when a change touches it.

## Resource names

Every entry renders one Rook resource, named after its `name` or else
its key.

- RK-1: Two entries that render the same output file MUST fail the compile,
  naming the file.

  The file name holds the name, the kind and, for a namespaced kind, the
  namespace, so such entries are one object in the cluster. Before, the
  later entry replaced the earlier one and its pool, filesystem or user was never created.

  - Test: `rook-ceph/tests/test_names.py::test_same_name_fails`,
    `::test_same_name_in_two_namespaces`
  - Since: this change

## Open questions

None.

## Implementation inventory

| Item | Value |
|---|---|
| Resource names | `rook-ceph/__init__.py` (`_new_output`) |
| Unit tests | `rook-ceph/tests/test_names.py` with `conftest.py`, run from the repository root with `PYTHONDONTWRITEBYTECODE=1 uv run -p 3.12 --with pytest --with 'kapitan==0.36.3' --with 'omegaconf==2.4.0.dev4' python3 -m pytest -q -p no:cacheprovider --import-mode=importlib rook-ceph/tests` (bytecode in the tree fails SEC-5; the directory name is no Python identifier) |
