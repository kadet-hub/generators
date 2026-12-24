# Specs

One spec per area in `docs/specs/<area>.md`, in the format of the registry's
[specs](https://github.com/kadet-hub/registry/tree/main/docs/specs): header
with status, governed code and verified commit, then problem and decisions,
subject sections with requirements, open questions and the implementation
inventory last. Requirements carry an area prefix, are never renumbered and
name their check (`Test:`) and origin (`Since:`). A change to code,
configuration or CI starts by editing the spec it touches, in the same pull
request, as its first commit.

| Spec | Area |
|---|---|
| [check.md](check.md) | Gate check (`CHK-`) |
| [images.md](images.md) | Default images (`IMG-`) |
| [published.md](published.md) | Published versions (`PUB-`) |
| [upstream.md](upstream.md) | Upstream schema updates (`UPD-`) |
| [third-party.md](third-party.md) | Third-party licences and notices (`TP-`) |
| [mutate.md](mutate.md) | mutate generator (`MUT-`) |
| [ocm.md](ocm.md) | ocm generator (`OCM-`) |
| [kubevirt.md](kubevirt.md) | kubevirt generator (`KV-`) |
| [kubernetes.md](kubernetes.md) | kubernetes generator (`K8S-`) |
| [cloudnative-pg.md](cloudnative-pg.md) | cloudnative-pg generator (`CNPG-`) |
| [rabbitmq.md](rabbitmq.md) | rabbitmq generator (`RMQ-`) |
| [strimzi.md](strimzi.md) | strimzi generator (`STZ-`) |
| [talos.md](talos.md) | talos generator (`TAL-`) |
| [keycloak.md](keycloak.md) | keycloak generator (`KC-`) |
| [grafana.md](grafana.md) | grafana generator (`GRF-`) |
| [tetragon.md](tetragon.md) | tetragon generator (`TET-`) |
| [flux.md](flux.md) | flux generator (`FLX-`) |
| [certmanager.md](certmanager.md) | certmanager generator (`CM-`) |
| [argocd.md](argocd.md) | argocd generator (`ACD-`) |
| [docker.md](docker.md) | docker generator (`DKR-`) |
| [external-secrets.md](external-secrets.md) | external-secrets generator (`ESO-`) |
| [kyverno.md](kyverno.md) | kyverno generator (`KYV-`) |
| [cilium.md](cilium.md) | cilium generator (`CIL-`) |
| [linkerd.md](linkerd.md) | linkerd generator (`LNK-`) |
| [calico.md](calico.md) | calico generator (`CAL-`) |
| [rook-ceph.md](rook-ceph.md) | rook-ceph generator (`RK-`) |
| [terraform.md](terraform.md) | Terraform generators (`TF-`) |
