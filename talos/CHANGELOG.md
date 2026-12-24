# Changelog

## 1.6.1

- `machine.install` with both `disk` and `diskSelector` now renders the selector of `UnattendedInstallConfig` from `diskSelector`, which Talos prefers. Before, it rendered `disk`, so a node that chose its disk by serial number over a `disk` in `base` was installed on the `base` disk. The rendered output changes for every node that sets both keys.
- A key a node sets to null keeps the map `base` has for it. Before, `cluster:` or `network:` with every line below it commented out removed the whole `base` section from that node. The rendered output changes for nodes with such a key. An empty `machine:` in both `base` and the node no longer stops the compile with an AttributeError.
- The compile fails when `machine.type` differs from the node's `type`. Before, `machine.type: controlplane` on a node without `type` rendered a worker.
- A base64-encoded certificate or key is decoded for the documents also when it is wrapped or ends with a newline. Before, it passed through still encoded.

Output is unchanged for inventories without these cases.

## 1.6.0

Built for Talos 1.14.9.

- The default installer image moves from Talos 1.14.5 to `factory.talos.dev/metal-installer/376567988ad370138ad8b2698212367b8edcb69b5fd68c80be1f2ec7d603b4ba:v1.14.9`, the one `talosctl gen config` 1.14.9 writes, pinned by digest. The rendered output changes for every node that does not set `install.image`.
- The default component images move from Kubernetes 1.37.3 to 1.37.4, the newest patch of the Kubernetes version Talos 1.14.9 defaults to, each by digest. Inventories that set a component image render these images as before.
- The Talos schemas are unchanged. Upstream's `config.schema.json` is the same file at v1.14.5 and v1.14.9.
- Since Talos 1.14.8, the installer refuses a disk that is in use, for example one with a mounted partition or in an active RAID array.
- Since Talos 1.14.9, the kubelet starts only once `STATE`, `EPHEMERAL` and every volume encrypted with a TPM key are ready, also on nodes without a TPM. Such a volume whose disk selector matches no disk keeps the node from starting pods ([release notes](https://github.com/siderolabs/talos/releases/tag/v1.14.9)).

## 1.5.1

Ships the Kubernetes 1.37.3 Secret schema instead of 1.37.2. kubernetes-json-schema has the same file for both releases, so validation is unchanged.

The default component images move from Kubernetes 1.37.2 to 1.37.3, the newest patch of the Kubernetes version Talos 1.14.5 defaults to, each by digest. Inventories that set a component image render as before. Inventories that set none render the 1.37.3 images.

## 1.5.0

- `cluster.serviceAccount.accepted` with `issuers` and `audiences` becomes `accepted` of `KubeServiceAccountConfig`, so tokens of an earlier control plane endpoint stay valid after the endpoint moves. The compile fails when the key is set without `serviceAccount.key` or `controlPlane.endpoint`. Output is unchanged for inventories without the key.

## 1.4.0

- `documents` in `base` and `nodes.<name>` takes Talos multi-documents the generator does not translate, such as `FilesystemTrimConfig`, `SecurityProfileConfig` and `UserVolumeConfig`. They are appended unchanged after the node's generated documents, in list order, on workers as well, and the userdata Secret carries them. A node's list replaces the `base` list. The compile fails when an entry lacks `apiVersion` or `kind`, or repeats the `kind` and `name` of a document the generator writes for that node. Output is unchanged for inventories without `documents`.

## 1.3.1

Ships the Kubernetes 1.37.2 Secret schema instead of 1.37.1. kubernetes-json-schema has the same file for both releases, so validation and rendered output are unchanged.

## 1.3.0

Built for Talos 1.14.5.

- The default images are pinned by digest. The five Kubernetes component images move from 1.37.1 to 1.37.2, the newest patch of the Kubernetes version Talos 1.14.5 defaults to, for its vulnerability fixes. The installer moves to `factory.talos.dev/metal-installer/376567988ad370138ad8b2698212367b8edcb69b5fd68c80be1f2ec7d603b4ba:v1.14.5`, which drops a high Go stdlib advisory of v1.14.3. Images the generator derives from a tag the inventory sets (1.2.0) carry no digest.
- Ships the Talos 1.14.5 schemas. Against 1.14.3 only the description of `KernelModuleConfig` changed.
- A component image set without a tag, such as `registry.k8s.io/kube-apiserver@sha256:...`, fails the compile. Since 1.2.0 it rendered the other component images with an empty tag (`ghcr.io/siderolabs/kubelet:`).

## 1.2.0

- One Kubernetes version for all component images of a node. Once the inventory sets the image of kubelet, kube-apiserver, kube-controller-manager, kube-scheduler or kube-proxy, every component image that is not set takes its tag, including components without a block, which now get one. Before, a missing image came from the generator's default (Kubernetes 1.37.1) and a missing block from Talos' runtime default, so a config pinned to 1.36.4 could carry kube-proxy 1.37.1. Set images with different tags fail the compile, naming the node and the components. Nodes that set no component image render as before.

## 1.1.0

Built for Talos 1.14.3.

- The default installer image moves to `factory.talos.dev/metal-installer/376567988ad370138ad8b2698212367b8edcb69b5fd68c80be1f2ec7d603b4ba:v1.14.3`, the one `talosctl gen config` 1.14.3 writes. The default Kubernetes images stay at 1.37.1, the default of Talos 1.14.3.
- `machine.time.servers` that are all PTP devices (`/dev/...`) become `TimeSyncConfig` `ptp.devices` instead of `ntp.servers`, which Talos 1.14.3 rejects for them. `machine.time` with both NTP servers and PTP devices stays in the `v1alpha1` document with a warning, because `TimeSyncConfig` takes either `ntp` or `ptp`.
- Ships the Talos 1.14.3 schemas and the Kubernetes 1.37.1 Secret schema. Upstream `config.schema.json` and the Secret schema are unchanged against Talos 1.14.2 and Kubernetes 1.35.0, so validation is unchanged.

## 1.0.0

First release on kadet-hub, migrated from kapitan-generators.

- Built for Talos 1.14.2. Node outputs are multi-document configs: the `v1alpha1` document keeps only the fields Talos 1.14 has not deprecated, and the deprecated ones are written as their replacement kinds (`HostnameConfig`, `LinkConfig`, `UnattendedInstallConfig`, `KubeletConfig`, `KubeAPIServerConfig` and others; see the README for the mapping). The inventory keys stay the same. Blocks without a multi-document equivalent (install kernel arguments and extensions, kubelet `extraMounts`, control plane `extraVolumes`, `machine.disks`, interface `deviceSelector`, files outside `/etc/cri/conf.d/*.part`, `cluster.discovery` with the Kubernetes registry, API server authentication and authorization flags) stay in the `v1alpha1` document with a warning.
- Changed meaning: certificate and key values for the API server, aggregator and service account CAs and registry TLS are decoded from base64 to PEM; Kapitan refs for them must hold PEM. Interfaces in link documents stop Talos from running DHCP on unconfigured links. `persist` is ignored.
- The default installer image moves from `ghcr.io/siderolabs/installer:v1.13.0` to `factory.talos.dev/metal-installer/376567988ad370138ad8b2698212367b8edcb69b5fd68c80be1f2ec7d603b4ba:v1.14.2`, the one `talosctl gen config` 1.14.2 writes; `ghcr.io/siderolabs/installer` is no longer published from Talos 1.14.
- A `hostname` or `ip` shorthand that overrides a nested value logs `Flat key '<key>' overrides spec passthrough '<path>' for resource '<node>'`.
- Ships the Talos 1.14.2 schema split per multi-document kind (MPL-2.0, notice in `schemas/core/NOTICE`) and the Kubernetes 1.35.0 Secret schema; the kadet-hub gate validates the Talos documents and the userdata Secret against them (QA-7). The `v1alpha1` base document has no `apiVersion`/`kind` and is not schema-checked.
- `/etc/cri/conf.d/<name>.part` files become `CRICustomizationConfig` documents named `<name>`.
