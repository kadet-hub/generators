# Changelog

## 2.0.3

`packages`, `copy`, `run`, `volumes` or `expose` of a Dockerfile that is not a list, such as a string or a mapping, now fails the compile. Before, the string was read character by character, so `run: make` rendered `RUN m`, `RUN a`, `RUN k` and `RUN e`. Output is unchanged for inventories that write lists.

## 2.0.2

Two entries of `dockerfiles` that render the same file now fail the compile and name both keys. Before, `api: {component: web}` next to `web` wrote one `web/Dockerfile`, the later entry's.

Output is unchanged for every other inventory.

## 2.0.0

Breaking for `compose.yml`: `null` and booleans render as in the kubernetes generator 2.0.0, so a component gets the same values on the cluster and on the Docker host.

- An `env` entry that is `null` is left out. Before, it rendered the word `None`.
- `true` and `false` in `env`, `command`, `args`, `healthcheck.readiness.command`, `secrets` and `config_maps` render in lower case. Before, they rendered as `True` and `False`. Quote the value (`"True"`) if the program needs the old spelling.
- An item of `secrets` or `config_maps` that is `null` or has the value `null` is left out. An `env` entry that refers to it takes the value from the next entry of `secrets` or `config_maps` that has one for the key, and fails the compile if there is none.
- A `null` item in a list of `command`, `args` or `healthcheck.readiness.command` fails the compile. Before, it rendered the word `None`.

Use it together with the kubernetes generator 2.0.0. The Dockerfile output is unchanged.

## 1.1.0

Docker Compose output from the components of the kubernetes generator.

- `generators.docker.compose` turns on `compose.yml` next to the Dockerfiles. Each component of `parameters.components` becomes a service, after the kubernetes generator's defaults: image, entrypoint and command, environment with Secret and ConfigMap values by key and refs as tokens, exposed ports, named volumes from `volume_claims`, the readiness probe of type `command` as health check, `deploy.resources`, `user`, `read_only` and `restart: always`. `generators.docker.compose` is merged over the result.
- A component key or value without a Compose counterpart fails the compile and names it.
- Without `generators.docker.compose` the output is unchanged.

## 1.0.2

Republished so the artefact carries the repository's LICENSE, which the kadet-hub registry adds to every artefact it builds since kadet-hub/registry#418. The artefact of 1.0.1 has no LICENSE although it declares Apache-2.0. Rendered output is unchanged.

## 1.0.1

apt package lists use a cache mount instead of rm -rf; 1.0.0 was tagged but never listed.

- `apt-get` installs run with `--mount=type=cache,target=/var/cache/apt,sharing=locked` and `--mount=type=cache,target=/var/lib/apt/lists,sharing=locked` (pattern from https://docs.docker.com/build/cache/optimize/#use-cache-mounts) and no longer delete `/var/lib/apt/lists`. Builds with apt packages now need BuildKit.

## 1.0.0

First release on kadet-hub, migrated from kapitan-generators.

- Package installation now comes before user creation and `USER`. Before, a Dockerfile with `create_user` and `packages` ran `apk add` or `apt-get install` as the non-root user and failed to build.
- The unused `alpine:latest` fallback for `base_image` is removed; `base_image` stays required.
- No schemas ship: Dockerfiles have no `apiVersion`/`kind`, so the kadet-hub gate does not validate the output (QA-7). The hand-written inventory schema of kapitan-generators is not carried over.
