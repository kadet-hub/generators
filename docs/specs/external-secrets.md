# external-secrets generator

Status: As-built
Code: `external-secrets/`, `conftest.py`
Verified against: main @ d155b60

## Problem and decision

The external-secrets generator had no spec. Its behaviour is described in
`external-secrets/README.md` and the CHANGELOG. This spec starts with the
direction into the provider: pushing a value and generating one. Other
behaviour moves in here when a change touches it.

Up to 1.0.6 the generator rendered the stores and the two kinds that read
from a provider. Writing a value to the provider was left to a person with
write access there, and so was making up a new password. The External
Secrets Operator does both with a PushSecret and a Password generator. An
inventory that used them had to render those two kinds elsewhere, where
`namespace_key_prefix` and `deny_cluster_scoped` do not apply.

The generator therefore renders both kinds. ClusterPushSecret,
ClusterGenerator and the other generator kinds stay out until someone needs
them.

## Pushing to a provider

- ESO-1: An entry of `pushsecrets` MUST render a PushSecret
  (`external-secrets.io/v1alpha1`) with the entry's `spec`. `store` or
  `cluster_store` MUST render as the only item of `secretStoreRefs`.

  The shorthands, the required refresh interval and their errors are those
  of an ExternalSecret. Only the field differs, because a PushSecret takes a
  list of stores. Several stores are written as `secretStoreRefs` in `spec`.

  - Test: `external-secrets/tests/test_push.py::test_push_secret`,
    `::test_push_secret_cluster_store`,
    `::test_push_secret_needs_refresh_interval`; fixture targets
    `complete` and `policy`
  - Since: #267

- ESO-2: `deny_cluster_scoped` MUST fail the compile on a PushSecret with a
  ClusterSecretStore in `secretStoreRefs`.

  `dataTo[].storeRef` needs no check of its own. The operator refuses one
  that does not match an item of `secretStoreRefs`.

  - Test: `external-secrets/tests/test_push.py::test_push_secret_cluster_store_denied`
  - Since: #267

- ESO-7: `deny_cluster_scoped` MUST fail the compile on a PushSecret whose
  `selector.generatorRef` has kind ClusterGenerator.

  Without the flag the reference renders unchanged. A reference to a
  namespaced generator such as Password compiles with the flag as well.

  - Test: `external-secrets/tests/test_push.py::test_push_secret_cluster_generator_denied`
  - Since: #267

## Generating passwords

- ESO-3: An entry of `passwords` MUST render a Password
  (`generators.external-secrets.io/v1alpha1`) with the entry's `spec`. An
  entry without `spec` MUST fail the compile.

  Every field of the kind has a default, and the default password contains
  symbols such as `@`, `/` and `:`, which break a connection URL. The entry
  has to say what it wants. `encoding: hex` in `spec` gives a password of
  `0-9a-f`, twice as long as `length`.

  - Test: `external-secrets/tests/test_push.py::test_password`,
    `::test_password_needs_spec`; fixture target `complete`
  - Since: #267

- ESO-4: A generator reference in `dataFrom[].sourceRef` of an
  ExternalSecret or in `selector` of a PushSecret MUST render unchanged. An
  ExternalSecret that reads only from generators MUST compile without a
  store.

  - Test: `external-secrets/tests/test_push.py::test_external_secret_from_generator`,
    `::test_push_secret`; fixture target `complete`
  - Since: #267

## Remote keys

`namespace_key_prefix` keeps the keys of a namespace below
`<prefix>/<namespace>/`. For a PushSecret it decides what a namespace can
overwrite, so a key that cannot be checked is refused.

- ESO-5: With `namespace_key_prefix`, every `data[].match.remoteRef.remoteKey`
  and `dataTo[].remoteKey` of a PushSecret MUST start with
  `<prefix>/<namespace>/` and MUST NOT contain a `..` segment anywhere.
  Other keys MUST fail the compile.

  The prefix alone proves nothing. The operator's Vault provider, which also
  serves OpenBao, builds the request path with Go's `path.Join`, and that
  resolves `..`. `platform/dev/a/../b/x` starts with the prefix of namespace
  `a` and writes to namespace `b`. The check is the one ExternalSecret keys
  already go through.

  - Test: `external-secrets/tests/test_push.py::test_remote_key_outside_prefix`,
    `::test_remote_key_inside_prefix`; fixture target `policy`
  - Since: #267

- ESO-6: With `namespace_key_prefix`, a `dataTo` item without `remoteKey`
  MUST fail the compile.

  The operator then names the remote keys after the keys of the source
  Secret, which the compile does not know.

  - Test: `external-secrets/tests/test_push.py::test_data_to_without_remote_key`
  - Since: #267

## Resource names

- ESO-8: Two entries that render the same output file MUST fail the compile,
  naming the file.

  Before, the later entry replaced the earlier one, and its store, secret or
  password was missing from the cluster.

  - Test: `external-secrets/tests/test_push.py::test_same_name_fails`,
    `::test_same_name_in_two_namespaces`
  - Since: #272

## Unknown keys

- ESO-9: A key of `generators.external_secrets` that is similar to
  `deny_cluster_scoped` or `namespace_key_prefix` but neither of them nor a
  key of a section entry MUST fail the compile, naming both.

  These two settings refuse output that would reach secrets of others.
  `deny_cluster_scope: true`, without the last letter, compiled without a
  message and left the guard off. Similar means a ratio of at least 0.65 in
  Python's `difflib`, ignoring case, which finds missing, swapped and extra
  letters, camelCase, capitals and a missing word such as in `key_prefix`.
  A key of a section entry is no misspelled guard: `cluster_store` at this
  level is similar to `deny_cluster_scoped`, but only logs the warning of
  ESO-10.

  - Test: `external-secrets/tests/test_push.py::test_misspelled_guard_fails`
  - Since: #279

- ESO-10: Any other key the generator does not know MUST log a warning that
  names it and where it is, in `generators.external_secrets` and in an entry
  of its sections. The output stays the same.

  It is a warning because inventories with leftover keys compile today. The
  content of `spec` is not checked here, the resource schemas cover it.
  `namespace` is unknown in an entry of a cluster-scoped kind, which has none.

  - Test: `external-secrets/tests/test_push.py::test_unknown_keys_warn`
  - Since: #279

## Reading from a provider

- ESO-11: `deny_cluster_scoped` MUST fail the compile on an ExternalSecret
  with a `sourceRef` in `data` or `dataFrom` that names a
  ClusterSecretStore or a ClusterGenerator.

  A `sourceRef` replaces the entry's `secretStoreRef` for one item. Up to
  1.x only `secretStoreRef` was checked, so such an item read from a
  cluster-wide store although the flag was on. Inventories that do this
  compile today and fail with 2.0.0. They need a namespaced store or
  generator, or the flag off.

  - Test: `external-secrets/tests/test_push.py::test_external_secret_cluster_source_denied`
  - Since: #276

## Open questions

None.

## Implementation inventory

| Item | Value |
|---|---|
| PushSecret and shorthands | `external-secrets/__init__.py` (`_secret_spec`, ESO-1, ESO-2, ESO-7, ESO-11) |
| Password | `external-secrets/__init__.py` (`_required_spec`, ESO-3) |
| Remote keys | `external-secrets/__init__.py` (`_remote_keys`, `_check_remote_keys`, ESO-5, ESO-6) |
| Resource names | `external-secrets/__init__.py` (`main`, ESO-8) |
| Known keys | `external-secrets/__init__.py` (`_check_keys`, ESO-9, ESO-10) |
| Operator behaviour | External Secrets Operator 2.15.0: `providers/v1/vault/client_push.go`, `pkg/controllers/pushsecret/pushsecret_controller.go`, `generators/v1/password/password.go`; `hashicorp/vault/api` 1.23.0, `api/client.go` (`NewRequest`) |
| Unit tests | `external-secrets/tests/test_push.py` with `conftest.py`, run from the repository root with `PYTHONDONTWRITEBYTECODE=1 uv run -p 3.12 --with pytest --with 'kapitan==0.36.3' --with 'omegaconf==2.4.0.dev4' python3 -m pytest -q -p no:cacheprovider --import-mode=importlib external-secrets/tests` (bytecode in the tree fails SEC-5; the directory name is no Python identifier) |
| Fixture | `external-secrets/tests/fixtures`, targets `minimal`, `complete` and `policy` |
