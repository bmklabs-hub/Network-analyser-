# IF-04 · `if_speed_duplex_mismatch` — Speed or duplex mismatch

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | info / warn |
| Prediction | none |
| Physical check | Sometimes |
| Status | draft |
| Version | 0.2 |
| Last changed | 2026-12-06 |
| Related rules | IF-02, IF-05, IF-06 |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.

## What it means

The two ends of the link disagree. A classic case: one end is fixed to full
duplex, the other auto-negotiates and falls back to half duplex. The link
works, but it is slow and has errors.

## Data NA needs

- `ifHighSpeed`
- EtherLike-MIB `dot3StatsDuplexStatus`, `dot3StatsLateCollisions`, `dot3StatsFCSErrors`
- LLDP (far-end speed / duplex, if advertised)

## Trigger

| Level | Condition |
|---|---|
| info | any new late collision (> 0) in 15 min on a full-duplex port |
| warn | > 100 new late collisions in 15 min, **or** LLDP shows different speed/duplex on the two ends, **or** half duplex on a 1G+ port |
| clear | both ends match and no late collisions for 1 hour |

Error counts follow owner decision D1 (see `../_common-guards.md` §Threshold policy).
A config mismatch seen through LLDP is a warning at once — it needs no count.

## What NA can do

- Compare both ends of the link using LLDP.
- Show late collisions and FCS errors side by side.

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | One side fixed, other side auto | Half duplex on one end; late collisions | Both ends auto, same result |
| 2 | Old device supports only 10/100 | Far-end model / LLDP capability | Far end supports 1G |
| 3 | Bad cable forcing fallback | Speed downgrade (IF-05), CRC errors | Clean counters |

## Prediction

None.

## Physical check

Sometimes — for old devices that don't report via LLDP.

## Recommended action

1. Set both ends to auto, **or** both ends to the same fixed value.
2. Never fix one end and leave the other on auto.

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-06 | Split from `architecture/rules.md` | Claude (draft) |
| 0.2 | 2026-12-06 | Late-collision trigger changed to owner's D1: > 0 = info, > 100 = warn | Owner decision, written by Claude |
