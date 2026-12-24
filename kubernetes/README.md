# Kubernetes Generator

Published on kadet-hub ([catalog](https://kadet-hub.org/generators/kubernetes/)): pin a released version by digest from its catalog page.

Kapitan kadet generator for plain Kubernetes resources. One component block under `parameters.components` becomes a workload (Deployment, StatefulSet, DaemonSet, Job or CronJob) plus the resources derived from it: Services selecting its pods, ConfigMaps and Secrets mounted into it, a ServiceAccount with Role or ClusterRole bindings, HorizontalPodAutoscaler, PodDisruptionBudget, VerticalPodAutoscaler, NetworkPolicies, PersistentVolumeClaims, admission webhooks and the APIService of an aggregated API. A second compile entry writes Chainsaw step templates that assert each workload is ready. Next to components it renders Ingresses (with GKE ManagedCertificates), Gateway API resources, standalone ConfigMaps, Secrets, Services, ServiceAccounts and volumes, cluster and namespace policy kinds, and any other kind through a passthrough.

Built for Kubernetes 1.37.3, Gateway API 1.7.0, Vertical Pod Autoscaler 1.8.1, GKE Managed Certificates 1.2.12 and Chainsaw 0.2.15.

ServiceMonitor, PodMonitor and PrometheusRule belong in the [prometheus-operator generator](https://kadet-hub.org/generators/prometheus-operator/) (`generators.prometheus_operator`); the component keys `service_monitors` and `prometheus_rules` and the section `generators.kubernetes.pod_monitors` are ignored with a warning naming it.

## Usage

```yaml
parameters:
  kapitan:
    dependencies:
      - type: oci
        source: ghcr.io/kadet-hub/kubernetes@sha256:<digest>
        output_path: lib/kubernetes
    compile:
      - output_path: manifests/
        input_type: kadet
        output_type: yml
        input_paths:
          - lib/kubernetes

  namespace: shop

  generators:
    manifest:
      default_config:           # merged into every component; component keys win
        recommended_labels: true
        security_profile: restricted
      resource_defaults:
        deployment:             # merged into components of this type
          revision_history_limit: 5

  components:
    web:
      image: registry.example.com/shop/web:1.4.2
      replicas: 2
      ports:
        http:
          container_port: 8080
          service_port: 80
      healthcheck:
        readiness:
          type: http
          port: http
          path: /ready
      resources:
        requests: {cpu: 100m, memory: 128Mi}
        limits: {memory: 256Mi}
      env:
        LOG_LEVEL: info
        CHECKOUT_URL:
          configMapKeyRef:
            key: checkout_url   # name resolved to the component's ConfigMap
      config_maps:
        config:
          mount: /etc/web
          data:
            checkout_url:
              value: https://shop.example.com/checkout
      service:
        type: ClusterIP
      hpa:
        min_replicas: 2
        max_replicas: 6
      pdb_min_available: 1
```

This renders `shop/web-deploy.yml` (Deployment with the ConfigMap volume, mount and env reference wired up, restricted security context), `shop/web-cm.yml`, `shop/web-svc.yml` (selector and ports from the container ports with a `service_port`) and `shop/web-scaling.yml` (HPA targeting the Deployment, PDB selecting its pods). `tests/fixtures/inventory/targets/complete.yml` uses every section below.

## Inputs

| Key | Renders |
|---|---|
| `components.<name>` | the component bundle, see below |
| `generators.manifest.default_config`, `.resource_defaults.<type>`, `applications.<app>.component_defaults` | defaults merged into components; `default_config.globals.config_maps` / `.secrets` add labels and annotations to every component ConfigMap or Secret |
| `ingresses.<name>` | Ingress (`networking.k8s.io/v1`); `managed_certificate` adds a GKE ManagedCertificate |
| `generators.kubernetes.gateway_classes`, `gateways`, `backend_tls_policies`, `reference_grants` | Gateway API GatewayClass, Gateway with HTTPRoute, GRPCRoute, TCPRoute, TLSRoute and UDPRoute, BackendTLSPolicy, ReferenceGrant |
| `generators.kubernetes.routes.<name>` | one route attached to Gateways outside the inventory, see below |
| `generators.kubernetes.configs`, `secrets`, `services`, `service_accounts`, `persistent_volumes`, `persistent_volume_claims` | standalone ConfigMap, Secret, Service (see below), ServiceAccount, PersistentVolume, PersistentVolumeClaim; a claim's `create_pv: true` adds a PersistentVolume with its class, access modes and volume mode, and `pv_capacity` or else the requested storage as capacity, but without a volume source, which the API requires (use a `persistent_volumes` entry with `spec` for a complete one). On a cluster with a default StorageClass, a claim without a class needs `spec.storageClassName: ""` so that claim and volume bind |
| `generators.kubernetes.storage_classes`, `ingress_classes`, `runtime_classes`, `priority_classes`, `limit_ranges`, `resource_quotas` | the matching kind; flat keys are the snake_case spec fields, `default: true` sets the default-class annotation on StorageClass and IngressClass |
| `generators.kubernetes.namespaces` | Namespace (`labels`, `annotations`, `in_own_directory`); `generators.kubernetes.namespaces_in_own_directory: true` writes them into their namespace directory, see [Output files](#output-files) |
| `generators.kubernetes.rbac.<name>` | one role and its bindings, see below |
| `generators.kubernetes.manifests.<name>` | any kind: `api_version`, `kind`, `name`, `namespace`, `labels`, `annotations` and the remaining fields under `body` |
| `generators.kubernetes.namespace`, `namespace` | default namespace (Gateway API resources check `generators.kubernetes.namespace` first), else `default` |

Component keys, by what they produce:

| Area | Keys |
|---|---|
| workload | `type` (`deployment` default, `statefulset`, `daemonset`, `job`), `schedule` (makes a Job a CronJob, any other `type` fails the compile), `workload_name`, `replicas`, `update_strategy`, `statefulset_service_name`, `pod_management_policy`, `revision_history_limit`, `min_ready_seconds`, `deployment_progress_deadline_seconds`, `backoff_limit`, `completions`, `parallelism`, `active_deadline_seconds`, `ttl_seconds_after_finished`, `concurrency_policy`, `suspend`, `starting_deadline_seconds`, `labels`, `annotations`, `pod_labels`, `pod_annotations`, `recommended_labels` |
| containers | `image`, `pull_policy`, `command`, `args`, `env`, `env_from`, `ports`, `healthcheck` (`startup`, `liveness`, `readiness`; type `http`, `tcp`, `command`, `grpc`), `resources`, `lifecycle`, `security_context`, `volume_mounts`, `tty`, `stdin`, `working_dir`, `additional_containers`, `init_containers` |
| pod | `volumes`, `volume_claims` (StatefulSet templates), `volume_claim_name_label`, `service_account`, `automount_service_account_token`, `enable_service_links`, `image_pull_secrets`, `dns_policy`, `grace_period`, `restart_policy`, `node_selector`, `tolerations`, `affinity`, `topology_spread_constraints`, `prefer_pods_in_different_nodes`, `prefer_pods_in_different_zones`, `prefer_pods_in_node_with_expression`, `priority_class_name`, `resource_claims`, `host_network`, `host_pid`, `host_ipc`, `share_process_namespace` |
| security | `security_profile` (`baseline`, `restricted`), `read_only_root_filesystem`, `workload_security_context`, `network_policies` |
| config | `config_maps`, `secrets` (`data`, `string_data` from `value`, `template` or `file`; a file that is not UTF-8 text renders as base64 in a Secret's `data` and fails the compile in a ConfigMap; `directory` takes every file of a folder and fails the compile if it is not one; `items`, `mount`, `versioned`) |
| services | `service`, `additional_services` |
| RBAC | `service_account.create`, `role` (rules, an optional `binding`, and `namespace` for a Role outside the component's namespace, such as leader election in `kube-system`), `cluster_role` (rules and an optional `binding`) |
| scaling | `hpa`, `pdb_min_available`, `auto_pdb`, `vpa` (update mode) |
| other | `persistent_volumes`, `persistent_volume_claims`, `webhooks` (Mutating), `validating_webhooks`, `webhook_annotations`, `webhook_labels`, `webhook_ca_injected`, `webhook_configuration_name`, `validating_webhook_configuration_name`, `api_service` (APIService), `backend_config` (GKE BackendConfig) |

An unknown component key logs a warning, and so does an unknown key of `generators.kubernetes` or of an entry of `storage_classes`, `ingress_classes`, `runtime_classes`, `priority_classes`, `limit_ranges`, `resource_quotas` or `namespaces`.

`labels` go on the workload, its Services, HPA and VPA. The pod template carries the `name` label, the recommended labels and `pod_labels`. The workload's `matchLabels` use the `name` label only; Service, PodDisruptionBudget and NetworkPolicy selectors take all pod template labels, `pod_labels` included. Every object has a `name` label with its own name, so a name must be a valid label value: at most 63 characters of letters, digits, `-`, `_` and `.`, without `:`. ConfigMaps, Secrets, the PodDisruptionBudget, NetworkPolicies, the ServiceAccount, Roles, ClusterRoles, their bindings, webhook configurations and the APIService carry only that label, webhook configurations also `webhook_labels`. `service_account.create` renders a ServiceAccount, `service_account.enabled` only sets `serviceAccountName`; either sets it, to `service_account.name` or the component name, and Role and ClusterRole bindings bind that name.

`workload_name` names the workload, its `name` label and its main container, for a program that finds its workload by a fixed name. Velero, for example, finds its node agent only as the DaemonSet `node-agent`. The selectors of the workload, its Services, PodDisruptionBudget and NetworkPolicies, the `prefer_pods_in_different_*` terms, the HPA and VPA targets and the Chainsaw assert follow it. Every other object, the output files, the recommended label `app.kubernetes.io/name`, `additional_containers` and `init_containers` keep the component name. `service.service_name` and `service_account.name` name the Service and the ServiceAccount.

A `volume_mounts` key names the volume it mounts. With `volume` set, the key names only the mount, so one volume can be mounted at several paths, each with its own `sub_path`.

A StatefulSet's `serviceName` is `statefulset_service_name`, else `service.service_name`, else the component name. `statefulset_service_name` renders no Service. It names a governing Service rendered elsewhere, such as the headless Service of a Helm release that the inventory takes over. `pod_management_policy` sets `podManagementPolicy`, `OrderedReady` (the API default) or `Parallel`. Each `volume_claims` entry is a claim template named after its key, with the `name` label set to the key unless `volume_claim_name_label: false`. The API rejects a change of `serviceName`, `podManagementPolicy` or the claim templates of an existing StatefulSet, so a StatefulSet applied over a running one has to keep them as they are. A StatefulSet that runs with the default switches to `Parallel` only after it is deleted with `--cascade=orphan` and applied again.

`tty`, `stdin` and `working_dir` render as the container fields `tty`, `stdin` and `workingDir`, on the main container and on `additional_containers` and `init_containers`. A container without them, or with `null`, renders none of them. `share_process_namespace` sets the pod's `shareProcessNamespace`, so its containers see and can signal each other's processes.

`topology_spread_constraints` sets the pod's `topologySpreadConstraints` as given, on every workload type. The generator adds no `labelSelector`, and a constraint without one counts no pods, so it spreads nothing. `matchLabels: {name: <component>}`, or the `workload_name` if set, selects the pods of the component.

`args` is a list, or a mapping whose values render in the mapping's order: a scalar as one argument, with booleans as `true` and `false`, a list as several, `null` as none. The keys only name the arguments, so a target can override or drop one that a class sets; a mapping value or a `null` item in a list fails the compile. Container ports render sorted by their key, which names them. A port with `unnamed: true` renders without `name`, which the API allows. A Service port from it keeps the key as its name and targets the container port by number. A probe of that port gives the number as well.

Probes are rendered only for the `healthcheck` entries that set a `type`, never on init containers. With `hpa` set, the workload has no `replicas`, so applying the manifest does not reset the HPA's count ([HPA docs](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/#migrating-deployments-and-statefulsets-to-horizontal-autoscaling)). A Job's pod template is immutable: changing the image or a versioned ConfigMap of an existing Job needs the Job deleted first, or `ttl_seconds_after_finished`. `backoff_limit` defaults to `1`, as documented before the migration.

An `env_from` item takes `optional` next to `name` in its `configMapRef` or `secretRef`, which renders unchanged, so the container starts without that ConfigMap or Secret. A `null` in `env`, or as an entry or its `value` in `data` or `string_data`, leaves the entry out, and booleans render as `true` and `false`; quote a value to keep its spelling. An entry with `template` or `file` is dropped with `KEY: null`. A value from `default_config`, `resource_defaults` or `component_defaults` stays when the component sets `null`; override it with `""`. Text in a Secret's `data` is base64-encoded unless the entry sets `b64_encode: false`; text in `string_data` stays plain. A Kapitan ref (`?{...}`) passes through unchanged, so a ref used in `data` must hold a base64 value. With `versioned: true` the ConfigMap or Secret name gets a content hash, and the `env`, `env_from` and `configMap`, `secret` and `projected` volume references of the component follow it. So do references by name to a versioned entry of `generators.kubernetes.configs` or `secrets` in the component's namespace. An `env` value that is a mapping, such as `resourceFieldRef`, renders as `valueFrom`. A `secretKeyRef`, `configMapKeyRef`, `secretRef` or `configMapRef` without `name` names the component's own Secret or ConfigMap, in `additional_containers` and `init_containers` too.

`service: {}` renders a Service with the API defaults, `service: null` none. `ip_family_policy` and `ip_families` set the Service's `ipFamilyPolicy` and `ipFamilies` as given, and the API checks their values. A Service needs at least one container port with a `service_port`, except `headless` and `ExternalName` Services. A `headless` Service with a `type` other than `ClusterIP` fails the compile, because the API rejects `clusterIP: None` on the other types. A Service port's `appProtocol` comes from the port name when the name says the protocol: `http` and `https` as they are, `h2c`, `ws` and `wss` as `kubernetes.io/h2c`, `kubernetes.io/ws` and `kubernetes.io/wss`. `app_protocol` sets it for any other name or overrides it, and an empty `app_protocol` leaves it out. `container_port` defaults to `service_port`, so a port that is the same on both needs only `service_port`. A port name that two containers of a component use fails the compile when one of the two ports has a `service_port`, because the Service takes one port per name. Two resources that map to the same output file fail the compile.

`generators.kubernetes.services.<name>` renders a Service for pods that no component renders, such as the Prometheus pods of prometheus-operator or static control-plane pods. It takes the keys `type`, `headless`, `publish_not_ready_address`, `session_affinity`, `ip_family_policy`, `ip_families` and `annotations` of a component's `service`, plus `name`, `namespace`, `labels`, `selector` and `ports`. `ports` has the shape of a component's ports, and the port rules above apply. `container_port` is the `targetPort`, a number or a port name of the selected pods. Without a component to derive it from, `selector` is required, except on a `headless` Service, whose endpoints can be managed elsewhere, and on an ExternalName Service. `external_name`, on a component's `service` or here, sets `spec.externalName` and makes the Service `type: ExternalName`; `type: ExternalName` without it, `external_name` with another `type`, and `external_name` with `headless` fail the compile.

`api_service` serves an aggregated API, such as metrics-server's `metrics.k8s.io`, from the component's Service. It renders an APIService named `<version>.<group>` whose `service` is the component's Service in the component's namespace. The port is `port` if set, else the Service port named `https`, else the Service's only port. A Service with several ports and none named `https` fails the compile. `group_priority_minimum` and `version_priority` default to 100, the values metrics-server, prometheus-adapter and KEDA register with. The API requires both and has no default for them. The API server verifies the Service's serving certificate against the APIService's CA, so the entry needs `ca_bundle`, one of the cert-manager CA injection annotations listed under [Security defaults](#security-defaults) in `annotations`, or `insecure_skip_tls_verify: true` for a self-signed certificate such as metrics-server's. Without any of them the compile fails. `insecure_skip_tls_verify` next to a CA fails as well, because the API rejects `insecureSkipTLSVerify` together with a `caBundle`. `group`, `version` and the component's `service` are required.

For PersistentVolumes and PersistentVolumeClaims, `spec` is merged over the generator defaults first, then the flat keys are applied; a flat key that overrides a `spec` value logs a warning.

The Gateway `services` shorthand turns `hostname`, `namespace`, `tls_secret`, `backend` and optional `cluster_issuer`/`issuer` into an HTTPS listener, an HTTP to HTTPS redirect route (not for `type: grpc`) and the backend route. `redirect_status_code` sets the redirect's `statusCode`, default 301. 301 and 302 are Core support; 303, 307 and 308 are Extended and need an implementation that supports them ([statusCode][gw-status]). Any other value fails the compile. `backend.path` limits the backend route to a path prefix and fails the compile with a `type` other than `http`. `backend.namespace` points the route at a Service in another namespace, which needs a ReferenceGrant there (`reference_grants`). `headers`, `method` or `matches` on a `services` entry or its `backend` fail the compile. An entry `<svc>` takes the listener name `https-<svc>` and the route names `http-<svc>-redirect` and `https-<svc>-route`, and the redirects attach to the Gateway's HTTP listener on port 80 or to a new listener `http`. The compile fails when the Gateway's own `listeners` or `routes` already use one of these names. cert-manager reads one issuer per Gateway, so `services` and the Gateway's `annotations` that together name more than one fail the compile. A listener without `allowed_routes.namespaces_from` admits the namespaces of the routes the generator renders for it: `Same` when they all live in the Gateway's namespace, otherwise a `Selector` on `kubernetes.io/metadata.name` listing them. The upstream default is `Same` ([AllowedRoutes](https://gateway-api.sigs.k8s.io/reference/spec/#allowedroutes)); `All` would let any namespace attach routes to the listener's hostnames. Routes rendered elsewhere need `allowed_routes` set explicitly.

`generators.kubernetes.routes.<name>` renders one route without a Gateway, for a Gateway the cluster already runs. It takes the route keys of `gateways.<gw>.routes` and `parent_refs`, a list of Gateways with `name` and optionally `namespace`, `section_name` and `port`, which render as `parentRefs` entries. A route without `parent_refs` or with an entry without `name` fails the compile. The Gateway's listener decides whether it admits the route (`allowedRoutes`), so a route in another namespace needs no ReferenceGrant. A redirect rule takes `scheme`, `port`, `status_code` and one of `replace_full_path` and `replace_prefix_match`, which set the redirect's `path`; both together fail the compile. A path redirect is Extended support (`HTTPRoutePathRedirect`), and the API accepts `replace_prefix_match` only with a `PathPrefix` match.

## RBAC

One `rbac` entry is one role with its bindings; role and binding take the entry's name.

| Keys | Renders |
|---|---|
| `rules` (and `aggregation_rule`) without `namespace` | ClusterRole |
| `rules` with `namespace` | Role in that namespace |
| `cluster_role` or `role` instead of `rules` | no role; binds that existing ClusterRole or Role |
| `namespaces` | a RoleBinding to the ClusterRole in each namespace |
| `cluster_wide: true` | a ClusterRoleBinding |
| `namespace` with subjects | a RoleBinding to the Role in its namespace |

Subjects come from `service_accounts` (`<namespace>/<name>`, or `<name>` in the binding's namespace), `groups`, `users` and `subjects` (passed through). Without subjects only the role is rendered. Contradictions fail the compile, naming the entry: subjects without `namespace`, `namespaces` or `cluster_wide`, a binding scope without subjects, `rules` together with `role` or `cluster_role`, `role` and `cluster_role` together, `role` without `namespace`, `cluster_role` with `namespace` (bind it with `namespaces`), a Role with `namespaces` or `cluster_wide`, and `aggregation_rule` on a Role.

## Security defaults

The generator sets no `privileged`, host namespace, `hostPath` or added capability default, and only sets a Service `type` that the inventory names, so nothing is exposed through `LoadBalancer` or `NodePort` unless configured. `security_profile: restricted` fills the [Pod Security Standards restricted](https://kubernetes.io/docs/concepts/security/pod-security-standards/#restricted) fields that are unset: pod `runAsNonRoot: true` and `seccompProfile.type: RuntimeDefault`, and on every container `allowPrivilegeEscalation: false` and `capabilities.drop: [ALL]`. A rendered value the chosen profile forbids is kept and logged as a warning naming the field. The profile is opt-in, per component or through `default_config`, because `runAsNonRoot` stops images that run as root.

Every pod and generated ServiceAccount has `automountServiceAccountToken` set, `false` by default ([Opt out of API credential automounting](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/#opt-out-of-api-credential-automounting)). A component that calls the API sets `automount_service_account_token: true`; a standalone ServiceAccount takes `service_account.automount_service_account_token`.

A component's webhook defaults to `admissionReviewVersions: [v1]` and `sideEffects: None`, the values a webhook written today declares; both are required by the API and can be set per webhook. A component's webhook without `clientConfig.url` is served by the component's own Service: `clientConfig.service` gets the Service's `name` and `namespace` unless it sets them, so only `path` (and `port`, if not 443) is left to write. A service webhook with `failurePolicy: Fail` (the API default) needs `clientConfig.caBundle` or `webhook_annotations` with one of cert-manager's CA injection annotations, `cert-manager.io/inject-ca-from`, `inject-ca-from-secret` or `inject-apiserver-ca`, else the compile fails. `webhook_ca_injected: true` on the component lets such a webhook render without a CA, for a server that writes `caBundle` into its own webhook configurations, as the CloudNativePG operator does; until it has, every call of the webhook fails. Each webhook without a `namespaceSelector` excludes the namespace of its own Service, so the webhook cannot block its own pods; `namespaceSelector: {}` matches every namespace. ClusterRoles, ClusterRoleBindings and webhook configurations are named `<namespace>-<component>`. `webhook_configuration_name` and `validating_webhook_configuration_name` name the two webhook configurations instead, for an operator that looks them up by a fixed name. `validating_webhooks` can also be a mapping, which renders one ValidatingWebhookConfiguration per key, named by the key, with the key's list of webhooks. `null` or an empty list renders none, and the mapping does not take `validating_webhook_configuration_name`. `webhook_labels` labels every webhook configuration of the component, for an operator that finds them by label, as the External Secrets Operator's cert-controller does with `external-secrets.io/component: webhook`.

The generator also warns about images without a pinned tag, containers without CPU and memory requests or a memory limit, ports without a readiness probe and PodDisruptionBudgets that allow no eviction.

## Output files

Each resource set goes to `<namespace>/<name>-<suffix>.yml` below the compile `output_path`; cluster-scoped kinds have no namespace directory. Component bundles without content are not written.

| Source | Suffix |
|---|---|
| component workload with its webhooks, APIService and BackendConfig | `deploy`, `sts`, `ds`, `job`, `cj` |
| component `config_maps` / `secrets` | `cm` / `secret` |
| component `service`, `additional_services` | `svc` |
| component ServiceAccount, Role, ClusterRole and bindings | `rbac` |
| component VPA, PDB, HPA | `scaling` |
| component NetworkPolicies | `security` |
| component `persistent_volumes` / `persistent_volume_claims` | `vol` |
| `ingresses` | `ingress`, `managed-certificate` |
| `gateways` | `gateway`; routes `gw-routes` in the route's namespace; generated ReferenceGrants `refgrant` in the target namespace |
| `routes` | `route` in the route's namespace |
| `gateway_classes` | `<name>-gatewayclass` |
| `reference_grants`, `backend_tls_policies` | `refgrant`, `btlspolicy` |
| standalone `secrets`, `configs`, `services`, `service_accounts`, `persistent_volume_claims` | `secret`, `config`, `svc`, `sa`, `pvc` |
| standalone `persistent_volumes`, PVs from `create_pv` | `<name>-pv`, no namespace directory |
| `storage_classes`, `ingress_classes`, `runtime_classes`, `priority_classes` | `<name>-sc`, `-ingressclass`, `-runtimeclass`, `-pc` |
| `limit_ranges`, `resource_quotas` | `limits`, `quota` |
| `namespaces` | `<name>-namespace`, no namespace directory; `<name>/namespace` in its own directory, see below |
| `rbac` | `<name>-clusterrole`, `<name>-clusterrolebinding` without namespace directory; `role`, `rolebinding` in the namespace |
| `manifests` | `<kind lowercased>`; no namespace directory without `namespace` |
| component workload, compile entry with `function: generate_chainsaw_asserts` | `assert`; CronJobs get none |
| namespace with at least one assert, compile entry with `function: generate_chainsaw_asserts` | `chainsaw-test` in the namespace directory |

`generators.kubernetes.namespaces_in_own_directory: true` is for projects that apply each namespace directory with its own Argo CD Application. That Application then applies the Namespace with its labels and annotations, which `CreateNamespace=true` leaves out. An entry's `in_own_directory` overrides the key for that Namespace, and `null` inherits it. Sync options such as `argocd.argoproj.io/sync-options: Prune=false,Delete=false` go into the entry's `annotations`. If another Application already applies the Namespaces from their old files, add `Prune=false` to their `annotations` and sync before turning the key on. With pruning on, that Application otherwise deletes a Namespace whose file it no longer finds, and everything in it.

## Chainsaw asserts

A compile entry with `input_params.function: generate_chainsaw_asserts` writes one [Chainsaw StepTemplate](https://kyverno.github.io/chainsaw/0.2.15/step-template/) per component, which asserts that the component's workload is ready. Give it its own `output_path`, so the templates stay out of the directory that kubectl, Argo CD or Flux apply:

```yaml
parameters:
  kapitan:
    compile:
      - output_path: manifests/
        input_type: kadet
        output_type: yml
        input_paths:
          - lib/kubernetes
      - output_path: chainsaw/
        input_type: kadet
        output_type: yml
        input_paths:
          - lib/kubernetes
        input_params:
          function: generate_chainsaw_asserts
```

Next to the templates, each namespace directory gets a `chainsaw-test` file: a Chainsaw Test named after the namespace that runs in it and uses its templates in component order, with the file extension of the compile entry's `output_type`. Run it after the manifests are applied, with an assert timeout that covers image pulls; Chainsaw's default of 30 seconds is short:

```sh
chainsaw test --test-dir compiled/prod/chainsaw --assert-timeout 3m
```

```yaml
# compiled/prod/chainsaw/shop/chainsaw-test.yml
apiVersion: chainsaw.kyverno.io/v1alpha1
kind: Test
metadata:
  name: shop
spec:
  namespace: shop
  steps:
    - use:
        template: web-assert.yml
```

A hand-written test can still use a template as a step, by its path relative to the test file, for checks beyond readiness.

Workloads that the generator does not render, such as those of a Helm chart compiled with Kapitan's helm input, get the same assert and step through `generators.kubernetes.chainsaw.workloads`, by name, `kind` (Deployment, StatefulSet, DaemonSet or Job) and `namespace` (default `parameters.namespace`):

```yaml
parameters:
  generators:
    kubernetes:
      chainsaw:
        workloads:
          rook-ceph-operator:
            kind: Deployment
            namespace: rook-ceph
          csi-rbdplugin:
            kind: DaemonSet
            namespace: rook-ceph
```

Their replica count is read from the cluster: a Deployment or StatefulSet is ready once it is rolled out as `kubectl rollout status` checks it, with `observedGeneration`, `updatedReplicas` and the available or ready replicas at `spec.replicas`. A Job is ready when it is `Complete`.

Custom resources whose operator reports readiness in `status` get a status assert through `generators.kubernetes.chainsaw.resources`, by `api_version`, `kind`, `name` (default the key), `namespace` (default `parameters.namespace`) and the expected `status`, which may use Chainsaw expressions:

```yaml
parameters:
  generators:
    kubernetes:
      chainsaw:
        resources:
          ceph-cluster:
            api_version: ceph.rook.io/v1
            kind: CephCluster
            name: rook-ceph
            namespace: rook-ceph
            status:
              phase: Ready
              ceph:
                health: HEALTH_OK
```

The namespace's test runs these asserts after the readiness asserts.

| Workload | Ready when |
|---|---|
| Deployment | `availableReplicas` equals `replicas`; with `hpa`, which leaves `replicas` unset, the `Available` condition is `True` |
| StatefulSet | `readyReplicas` equals `replicas`; with `hpa`, it is at least `hpa.min_replicas` |
| DaemonSet | `numberReady` equals `desiredNumberScheduled` and `observedGeneration` is set |
| Job | `succeeded` equals `completions` |

A DaemonSet is created with both counts at 0, so the assert also waits for `observedGeneration`, which the controller sets once it has counted the nodes. A CronJob gets no template, because it starts no pod before its schedule. The templates are StepTemplates and not plain assert files, because the kadet-hub gate creates every document of a built-in kind in the output with a server-side dry run, and a partial Deployment without `spec` fails it.

## API versions and schemas

Built-in kinds use the GA versions served by Kubernetes 1.37: `v1`, `apps/v1`, `batch/v1`, `autoscaling/v2`, `policy/v1`, `networking.k8s.io/v1`, `rbac.authorization.k8s.io/v1`, `storage.k8s.io/v1`, `node.k8s.io/v1`, `scheduling.k8s.io/v1`, `admissionregistration.k8s.io/v1`, `apiregistration.k8s.io/v1`. Gateway API kinds use their storage versions in the 1.7 standard channel, `gateway.networking.k8s.io/v1` for every kind except ReferenceGrant (`v1beta1`); a route's `api_version` overrides it. VerticalPodAutoscaler is `autoscaling.k8s.io/v1`, ManagedCertificate `networking.gke.io/v1`, BackendConfig `cloud.google.com/v1`, the Chainsaw StepTemplate and Test `chainsaw.kyverno.io/v1alpha1`.

`schemas/` holds the JSON Schemas of these kinds: built-in kinds from [kubernetes-json-schema](https://github.com/yannh/kubernetes-json-schema) v1.37.3-standalone-strict, CRD kinds from the upstream CRDs at the versions above, closed against unknown fields. BackendConfig is not schema-checked, because GKE publishes no BackendConfig CRD file; kinds rendered through `manifests` are checked only where `schemas/` has their schema.

## ingress-nginx annotations

For moving an Ingress from `ingresses.<name>` to `generators.kubernetes.gateways`, the table maps common [ingress-nginx annotations][inx] (controller v1.15.1, prefix `nginx.ingress.kubernetes.io/`) to the Gateway API 1.7.0 standard channel this generator renders, and to the generator keys below `generators.kubernetes` that render the field. Ingress and Gateway can run side by side during the move: the Ingress keeps its `annotations`, and the Gateway gets its own address ([ingress-nginx migration guide][gw-inx]). [ingress2gateway][i2g] v1.2.0 converts most of these annotations and warns about the rest.

| Annotation | Gateway API 1.7.0 standard | Generator |
|---|---|---|
| [`ssl-redirect`, `force-ssl-redirect`][inx-ssl] | [`RequestRedirect`][gw-redirect] filter with `scheme: https` on a route attached to the HTTP listener | `gateways.<gw>.services.<svc>` (301 or `redirect_status_code`, `http_redirect: false` drops it), or a `gateways.<gw>.routes` rule with `redirect.scheme` and `redirect.status_code` |
| [`rewrite-target`][inx-rewrite] | [`URLRewrite`][gw-redirect] filter, `path.type` `ReplacePrefixMatch` or `ReplaceFullPath` | none |
| [`backend-protocol`][inx-proto] | `GRPC`: [GRPCRoute][gw-grpc]; `HTTPS`: [BackendTLSPolicy][gw-btls]; `GRPCS`: both; `FCGI`: none | `type: grpc` on a `services` entry or route; `backend_tls_policies` |
| [`canary`, `canary-weight`][inx-canary] | two `backendRefs` with [`weight`][gw-split] in one rule; `canary-by-header` is a [`headers` match][gw-routing] | none |
| [`enable-cors`, `cors-*`][inx-cors] | [`CORS`][gw-cors] filter | none |
| [`use-regex`][inx-regex] | path match `type: RegularExpression` | `gateways.<gw>.routes.<route>.rules.<rule>.matches.<match>.type: RegularExpression` |
| [`proxy-body-size`][inx-body] | none | none |
| [`whitelist-source-range`][inx-ip] | none | none |
| [`auth-url`][inx-auth] | none; experimental channel: `ExternalAuth` filter ([GEP-1494][gep-1494]) | none |
| [`affinity`][inx-affinity], [`session-cookie-*`][inx-cookie] | none; experimental channel: `sessionPersistence` of an `XBackend`, the rule's is deprecated ([GEP-1619][gep-1619]) | none |
| [`server-snippet`][inx-server-snippet], [`configuration-snippet`][inx-snippet] | none | none |

A Gateway API field with "none" in the generator column is one the route keys cannot render: a route rule renders one backend, path (or gRPC method) matches and no filter other than `redirect` (scheme, port, status code and path). An unknown route `type` and a match key such as `headers` or `method` on an HTTPRoute fail the compile, as do `headers` or `method` on a rule itself, `matches` on a `tcp`, `tls` or `udp` route, and any of the three on the route itself. A route that needs such a field goes in `generators.kubernetes.manifests` as `kind: HTTPRoute` with its spec under `body`, as do the implementation policies below. Experimental fields also need the experimental channel CRDs in the cluster.

ingress-nginx redirects to HTTPS with 308 ([ssl-redirect][inx-ssl]). The `services` shorthand defaults to 301, which does not guarantee that the client keeps the request method; `redirect_status_code: 308` on the service or `status_code: 308` on a route rule behaves like ingress-nginx ([redirects][gw-redirect]). The redirect route does not depend on TLS on the Gateway, so `ssl-redirect` and `force-ssl-redirect` map to the same route, and `ssl-redirect: "false"` means no redirect route. ingress2gateway adds the 308 redirect only for hosts with TLS on the Ingress and does not convert `force-ssl-redirect`.

`ReplacePrefixMatch` with an empty `replacePrefixMatch` strips the matched prefix: `/foo/bar` with prefix `/foo` becomes `/bar` ([API spec][gw-prefix]). That covers the common `path: /something(/|$)(.*)` with `rewrite-target: /$2` ([rewrite example][inx-rewrite-example]). Other capture group references have no equivalent; ingress2gateway converts `rewrite-target` to `ReplaceFullPath` and flags them. Path rewrites are Extended support.

BackendTLSPolicy (standard since v1.4.0) requires `validation.hostname` and a CA from `caCertificateRefs` or `wellKnownCACertificates`, so it always verifies the backend certificate ([BackendTLSPolicy][gw-btls]). `backend-protocol: HTTPS` alone does not, because `proxy-ssl-verify` defaults to `off` ([backend certificate authentication][inx-proxy-ssl]); ingress2gateway emits a BackendTLSPolicy only when `proxy-ssl-verify` and `proxy-ssl-server-name` are `on` and `proxy-ssl-secret` and `proxy-ssl-name` name the CA Secret and the hostname ([backend_tls.go][i2g-btls]).

Weights are proportional, not percentages: `canary-weight: "10"` with the default `canary-weight-total` of 100 is weight 90 on the main backend and 10 on the canary ([traffic splitting][gw-split]). ingress2gateway converts `canary-weight`, `canary-by-header` and `canary-by-header-value`, and warns on `canary-by-cookie` and `canary-by-header-pattern`.

The CORS filter is standard since v1.5.0 with Extended support ([CORS][gw-cors]) and has none of the ingress-nginx defaults. ingress-nginx allows origin `*`, allows credentials and caches preflights for 1728000 seconds ([CORS][inx-cors]); the filter has no default origins, methods or headers, sends `Access-Control-Allow-Credentials` only with `allowCredentials: true` and defaults `maxAge` to 5 seconds. Set `allowOrigins`, `allowMethods`, `allowHeaders`, `exposeHeaders`, `allowCredentials` and `maxAge` explicitly.

`RegularExpression` path matches have Implementation-specific support, so the regex dialect and case sensitivity are the implementation's ([extension points][gw-ext]). ingress-nginx matches case-insensitively, on every path of the host once one of its Ingresses sets `use-regex` ([use-regex][inx-regex]); ingress2gateway writes `(?i)<path>.*` ([regex.go][i2g-regex]).

Body size, IP ranges, external auth, session affinity and snippets need an implementation extension: a policy that targets the Gateway or route, or an `ExtensionRef` filter in the route ([extension points][gw-ext]). Examples from Envoy Gateway 1.9 and NGINX Gateway Fabric:

- `proxy-body-size`: Envoy Gateway BackendTrafficPolicy `requestBuffer.limit` ([request buffering][eg-buffer]), which ingress2gateway's envoy-gateway emitter renders ([buffer.go][i2g-eg-buffer]). Above the limit it answers 413 like ingress-nginx, but it buffers the whole request, so streaming gRPC and WebSocket routes can hang.
- `whitelist-source-range`, `denylist-source-range`: Envoy Gateway SecurityPolicy `authorization` rules with `principal.clientCIDRs` ([IP allowlist][eg-ip]), also rendered by the envoy-gateway emitter ([iprange.go][i2g-eg-ip]).
- `auth-url`: Envoy Gateway SecurityPolicy `extAuth` ([external authorization][eg-extauth]). ingress2gateway does not convert it.
- `affinity: cookie`: Envoy Gateway implements the rule's experimental `sessionPersistence` ([session persistence][eg-session]); `session-cookie-name` becomes `sessionName`. ingress2gateway converts affinity only with its gce emitter ([gce.go][i2g-gce]).
- `server-snippet`, `configuration-snippet`: NGINX Gateway Fabric SnippetsFilter, NGINX syntax referenced through `extensionRef` ([snippets][ngf-snippets]), or Envoy Gateway EnvoyPatchPolicy, JSON patches to the generated Envoy configuration ([Envoy patch policy][eg-patch]). Both are disabled by default. ingress2gateway does not convert snippets.

[inx]: https://github.com/kubernetes/ingress-nginx/blob/controller-v1.15.1/docs/user-guide/nginx-configuration/annotations.md
[inx-ssl]: https://github.com/kubernetes/ingress-nginx/blob/controller-v1.15.1/docs/user-guide/nginx-configuration/annotations.md#server-side-https-enforcement-through-redirect
[inx-rewrite]: https://github.com/kubernetes/ingress-nginx/blob/controller-v1.15.1/docs/user-guide/nginx-configuration/annotations.md#rewrite
[inx-rewrite-example]: https://github.com/kubernetes/ingress-nginx/blob/controller-v1.15.1/docs/examples/rewrite/README.md
[inx-proto]: https://github.com/kubernetes/ingress-nginx/blob/controller-v1.15.1/docs/user-guide/nginx-configuration/annotations.md#backend-protocol
[inx-proxy-ssl]: https://github.com/kubernetes/ingress-nginx/blob/controller-v1.15.1/docs/user-guide/nginx-configuration/annotations.md#backend-certificate-authentication
[inx-canary]: https://github.com/kubernetes/ingress-nginx/blob/controller-v1.15.1/docs/user-guide/nginx-configuration/annotations.md#canary
[inx-cors]: https://github.com/kubernetes/ingress-nginx/blob/controller-v1.15.1/docs/user-guide/nginx-configuration/annotations.md#enable-cors
[inx-regex]: https://github.com/kubernetes/ingress-nginx/blob/controller-v1.15.1/docs/user-guide/nginx-configuration/annotations.md#use-regex
[inx-body]: https://github.com/kubernetes/ingress-nginx/blob/controller-v1.15.1/docs/user-guide/nginx-configuration/annotations.md#custom-max-body-size
[inx-ip]: https://github.com/kubernetes/ingress-nginx/blob/controller-v1.15.1/docs/user-guide/nginx-configuration/annotations.md#whitelist-source-range
[inx-auth]: https://github.com/kubernetes/ingress-nginx/blob/controller-v1.15.1/docs/user-guide/nginx-configuration/annotations.md#external-authentication
[inx-affinity]: https://github.com/kubernetes/ingress-nginx/blob/controller-v1.15.1/docs/user-guide/nginx-configuration/annotations.md#session-affinity
[inx-cookie]: https://github.com/kubernetes/ingress-nginx/blob/controller-v1.15.1/docs/user-guide/nginx-configuration/annotations.md#cookie-affinity
[inx-server-snippet]: https://github.com/kubernetes/ingress-nginx/blob/controller-v1.15.1/docs/user-guide/nginx-configuration/annotations.md#server-snippet
[inx-snippet]: https://github.com/kubernetes/ingress-nginx/blob/controller-v1.15.1/docs/user-guide/nginx-configuration/annotations.md#configuration-snippet
[gw-inx]: https://github.com/kubernetes-sigs/gateway-api/blob/v1.7.0/site/content/en/guides/getting-started/migrating-from-ingress-nginx.md
[gw-ext]: https://github.com/kubernetes-sigs/gateway-api/blob/v1.7.0/site/content/en/guides/getting-started/migrating-from-ingress.md#approach-to-extensibility
[gw-redirect]: https://github.com/kubernetes-sigs/gateway-api/blob/v1.7.0/site/content/en/guides/user-guides/http-redirect-rewrite.md
[gw-prefix]: https://github.com/kubernetes-sigs/gateway-api/blob/v1.7.0/apis/v1/httproute_types.go#L1212-L1224
[gw-status]: https://github.com/kubernetes-sigs/gateway-api/blob/v1.7.0/apis/v1/httproute_types.go#L1300-L1321
[gw-grpc]: https://github.com/kubernetes-sigs/gateway-api/blob/v1.7.0/site/content/en/guides/user-guides/grpc-routing.md
[gw-btls]: https://github.com/kubernetes-sigs/gateway-api/blob/v1.7.0/site/content/en/reference/api-types/policy/backendtlspolicy.md
[gw-split]: https://github.com/kubernetes-sigs/gateway-api/blob/v1.7.0/site/content/en/guides/user-guides/traffic-splitting.md
[gw-routing]: https://github.com/kubernetes-sigs/gateway-api/blob/v1.7.0/site/content/en/guides/user-guides/http-routing.md
[gw-cors]: https://github.com/kubernetes-sigs/gateway-api/blob/v1.7.0/site/content/en/guides/user-guides/http-cors.md
[gep-1494]: https://github.com/kubernetes-sigs/gateway-api/blob/v1.7.0/geps/gep-1494/index.md
[gep-1619]: https://github.com/kubernetes-sigs/gateway-api/blob/v1.7.0/geps/gep-1619/index.md
[i2g]: https://github.com/kubernetes-sigs/ingress2gateway/blob/v1.2.0/pkg/i2gw/providers/ingressnginx/README.md
[i2g-btls]: https://github.com/kubernetes-sigs/ingress2gateway/blob/v1.2.0/pkg/i2gw/providers/ingressnginx/backend_tls.go
[i2g-regex]: https://github.com/kubernetes-sigs/ingress2gateway/blob/v1.2.0/pkg/i2gw/providers/ingressnginx/regex.go
[i2g-eg-buffer]: https://github.com/kubernetes-sigs/ingress2gateway/blob/v1.2.0/pkg/i2gw/emitters/envoygateway/buffer.go
[i2g-eg-ip]: https://github.com/kubernetes-sigs/ingress2gateway/blob/v1.2.0/pkg/i2gw/emitters/envoygateway/iprange.go
[i2g-gce]: https://github.com/kubernetes-sigs/ingress2gateway/blob/v1.2.0/pkg/i2gw/emitters/gce/gce.go
[eg-buffer]: https://gateway.envoyproxy.io/v1.9/tasks/traffic/request-buffering/
[eg-ip]: https://gateway.envoyproxy.io/v1.9/tasks/security/restrict-ip-access/
[eg-extauth]: https://gateway.envoyproxy.io/v1.9/tasks/security/ext-auth/
[eg-session]: https://gateway.envoyproxy.io/v1.9/tasks/traffic/session-persistence/
[eg-patch]: https://gateway.envoyproxy.io/v1.9/tasks/extensibility/envoy-patch-policy/
[ngf-snippets]: https://docs.nginx.com/nginx-gateway-fabric/traffic-management/snippets/
