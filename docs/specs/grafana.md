# grafana generator

Status: As-built
Code: `grafana/`, `conftest.py`
Verified against: main @ 8dc4fe9

## Problem and decision

The generator has shipped without a spec. Its behaviour is described in
`grafana/README.md`. This spec starts with the matchers of a notification
policy route, and gets further requirements when a change touches them.

A matcher of a GrafanaNotificationPolicyRoute decides which alerts the
route sends to its receiver. The CRD takes the comparison as the two flags
`isEqual` and `isRegex`. The generator also takes `type`, with the
operators of Alertmanager (`=`, `!=`, `=~`, `!~`) or their names
(`equal`, `not_equal`, `regex`, `not_regex`), and renders the flags from
it. It reads `type` in the flat key `matchers` of the route only. `spec`
and the entries of `routes` pass through in the form of the CRD, which
has no `type`.

A matcher without `type` was treated as `type: "="`, and the flags of
`=` replaced the ones the matcher set. `isEqual: false` rendered
`isEqual: true`, which turns "every severity but info" into "only info".
A `type` the generator does not know, such as the mistyped `"!=~"`, was
skipped without a message.

## Route matchers

- GRF-1: A matcher without `type` MUST render its own `isEqual` and
  `isRegex`, with `isEqual: true` and `isRegex: false` for a flag it does
  not set.

  `type: null` counts as no `type`. A matcher with a `type` renders the
  flags of the type, also when it sets flags of its own.

  - Test: `grafana/tests/test_matchers.py::test_matcher_flags_render_without_type`
  - Since: #299

- GRF-2: A matcher with a `type` other than the eight named above MUST
  fail the compile, naming the route and the type.

  - Test: `grafana/tests/test_matchers.py::test_unknown_matcher_type_fails`
  - Since: #299

## Open questions

None.

## Implementation inventory

| Item | Value |
|---|---|
| Matchers | `grafana/__init__.py` (`GrafanaNotificationPolicyRoute._convert_matcher`, `MATCHER_TYPE_MAP`) |
| Unit tests | `grafana/tests/test_matchers.py` with `conftest.py`, run from the repository root with `PYTHONDONTWRITEBYTECODE=1 uv run -p 3.12 --with pytest --with 'kapitan==0.36.3' --with 'omegaconf==2.4.0.dev4' python3 -m pytest -q -p no:cacheprovider grafana/tests` |
| Fixture | `grafana/tests/fixtures`, targets `minimal` and `complete` |
