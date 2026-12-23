# Changelog

## 1.1.0

Two entries of one section that render the same output file, such as two with the same `name` in one namespace, now fail the compile. Before, the later one replaced the earlier without a message. Output of inventories without such entries is unchanged.

## 1.0.5

Built for Rook 1.21.3. The schemas and CRDs gain CephCluster `storage.osdUpdateFailureDomain`, which limits parallel OSD updates to OSDs in one CRUSH bucket of that type. The `spec` passthrough and the flat key `storage` set it. CephObjectStore `sharedPools.poolPlacements[].storageClasses` accepts 32 entries instead of 10. The probe override fields of CephCluster, CephFilesystem, CephNFS and CephObjectStore now state that Rook takes only the timing and thresholds and ignores an `exec`, `httpGet`, `tcpSocket` or `grpc` handler. The generator sets no probe. The remaining schema changes are descriptions. Rendered output of existing inventories is unchanged. The upstream files the README cites are unchanged at v1.21.3, `spec.go` included at the same lines, and their links move to that tag. The compile error for a missing Ceph image now names Rook v1.21.3. The example Ceph image is still `quay.io/ceph/ceph:v20.2.4`. The release notes of 1.21.3 remove or reject no kind or version.

## 1.0.4

Built for Rook 1.21.2. Its `deploy/examples/crds.yaml` is the same file as at 1.21.1, so the shipped schemas and CRDs and the rendered output are unchanged. The upstream files the README cites are unchanged at v1.21.2 apart from `spec.go`, where the cited code is the same but now at lines 198 to 204. Their links move to that tag. The example Ceph image is still `quay.io/ceph/ceph:v20.2.4`.

## 1.0.3

Built for Rook 1.21.1. The schemas and CRDs gain CephCluster `monitoring.scrapeTimeoutSeconds`, CephObjectStore `gateway.service.trafficDistribution` and CephObjectStoreUser `secretTemplate`. The `spec` passthrough and the flat keys `monitoring` and `gateway` set them. CephBlockPool, CephFilesystem, CephNFS and CephObjectStore gain a bounded `status.message`, which the generator does not set. Rendered output of existing inventories is unchanged. The upstream files the README cites are unchanged at v1.21.1, and their links move to that tag. The example Ceph image is still `quay.io/ceph/ceph:v20.2.4`.

## 1.0.2

Ships the CRDs of the custom resources it renders under `schemas/<group>/crds/`, so the kadet-hub gate dry-runs them on a kube-apiserver (QA-11). Rendered output is unchanged.

## 1.0.1

Fails the compile when metadata.name is not a valid label value (over 63 characters), instead of rendering output the API server rejects.

## 1.0.0

First release on kadet-hub, migrated from kapitan-generators.

- Targets Rook 1.21.0 and ships its CRD schemas (`deploy/examples/crds.yaml`) under `schemas/` for QA-7, replacing the CRDs-catalog schemas of the previous repository.
- CephCluster defaults `dataDirHostPath` to `/var/lib/rook`, the value of Rook's example cluster, and fails the compile without `cephVersion.image` unless `external.enable` is set.
- CephFilesystem defaults `metadataServer` to one active MDS with an active standby, CephNFS `server.active` to 1 and CephRBDMirror `count` to 1; the CRD requires these fields.
- A `rados` flat key on CephNFS is ignored with a warning; Rook deprecated the field and overwrites it.
