# Terraform generators

Status: As-built
Code: `terraform-aws/`, `terraform-azurerm/`, `terraform-google/`, `terraform-opentelekomcloud/`
Verified against: main @ ebd30f5

## Problem and decision

The Terraform generators had no spec. Their behaviour is described in each
`README.md` and CHANGELOG. This spec starts with the inventory keys and
the subnet ranges. Other behaviour moves in here when a change touches it.

## Inventory keys

- TF-1: terraform-azurerm, terraform-google and terraform-opentelekomcloud
  MUST log a warning that names every inventory key they do not know and
  where it is. The output stays the same.

  The warning comes before the check of required keys, so a misspelled
  `tenant_name`, `project` or azurerm subnet size (`newbits`, `prefix`) is
  named before the compile fails. The keys of `nat`, `firewall` and `kms`
  are named before any other check of their network or bucket. A compile that
  fails does not name the keys of subnets, networks and buckets it has not
  reached.
  A block with `enabled: false` is checked too.

  Before, a misspelled key such as `public_network_acces` compiled without a
  message and the default applied. It is a warning because inventories with
  leftover keys compile today. terraform-aws has always failed the compile
  on an unknown key, and azurerm does so for a key of a security rule. Maps
  whose keys the user chooses, such as `tags`, `labels`, `iam` and
  `secondary_ranges`, and the contents of `action` and `condition` in a
  terraform-google `lifecycle_rules` entry, which are passed through to the
  provider, are not checked.

  - Test: `terraform-azurerm/tests/test_keys.py`,
    `terraform-google/tests/test_keys.py`,
    `terraform-opentelekomcloud/tests/test_keys.py`
  - Since: #279

## Subnet ranges

- TF-2: The subnet ranges a generator renders MUST follow from the network
  range as listed below. A subnet that does not fit, or that overlaps
  another one, MUST fail the compile.

  | Generator | Range of a subnet |
  |---|---|
  | terraform-aws | network prefix plus `subnet_newbits`; one block per zone, from `public_offset` and `private_offset` |
  | terraform-azurerm | `prefix`, else the first free block of network prefix plus `newbits`, in inventory order |
  | terraform-google | `cidr` and `secondary_ranges` as given, checked for overlaps in the network |
  | terraform-opentelekomcloud | `cidr`, else network prefix plus `newbits` at `index`, by default the position in sorted order |

  The gate validates the output against the provider schemas, which accept
  any valid range. A mistake in the calculation would show only after
  `terraform apply`, so unit tests compare the ranges.

  - Test: `terraform-aws/tests/test_subnets.py`,
    `terraform-azurerm/tests/test_subnets.py`,
    `terraform-google/tests/test_subnets.py`,
    `terraform-opentelekomcloud/tests/test_subnets.py`
  - Since: #275

## Empty bucket keys

- TF-3: A bucket key of terraform-google or terraform-opentelekomcloud that
  is set without a value MUST render the default of the key.

  `public_access_prevention:` with nothing after it is `null` in YAML.
  Before, the `null` replaced the generator's default and reached the
  Terraform file. Terraform reads `null` as not set, so the provider's
  default applied in place of `enforced`, and likewise for
  `uniform_bucket_level_access` and `versioning`. What the providers
  default to was not checked with a `terraform plan`.

  In terraform-opentelekomcloud this covers `bucket`, `versioning`,
  `force_destroy`, `tags` and the keys of `kms`, where an empty
  `create_key` rendered no key for the bucket.
  `noncurrent_expiration_days` and `abort_multipart_days` keep `null` as
  the way to turn the rule off. terraform-azurerm reads its keys this way
  already (`_get`).

  - Test: `terraform-google/tests/test_buckets.py`,
    `terraform-opentelekomcloud/tests/test_buckets.py`
  - Since: this change

## Open questions

None.

## Implementation inventory

| Item | Value |
|---|---|
| Unknown keys | `_warn_unknown` in each `__init__.py`; terraform-aws `_spec` |
| Bucket defaults | terraform-google `_bucket` (`BUCKET`), terraform-opentelekomcloud `_bucket` |
| Subnet ranges | terraform-aws `_vpc`, terraform-azurerm `_allocate`, terraform-google `_network`, terraform-opentelekomcloud `_subnet_cidrs` |
| Unit tests | `terraform-*/tests/test_*.py` with `conftest.py`, run per generator from the repository root with `PYTHONDONTWRITEBYTECODE=1 uv run -p 3.12 --with pytest --with 'kapitan==0.36.3' --with 'omegaconf==2.4.0.dev4' python3 -m pytest -q -p no:cacheprovider --import-mode=importlib terraform-google/tests` (bytecode in the tree fails SEC-5; the directory name is no Python identifier) |
