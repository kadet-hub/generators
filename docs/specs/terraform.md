# Terraform generators

Status: As-built
Code: `terraform-aws/`, `terraform-azurerm/`, `terraform-google/`, `terraform-opentelekomcloud/`
Verified against: main @ ebd30f5

## Problem and decision

The Terraform generators had no spec. Their behaviour is described in each
`README.md` and CHANGELOG. This spec starts with the subnet ranges. Other
behaviour moves in here when a change touches it.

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
  - Since: this change

## Open questions

None.

## Implementation inventory

| Item | Value |
|---|---|
| Subnet ranges | terraform-aws `_vpc`, terraform-azurerm `_allocate`, terraform-google `_network`, terraform-opentelekomcloud `_subnet_cidrs` |
| Unit tests | `terraform-*/tests/test_*.py` with `conftest.py`, run per generator from the repository root with `PYTHONDONTWRITEBYTECODE=1 uv run -p 3.12 --with pytest --with 'kapitan==0.36.3' --with 'omegaconf==2.4.0.dev4' python3 -m pytest -q -p no:cacheprovider --import-mode=importlib terraform-google/tests` (bytecode in the tree fails SEC-5; the directory name is no Python identifier) |
