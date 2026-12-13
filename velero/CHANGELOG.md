# Changelog

## 1.0.4

Built for Velero 1.19.0. The schemas and CRDs gain `backupType` (`Full` or `Incremental`), `metadata.annotations` and `uploaderConfig.parallelBlocksUpload` on Backup and on the Schedule `template`, and `allowExistingVolumeMismatch`, `csiSnapshotTimeout`, `existingVolumeDataPolicy`, `skipDefaultResourceModifier` and `uploaderConfig.deleteExtraFiles` on Restore. The `spec` passthrough sets them. The CRDs also gain the short names `bak`, `sched` and `rst` and printer columns, which the generator does not set. Rendered output of existing inventories is unchanged. Velero 1.19.0 ignores `spec.config.credentialsFile` of a BackupStorageLocation and a VolumeSnapshotLocation and reads `spec.credential` instead. The generator sets only `credential`, but `config` passes through as written. The release also removes the Restic path of fs-backup, which the generator does not render. The README links to the Velero source and docs move to v1.19.0 and v1.19. The cited lines of `config.go` are unchanged but now sit at lines 243 and 238 to 260, those of `backup_storage_location_controller.go` are at the same lines, and the cited docs statements hold.

## 1.0.3

Republished so the artefact carries the repository's LICENSE, which the kadet-hub registry adds to every artefact it builds since kadet-hub/registry#418. The artefacts of 1.0.2 and earlier have no LICENSE although they declare Apache-2.0. Rendered output is unchanged.

## 1.0.2

Ships the CRDs of the custom resources it renders under `schemas/<group>/crds/`, so the kadet-hub gate dry-runs them on a kube-apiserver (QA-11). Rendered output is unchanged.

## 1.0.1

Fails the compile when metadata.name is not a valid label value (over 63 characters), instead of rendering output the API server rejects.

## 1.0.0

First release on kadet-hub, migrated from kapitan-generators.

Ships the Velero 1.18.4 CRD schemas under `schemas/`; the kadet-hub gate validates the compiled output against them (QA-7). Fixtures set `parameters.kapitan.vars.target`.

New defaults, overridable from the inventory and documented with sources in the README:

- A BackupStorageLocation that is the only entry in `backup_storage_locations` gets `default: true`, since Velero's fallback to a location named `default` is deprecated.
- A Schedule without `template` gets `template: {}` (all namespaces). Previously the CRD rejected the output.
