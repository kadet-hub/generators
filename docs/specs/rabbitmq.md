# rabbitmq generator

Status: As-built
Code: `rabbitmq/`, `conftest.py`
Verified against: main @ fbe8c39

## Problem and decision

The rabbitmq generator had no spec. Its behaviour is described in
`rabbitmq/README.md` and the CHANGELOG. This spec starts with the resource
names, which a recipe in kadet-hub/recipes could not set. Other behaviour
moves in here when a change touches it.

Every entry of a custom resource section renders one resource named after
its key. kadet-hub/recipes lets a recipe write only keys below its own name
(RCP-18 there), so its `rabbitmq` recipe could only render a RabbitmqCluster
named `rabbitmq*`. The kadet-hub/examples recipe it replaces names the
cluster `production`. The RabbitMQ Cluster Operator names the cluster's
StatefulSet `production-server`, its claims
`persistence-production-server-<n>`, its Services and the Secret
`production-default-user` after it. A target that moves to the recipe
keeps its data and its clients' Secret only if the cluster keeps its name.

## Resource names

- RMQ-1: An entry of `rabbitmqcluster`, `queue`, `policy`, `exchange`,
  `binding`, `user`, `permission`, `vhost`, `federation` or `shovel` with
  `name` MUST render its resource with that name and write it to
  `<namespace>/<name>-<kind>`. An entry without `name` MUST keep the name
  of its key.

  The `spec.name` default of Queue, Exchange, Policy, Vhost, Federation and
  Shovel is the resource's name. An entry that keeps an existing resource
  through `name` then also keeps its name inside RabbitMQ, which the
  Messaging Topology Operator's webhook forbids changing. A
  `cluster_reference` names the cluster's resource, not its key. `secrets`
  and `configs` took `name` before.

  - Test: `rabbitmq/tests/test_names.py::test_name_names_the_resource`,
    `::test_key_names_the_resource_without_name`; fixture target `complete`
  - Since: #111

- RMQ-2: Two entries of one section that render the same name in the same
  namespace MUST fail the compile, naming both keys.

  Before, the later one would have replaced the earlier output file.

  - Test: `rabbitmq/tests/test_names.py::test_same_name_fails`
  - Since: #111

DEC-1: The name is a key of the entry, as for this generator's `secrets`
and `configs` and for every entry of the cloudnative-pg generator (CNPG-1).
Letting kadet-hub/recipes accept the examples recipe's names was rejected
for the reason DEC-1 of the cloudnative-pg spec gives.

- RMQ-3: Two users of `rabbitmq_resources` in one namespace with a permission
  of the same name MUST fail the compile, naming both users. In different
  namespaces both Permissions MUST be rendered. An entry of
  `rabbitmq_resources` and an entry of the top-level `permission`, `user` or
  `vhost` section that render the same name in one namespace MUST fail the
  compile, naming the output.

  Permissions are listed per user, but a Permission is named after its own
  key. Before, the last user's Permission replaced the others, and an entry
  of `rabbitmq_resources` replaced the one of the top-level section.

  - Test: `rabbitmq/tests/test_names.py::test_same_permission_of_two_users_fails`,
    `::test_same_permission_in_two_namespaces`,
    `::test_same_permission_in_section_and_resources_fails`,
    `::test_same_user_in_section_and_resources_fails`,
    `::test_same_vhost_in_section_and_resources_fails`
  - Since: #271

- RMQ-5: Two entries of `secrets`, or two of `configs`, that render the
  same name in the same namespace MUST fail the compile, naming both keys.

  RMQ-2 left these two sections out. Before, `secrets: {app: ..., other:
  {name: app, ...}}` rendered one Secret with the second entry's data
  only.

  - Test: `rabbitmq/tests/test_names.py::test_same_secret_or_config_name_fails`
  - Since: this change

## Secrets and ConfigMaps

- RMQ-4: An entry of `data` or `string_data` without `value`, `template` or
  `file` MUST fail the compile, naming the entry and its resource.

  Before, it took the value of the entry above it, so a misspelled `value`
  copied a password into the next field.

  - Test: `rabbitmq/tests/test_data.py::test_entry_without_source_fails`,
    `::test_sources`
  - Since: #271

- RMQ-6: A Secret or ConfigMap whose `directory` is not a directory MUST
  fail the compile, naming the entry and the path.

  Before, a mistyped path rendered the object without data, and an apply
  replaced the live configuration or credentials with nothing.

  - Test: `rabbitmq/tests/test_data.py::test_directory_must_exist`
  - Since: this change

## Unit tests

The generator reads the inventory when its package is imported, so a unit
test needs a target before the package loads. `conftest.py` at the
repository root registers the empty target `unit-test` for that. It lies
outside every generator directory, so the gate does not scan it, and the
tests themselves import only their package and `box`, which the gate's
import policy allows.

## Implementation inventory

| Item | Value |
|---|---|
| Resource names | `rabbitmq/__init__.py` (`generate_rabbitmq_obj`, `generate_rabbitmq_resources`, `main`) |
| Secret and ConfigMap values | `rabbitmq/__init__.py` (`SharedConfig`) |
| Unit tests | `rabbitmq/tests/test_names.py` and `rabbitmq/tests/test_data.py` with `conftest.py`, run from the repository root with `PYTHONDONTWRITEBYTECODE=1 uv run -p 3.12 --with pytest --with 'kapitan==0.36.3' --with 'omegaconf==2.4.0.dev4' python3 -m pytest -q -p no:cacheprovider rabbitmq/tests` (bytecode in the tree fails SEC-5) |
| Fixture | `rabbitmq/tests/fixtures`, targets `minimal` and `complete` |
