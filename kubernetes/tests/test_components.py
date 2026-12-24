"""Unit tests of the kubernetes generator (docs/specs/kubernetes.md); command in the spec's implementation inventory."""

import base64
import logging
import tempfile
from pathlib import Path

from box import Box

from .. import utils
from ..base import Container, Workload
from ..generators import (
    _build_rbac_bundle,
    _build_scaling_bundle,
    _build_service_bundle,
    _build_workload_extras,
    generate_chainsaw_asserts,
    generate_component_manifests,
    generate_gateway,
    generate_resource_manifests,
)
from ..manifests import rbac_manifests
from ..storage import PersistentVolumeClaim
from ..webhooks import APIService, MutatingWebhookConfiguration, ValidatingWebhookConfiguration, _webhooks
from ..workloads import CronJob

# The generator reads the target's inventory; these tests have none. The
# gate's import policy has no pytest, so there are no fixtures.
utils.inventory = lambda: Box(parameters={})


def component(**keys):
    return {
        "name": "web",
        "type": "deployment",
        "namespace": "demo",
        "image": "x/web:1.0",
        "ports": {"http": {"service_port": 80}},
        **keys,
    }


def services(comp):
    workload = Workload(name="web", component=comp).root
    return [s.to_dict() for s in _build_service_bundle("web", comp, workload)]


def test_empty_service_renders_service():
    [service] = services(component(service={}))
    assert service["kind"] == "Service"
    assert "type" not in service["spec"]
    assert service["spec"]["ports"][0]["port"] == 80


def test_missing_or_null_service_renders_none():
    assert services(component()) == []
    assert services(component(service=None)) == []


def args(value):
    return Container(name="web", container={"image": "x/web:1.0", "args": value}).root.to_dict().get("args")


def test_args_list():
    assert args(["--since", "24h"]) == ["--since", "24h"]


def test_args_mapping():
    value = {"v": "--v=4", "port": 8080, "leader": ["--leader-election-namespace", "kube-system"], "dropped": None}
    assert args(value) == ["--v=4", "8080", "--leader-election-namespace", "kube-system"]


def test_args_mapping_value_mapping_fails():
    try:
        args({"v": {"level": 4}})
    except ValueError as e:
        assert "web: args.v" in str(e), str(e)
    else:
        raise AssertionError("no ValueError")


def pod_containers(**keys):
    """The main, additional and init container of one workload, each with keys."""
    comp = component(additional_containers={"sidecar": {"image": "x/side:1.0", **keys}},
                     init_containers={"setup": {"image": "x/setup:1.0", **keys}}, **keys)
    spec = Workload(name="web", component=comp).root.spec.template.spec.to_dict()
    containers = spec["containers"] + spec["initContainers"]
    assert [c["name"] for c in containers] == ["web", "sidecar", "setup"], containers
    return containers


def test_tty_and_stdin():  # K8S-16
    for container in pod_containers(tty=True, stdin=True):
        assert container["tty"] is True and container["stdin"] is True, container
    for container in pod_containers(tty=False):
        assert container["tty"] is False and "stdin" not in container, container


def test_env_from_optional():  # K8S-29
    env_from = {"extra": [{"secretRef": {"name": "web-extra", "optional": True}},
                          {"configMapRef": {"name": "web-env", "optional": False}},
                          {"secretRef": {"name": "web-plain"}},
                          {"secretRef": {"name": "web-null", "optional": None}}]}
    for container in pod_containers(env_from=env_from):
        assert container["envFrom"] == [
            {"secretRef": {"name": "web-extra", "optional": True}},
            {"configMapRef": {"name": "web-env", "optional": False}},
            {"secretRef": {"name": "web-plain"}},
            {"secretRef": {"name": "web-null"}},
        ], container


def test_no_tty_or_stdin_renders_as_before():  # K8S-16
    for keys in ({}, {"tty": None, "stdin": None}):
        for container in pod_containers(**keys):
            assert "tty" not in container and "stdin" not in container, container


def test_working_dir():  # K8S-19
    for container in pod_containers(working_dir="/srv"):
        assert container["workingDir"] == "/srv", container
    for keys in ({}, {"working_dir": None}):
        for container in pod_containers(**keys):
            assert "workingDir" not in container, container


def pod_spec(**keys):
    return Workload(name="web", component=component(**keys)).root.spec.template.spec.to_dict()


def test_share_process_namespace():  # K8S-20
    assert pod_spec(share_process_namespace=True)["shareProcessNamespace"] is True
    assert pod_spec(share_process_namespace=False)["shareProcessNamespace"] is False
    for keys in ({}, {"share_process_namespace": None}):
        assert "shareProcessNamespace" not in pod_spec(**keys)


def test_unnamed_port():  # K8S-21
    comp = component(ports={"http": {"container_port": 8080, "service_port": 80, "unnamed": True},
                            "metrics": {"container_port": 9100}}, service={})
    assert pod_spec(**comp)["containers"][0]["ports"] == [
        {"containerPort": 8080, "protocol": "TCP"},
        {"containerPort": 9100, "name": "metrics", "protocol": "TCP"},
    ]
    [service] = services(comp)
    assert service["spec"]["ports"] == [{"name": "http", "port": 80, "targetPort": 8080, "protocol": "TCP", "appProtocol": "http"}]


def test_named_port_renders_as_before():  # K8S-21
    for keys in ({}, {"unnamed": False}, {"unnamed": None}):
        comp = component(ports={"http": {"container_port": 8080, "service_port": 80, **keys}}, service={})
        assert pod_spec(**comp)["containers"][0]["ports"] == [{"containerPort": 8080, "name": "http", "protocol": "TCP"}]
        assert services(comp)[0]["spec"]["ports"][0]["targetPort"] == "http"


def test_service_ip_families():  # K8S-22
    families = {"ip_family_policy": "PreferDualStack", "ip_families": ["IPv6", "IPv4"]}
    comp = component(service=families, additional_services={
        "web-v4": {"ip_family_policy": "SingleStack", "ip_families": ["IPv4"]},
        "web-plain": {"ip_family_policy": None, "ip_families": None},
    })
    main, v4, plain = [s["spec"] for s in services(comp)]
    assert (main["ipFamilyPolicy"], main["ipFamilies"]) == ("PreferDualStack", ["IPv6", "IPv4"])
    assert (v4["ipFamilyPolicy"], v4["ipFamilies"]) == ("SingleStack", ["IPv4"])
    assert "ipFamilyPolicy" not in plain and "ipFamilies" not in plain
    dns = {"selector": {"app": "dns"}, "ports": {"dns": {"service_port": 53, "protocol": "UDP"}}}
    spec = resources({"services": {"dns": {**dns, **families}}})["shop/dns-svc"]["spec"]
    assert (spec["ipFamilyPolicy"], spec["ipFamilies"]) == ("PreferDualStack", ["IPv6", "IPv4"])
    spec = resources({"services": {"dns": dns}})["shop/dns-svc"]["spec"]
    assert "ipFamilyPolicy" not in spec and "ipFamilies" not in spec


def test_null_service_on_statefulset():
    workload = Workload(name="web", component=component(type="statefulset", service=None)).root
    assert workload.spec.serviceName == "web"


def test_statefulset_service_name():  # K8S-17
    def service_name(**keys):
        return Workload(name="web", component=component(type="statefulset", **keys)).root.spec.serviceName

    assert service_name(statefulset_service_name="web-headless", service={"service_name": "web-http"}) == "web-headless"
    assert service_name(statefulset_service_name=None, service={"service_name": "web-http"}) == "web-http"
    assert service_name(statefulset_service_name=None) == "web"
    # The key renders no Service.
    assert services(component(type="statefulset", statefulset_service_name="web-headless")) == []


def claim_templates(**keys):
    claims = {
        "data": {"metadata": {"labels": {"tier": "db"}}, "spec": {"accessModes": ["ReadWriteOnce"]}},
        "wal": {"metadata": {"labels": {"name": "wal-own"}}},
        "logs": {"spec": {"accessModes": ["ReadWriteOnce"]}},
    }
    comp = component(type="statefulset", volume_claims=claims, **keys)
    return {t["metadata"]["name"]: t["metadata"] for t in Workload(name="web", component=comp).root.spec.to_dict()["volumeClaimTemplates"]}


def test_volume_claim_name_label():  # K8S-18
    assert claim_templates() == {
        "data": {"name": "data", "labels": {"tier": "db", "name": "data"}},
        "wal": {"name": "wal", "labels": {"name": "wal-own"}},
        "logs": {"name": "logs", "labels": {"name": "logs"}},
    }
    for value in (True, None):
        assert claim_templates(volume_claim_name_label=value) == claim_templates()
    assert claim_templates(volume_claim_name_label=False) == {
        "data": {"name": "data", "labels": {"tier": "db"}},
        "wal": {"name": "wal", "labels": {"name": "wal-own"}},
        "logs": {"name": "logs"},
    }


WORKLOAD_TYPES = ("deployment", "statefulset", "daemonset", "job")


def workload_spec(**keys):
    return Workload(name="web", component=component(**keys)).root.spec.to_dict()


def test_pod_management_policy():  # K8S-23
    for value in ("Parallel", "OrderedReady"):
        assert workload_spec(type="statefulset", pod_management_policy=value)["podManagementPolicy"] == value
    # Only a StatefulSet has the field.
    for kind in ("deployment", "daemonset", "job"):
        assert "podManagementPolicy" not in workload_spec(type=kind, pod_management_policy="Parallel")


def test_topology_spread_constraints():  # K8S-24
    # As matrix-stack 26.11.0 renders it, empty matchLabelKeys included.
    constraints = [{"labelSelector": {"matchLabels": {"name": "web"}}, "matchLabelKeys": [], "maxSkew": 1,
                    "topologyKey": "kubernetes.io/hostname", "whenUnsatisfiable": "ScheduleAnyway"}]
    for kind in WORKLOAD_TYPES:
        assert pod_spec(type=kind, topology_spread_constraints=constraints)["topologySpreadConstraints"] == constraints


def test_no_pod_management_or_spread_renders_as_before():  # K8S-23, K8S-24
    for kind in WORKLOAD_TYPES:
        for keys in ({}, {"pod_management_policy": None, "topology_spread_constraints": None},
                     {"topology_spread_constraints": []}):
            spec = workload_spec(type=kind, **keys)
            assert "podManagementPolicy" not in spec, (kind, keys)
            assert "topologySpreadConstraints" not in spec["template"]["spec"], (kind, keys)


def test_workload_name():  # K8S-28
    for kind in WORKLOAD_TYPES:
        comp = component(type=kind, workload_name="node-agent", additional_containers={"sidecar": {"image": "x/side:1.0"}})
        workload = Workload(name="web", component=comp).root.to_dict()
        assert workload["metadata"]["name"] == "node-agent", kind
        assert workload["metadata"]["labels"]["name"] == "node-agent", kind
        assert workload["spec"]["template"]["metadata"]["labels"]["name"] == "node-agent", kind
        if kind != "job":
            assert workload["spec"]["selector"]["matchLabels"] == {"name": "node-agent"}, kind
        assert [c["name"] for c in workload["spec"]["template"]["spec"]["containers"]] == ["node-agent", "sidecar"], kind
    comp = component(type="job", schedule="0 3 * * *", workload_name="node-agent")
    cron = CronJob(name="web", component=comp, job=Workload(name="web", component=comp)).root.to_dict()
    assert cron["metadata"]["name"] == "node-agent"


def test_workload_name_derived_objects():  # K8S-28
    comp = component(workload_name="node-agent", service={}, service_account={"create": True},
                     pdb_min_available=1, hpa={"min_replicas": 1, "max_replicas": 3}, vpa="Auto",
                     prefer_pods_in_different_nodes=True)
    workload = Workload(name="web", component=comp).root
    pod = workload.spec.template.spec.to_dict()
    [service] = [s.to_dict() for s in _build_service_bundle("web", comp, workload)]
    assert service["metadata"]["name"] == "web"
    assert service["spec"]["selector"] == {"name": "node-agent"}
    [account] = [o.to_dict() for o in _build_rbac_bundle("web", comp)]
    assert account["metadata"]["name"] == pod["serviceAccountName"] == "web"
    [term] = pod["affinity"]["podAntiAffinity"]["preferredDuringSchedulingIgnoredDuringExecution"]
    assert term["podAffinityTerm"]["labelSelector"]["matchExpressions"][0]["values"] == ["node-agent"]
    scaling = {o["kind"]: o for o in (b.to_dict() for b in _build_scaling_bundle("web", comp, workload))}
    assert scaling["PodDisruptionBudget"]["spec"]["selector"]["matchLabels"] == {"name": "node-agent"}
    assert scaling["HorizontalPodAutoscaler"]["spec"]["scaleTargetRef"]["name"] == "node-agent"
    assert scaling["VerticalPodAutoscaler"]["spec"]["targetRef"]["name"] == "node-agent"
    # Each keeps its own name and name label.
    for kind, obj in scaling.items():
        assert obj["metadata"]["name"] == "web" and obj["metadata"]["labels"]["name"] == "web", kind
    statefulset = Workload(name="web", component=component(type="statefulset", workload_name="node-agent")).root
    assert statefulset.spec.serviceName == "web"
    out = chainsaw({"web": component(workload_name="node-agent")})
    assert out["demo/web-assert"]["metadata"]["name"] == "web"
    assert out["demo/web-assert"]["spec"]["try"][0]["assert"]["resource"]["metadata"]["name"] == "node-agent"
    # References without a name point at the ConfigMaps and Secrets, which keep the component name.
    comp = component(workload_name="node-agent",
                     secrets={"a": {"string_data": {"A": {"value": "1"}}}, "b": {"string_data": {"B": {"value": "2"}}}},
                     config_maps={"c": {"data": {"C": {"value": "3"}}}},
                     env={"B": {"secretKeyRef": {"key": "B"}}, "C": {"configMapKeyRef": {"key": "C"}}},
                     env_from={"c": [{"configMapRef": {}}]})
    [main] = Workload(name="web", component=comp).root.spec.template.spec.containers.to_list()
    assert main["name"] == "node-agent"
    env = {e["name"]: e["valueFrom"] for e in main["env"]}
    assert env["B"]["secretKeyRef"]["name"] == "web-b"
    assert env["C"]["configMapKeyRef"]["name"] == "web"
    assert main["envFrom"] == [{"configMapRef": {"name": "web"}}]


def test_no_workload_name_renders_as_before():  # K8S-28
    for kind in WORKLOAD_TYPES:
        before = Workload(name="web", component=component(type=kind, prefer_pods_in_different_nodes=True)).root.to_dict()
        assert before["metadata"]["name"] == before["spec"]["template"]["spec"]["containers"][0]["name"] == "web"
        for value in (None, "web"):
            comp = component(type=kind, prefer_pods_in_different_nodes=True, workload_name=value)
            assert Workload(name="web", component=comp).root.to_dict() == before, (kind, value)


def test_empty_service_serves_api_service():
    comp = component(service={}, api_service={"group": "m.example.com", "version": "v1", "insecure_skip_tls_verify": True})
    workload = Workload(name="web", component=comp).root
    api = APIService(name="web", component=comp, workload=workload).root.to_dict()
    assert api["spec"]["service"] == {"name": "web", "namespace": "demo", "port": 80}


def routes(settings, namespace="cloud"):
    """generate_gateway with generators.kubernetes set to settings, as {output key: manifest}."""
    previous = utils.inventory
    utils.inventory = lambda: Box(parameters={"namespace": namespace, "generators": {"kubernetes": settings}})
    try:
        return {key: value.root.to_dict() for key, value in generate_gateway({}).root.items()}
    finally:
        utils.inventory = previous


NEXTCLOUD_ROUTE = {
    "hostnames": ["cloud.example.com"],
    "parent_refs": [{"name": "gateway", "namespace": "gateway", "section_name": "https"}],
    "rules": {
        "caldav": {
            "matches": {"caldav": {"type": "Exact", "value": "/.well-known/caldav"}},
            "redirect": {"replace_full_path": "/remote.php/dav", "status_code": 301},
        },
        "app": {
            "matches": {"root": {"type": "PathPrefix", "value": "/"}},
            "name": "nextcloud",
            "port": 8080,
        },
    },
}


def test_route_parent_refs():
    out = routes({"routes": {"nextcloud": NEXTCLOUD_ROUTE}})
    assert list(out) == ["cloud/nextcloud-route"]
    route = out["cloud/nextcloud-route"]
    assert (route["kind"], route["metadata"]["namespace"]) == ("HTTPRoute", "cloud")
    assert route["spec"]["parentRefs"] == [{"name": "gateway", "namespace": "gateway", "sectionName": "https"}]
    assert route["spec"]["rules"][1]["backendRefs"] == [
        {"group": "", "kind": "Service", "name": "nextcloud", "port": 8080, "weight": 1}
    ]


def test_route_without_parent_fails():
    for parent_refs in (None, [], [{"namespace": "gateway"}]):
        try:
            routes({"routes": {"nextcloud": {**NEXTCLOUD_ROUTE, "parent_refs": parent_refs}}})
        except ValueError as e:
            assert "route 'nextcloud'" in str(e), str(e)
        else:
            raise AssertionError(f"no ValueError for parent_refs {parent_refs!r}")


def test_redirect_path():
    route = routes({"routes": {"nextcloud": NEXTCLOUD_ROUTE}})["cloud/nextcloud-route"]
    assert route["spec"]["rules"][0]["filters"] == [
        {
            "type": "RequestRedirect",
            "requestRedirect": {"statusCode": 301, "path": {"type": "ReplaceFullPath", "replaceFullPath": "/remote.php/dav"}},
        }
    ]
    gateway = {
        "listeners": {"http": {"port_number": 80, "protocol": "HTTP"}},
        "routes": {
            "strip": {
                "type": "http",
                "rules": {"api": {"matches": {"api": {"value": "/api"}}, "redirect": {"replace_prefix_match": ""}}},
            }
        },
    }
    route = routes({"gateways": {"public": gateway}})["cloud/strip-gw-routes"]
    assert route["spec"]["rules"][0]["filters"][0]["requestRedirect"] == {
        "path": {"type": "ReplacePrefixMatch", "replacePrefixMatch": ""}
    }


def test_redirect_both_paths_fails():
    rule = {"redirect": {"replace_full_path": "/a", "replace_prefix_match": "/b"}}
    try:
        routes({"routes": {"nextcloud": {**NEXTCLOUD_ROUTE, "rules": {"both": rule}}}})
    except ValueError as e:
        assert "not both" in str(e), str(e)
    else:
        raise AssertionError("no ValueError")


def route_error(settings):
    """The message generate_gateway fails with."""
    try:
        out = routes(settings)
    except ValueError as e:
        return str(e)
    raise AssertionError(f"no ValueError: {out}")


def test_route_unknown_type_fails():
    for route_type in ("HTTP", "https", ""):
        message = route_error({"routes": {"nextcloud": {**NEXTCLOUD_ROUTE, "type": route_type}}})
        assert message == f"route 'nextcloud': unknown type {route_type!r}, use http, grpc, tcp, tls or udp"


MATCH_CONDITIONS = {"headers": {"x-canary": "1"}, "method": "GET", "matches": {"admin": {"value": "/admin"}}}


def test_route_unsupported_match_fails():
    for route_type, match, key in (
        ("http", {"value": "/admin", "headers": {"x-canary": "1"}}, "headers"),
        ("http", {"value": "/admin", "method": "GET"}, "method"),
        ("grpc", {"service": "orders", "headers": {"x-canary": "1"}}, "headers"),
    ):
        rules = {"app": {"matches": {"admin": match}, "name": "nextcloud", "port": 8080}}
        message = route_error({"routes": {"nextcloud": {**NEXTCLOUD_ROUTE, "type": route_type, "rules": rules}}})
        assert message.startswith(f"route 'nextcloud' match 'admin': unsupported key '{key}'"), message
    backend = {"name": "nextcloud", "port": 8080}
    for route_type in ("tcp", "tls", "udp"):
        rules = {"app": {"matches": {"admin": {"value": "/admin"}}, **backend}}
        message = route_error({"routes": {"nextcloud": {**NEXTCLOUD_ROUTE, "type": route_type, "rules": rules}}})
        assert message == f"route 'nextcloud': a rule of type '{route_type}' takes no matches"
        out = routes({"routes": {"nextcloud": {**NEXTCLOUD_ROUTE, "type": route_type, "rules": {"app": backend}}}})
        [route] = out.values()
        assert "matches" not in route["spec"]["rules"][0]
    for route_type in ("http", "grpc", "tls"):
        for key, value in (("headers", {"x-canary": "1"}), ("method", "GET")):
            rules = {"app": {key: value, **backend}}
            message = route_error({"routes": {"nextcloud": {**NEXTCLOUD_ROUTE, "type": route_type, "rules": rules}}})
            assert message == f"route 'nextcloud': unsupported key '{key}' on a rule"
    for key, value in MATCH_CONDITIONS.items():
        message = route_error({"routes": {"nextcloud": {**NEXTCLOUD_ROUTE, key: value}}})
        assert message == f"route 'nextcloud': unsupported key '{key}' on a route"


def gateway_service(**keys):
    return {"hostname": "a.example.com", "tls_secret": "tls", "backend": {"name": "web", "port": 80, "path": "/admin"}, **keys}


def test_gateway_service_type():
    for route_type in ("HTTP", ""):
        message = route_error({"gateways": {"public": {"services": {"web": gateway_service(type=route_type)}}}})
        assert message.startswith(f"route 'https-web-route': unknown type {route_type!r}"), message
    out = routes({"gateways": {"public": {"services": {"web": gateway_service(type=None)}}}})
    route = out["cloud/https-web-route-gw-routes"]
    assert route["spec"]["rules"][0]["matches"] == [{"path": {"type": "PathPrefix", "value": "/admin"}}]


def test_gateway_service_path_needs_http():
    for route_type, kind in (("grpc", "GRPCRoute"), ("tcp", "TCPRoute"), ("tls", "TLSRoute"), ("udp", "UDPRoute")):
        message = route_error({"gateways": {"public": {"services": {"web": gateway_service(type=route_type)}}}})
        assert message == f"route 'https-web-route': backend.path needs type http, not '{route_type}'"
        service = gateway_service(type=route_type, backend={"name": "web", "port": 80})
        out = routes({"gateways": {"public": {"services": {"web": service}}}})
        assert out["cloud/https-web-route-gw-routes"]["kind"] == kind


def test_gateway_service_unsupported_match_fails():
    backend = {"name": "web", "port": 80}
    for route_type in ("http", "grpc"):
        for key, value in MATCH_CONDITIONS.items():
            for keys in ({key: value, "backend": backend}, {"backend": {**backend, key: value}}):
                service = gateway_service(type=route_type, **keys)
                message = route_error({"gateways": {"public": {"services": {"web": service}}}})
                assert message.startswith(f"route 'https-web-route': unsupported key '{key}'"), message


def test_gateway_issuers():
    def issuers(*services, **annotations):
        annotations = {f"cert-manager.io/{key.replace('_', '-')}": name for key, name in annotations.items()}
        entries = {f"s{i}": gateway_service(**keys) for i, keys in enumerate(services)}
        return {"gateways": {"public": {"annotations": annotations, "services": entries}}}

    for settings in (
        issuers({"cluster_issuer": "letsencrypt"}, {"cluster_issuer": "internal-ca"}),
        issuers({"issuer": "letsencrypt"}, {"issuer": "internal-ca"}),
        issuers({"cluster_issuer": "letsencrypt"}, {"issuer": "internal-ca"}),
        issuers({"cluster_issuer": "internal-ca"}, {}, cluster_issuer="letsencrypt"),
        issuers({"issuer": "internal-ca"}, issuer="letsencrypt"),
        issuers({"cluster_issuer": "internal-ca"}, issuer="letsencrypt"),
        issuers({"issuer": "internal-ca"}, cluster_issuer="letsencrypt"),
    ):
        message = route_error(settings)
        assert message.startswith("gateway 'public': its services and annotations name more than one issuer"), message
        assert "letsencrypt" in message and "internal-ca" in message, message
    for settings in (
        issuers({"cluster_issuer": "letsencrypt"}, {"cluster_issuer": "letsencrypt"}, {}),
        issuers({"cluster_issuer": "letsencrypt"}, {}, cluster_issuer="letsencrypt"),
        issuers({}, cluster_issuer="letsencrypt"),
    ):
        [gateway] = [m for m in routes(settings).values() if m["kind"] == "Gateway"]
        assert gateway["metadata"]["annotations"] == {"cert-manager.io/cluster-issuer": "letsencrypt"}


OPERATOR_WEBHOOK = {"name": "vcluster.cnpg.io", "clientConfig": {"service": {"name": "cnpg-webhook-service", "path": "/validate"}}}


def test_webhook_ca_injected():
    comp = component(validating_webhooks=[OPERATOR_WEBHOOK], webhook_ca_injected=True)
    _, [webhook] = _webhooks("web", comp, "validating_webhooks")
    assert "caBundle" not in webhook["clientConfig"]
    assert webhook.get("failurePolicy", "Fail") == "Fail"


def test_webhook_without_ca_fails():
    try:
        _webhooks("web", component(validating_webhooks=[OPERATOR_WEBHOOK]), "validating_webhooks")
    except ValueError as e:
        assert "webhook_ca_injected" in str(e), str(e)
    else:
        raise AssertionError("no ValueError")


def test_webhook_configuration_names():
    comp = component(
        webhooks=[OPERATOR_WEBHOOK],
        validating_webhooks=[OPERATOR_WEBHOOK],
        webhook_ca_injected=True,
        webhook_configuration_name="cnpg-mutating-webhook-configuration",
        validating_webhook_configuration_name="cnpg-validating-webhook-configuration",
    )
    mutating = MutatingWebhookConfiguration(name="web", component=comp).root.to_dict()
    validating = ValidatingWebhookConfiguration(name="web", component=comp).root.to_dict()
    assert mutating["metadata"]["name"] == "cnpg-mutating-webhook-configuration"
    assert validating["metadata"]["name"] == "cnpg-validating-webhook-configuration"


def test_webhook_configuration_default_names():
    comp = component(webhooks=[OPERATOR_WEBHOOK], validating_webhooks=[OPERATOR_WEBHOOK], webhook_ca_injected=True)
    assert MutatingWebhookConfiguration(name="web", component=comp).root.to_dict()["metadata"]["name"] == "demo-web"
    assert ValidatingWebhookConfiguration(name="web", component=comp).root.to_dict()["metadata"]["name"] == "demo-web"


ESO_WEBHOOKS = {
    "secretstore-validate": [
        {"name": "validate.secretstore.external-secrets.io", "clientConfig": {"service": {"path": "/validate-secretstore"}}},
        {"name": "validate.clustersecretstore.external-secrets.io", "clientConfig": {"service": {"path": "/validate-clustersecretstore"}}},
    ],
    "externalsecret-validate": [
        {"name": "validate.externalsecret.external-secrets.io", "clientConfig": {"service": {"path": "/validate-externalsecret"}}},
    ],
}
ESO_LABEL = {"external-secrets.io/component": "webhook"}


def webhook_configurations(**keys):
    comp = component(webhook_ca_injected=True, **keys)
    workload = Workload(name="web", component=comp).root
    return [o.to_dict() for o in _build_workload_extras("web", comp, workload)]


def test_webhook_labels():  # K8S-25
    both = {"webhooks": [OPERATOR_WEBHOOK], "validating_webhooks": [OPERATOR_WEBHOOK]}
    configs = webhook_configurations(webhook_labels=ESO_LABEL, **both)
    assert [c["kind"] for c in configs] == ["MutatingWebhookConfiguration", "ValidatingWebhookConfiguration"]
    for config in configs:
        assert config["metadata"]["labels"] == {"name": "demo-web", **ESO_LABEL}, config
    for config in webhook_configurations(**both):
        assert config["metadata"]["labels"] == {"name": "demo-web"}, config


def test_validating_webhooks_mapping():  # K8S-26
    configs = webhook_configurations(validating_webhooks={**ESO_WEBHOOKS, "dropped": None, "empty": []}, webhook_labels=ESO_LABEL)
    assert [(c["kind"], c["metadata"]["name"], [w["name"] for w in c["webhooks"]]) for c in configs] == [
        ("ValidatingWebhookConfiguration", "secretstore-validate",
         ["validate.secretstore.external-secrets.io", "validate.clustersecretstore.external-secrets.io"]),
        ("ValidatingWebhookConfiguration", "externalsecret-validate", ["validate.externalsecret.external-secrets.io"]),
    ]
    for config in configs:
        assert config["metadata"]["labels"] == {"name": config["metadata"]["name"], **ESO_LABEL}, config
        # The defaults of the list form apply to each configuration.
        for webhook in config["webhooks"]:
            assert webhook["clientConfig"]["service"]["name"] == "web", webhook
            assert webhook["clientConfig"]["service"]["namespace"] == "demo", webhook
            assert webhook["sideEffects"] == "None", webhook
    # K8S-9 holds per configuration.
    try:
        _build_workload_extras("web", component(validating_webhooks=ESO_WEBHOOKS), None)
    except ValueError as e:
        assert "webhook_ca_injected" in str(e), str(e)
    else:
        raise AssertionError("no ValueError")
    # The list form renders one configuration, as before.
    [config] = webhook_configurations(validating_webhooks=ESO_WEBHOOKS["secretstore-validate"])
    assert config["metadata"]["name"] == "demo-web" and len(config["webhooks"]) == 2


def test_validating_webhooks_mapping_fails():  # K8S-27
    for keys, message in (
        ({"validating_webhooks": ESO_WEBHOOKS, "validating_webhook_configuration_name": "x"},
         "validating_webhook_configuration_name"),
        ({"validating_webhooks": {"secretstore-validate": ESO_WEBHOOKS["secretstore-validate"][0]}},
         "validating_webhooks.secretstore-validate"),
    ):
        try:
            webhook_configurations(**keys)
        except ValueError as e:
            assert str(e).startswith("web: ") and message in str(e), str(e)
        else:
            raise AssertionError(f"no ValueError for {keys}")


def mounts(volume_mounts):
    return Container(name="web", container={"image": "x/web:1.0", "volume_mounts": volume_mounts}).root.to_dict()["volumeMounts"]


def test_volume_mounts_of_one_volume():
    assert mounts(
        {
            "html": {"volume": "main", "mount_path": "/var/www/html", "sub_path": "html"},
            "config": {"volume": "main", "mount_path": "/var/www/html/config", "sub_path": "config"},
        }
    ) == [
        {"name": "main", "mountPath": "/var/www/html", "subPath": "html"},
        {"name": "main", "mountPath": "/var/www/html/config", "subPath": "config"},
    ]


def test_volume_mount_named_by_key():
    assert mounts({"data": {"mount_path": "/data"}}) == [{"name": "data", "mountPath": "/data"}]


def chainsaw(components, output_type=None, workloads=None, resources=None):
    """generate_chainsaw_asserts over components, chainsaw.workloads and chainsaw.resources, as {output key: manifest}."""
    entry = {"input_params": {"function": "generate_chainsaw_asserts"}}
    if output_type:
        entry["output_type"] = output_type
    previous = utils.inventory
    utils.inventory = lambda: Box(parameters={
        "namespace": "demo", "components": components, "kapitan": {"compile": [{"output_type": "yml"}, entry]},
        "generators": {"kubernetes": {"chainsaw": {"workloads": workloads, "resources": resources}}},
    })
    try:
        return {key: value.to_dict() for key, value in generate_chainsaw_asserts({}).root.items()}
    finally:
        utils.inventory = previous


def test_chainsaw_test_per_namespace():  # K8S-12
    out = chainsaw({
        "web": component(),
        "db": component(type="statefulset", replicas=1),
        "backup": component(type="job", schedule="0 3 * * *"),
        "api": component(namespace="other"),
    })
    assert out["demo/chainsaw-test"] == {
        "apiVersion": "chainsaw.kyverno.io/v1alpha1",
        "kind": "Test",
        "metadata": {"name": "demo"},
        "spec": {"namespace": "demo", "steps": [
            {"use": {"template": "web-assert.yaml"}},
            {"use": {"template": "db-assert.yaml"}},
        ]},
    }
    assert out["other/chainsaw-test"]["spec"]["steps"] == [{"use": {"template": "api-assert.yaml"}}]
    assert "demo/backup-assert" not in out
    assert {k for k in out if k.endswith("-assert")} == {"demo/web-assert", "demo/db-assert", "other/api-assert"}


def test_chainsaw_test_uses_output_type():  # K8S-12
    out = chainsaw({"web": component()}, output_type="yml")
    assert out["demo/chainsaw-test"]["spec"]["steps"] == [{"use": {"template": "web-assert.yml"}}]


def test_no_chainsaw_test_for_cronjobs_only():  # K8S-12
    assert chainsaw({"backup": component(type="job", schedule="0 3 * * *")}) == {}


def test_chainsaw_workloads_rendered_elsewhere():  # K8S-13
    out = chainsaw({"web": component()}, workloads={
        "operator": {"kind": "Deployment", "namespace": "storage"},
        "mon": {"kind": "StatefulSet", "namespace": "storage"},
        "csi-node": {"kind": "DaemonSet", "namespace": "storage"},
        "setup": {"kind": "Job"},
    })
    operator = out["storage/operator-assert"]["spec"]["try"][0]["assert"]["resource"]
    assert operator["apiVersion"] == "apps/v1"
    assert operator["metadata"] == {"name": "operator", "namespace": "storage"}
    [rollout] = [k for k in operator if k.startswith("(")]
    assert "status.updatedReplicas" in rollout and "status.availableReplicas" in rollout and ">= spec.replicas" in rollout
    mon = out["storage/mon-assert"]["spec"]["try"][0]["assert"]["resource"]
    assert any("status.readyReplicas" in k for k in mon)
    assert "status" in out["storage/csi-node-assert"]["spec"]["try"][0]["assert"]["resource"]
    setup = out["demo/setup-assert"]["spec"]["try"][0]["assert"]["resource"]
    assert (setup["apiVersion"], setup["status"]) == ("batch/v1", {"(conditions[?type == 'Complete'])": [{"status": "True"}]})
    assert out["storage/chainsaw-test"]["spec"]["steps"] == [
        {"use": {"template": "operator-assert.yaml"}},
        {"use": {"template": "mon-assert.yaml"}},
        {"use": {"template": "csi-node-assert.yaml"}},
    ]
    assert out["demo/chainsaw-test"]["spec"]["steps"] == [
        {"use": {"template": "web-assert.yaml"}},
        {"use": {"template": "setup-assert.yaml"}},
    ]


def test_chainsaw_workload_kind_must_be_known():  # K8S-13
    for entry in ({"kind": "CronJob"}, {}):
        try:
            chainsaw({}, workloads={"x": entry})
        except Exception as e:
            assert "chainsaw.workloads.x" in str(e) and "Deployment" in str(e), str(e)
        else:
            raise AssertionError(f"{entry} rendered")


def test_chainsaw_workload_and_component_of_one_name_fail():  # K8S-13
    try:
        chainsaw({"web": component()}, workloads={"web": {"kind": "Deployment"}})
    except ValueError as e:
        assert "produced twice" in str(e), str(e)
    else:
        raise AssertionError("rendered")


CEPH_CLUSTER = {
    "api_version": "ceph.rook.io/v1",
    "kind": "CephCluster",
    "name": "rook-ceph",
    "namespace": "rook-ceph",
    "status": {"phase": "Ready", "ceph": {"health": "HEALTH_OK"}},
}


def test_chainsaw_resource_status_assert():  # K8S-14
    out = chainsaw({"web": component()}, workloads={"rook-ceph-operator": {"kind": "Deployment", "namespace": "rook-ceph"}},
                   resources={"ceph-cluster": CEPH_CLUSTER, "pool": {"api_version": "ceph.rook.io/v1", "kind": "CephBlockPool", "status": {"phase": "Ready"}}})
    assert out["rook-ceph/ceph-cluster-assert"] == {
        "apiVersion": "chainsaw.kyverno.io/v1alpha1",
        "kind": "StepTemplate",
        "metadata": {"name": "ceph-cluster"},
        "spec": {"try": [{"assert": {"resource": {
            "apiVersion": "ceph.rook.io/v1",
            "kind": "CephCluster",
            "metadata": {"name": "rook-ceph", "namespace": "rook-ceph"},
            "status": {"phase": "Ready", "ceph": {"health": "HEALTH_OK"}},
        }}}]},
    }
    pool = out["demo/pool-assert"]["spec"]["try"][0]["assert"]["resource"]
    assert pool["metadata"] == {"name": "pool", "namespace": "demo"}
    assert out["rook-ceph/chainsaw-test"]["spec"]["steps"] == [
        {"use": {"template": "rook-ceph-operator-assert.yaml"}},
        {"use": {"template": "ceph-cluster-assert.yaml"}},
    ]
    assert out["demo/chainsaw-test"]["spec"]["steps"][-1] == {"use": {"template": "pool-assert.yaml"}}


def test_chainsaw_resource_needs_kind_and_status():  # K8S-14
    for entry in ({"kind": "CephCluster", "status": {"phase": "Ready"}}, {**CEPH_CLUSTER, "status": None},
                  {**CEPH_CLUSTER, "status": "Ready"}):
        try:
            chainsaw({}, resources={"x": entry})
        except Exception as e:
            assert "chainsaw.resources.x" in str(e) and "status mapping" in str(e), str(e)
        else:
            raise AssertionError(f"{entry} rendered")


def test_no_chainsaw_keys_render_as_before():  # K8S-14
    assert chainsaw({"web": component()}) == chainsaw({"web": component()}, workloads={}, resources={})


def resources(settings):
    """generate_resource_manifests with generators.kubernetes set to settings, as {output key: manifest}."""
    previous = utils.inventory
    utils.inventory = lambda: Box(parameters={"namespace": "shop", "generators": {"kubernetes": settings}})
    try:
        return {key: value.root.to_dict() for key, value in generate_resource_manifests({}).root.items()}
    finally:
        utils.inventory = previous


def test_gateway_services_keep_the_gateways_own_names():  # K8S-41
    gateway = lambda **own: {"gateways": {"public": {"services": {"web": gateway_service()}, **own}}}
    for section, name in (("listeners", "http"), ("listeners", "https-web"), ("routes", "http-web-redirect"), ("routes", "https-web-route")):
        message = route_error(gateway(**{section: {name: {"port_number": 8080, "protocol": "HTTP"}}}))
        assert message == f"gateway 'public': its services need the name {name!r} in {section}, which the gateway already uses", message
    # an HTTP listener on port 80 takes the redirects under its own name
    out = routes(gateway(listeners={"plain": {"port_number": 80, "protocol": "HTTP"}}))
    assert [listener["name"] for listener in out["cloud/public-gateway"]["spec"]["listeners"]] == ["plain", "https-web"]
    assert out["cloud/http-web-redirect-gw-routes"]["spec"]["parentRefs"][0]["sectionName"] == "plain"


def test_gateway_service_backend_namespace():  # K8S-42
    backend = lambda **keys: {"gateways": {"public": {"services": {"web": gateway_service(backend={"name": "api", "port": 80, **keys})}}}}
    [ref] = routes(backend(namespace="other"))["cloud/https-web-route-gw-routes"]["spec"]["rules"][0]["backendRefs"]
    assert ref["namespace"] == "other"
    [ref] = routes(backend())["cloud/https-web-route-gw-routes"]["spec"]["rules"][0]["backendRefs"]
    assert "namespace" not in ref


def test_service_port_name_in_two_containers_fails():  # K8S-43
    side = lambda **port: {"side": {"image": "x/side:1.0", "ports": {"http": port}}}
    for main, sidecar in (({"service_port": 80}, {"service_port": 9090}), ({"service_port": 80}, {"container_port": 9090}), ({"container_port": 80}, {"service_port": 9090})):
        try:
            out = services(component(ports={"http": main}, service={}, additional_containers=side(**sidecar)))
        except ValueError as e:
            assert str(e) == "service 'web': port 'http' of additional container 'side' is in another container too; a Service port needs a name of its own"
        else:
            raise AssertionError(f"no ValueError: {out}")
    # neither is a Service port, so the name is free
    comp = component(ports={"http": {"container_port": 80}, "web": {"service_port": 80}}, service={}, additional_containers=side(container_port=9090))
    [service] = services(comp)
    assert [port["name"] for port in service["spec"]["ports"]] == ["web"]


def test_directory_must_exist():  # K8S-44
    with tempfile.TemporaryDirectory() as directory:
        missing = f"{directory}/typo"
        for section in ("configs", "secrets"):
            try:
                out = resources({section: {"app": {"directory": missing}}})
            except ValueError as e:
                assert str(e) == f"app: directory {missing!r} is not a directory"
            else:
                raise AssertionError(f"no ValueError: {out}")
        # an empty directory is an empty object, as before
        [config] = resources({"configs": {"app": {"directory": directory}}}).values()
        assert "data" not in config


def test_sidecar_references_mean_the_components_objects():  # K8S-45
    refs = lambda: {
        "env": {"K": {"configMapKeyRef": {"key": "k"}}, "S": {"secretKeyRef": {"key": "s"}}},
        "env_from": {"s": [{"secretRef": {}}]},
    }
    comp = component(
        config_maps={"config": {"data": {"k": {"value": "1"}}}, "other": {"data": {"o": {"value": "2"}}}},
        secrets={"only": {"string_data": {"s": {"value": "3"}}}},
        additional_containers={"side": {"image": "x/side:1.0", "config_maps": {"config": {"mount": "/etc/side"}}, **refs()}},
        init_containers={"init": {"image": "x/init:1.0", **refs()}},
    )
    spec = Workload(name="web", component=comp).root.spec.template.spec
    for container in (spec.containers.to_list()[1], spec.initContainers.to_list()[0]):
        env = {e["name"]: e["valueFrom"] for e in container["env"]}
        assert env["K"]["configMapKeyRef"]["name"] == "web-config", container
        assert env["S"]["secretKeyRef"]["name"] == "web", container
        assert container["envFrom"] == [{"secretRef": {"name": "web"}}], container


def test_namespaces_in_own_directory():  # K8S-15
    labels = {"labels": {"pod-security.kubernetes.io/enforce": "restricted"}}
    moved = resources({"namespaces": {"payments": labels}, "namespaces_in_own_directory": True})
    assert list(moved) == ["payments/namespace"]
    top = {"payments-namespace": moved["payments/namespace"]}
    # (target default, entry keys, output): the entry's in_own_directory wins, null inherits
    for default, entry, expected in (
        ({}, {}, top),
        ({"namespaces_in_own_directory": False}, {}, top),
        ({"namespaces_in_own_directory": True}, {"in_own_directory": None}, moved),
        ({"namespaces_in_own_directory": False}, {"in_own_directory": True}, moved),
        ({"namespaces_in_own_directory": True}, {"in_own_directory": False}, top),
    ):
        assert resources({"namespaces": {"payments": {**labels, **entry}}, **default}) == expected, (default, entry)


def test_env_value_from():  # K8S-33
    env = {
        "MEMORY_LIMIT": {"resourceFieldRef": {"resource": "limits.memory"}},
        "POD_IP": {"fieldRef": {"fieldPath": "status.podIP"}},
        "TOKEN": {"secretKeyRef": {"name": "web-extra", "key": "token"}},
    }
    for container in pod_containers(env=env):
        assert container["env"] == [{"name": name, "valueFrom": source} for name, source in env.items()], container


def versioned_references(settings, config, secret):
    """The rendered names by output key, and the names a pod renders for references to config and secret."""
    comp = component(
        env={"A": {"configMapKeyRef": {"name": config, "key": "a"}}, "B": {"secretKeyRef": {"name": secret, "key": "b"}}},
        env_from={"all": [{"configMapRef": {"name": config}}, {"secretRef": {"name": secret}}]},
        volumes={
            "config": {"name": "config", "configMap": {"name": config}},
            "secret": {"secret": {"secretName": secret}},
            "both": {"projected": {"sources": [{"configMap": {"name": config}}, {"secret": {"name": secret}}]}},
        },
    )
    previous = utils.inventory
    inventory = Box(parameters={"namespace": "demo", "generators": {"kubernetes": settings}})
    utils.inventory = lambda: inventory
    try:
        rendered = {key: m.root.to_dict()["metadata"]["name"] for key, m in generate_resource_manifests({}).root.items()}
        spec = Workload(name="web", component=comp).root.spec.template.spec.to_dict()
    finally:
        utils.inventory = previous
    [container] = spec["containers"]
    volumes = {volume["name"]: volume for volume in spec["volumes"]}
    projected = volumes["both"]["projected"]["sources"]
    configs = [
        container["env"][0]["valueFrom"]["configMapKeyRef"]["name"],
        container["envFrom"][0]["configMapRef"]["name"],
        volumes["config"]["configMap"]["name"],
        projected[0]["configMap"]["name"],
    ]
    secrets = [
        container["env"][1]["valueFrom"]["secretKeyRef"]["name"],
        container["envFrom"][1]["secretRef"]["name"],
        volumes["secret"]["secret"]["secretName"],
        projected[1]["secret"]["name"],
    ]
    return rendered, configs, secrets


def test_versioned_names():  # K8S-34
    entry = {"versioned": True, "data": {"a": {"value": "1"}}}
    names, configs, secrets = versioned_references({"secrets": {"s1": entry}, "configs": {"c1": entry}}, "c1", "s1")
    secret, config = names["demo/s1-secret"], names["demo/c1-config"]
    assert secret.startswith("s1-") and config.startswith("c1-")
    assert configs == [config] * 4
    assert secrets == [secret] * 4
    plain = {"data": {"a": {"value": "1"}}}
    _, configs, secrets = versioned_references({"secrets": {"s1": plain}, "configs": {"c1": plain}}, "c1", "s1")
    assert configs == ["c1"] * 4 and secrets == ["s1"] * 4
    _, configs, secrets = versioned_references({}, "c1", "s1")
    assert configs == ["c1"] * 4 and secrets == ["s1"] * 4


def test_versioned_name_of_a_renamed_entry():  # K8S-34
    entry = {"name": "app", "versioned": True, "data": {"a": {"value": "1"}}}
    names, configs, secrets = versioned_references({"secrets": {"key": entry}, "configs": {"key": entry}}, "app", "app")
    secret, config = names["demo/app-secret"], names["demo/app-config"]
    assert configs == [config] * 4
    assert secrets == [secret] * 4


def test_versioned_name_in_another_namespace():  # K8S-34
    def entry(namespace, value):
        return {"name": "app", "namespace": namespace, "versioned": True, "data": {"a": {"value": value}}}

    other, own = entry("other", "1"), entry("demo", "2")
    both = {"other": other, "own": own}
    names, configs, secrets = versioned_references({"secrets": both, "configs": both}, "app", "app")
    secret, config = names["demo/app-secret"], names["demo/app-config"]
    assert len(set(names.values())) == 4, names
    assert configs == [config] * 4
    assert secrets == [secret] * 4
    only_other = {"other": other}
    _, configs, secrets = versioned_references({"secrets": only_other, "configs": only_other}, "app", "app")
    assert configs == ["app"] * 4 and secrets == ["app"] * 4


def test_versioned_name_in_a_direct_container():  # K8S-34
    inventory = Box(parameters={"namespace": "demo", "generators": {"kubernetes": {"secrets": {"s1": {"versioned": True, "hash": "abc"}}}}})
    previous = utils.inventory
    utils.inventory = lambda: inventory
    try:
        for keys, name in (({}, "s1-abc"), ({"namespace": "other"}, "s1")):
            config = Box(image="x/web:1.0", env_from={"all": [{"secretRef": {"name": "s1"}}]}, env={"A": {"secretKeyRef": {"name": "s1", "key": "a"}}})
            container = Container(name="web", container=config, **keys).root.to_dict()
            assert container["envFrom"] == [{"secretRef": {"name": name}}], keys
            assert container["env"][0]["valueFrom"]["secretKeyRef"]["name"] == name, keys
    finally:
        utils.inventory = previous


def test_own_versioned_objects_in_volumes():  # K8S-34
    entry = {"versioned": True, "data": {"a": {"value": "1"}}}
    previous = utils.inventory
    for keys in ({}, {"schedule": "0 0 * * *", "type": "job"}):
        sources = [{"configMap": {"name": "web"}}, {"secret": {"name": "web"}}, {"secret": {"name": "external"}}]
        volumes = {
            "config": {"configMap": {"name": "web"}},
            "secret": {"secret": {"secretName": "web"}},
            "both": {"projected": {"sources": sources}},
        }
        comp = component(config_maps={"settings": entry}, secrets={"tls": entry}, volumes=volumes, **keys)
        inventory = Box(parameters={"components": {"web": comp}})
        utils.inventory = lambda: inventory
        try:
            manifests = generate_component_manifests({}).root
        finally:
            utils.inventory = previous
        [config] = [m.root.metadata.name for m in manifests["demo/web-cm"]]
        [secret] = [m.root.metadata.name for m in manifests["demo/web-secret"]]
        assert config.startswith("web-") and secret.startswith("web-") and config != secret
        [workload] = [m for key in ("demo/web-deploy", "demo/web-cj") for m in manifests.get(key, [])]
        spec = workload.spec.jobTemplate.spec if keys else workload.spec
        rendered = {volume["name"]: volume for volume in spec.template.spec.volumes}
        assert rendered["config"]["configMap"]["name"] == config
        assert rendered["secret"]["secret"]["secretName"] == secret
        assert rendered["both"]["projected"]["sources"] == [
            {"configMap": {"name": config}}, {"secret": {"name": secret}}, {"secret": {"name": "external"}}
        ]


def test_bound_volume_matches_claim():  # K8S-35
    for claim, storage_class in (
        ({"storage_class": "fast", "access_modes": ["ReadWriteMany"], "volume_mode": "Block"}, "fast"),
        ({"spec": {"storageClassName": "fast", "accessModes": ["ReadWriteMany"], "volumeMode": "Block"}}, "fast"),
        ({}, None),
        ({"spec": {"storageClassName": ""}}, ""),
        ({"storage_class_name": "old"}, None),
    ):
        pvc = PersistentVolumeClaim(name="data", volume_claim={"storage": "1Gi", "pv_capacity": {"storage": "1Gi"}, **claim})
        volume = pvc.bind_persistent_volume().root.to_dict()["spec"]
        spec = pvc.root.to_dict()["spec"]
        assert spec["volumeName"] == "data"
        assert volume.get("storageClassName") == storage_class
        for key in ("storageClassName", "accessModes", "volumeMode"):
            assert volume.get(key) == spec.get(key), (claim, key)


def test_bound_volume_capacity():  # K8S-35
    for claim, capacity in (
        ({"storage": "1Gi"}, {"storage": "1Gi"}),
        ({"spec": {"resources": {"requests": {"storage": "2Gi"}}}}, {"storage": "2Gi"}),
        ({"storage": "1Gi", "pv_capacity": {"storage": "5Gi"}}, {"storage": "5Gi"}),
    ):
        volume = PersistentVolumeClaim(name="data", volume_claim=claim).bind_persistent_volume().root.to_dict()["spec"]
        assert volume["capacity"] == capacity, claim


def test_schedule_needs_job():  # K8S-36
    for component_type in ("deployment", "statefulset", "daemonset"):
        comp = component(type=component_type, schedule="0 3 * * *")
        try:
            CronJob(name="web", component=comp, job=Workload(name="web", component=comp))
        except ValueError as e:
            assert str(e) == f"component 'web': schedule needs type job, not '{component_type}'"
        else:
            raise AssertionError(f"a {component_type} with a schedule compiled")


KEYSTORE = b"\xfe\xed\xfe\xed\x00\x00\r\n"


def with_binary_file(render):
    """render(directory), where the directory holds a keystore and a text file."""
    with tempfile.TemporaryDirectory() as directory:
        Path(directory, "app.jks").write_bytes(KEYSTORE)
        Path(directory, "app.txt").write_text("text")
        return render(directory)


def test_binary_file_in_secret():  # K8S-37
    keystore, text = (base64.b64encode(content).decode() for content in (KEYSTORE, b"text"))
    for entry in (
        lambda d: {"directory": d},
        lambda d: {"data": {name: {"file": f"{d}/{name}"} for name in ("app.jks", "app.txt")}},
        lambda d: {"data": {"app.jks": {"file": f"{d}/app.jks", "b64_encode": False}, "app.txt": {"file": f"{d}/app.txt"}}},
    ):
        [secret] = with_binary_file(lambda d: resources({"secrets": {"app": entry(d)}})).values()
        assert secret["data"] == {"app.jks": keystore, "app.txt": text}
    string_data = lambda d: {"string_data": {"app.jks": {"file": f"{d}/app.jks"}}}
    [secret] = with_binary_file(lambda d: resources({"secrets": {"app": string_data(d)}})).values()
    assert secret["data"] == {"app.jks": keystore}
    assert "stringData" not in secret


def test_binary_file_in_config_map_fails():  # K8S-37
    try:
        with_binary_file(lambda d: resources({"configs": {"app": {"directory": d}}}))
    except ValueError as e:
        assert str(e) == "ConfigMap 'app': 'app.jks' is not UTF-8 text, put the file in a Secret"
    else:
        raise AssertionError("a ConfigMap with a binary file compiled")


def test_null_and_boolean_env():  # K8S-38
    env = {"PROXY": None, "DEBUG": True, "CACHE": False, "EMPTY": "", "WORKERS": 4, "WORD": "True"}
    rendered = Container(name="web", container={"image": "x/web:1.0", "env": env}).root.to_dict()["env"]
    assert rendered == [
        {"name": "DEBUG", "value": "true"},
        {"name": "CACHE", "value": "false"},
        {"name": "EMPTY", "value": ""},
        {"name": "WORKERS", "value": "4"},
        {"name": "WORD", "value": "True"},
    ]


def test_null_and_boolean_data():  # K8S-38
    entries = {"proxy": {"value": None}, "debug": {"value": True}, "cache": {"value": False}, "workers": {"value": 4}}
    text = {"debug": "true", "cache": "false", "workers": "4"}
    [config] = resources({"configs": {"app": {"data": entries}}}).values()
    assert config["data"] == text
    [secret] = resources({"secrets": {"app": {"data": entries}}}).values()
    assert secret["data"] == {key: base64.b64encode(value.encode()).decode() for key, value in text.items()}
    [secret] = resources({"secrets": {"app": {"string_data": entries}}}).values()
    assert secret["stringData"] == text


def test_null_and_boolean_args():  # K8S-4, K8S-38
    assert args({"debug": True, "cache": ["--cache", False], "dropped": None, "word": "True"}) == [
        "true", "--cache", "false", "True",
    ]


def test_args_mapping_null_list_item_fails():  # K8S-4
    try:
        args({"ns": ["--leader-election-namespace", None], "v": "--v=2"})
    except ValueError as e:
        assert "web: args.ns" in str(e), str(e)
    else:
        raise AssertionError("no ValueError")


def test_null_entry():  # K8S-38
    entries = {"proxy": None, "level": {"value": "info"}}
    [config] = resources({"configs": {"app": {"data": entries}}}).values()
    assert config["data"] == {"level": "info"}
    [secret] = resources({"secrets": {"app": {"data": entries}}}).values()
    assert secret["data"] == {"level": base64.b64encode(b"info").decode()}
    [secret] = resources({"secrets": {"app": {"string_data": entries}}}).values()
    assert secret["stringData"] == {"level": "info"}


def test_key_lookup_skips_null_entries():  # K8S-38
    def ref_name(kind, ref, objects):
        container = {"image": "x/web:1.0", "env": {"E": {ref: {"key": "X"}}}, kind: objects}
        [env] = Container(name="web", container=container).root.to_dict()["env"]
        return env["valueFrom"][ref]["name"]

    for kind, ref, field in (
        ("config_maps", "configMapKeyRef", "data"),
        ("secrets", "secretKeyRef", "data"),
        ("secrets", "secretKeyRef", "string_data"),
    ):
        for dropped in (None, {"value": None}):
            first = {field: {"X": dropped}}
            assert ref_name(kind, ref, {"a": first, "b": {field: {"X": {"value": "v"}}}}) == "web-b", (kind, field, dropped)
            try:
                ref_name(kind, ref, {"a": first, "b": {field: {}}})
            except ValueError as e:
                assert "Unable to find key X" in str(e), str(e)
            else:
                raise AssertionError("no ValueError")


def test_null_takes_generator_default():  # K8S-38
    previous = utils.inventory
    utils.inventory = lambda: Box(parameters={
        "generators": {"manifest": {"default_config": {"env": {"PROXY": "http://proxy", "NO_PROXY": "local"}}}},
        "components": {"web": component(env={"PROXY": None, "NO_PROXY": ""})},
    })
    try:
        [(name, comp)] = utils.get_components()
        env = Container(name=name, container=comp).root.to_dict()["env"]
    finally:
        utils.inventory = previous
    assert {e["name"]: e["value"] for e in env} == {"PROXY": "http://proxy", "NO_PROXY": ""}


def unknown_keys(components, **settings):
    """The unknown-key messages of a compile with these components, and its component manifests."""
    messages = []
    handler = logging.Handler()
    handler.emit = lambda record: messages.append(record.getMessage())
    logger = logging.getLogger(utils.__package__)
    logger.addHandler(handler)
    previous = utils.inventory
    # One inventory for all functions, as in a compile: they write into it.
    inventory = Box(parameters={"generators": {"kubernetes": settings}, "components": components}, default_box=True)
    utils.inventory = lambda: inventory
    try:
        generate_resource_manifests({})
        out = generate_component_manifests({}).root
        generate_chainsaw_asserts({})
    finally:
        utils.inventory = previous
        logger.removeHandler(handler)
    return [m for m in messages if "ignoring unknown keys" in m], out


def test_unknown_keys_warn():  # K8S-39
    messages, out = unknown_keys(
        {"web": component(name="shop", replica=3, livenessProbe={}, replicas=2, resources={"limits": {"any": 1}})},
        storage_class={},
        storage_classes={"fast": {"provisioner": "x", "reclaimPolicy": "Retain", "default": True, "namespace": "demo"}},
        resource_quotas={"compute": {"hard": {"any": 1}, "namespace": "demo"}},
        namespaces={"shop": {"labels": {}, "in_own_directory": True, "namespace": "demo"}},
    )
    assert messages == [
        "generators.kubernetes: ignoring unknown keys storage_class",
        "generators.kubernetes.storage_classes.fast: ignoring unknown keys namespace, reclaimPolicy",
        "generators.kubernetes.namespaces.shop: ignoring unknown keys namespace",
        "components.web: ignoring unknown keys name",
        "components.web: ignoring unknown keys livenessProbe, replica",
    ]
    assert out["demo/web-deploy"][0].to_dict()["spec"]["replicas"] == 2


def test_known_keys_do_not_warn():  # K8S-39: the component keys of the README
    rules = [{"apiGroups": [""], "resources": ["pods"], "verbs": ["get"]}]
    webhook = {"name": "any.example.com", "clientConfig": {"service": {"path": "/"}}, "rules": []}
    script = {"data": {"any": {"value": "x"}}}
    web = component(
        enabled=True,
        application="shop",
        globals={"deployment": {}},
        replicas=2,
        workload_name="web-main",
        update_strategy={"type": "Recreate"},
        revision_history_limit=1,
        min_ready_seconds=1,
        deployment_progress_deadline_seconds=60,
        labels={"any": "x"},
        annotations={"any": "x"},
        pod_labels={"any": "x"},
        pod_annotations={"any": "x"},
        recommended_labels=True,
        pull_policy="Always",
        command=["/web"],
        args=["-v"],
        env={"ANY": "x"},
        env_from={"any": [{"secretRef": {"name": "x"}}]},
        healthcheck={"readiness": {"type": "http", "port": "http", "path": "/"}},
        resources={"limits": {"memory": "1Gi"}},
        lifecycle={"preStop": {"exec": {"command": ["x"]}}},
        security_context={"runAsUser": 1},
        volume_mounts={"tmp": {"mount_path": "/tmp"}},
        tty=True,
        stdin=True,
        working_dir="/",
        additional_containers={"side": {"image": "x/side:1.0"}},
        init_containers={"init": {"image": "x/init:1.0"}},
        volumes={"tmp": {"emptyDir": {}}},
        service_account={"create": True},
        automount_service_account_token=True,
        enable_service_links=False,
        image_pull_secrets=[{"name": "x"}],
        dns_policy="ClusterFirst",
        grace_period=1,
        restart_policy="Always",
        node_selector={"any": "x"},
        tolerations=[{"operator": "Exists"}],
        affinity={},
        topology_spread_constraints=[{"maxSkew": 1, "topologyKey": "x", "whenUnsatisfiable": "DoNotSchedule"}],
        prefer_pods_in_different_nodes=True,
        prefer_pods_in_different_zones=True,
        prefer_pods_in_node_with_expression={"key": "x", "operator": "Exists"},
        priority_class_name="x",
        resource_claims=[{"name": "x"}],
        host_network=False,
        host_pid=False,
        host_ipc=False,
        share_process_namespace=True,
        security_profile="restricted",
        read_only_root_filesystem=True,
        workload_security_context={"fsGroup": 1},
        network_policies={"any": {"ingress": []}},
        config_maps={"config": script},
        secrets={"secret": script},
        service={},
        additional_services={"web-extra": {}},
        role={"rules": rules},
        cluster_role={"rules": rules},
        roleRef={"apiGroup": "rbac.authorization.k8s.io", "kind": "ClusterRole", "name": "view"},
        subject=[{"kind": "ServiceAccount", "name": "x", "namespace": "demo"}],
        hpa={"min_replicas": 1, "max_replicas": 2},
        pdb_min_available=1,
        auto_pdb=True,
        vpa="Off",
        persistent_volumes={"any": {"capacity": {"storage": "1Gi"}, "access_modes": ["ReadWriteOnce"]}},
        persistent_volume_claims={"any": {"storage": "1Gi"}},
        webhooks=[webhook],
        validating_webhooks=[webhook],
        webhook_annotations={"any": "x"},
        webhook_labels={"any": "x"},
        webhook_ca_injected=True,
        webhook_configuration_name="x",
        validating_webhook_configuration_name="x",
        api_service={"group": "any.example.com", "version": "v1", "insecure_skip_tls_verify": True},
        backend_config={"timeoutSec": 1},
        service_monitors={"any": {}},
        prometheus_rules={"any": {}},
    )
    db = component(
        type="statefulset",
        statefulset_service_name="x",
        pod_management_policy="Parallel",
        volume_claims={"data": {"spec": {}}},
        volume_claim_name_label=False,
    )
    report = component(
        type="job",
        schedule="0 3 * * *",
        backoff_limit=1,
        completions=1,
        parallelism=1,
        active_deadline_seconds=1,
        ttl_seconds_after_finished=1,
        concurrency_policy="Forbid",
        suspend=False,
        starting_deadline_seconds=1,
    )
    for comp in (web, db, report):
        del comp["name"]
    messages, out = unknown_keys({"web": web, "db": db, "report": report})
    assert messages == []
    assert {"demo/web-deploy", "demo/db-sts", "demo/report-cj"} <= set(out)


def test_rbac_subject_lists_must_not_be_strings():
    for key in ("subjects", "service_accounts", "groups", "users", "namespaces"):
        for value in ("admins", 5, {"admins": True}):
            try:
                list(rbac_manifests("ops", {"cluster_role": "view", "cluster_wide": True, key: value}))
            except ValueError as e:
                assert str(e) == f"rbac.ops: {key} takes a list, not {value!r}", e
            else:
                raise AssertionError(f"no ValueError for {key}: {value!r}")
    from omegaconf import OmegaConf

    entry = {"cluster_role": "view", "cluster_wide": True, "groups": ["admins"]}
    for config in (entry, OmegaConf.create(entry)):  # a ListConfig is a list too
        [(_, binding)] = rbac_manifests("ops", config)
        assert [s["name"] for s in binding.root.to_dict()["subjects"]] == ["admins"]
