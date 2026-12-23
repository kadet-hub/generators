# Changelog

## 1.4.4

Built for CDI 1.67.0. The CRD schemas of the cdi.kubevirt.io group are regenerated from v1.67.0's `crds_generated.go`. Only the DataVolume changes: `spec.source.registry` gains the optional `layer.matchAnnotations`, which selects one layer of an OCI artifact as the disk image. `source` passes through, so inventories can set it. CDI rejects `layer` without annotations and together with `pullMethod: node`. The DataSource and ObjectTransfer schemas are the same files as before.

Rendered output is unchanged.

## 1.4.3

Renders the csi-snapshotter sidecar and the snapshot-controller at external-snapshotter v8.7.1 by digest instead of v8.7.0, and ships the Kubernetes 1.37.3 schemas of the built-in kinds the CSI driver uses instead of 1.37.2. The `snapshot.storage.k8s.io` CRDs and the Kubernetes schemas are the same files as before. v8.7.1 changes only dependencies and release tooling, so the RBAC, the snapshot-controller manifests and the flags the generator passes are unchanged, and the README links to them move to the v8.7.1 tag. Rendered output changes in the two image references. Inventories without `csi` render the same output.

## 1.4.2

Built for KubeVirt 1.10.0. The CRD schemas of the kubevirt.io, pool.kubevirt.io, clone.kubevirt.io and snapshot.kubevirt.io groups are regenerated from v1.10.0's `validations_generated.go`; seven of the nine kinds change. New optional spec fields: the KubeVirt CR gains `spec.synchronizationPlacement`, `spec.configuration.emulationPolicy`, `spec.configuration.multiIOThreadAutoPolicy`, `spec.configuration.tlsConfiguration.groups` and the `crossClusterNetwork` and `decentralizedLiveMigrationDatapath` migration settings; the VirtualMachine, VirtualMachineInstance, VirtualMachineInstanceReplicaSet and VirtualMachinePool specs gain `emulationPolicy` and `virtualMachineState`; the VirtualMachineSnapshot gains `snapshotMode` and `overlayScratchSize`. The clone and restore schemas are byte for byte the same at v1.10.0. The fixtures use the `cirros-container-disk-demo:v1.10.0` image. The only removed fields are three entries of `status.changedBlockTracking.backupStatus.volumes` that the generator never renders, and every added field is optional or sits in a new optional subtree.

KubeVirt 1.10.0 rejects a LUN with `reservation: true` on any bus but SCSI. A LUN with `reservation: true` and no `bus` in the template of a VirtualMachinePool therefore renders `bus: scsi` instead of `virtio`. Output of other inventories is unchanged.

## 1.4.1

Ships the Kubernetes 1.37.2 schemas of the built-in kinds the CSI driver uses instead of 1.37.1. kubernetes-json-schema has the same files for both releases, so validation and rendered output are unchanged.

## 1.4.0

Renders the CSI sidecars at current kubernetes-csi releases instead of the tags upstream pins at csi-driver e13603a, for their vulnerability fixes: csi-provisioner v6.4.0, csi-attacher v4.13.0, csi-resizer v2.3.0, livenessprobe v2.20.0 and csi-node-driver-registrar v2.18.0, each by digest. Their RBAC and the flags the generator passes are unchanged. csi-snapshotter and snapshot-controller stay at v8.7.0, the latest release.

## 1.3.2

`__version__` now reports the release version, which still read 1.1.1. Rendered output is unchanged.

## 1.3.1

The KubeVirt CR renders `spec: {}` when the inventory sets no `spec` or `spec: null`. Before, it rendered without `spec`, which the CRD requires, so the API server rejected it with `spec: Required value`. Targets that set `spec` render the same output.

## 1.3.0

`csi.image` is optional and defaults to `ghcr.io/kadet-hub/mirror/kubevirt-csi-driver:3a1a099330045754011803e3d53cd8276ff21723@sha256:44c98353e6137455d6a393ad13e04f60e10ee49fdcd00cf078f7f7084714f409`, kadet-hub's unmodified copy of the quay.io `latest` build of 3a1a099. Targets that set `image` render the same output. The README's Driver image section links the image's upstream sources.

## 1.2.0

Adds `csi.snapshot_controller` for the tenant role. `true` renders the snapshot-controller of external-snapshotter v8.7.0 with its RBAC and the VolumeSnapshotClass, VolumeSnapshotContent and VolumeSnapshot CRDs, so a tenant VolumeSnapshotClass works without a separate install. The controller runs in the CSI namespace with a restricted security context. The README's CSI defaults list where it differs from upstream's manifest. On the infra role the key fails the compile. Output without the key stays the same.

The `snapshot.storage.k8s.io` schema group now names external-snapshotter 8.7.0 (`client/config/crd`) as its source instead of the KubeVirt CSI driver's copy, and adds the VolumeSnapshotContent and VolumeSnapshot CRDs. All three files are upstream's byte for byte, and the output renders them from there.

## 1.1.2

Built for the KubeVirt CSI driver at main@e13603a. Upstream now deploys what `csi` already rendered. Since kubevirt/csi-driver#392 its controller runs with the restricted security context, with UID and GID 1001 from the `plain-kubernetes` component, and the node plugin's `csi-driver` container as UID 0. Since kubevirt/csi-driver#396 it pins csi-snapshotter v8.7.0. The rendered output stays the same, and the README's CSI defaults keep only the remaining differences. The VolumeSnapshotClass CRD and schema move to e13603a, whose file is external-snapshotter's v8.7.0 CRD and differs from the shipped one only in descriptions.

The driver image is still the `latest` build of 3a1a099. Upstream removed its image workflow (kubevirt/csi-driver#393), so the controller fix of kubevirt/csi-driver#397 is in no published image.

## 1.1.1

Built for KubeVirt 1.9.1. Its CRD validations are unchanged from 1.9.0, so the shipped schemas and the rendered output stay the same. The fixtures use the `cirros-container-disk-demo:v1.9.1` image, the same digest as `v1.9.0`.

## 1.1.0

Adds `csi`, the KubeVirt CSI driver in its split deployment at upstream commit 3a1a099: `role: infra` renders the controller with its RBAC into the namespace of a tenant cluster's VMs, optionally restricted to `allowed_storage_classes` with `snapshot_classes`; `role: tenant` renders the node plugin, CSIDriver, StorageClasses, VolumeSnapshotClasses, and the ServiceAccount, RBAC and token Secret for the controller's tenant kubeconfig. `csi.image` is required, because upstream publishes only a moving `latest` tag; the README names the digest to mirror. The sidecars are pinned by tag and digest, csi-snapshotter at v8.7.0 instead of upstream's v4.2.1, which cannot create snapshots with the external-snapshotter v8 CRDs. The README's CSI defaults list where the output differs from upstream's manifests and why.

Ships the VolumeSnapshotClass CRD and schema of the CSI driver and the Kubernetes 1.37.1 schemas of the built-in kinds it renders.

## 1.0.1

Fails the compile when metadata.name is not a valid label value (over 63 characters), instead of rendering output the API server rejects.

## 1.0.0

First release on kadet-hub, migrated from kapitan-generators.

Ships the CRD schemas of KubeVirt 1.9.0 and CDI 1.66.1 under `schemas/`; the kadet-hub gate validates the compiled output against them (QA-7).

Changes against the last kapitan-generators release:

- Precedence is generator defaults < `spec` < flat keys for every kind. `spec` without `spec_strategy` is now merged over the defaults instead of replacing the generated spec, and flat keys override `spec` with a warning. `spec_strategy: replace` only drops the generator defaults.
- Breaking: no default `runStrategy: Always` for VirtualMachines and pool templates any more; the compile fails unless `run_strategy`, `spec.runStrategy` or the deprecated `running` is set. To keep the old behaviour add `run_strategy: Always` to each entry.
- Breaking: no default machine type `q35` any more; KubeVirt takes it from its cluster configuration. To restore it add `machine_type: q35` to each entry.
- ObjectTransfer is emitted without `metadata.namespace` and under `<name>-ot`, as the kind is cluster-scoped; `namespace` still defaults the source namespace.
- VirtualMachinePool, VirtualMachineClone, VirtualMachineSnapshot and VirtualMachineRestore are emitted as `v1beta1`, the storage version in KubeVirt 1.9.0 (`v1alpha1` is still served); this needs KubeVirt 1.7.0 or later.
- The KubeVirt CR gets `metadata.namespace: kubevirt` unless `namespace` is set; it was emitted without a namespace although the CRD is namespaced.
- The pool anti-affinity default matches `app.kubernetes.io/instance`; the former `kubevirt.io/vmPoolName` label is not set by KubeVirt 1.9.0.
- Pool CPU and memory defaults are skipped when an `instancetype` is set, and an explicit pool `machine`/`machine_type` is kept.
- CD-ROM disks no longer get the virtio bus, which KubeVirt rejects for them.
- DataSource `source.pvc.namespace` defaults to the DataSource namespace, as the CRD requires it.
