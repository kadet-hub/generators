"""Unit tests of the terraform-google generator's bucket defaults (docs/specs/terraform.md TF-3); command in the spec's implementation inventory."""

from .. import BUCKET, inventory, main


def bucket(**keys):
    config = {"project": "p", "buckets": {"b": {"location": "EU", **keys}}}
    inventory()["parameters"] = {"generators": {"terraform-google": config}}
    return main().root["bucket-b.tf"]["resource"]


def test_empty_keys_keep_the_defaults():
    [default] = bucket()["google_storage_bucket"].values()
    assert default["public_access_prevention"] == "enforced"
    assert default["uniform_bucket_level_access"] is True
    assert default["versioning"] == {"enabled": True}
    assert bucket(public_access_prevention=None, uniform_bucket_level_access=None, versioning=None) == bucket()
    assert bucket(**dict.fromkeys(BUCKET)) == bucket()
    # a value still replaces the default
    [inherited] = bucket(public_access_prevention="inherited", versioning=False)["google_storage_bucket"].values()
    assert inherited["public_access_prevention"] == "inherited"
    assert inherited["versioning"] == {"enabled": False}
