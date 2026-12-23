"""Unit tests of the external-secrets generator (docs/specs/external-secrets.md); command in the spec's implementation inventory."""

import logging

from box import Box

from .. import inv, main

PREFIX = {"namespace_key_prefix": "platform/dev"}


def render(**config):
    inv["parameters"] = Box(namespace="a", generators={"external_secrets": config})
    return {key: obj.root.to_dict() for key, obj in main({}).root.items()}


def error(**config):
    """The message a compile of config fails with."""
    try:
        render(**config)
    except ValueError as e:
        return str(e)
    raise AssertionError(f"compiled: {config}")


def push(*keys, **spec):
    data = [{"match": {"remoteRef": {"remoteKey": key}}} for key in keys]
    return {"store": "backend", "refresh_interval": "1h", "spec": {"selector": {"secret": {"name": "db"}}, "data": data, **spec}}


def test_push_secret():
    selector = {"generatorRef": {"apiVersion": "generators.external-secrets.io/v1alpha1", "kind": "Password", "name": "hex"}}
    out = render(pushsecrets={"db": push("a/db", selector=selector, updatePolicy="IfNotExists")})
    assert set(out) == {"a/db-ps"}
    resource = out["a/db-ps"]
    assert (resource["apiVersion"], resource["kind"]) == ("external-secrets.io/v1alpha1", "PushSecret")
    assert resource["metadata"] == {"name": "db", "namespace": "a", "labels": {"name": "db"}}
    assert resource["spec"] == {
        "secretStoreRefs": [{"kind": "SecretStore", "name": "backend"}],
        "refreshInterval": "1h",
        "updatePolicy": "IfNotExists",
        "selector": selector,
        "data": [{"match": {"remoteRef": {"remoteKey": "a/db"}}}],
    }


def test_push_secret_cluster_store():
    entry = {**push("a/db"), "store": None, "cluster_store": "shared"}
    out = render(pushsecrets={"db": entry})
    assert out["a/db-ps"]["spec"]["secretStoreRefs"] == [{"kind": "ClusterSecretStore", "name": "shared"}]


def test_push_secret_needs_refresh_interval():
    message = error(pushsecrets={"db": {**push("a/db"), "refresh_interval": None}})
    assert message.startswith("external-secrets PushSecret 'db': 'refresh_interval' is required")


def test_push_secret_cluster_store_denied():
    refs = [{"name": "backend"}, {"kind": "ClusterSecretStore", "name": "shared"}]
    for entry in (
        {**push("a/db"), "store": None, "cluster_store": "shared"},
        {**push("a/db", secretStoreRefs=refs), "store": None},
    ):
        message = error(deny_cluster_scoped=True, pushsecrets={"db": entry})
        assert message == "external-secrets PushSecret 'db': ClusterSecretStore reference denied by deny_cluster_scoped"
    assert render(deny_cluster_scoped=True, pushsecrets={"db": push("a/db")})


def test_push_secret_cluster_generator_denied():
    def entry(kind):
        ref = {"apiVersion": "generators.external-secrets.io/v1alpha1", "kind": kind, "name": "hex"}
        return push("a/db", selector={"generatorRef": ref})

    message = error(deny_cluster_scoped=True, pushsecrets={"db": entry("ClusterGenerator")})
    assert message == "external-secrets PushSecret 'db': ClusterGenerator reference denied by deny_cluster_scoped"
    for config in (
        {"deny_cluster_scoped": True, "pushsecrets": {"db": entry("Password")}},
        {"pushsecrets": {"db": entry("ClusterGenerator")}},
    ):
        out = render(**config)
        assert out["a/db-ps"]["spec"]["selector"] == config["pushsecrets"]["db"]["spec"]["selector"]


def test_external_secret_cluster_source_denied():
    def entry(section, ref, kind):
        item = {"secretKey": "x", "remoteRef": {"key": "k"}, "sourceRef": {ref: {"kind": kind, "name": "shared"}}}
        # the first item is fine, so every item must be looked at
        return {"store": "backend", "refresh_interval": "1h", "spec": {section: [{"extract": {"key": "k"}}, item]}}

    for section, ref, kind, namespaced in (
        ("data", "storeRef", "ClusterSecretStore", "SecretStore"),
        ("dataFrom", "storeRef", "ClusterSecretStore", "SecretStore"),
        ("dataFrom", "generatorRef", "ClusterGenerator", "Password"),
    ):
        denied = {"db": entry(section, ref, kind)}
        message = error(deny_cluster_scoped=True, externalsecrets=denied)
        assert message == f"external-secrets ExternalSecret 'db': {kind} reference denied by deny_cluster_scoped"
        assert render(externalsecrets=denied)["a/db-es"]["spec"][section] == denied["db"]["spec"][section]
        assert render(deny_cluster_scoped=True, externalsecrets={"db": entry(section, ref, namespaced)})


def test_password():
    spec = {"length": 32, "symbols": 0, "noUpper": False, "allowRepeat": True, "encoding": "hex"}
    out = render(passwords={"hex": {"spec": spec}})
    assert out == {"a/hex-pw": {
        "apiVersion": "generators.external-secrets.io/v1alpha1",
        "kind": "Password",
        "metadata": {"name": "hex", "namespace": "a", "labels": {"name": "hex"}},
        "spec": spec,
    }}


def test_password_needs_spec():
    assert error(passwords={"hex": {}}) == "external-secrets Password 'hex': 'spec' is required"


def test_external_secret_from_generator():
    spec = {"dataFrom": [{"sourceRef": {"generatorRef": {"kind": "Password", "name": "hex"}}}]}
    out = render(**PREFIX, externalsecrets={"db": {"refresh_interval": "0", "spec": spec}})
    assert out["a/db-es"]["apiVersion"] == "external-secrets.io/v1"
    assert out["a/db-es"]["spec"] == {"refreshInterval": "0", **spec}


def test_remote_key_inside_prefix():
    key = "platform/dev/a/db"
    out = render(**PREFIX, pushsecrets={"db": push(key, dataTo=[{"remoteKey": "platform/dev/a/all"}])})
    assert out["a/db-ps"]["spec"]["data"][0]["match"]["remoteRef"]["remoteKey"] == key


def test_remote_key_outside_prefix():
    inside = "platform/dev/a/db"
    for key in (
        "platform/dev/b/x",
        "platform/dev/ab/x",
        "platform/dev/a/../b/x",
        "platform/dev/a/x/../../b/x",
        "platform/dev/a/..",
        "x/platform/dev/a/db",
    ):
        reason = f"'db': remote key '{key}' must start with 'platform/dev/a/' and must not contain '..'"
        for entry in (push(inside, key), push(inside, dataTo=[{"remoteKey": inside}, {"remoteKey": key}])):
            assert error(**PREFIX, pushsecrets={"db": entry}) == f"external-secrets PushSecret {reason}"
        entry = {"refresh_interval": "1h", "spec": {"data": [{"remoteRef": {"key": key}}]}}
        assert error(**PREFIX, externalsecrets={"db": entry}) == f"external-secrets ExternalSecret {reason}"


def test_data_to_without_remote_key():
    entry = push(dataTo=[{"storeRef": {"name": "backend"}}])
    assert render(pushsecrets={"db": entry})
    assert "dataTo without remoteKey cannot be checked" in error(**PREFIX, pushsecrets={"db": entry})


def test_same_name_fails():
    store, password = {"spec": {"provider": {}}}, {"spec": {"length": 32}}
    secret = {"store": "backend", "refresh_interval": "1h"}
    for section, entry, output in (
        ("secretstores", store, "a/second-ss"),
        ("clustersecretstores", store, "second-css"),
        ("externalsecrets", secret, "a/second-es"),
        ("clusterexternalsecrets", secret, "second-ces"),
        ("pushsecrets", push("a/db"), "a/second-ps"),
        ("passwords", password, "a/second-pw"),
    ):
        message = error(**{section: {"first": {**entry, "name": "second"}, "second": entry}})
        assert message == f"external-secrets: two entries render '{output}'"


def test_same_name_in_two_namespaces():
    entry = {"spec": {"length": 32}, "name": "db"}
    out = render(passwords={"one": entry, "two": {**entry, "namespace": "b"}})
    assert set(out) == {"a/db-pw", "b/db-pw"}


def test_misspelled_guard_fails():
    for guard, keys in (
        ("deny_cluster_scoped", ("deny_cluster_scope", "deny_clusterscoped", "denyClusterScoped", "deny_cluster_scoped_", "DENY_CLUSTER_SCOPED")),
        ("namespace_key_prefix", ("namespace_prefix", "namespace_key_prefx", "namespaceKeyPrefix", "key_prefix")),
    ):
        for key in keys:
            message = error(**{key: True}, pushsecrets={"db": push("a/db")})
            assert message == f"external-secrets: unknown key '{key}', did you mean '{guard}'?", key


def test_unknown_keys_warn():
    messages = []
    handler = logging.Handler()
    handler.emit = lambda record: messages.append(record.getMessage())
    logger = logging.getLogger(main.__module__)
    logger.addHandler(handler)
    try:
        out = render(
            externalsecret={},
            cluster_store="shared",
            secretstores={"backend": {"spec": {"provider": {"any": {}}}, "refresh_interval": "1h", "namespace": "b"}},
            clustersecretstores={"shared": {"spec": {"provider": {"any": {}}}, "namespace": "b"}},
            clusterexternalsecrets={"shared": {"store": "backend", "refresh_interval": "1h", "namespace": "b"}},
            pushsecrets={"db": {**push("a/db"), "refreshInterval": "2h", "labels": {"any": "x"}}},
        )
    finally:
        logger.removeHandler(handler)
    assert messages == [
        "external-secrets: ignoring unknown keys cluster_store, externalsecret",
        "external-secrets secretstores.backend: ignoring unknown keys refresh_interval",
        "external-secrets clustersecretstores.shared: ignoring unknown keys namespace",
        "external-secrets clusterexternalsecrets.shared: ignoring unknown keys namespace",
        "external-secrets pushsecrets.db: ignoring unknown keys refreshInterval",
    ]
    assert out["a/db-ps"]["spec"]["refreshInterval"] == "1h"
