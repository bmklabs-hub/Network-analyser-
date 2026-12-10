# IF-08 · `if_input_drops` — Input discards

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | warn |
| Prediction | low |
| Physical check | No |
| Status | draft |
| Version | 0.1 |
| Last changed | 2026-12-06 |
| Related rules | IF-07 |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.

## What it means

The switch received good frames but threw them away — because of CPU or
buffer overload, an unknown VLAN, or a policy.

## Data NA needs

- `ifInDiscards`, `ifInUnknownProtos`
- Device CPU

## Trigger

| Level | Condition *(Claude's view)* |
|---|---|
| warn | discard rate > 0.1% over 15 min |
| clear | discard rate ~0 for 1 hour |

## What NA can do

- Link discards to CPU load and trunk VLAN config.

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | VLAN not allowed on the trunk | Trunk; allowed VLANs differ between ends | Allowed lists match |
| 2 | Switch CPU busy | CPU high at the same time | CPU normal |
| 3 | Ingress ACL / policy | Policy applied; drops match policy counters | No policy |
| 4 | Buffer overflow | Bursty ingress traffic | Steady traffic |

## Prediction

Low.

## Physical check

No.

## Recommended action

1. Check trunk allowed VLANs and native VLAN on both ends.
2. Check device CPU.

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-06 | Split from `architecture/rules.md` | Claude (draft) |
