"""Unit tests of the Dockerfile output (docs/specs/docker.md); command in the spec's implementation inventory."""

from box import Box

from .. import inventory_data, main


def dockerfiles(entries, **input_params):
    inventory_data["parameters"] = Box({"generators": {"docker": {"dockerfiles": entries}}})
    return dict(main(input_params).root)


def test_two_entries_with_one_output_fail():  # DKR-12
    image = {"base_image": "alpine:3.24.2"}
    for output_path, path in (("", "web/Dockerfile"), ("docker", "docker/web/Dockerfile")):
        try:
            out = dockerfiles({"web": image, "api": {**image, "component": "web"}}, output_path=output_path)
        except ValueError as e:
            assert str(e) == f"docker: dockerfiles 'web' and 'api' both render '{path}'"
        else:
            raise AssertionError(f"two entries rendering one file compiled: {sorted(out)}")
    # one directory written two ways is one file
    for component in ("web/", "./web", "a/../web"):
        try:
            out = dockerfiles({"web": image, "api": {**image, "component": component}})
        except ValueError as e:
            assert str(e) == f"docker: dockerfiles 'web' and 'api' both render '{component}/Dockerfile'"
        else:
            raise AssertionError(f"two entries rendering one file compiled: {sorted(out)}")
    assert set(dockerfiles({"web": image, "api": {**image, "component": "backend"}})) == {"web/Dockerfile", "backend/Dockerfile"}
