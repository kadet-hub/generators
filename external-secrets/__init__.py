"""External Secrets Operator resource generators for Kapitan.

Renders SecretStore, ClusterSecretStore, ExternalSecret,
ClusterExternalSecret, PushSecret and the Password generator. Provider blocks
pass through unchanged; see README.md for the inventory contract.
"""

from __future__ import annotations

import difflib
import logging
from typing import Any

from kapitan.inputs.kadet import BaseObj, inventory

from . import k8s


__version__ = "1.3.0"

logger = logging.getLogger(__name__)

inv = inventory()

API_VERSION = "external-secrets.io/v1"
# Kinds that upstream does not serve as API_VERSION.
_API_VERSIONS = {
    "PushSecret": "external-secrets.io/v1alpha1",
    "Password": "generators.external-secrets.io/v1alpha1",
}

_OMEGACONF_TYPES: tuple[type, ...]
try:
    from omegaconf import DictConfig, ListConfig

    _OMEGACONF_TYPES = (DictConfig, ListConfig)
except ImportError:
    _OMEGACONF_TYPES = ()


def _convert_to_dict(obj: Any) -> Any:
    """Recursively convert BaseObj / OmegaConf objects to plain Python dicts."""
    if _OMEGACONF_TYPES and isinstance(obj, _OMEGACONF_TYPES):
        from omegaconf import OmegaConf

        return _convert_to_dict(OmegaConf.to_container(obj, resolve=True))
    if hasattr(obj, "to_dict"):
        return obj.to_dict()
    if hasattr(obj, "root"):
        return _convert_to_dict(obj.root)
    if isinstance(obj, dict):
        return {k: _convert_to_dict(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_convert_to_dict(item) for item in obj]
    return obj


# Settings that refuse output; a misspelled one must not be ignored (ESO-9).
_GUARDS = ("deny_cluster_scoped", "namespace_key_prefix")
_ENTRY_KEYS = {"name", "labels", "annotations", "spec"}
_SECRET_KEYS = _ENTRY_KEYS | {"store", "cluster_store", "refresh_interval", "allow_default_refresh"}


def _check_keys(where: str, config: dict, known: set[str]) -> None:
    """Log the keys of config that the generator does not know (ESO-10)."""
    unknown = sorted(str(key) for key in config if key not in known)
    if unknown:
        logger.warning("%s: ignoring unknown keys %s", where, ", ".join(unknown))


def _error(kind: str, name: str, reason: str) -> ValueError:
    return ValueError(f"external-secrets {kind} '{name}': {reason}")


class ExternalSecretsResource(k8s.Base):
    """One ESO custom resource. Namespace is omitted for cluster-scoped kinds.

    Required kwargs:
        kind, name, config: inventory entry, spec: rendered spec.
    Optional kwargs:
        namespace
    """

    def new(self) -> None:
        self.need("config")
        self.need("spec")
        self.kwargs.apiVersion = _API_VERSIONS.get(self.kwargs.kind, API_VERSION)
        super().new()

    def body(self) -> None:
        super().body()
        config = self.kwargs.config
        if self.kwargs.get("namespace"):
            self.add_namespace(self.kwargs.namespace)
        self.add_labels(config.get("labels") or {})
        self.add_annotations(config.get("annotations") or {})
        self.root.spec = self.kwargs.spec


def _required_spec(kind: str, name: str, config: dict) -> dict:
    spec = config.get("spec")
    if not spec:
        raise _error(kind, name, "'spec' is required")
    return spec


def _secret_spec(
    kind: str, name: str, config: dict, generator_config: dict, namespace: str | None
) -> dict:
    spec = config.get("spec") or {}
    # ClusterExternalSecret wraps the ExternalSecret spec in externalSecretSpec.
    target = spec.setdefault("externalSecretSpec", {}) if namespace is None else spec

    store = config.get("store")
    cluster_store = config.get("cluster_store")
    if store and cluster_store:
        raise _error(kind, name, "set either 'store' or 'cluster_store', not both")

    # A PushSecret takes a list of stores.
    push = kind == "PushSecret"
    store_key = "secretStoreRefs" if push else "secretStoreRef"

    # Flat inventory key -> spec key. Flat keys win over `spec`.
    flat_key_map = {
        "store": store_key,
        "cluster_store": store_key,
        "refresh_interval": "refreshInterval",
    }
    for flat_key, crd_key in flat_key_map.items():
        if config.get(flat_key) is not None and crd_key in target:
            logger.warning(
                "Flat key '%s' overrides spec passthrough '%s' for %s '%s'",
                flat_key,
                crd_key,
                kind,
                name,
            )

    if store:
        ref = {"kind": "SecretStore", "name": store}
        target[store_key] = [ref] if push else ref
    elif cluster_store:
        ref = {"kind": "ClusterSecretStore", "name": cluster_store}
        target[store_key] = [ref] if push else ref

    if config.get("refresh_interval") is not None:
        target["refreshInterval"] = config["refresh_interval"]
    elif "refreshInterval" not in target and not config.get("allow_default_refresh"):
        raise _error(
            kind,
            name,
            "'refresh_interval' is required (or set allow_default_refresh: true)",
        )

    refs = target.get(store_key) or {}
    if generator_config.get("deny_cluster_scoped") and any(
        ref.get("kind") == "ClusterSecretStore" for ref in (refs if push else [refs])
    ):
        raise _error(
            kind, name, "ClusterSecretStore reference denied by deny_cluster_scoped"
        )
    if push and generator_config.get("deny_cluster_scoped"):
        generator_ref = (target.get("selector") or {}).get("generatorRef") or {}
        if generator_ref.get("kind") == "ClusterGenerator":
            raise _error(
                kind, name, "ClusterGenerator reference denied by deny_cluster_scoped"
            )

    prefix = generator_config.get("namespace_key_prefix")
    if prefix:
        if namespace is None:
            raise _error(
                kind,
                name,
                "namespace_key_prefix cannot be enforced: keys are shared across namespaces",
            )
        _check_remote_keys(kind, name, target, f"{prefix.rstrip('/')}/{namespace}/")

    return spec


def _remote_keys(kind: str, name: str, spec: dict) -> list:
    if kind == "PushSecret":
        keys = [
            ((item.get("match") or {}).get("remoteRef") or {}).get("remoteKey")
            for item in spec.get("data") or []
        ]
        for item in spec.get("dataTo") or []:
            if not item.get("remoteKey"):
                raise _error(
                    kind,
                    name,
                    "dataTo without remoteKey cannot be checked against namespace_key_prefix",
                )
            keys.append(item["remoteKey"])
        return keys
    keys = [(item.get("remoteRef") or {}).get("key") for item in spec.get("data") or []]
    for item in spec.get("dataFrom") or []:
        if "find" in item:
            raise _error(
                kind,
                name,
                "dataFrom.find cannot be checked against namespace_key_prefix",
            )
        if "extract" in item:
            keys.append(item["extract"].get("key"))
    return keys


def _check_remote_keys(kind: str, name: str, spec: dict, required: str) -> None:
    for key in _remote_keys(kind, name, spec):
        if key is None:
            continue
        if not key.startswith(required) or ".." in key.split("/"):
            raise _error(
                kind,
                name,
                f"remote key '{key}' must start with '{required}' and must not contain '..'",
            )


def main(input_params: dict | None = None) -> BaseObj:
    """Kapitan kadet entry point. Reads parameters.generators.external_secrets."""
    obj = BaseObj()
    generator_config = _convert_to_dict(
        inv.parameters.get("generators", {}).get("external_secrets", {}) or {}
    )
    if not generator_config:
        return obj

    default_namespace = generator_config.get(
        "namespace", inv.parameters.get("namespace", "default")
    )
    sections = (
        ("secretstores", "SecretStore", "ss", True),
        ("clustersecretstores", "ClusterSecretStore", "css", False),
        ("externalsecrets", "ExternalSecret", "es", True),
        ("clusterexternalsecrets", "ClusterExternalSecret", "ces", False),
        ("pushsecrets", "PushSecret", "ps", True),
        ("passwords", "Password", "pw", True),
    )
    known = {"namespace", *_GUARDS, *(section for section, *_ in sections)}
    for key in generator_config:
        if key not in known | _SECRET_KEYS and (guard := difflib.get_close_matches(str(key).lower(), _GUARDS, 1, 0.65)):
            raise ValueError(f"external-secrets: unknown key '{key}', did you mean '{guard[0]}'?")
    _check_keys("external-secrets", generator_config, known)

    for section, kind, suffix, namespaced in sections:
        for key, config in (generator_config.get(section) or {}).items():
            config = config or {}
            name = config.get("name", key)
            plain = kind.endswith("SecretStore") or kind == "Password"
            entry_keys = (_ENTRY_KEYS if plain else _SECRET_KEYS) | ({"namespace"} if namespaced else set())
            _check_keys(f"external-secrets {section}.{key}", config, entry_keys)
            if not namespaced and generator_config.get("deny_cluster_scoped"):
                raise _error(
                    kind, name, "cluster-scoped kind denied by deny_cluster_scoped"
                )
            namespace = (
                config.get("namespace", default_namespace) if namespaced else None
            )
            if plain:
                spec = _required_spec(kind, name, config)
            else:
                spec = _secret_spec(kind, name, config, generator_config, namespace)
            output_key = (
                f"{namespace}/{name}-{suffix}" if namespaced else f"{name}-{suffix}"
            )
            if output_key in obj.root:
                raise ValueError(f"external-secrets: two entries render '{output_key}'")
            obj.root[output_key] = ExternalSecretsResource(
                kind=kind, name=name, config=config, spec=spec, namespace=namespace
            )
    return obj


__all__ = ["API_VERSION", "ExternalSecretsResource", "inv", "k8s", "main"]
