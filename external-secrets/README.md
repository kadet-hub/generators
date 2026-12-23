# External Secrets Generator

Published on [kadet-hub](https://kadet-hub.org/generators/external-secrets/): pin a released version by digest from its catalog page.

Kapitan kadet generator for [External Secrets Operator](https://external-secrets.io/) resources. Built for External Secrets Operator 2.15.0.

- **SecretStore**: namespaced provider configuration
- **ClusterSecretStore**: cluster-scoped provider configuration
- **ExternalSecret**: syncs provider values into a Kubernetes Secret
- **ClusterExternalSecret**: one ExternalSecret spec fanned out across namespaces
- **PushSecret**: writes a Kubernetes Secret or a generated value to a provider
- **Password**: generates random passwords for an ExternalSecret or a PushSecret

Only ESO custom resources are rendered. ServiceAccounts, Roles and RoleBindings (for example the reader ServiceAccount a SecretStore authenticates with) belong in the `kubernetes` generator.

## Usage

### Kapitan Configuration

```yaml
parameters:
  kapitan:
    dependencies:
      - type: oci
        source: ghcr.io/kadet-hub/external-secrets@sha256:<digest>
        output_path: lib/external-secrets
    compile:
      - output_path: manifests/external-secrets/
        input_type: kadet
        output_type: yml
        input_paths:
          - lib/external-secrets
```

### Inventory Contract

All keys live under `parameters.generators.external_secrets`. An unknown key logs a warning, and one that looks like a misspelled `deny_cluster_scoped` or `namespace_key_prefix` fails the compile.

| Key | Scope | Description |
|---|---|---|
| `namespace` | generator | Default namespace for namespaced kinds. Falls back to `parameters.namespace`, then `default`. |
| `deny_cluster_scoped` | generator | `true` fails the compile on any ClusterSecretStore, ClusterExternalSecret, `secretStoreRef`, `secretStoreRefs` item or `sourceRef.storeRef` of kind ClusterSecretStore, and any `sourceRef.generatorRef` or PushSecret `selector.generatorRef` of kind ClusterGenerator. |
| `namespace_key_prefix` | generator | Every `data[].remoteRef.key` and `dataFrom[].extract.key` of an ExternalSecret, and every `data[].match.remoteRef.remoteKey` and `dataTo[].remoteKey` of a PushSecret, must start with `<prefix>/<namespace>/` and must not contain a `..` segment. `dataFrom[].find`, `dataTo` without `remoteKey` and ClusterExternalSecret fail the compile because their keys cannot be checked per namespace. |
| `secretstores.<name>` | resource | SecretStore. `spec` is required and passed through. |
| `clustersecretstores.<name>` | resource | ClusterSecretStore. `spec` is required and passed through. |
| `externalsecrets.<name>` | resource | ExternalSecret. `spec` is passed through; shorthands below. |
| `clusterexternalsecrets.<name>` | resource | ClusterExternalSecret. Shorthands apply to `spec.externalSecretSpec`. |
| `pushsecrets.<name>` | resource | PushSecret. `spec` is passed through; shorthands below. |
| `passwords.<name>` | resource | Password generator. `spec` is required and passed through. |

Every resource entry accepts `name` (overrides the map key), `labels`, `annotations`, and, for namespaced kinds, `namespace`.

ExternalSecret, ClusterExternalSecret and PushSecret shorthands. In a PushSecret the store becomes the only item of `secretStoreRefs`:

| Key | Result |
|---|---|
| `store: <name>` | `secretStoreRef: {kind: SecretStore, name: <name>}` |
| `cluster_store: <name>` | `secretStoreRef: {kind: ClusterSecretStore, name: <name>}` |
| `refresh_interval: <duration>` | `refreshInterval: <duration>` |
| `allow_default_refresh: true` | Allows omitting a refresh interval; ESO's default applies. |

A refresh interval is required: set `refresh_interval`, `refreshInterval` in `spec`, or `allow_default_refresh: true` on the entry. `store` and `cluster_store` are mutually exclusive. Shorthands override the same field in `spec` and log a warning.

Provider blocks (`vault`, `conjur`, or any other ESO provider) pass through as dicts. OpenBao uses the `vault` provider.

### Generated passwords

This generates a password once, stores it in the provider and reads it back
into the Secret `db`:

```yaml
parameters:
  generators:
    external_secrets:
      passwords:
        hex:
          spec:
            length: 32
            symbols: 0
            noUpper: false
            allowRepeat: true
            encoding: hex
      pushsecrets:
        db:
          store: vault-backend
          refresh_interval: 1h
          spec:
            updatePolicy: IfNotExists
            selector:
              generatorRef:
                apiVersion: generators.external-secrets.io/v1alpha1
                kind: Password
                name: hex
            data:
              - match:
                  secretKey: password
                  remoteRef:
                    remoteKey: thanos/db
                    property: password
      externalsecrets:
        db:
          store: vault-backend
          refresh_interval: 1h
          spec:
            data:
              - secretKey: password
                remoteRef:
                  key: thanos/db
                  property: password
```

- `encoding: hex` encodes the generated characters, so `length: 32` gives 64
  characters of `0-9a-f`. The operator's default is `raw` with symbols in a
  quarter of the password.
- Without `updatePolicy: IfNotExists` the operator replaces the stored
  password with a new one at every refresh.
- An ExternalSecret can also read the generator directly, with
  `dataFrom: [{sourceRef: {generatorRef: {...}}}]` and no store. Its Secret
  then gets a new password at every refresh, and when it is deleted.

### Example

```yaml
parameters:
  generators:
    external_secrets:
      deny_cluster_scoped: true
      namespace_key_prefix: platform/dev
      secretstores:
        vault-backend:
          namespace: thanos
          spec:
            provider:
              vault:
                server: https://vault.example.internal
                path: secret
                version: v2
                caProvider:
                  type: ConfigMap
                  name: platform-ca
                  key: ca-bundle.crt
                auth:
                  jwt:
                    path: jwt
                    role: thanos
                    kubernetesServiceAccountToken:
                      serviceAccountRef:
                        name: external-secrets-reader
                        audiences: [vault]
        conjur-backend:
          namespace: loki
          spec:
            provider:
              conjur:
                url: https://conjur.example.internal
                auth:
                  jwt:
                    account: platform
                    serviceID: k8s-cluster-a
                    serviceAccountRef:
                      name: external-secrets-reader
      externalsecrets:
        thanos-objstore-config:
          namespace: thanos
          store: vault-backend
          refresh_interval: 1h
          spec:
            target:
              creationPolicy: Owner
              template:
                data:
                  objstore.yml: |
                    type: S3
                    config:
                      access_key: "{{ .access_key }}"
                      secret_key: "{{ .secret_key }}"
            data:
              - secretKey: access_key
                remoteRef:
                  key: platform/dev/thanos/s3
                  property: access_key
              - secretKey: secret_key
                remoteRef:
                  key: platform/dev/thanos/s3
                  property: secret_key
```

Output files:

| Kind | Output key |
|---|---|
| SecretStore | `<namespace>/<name>-ss` |
| ClusterSecretStore | `<name>-css` |
| ExternalSecret | `<namespace>/<name>-es` |
| ClusterExternalSecret | `<name>-ces` |
| PushSecret | `<namespace>/<name>-ps` |
| Password | `<namespace>/<name>-pw` |

Validation failures raise `ValueError: external-secrets <Kind> '<name>': <reason>` and stop the compile. For two entries that render the same output file the error is `ValueError: external-secrets: two entries render '<output key>'`.
