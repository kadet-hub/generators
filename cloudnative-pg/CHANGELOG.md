# Changelog

## 1.1.3

Built for CloudNativePG 1.30.2 and the Barman Cloud Plugin 0.16.0.

- Cluster: the in-tree `barmanObjectStore` under `backup` and `externalClusters` accepts `s3Credentials.sseCustomerKey`, `s3AddressingStyle` and `zstd` as `data.compression`. `s3AddressingStyle` requires `s3Credentials`.
- Backup: `status.s3Credentials` accepts `sseCustomerKey`.
- Pooler: `evictionResponders` allows at most 10 items, each with a `name` of at least 1 character and a `priority` from 0 to 100000.
- ObjectStore: `configuration` accepts `s3Credentials.sseCustomerKey`, `s3AddressingStyle` and `zstd` as `data.compression`. `sseCustomerKey` cannot be combined with `data.encryption` or `wal.encryption`, and `s3AddressingStyle` requires `s3Credentials`.
- The Database and ScheduledBackup schemas are unchanged.
- The README and the compile warning for the in-tree `barmanObjectStore` named CloudNativePG 1.31.0 as the release that removes it. The upstream backup documentation at v1.30.2 says it is removed starting from 1.32.0, and both now say so.
- The operator's default PostgreSQL image is 18.7-system-trixie at 1.30.2 (18.6 at 1.30.1). The README states it, and its example and the fixture use it.
- The links to upstream files move to v1.30.2 and v0.16.0. The cited files are identical at the new tags, except `parameters.md` (a new `sidecarImage` entry, the `serverName` text is unchanged), `monitoring.md` (a sample output and a curl image tag) and `backup.md` (the removal notice above, the cited deprecation, cron and owner reference text is unchanged).

Rendered output is unchanged except for the text of that warning.

## 1.1.2

Republished so the artefact carries the repository's LICENSE, which the kadet-hub registry adds to every artefact it builds since kadet-hub/registry#418. The artefacts of 1.1.1 and earlier have no LICENSE although they declare Apache-2.0. Rendered output is unchanged.

## 1.1.1

`__version__` now reports the release version, which still read 1.0.1. Rendered output is unchanged.

## 1.1.0

`name` on any entry names its resource and its output file, which before always took the entry's key. A recipe that may write only keys of its own name can then keep a resource name, such as the Cluster `app-db` whose claims and Secrets carry its name. Two entries of a section with the same name in one namespace now fail the compile; before, the later one replaced the earlier output file. Output is unchanged for inventories without `name` and without such a collision.

## 1.0.1

Ships the CRDs of the custom resources it renders under `schemas/<group>/crds/`, so the kadet-hub gate dry-runs them on a kube-apiserver (QA-11). Rendered output is unchanged.

## 1.0.0

First release on kadet-hub. Targets CloudNativePG 1.30.1 and the Barman Cloud Plugin 0.15.1 and ships their CRD schemas under `schemas/` for QA-7. PodMonitors come from the prometheus-operator generator; the README has the inventory snippet.
