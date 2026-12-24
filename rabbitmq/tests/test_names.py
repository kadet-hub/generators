"""Unit tests of the rabbitmq generator (docs/specs/rabbitmq.md); command in the spec's implementation inventory."""

from box import Box

from .. import inv, main


def render(**sections):
    inv["parameters"] = Box(namespace="messaging", generators={"rabbitmq": sections})
    return {key: obj.root.to_dict() for key, obj in main({}).root.items()}


def test_name_names_the_resource():
    out = render(
        rabbitmqcluster={"rabbitmq": {"name": "production"}},
        queue={"rabbitmq-orders": {"name": "orders", "cluster_reference": "production"}},
    )
    assert set(out) == {"messaging/production-rabbitmqcluster", "messaging/orders-queue"}
    assert out["messaging/production-rabbitmqcluster"]["metadata"]["name"] == "production"
    assert out["messaging/production-rabbitmqcluster"]["metadata"]["labels"] == {"name": "production"}
    assert out["messaging/orders-queue"]["spec"] == {"name": "orders", "rabbitmqClusterReference": {"name": "production"}}


def test_key_names_the_resource_without_name():
    out = render(rabbitmqcluster={"rabbitmq": {}}, queue={"orders": {"cluster_reference": "rabbitmq"}})
    assert set(out) == {"messaging/rabbitmq-rabbitmqcluster", "messaging/orders-queue"}
    assert out["messaging/orders-queue"]["spec"]["name"] == "orders"


def test_same_name_fails():
    try:
        render(rabbitmqcluster={"rabbitmq": {"name": "production"}, "production": {}})
    except ValueError as e:
        assert str(e) == "rabbitmq: rabbitmqcluster 'rabbitmq' and 'production' both render 'production' in namespace 'messaging'"
    else:
        raise AssertionError("two entries rendering one name compiled")


def test_same_permission_of_two_users_fails():
    users = {"alice": {"permissions": {"main": {}}}, "bob": {"permissions": {"main": {}}}}
    try:
        render(rabbitmq_resources={"users": users})
    except ValueError as e:
        assert str(e) == "rabbitmq: users 'alice' and 'bob' both render permission 'main' in namespace 'messaging'"
    else:
        raise AssertionError("two users rendering one permission compiled")


def test_same_permission_in_two_namespaces():
    users = {"alice": {"permissions": {"main": {}}}, "bob": {"namespace": "apps", "permissions": {"main": {}}}}
    out = render(rabbitmq_resources={"users": users})
    assert out["messaging/main-permission"]["spec"]["userReference"] == {"name": "alice"}
    assert out["apps/main-permission"]["spec"]["userReference"] == {"name": "bob"}


def assert_section_and_resources_fail(output, **sections):
    try:
        render(**sections)
    except ValueError as e:
        assert str(e) == f"rabbitmq: rabbitmq_resources and a top-level section both render '{output}'"
    else:
        raise AssertionError(f"two entries rendering {output} compiled")


def test_same_permission_in_section_and_resources_fails():
    assert_section_and_resources_fail(
        "messaging/main-permission",
        permission={"main": {"spec": {"user": "carol", "permissions": {"read": ".*"}}}},
        rabbitmq_resources={"users": {"alice": {"permissions": {"main": {}}}}},
    )


def test_same_user_in_section_and_resources_fails():
    assert_section_and_resources_fail(
        "messaging/alice-user",
        user={"alice": {"spec": {"tags": ["administrator"]}}},
        rabbitmq_resources={"users": {"alice": {}}},
    )


def test_same_vhost_in_section_and_resources_fails():
    assert_section_and_resources_fail(
        "messaging/orders-vhost",
        vhost={"orders": {}},
        rabbitmq_resources={"vhosts": {"orders": {}}},
    )


def test_same_secret_or_config_name_fails():  # RMQ-5
    entry = lambda **keys: {"data": {"a": {"value": "1"}}, **keys}
    for section in ("secrets", "configs"):
        try:
            out = render(**{section: {"app": entry(), "other": entry(name="app")}})
        except ValueError as e:
            assert str(e) == f"rabbitmq: {section} 'app' and 'other' both render 'app' in namespace 'messaging'"
        else:
            raise AssertionError(f"two {section} rendering one name compiled: {sorted(out)}")
    # one name in two namespaces is two objects
    out = render(secrets={"app": entry(), "other": entry(name="app", namespace="second")})
    assert set(out) == {"messaging/app-secret", "second/app-secret"}
