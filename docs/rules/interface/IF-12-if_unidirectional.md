# IF-12 · `if_unidirectional` — Link works in one direction only

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | critical |
| Prediction | low |
| Physical check | Yes |
| Status | draft |
| Version | 0.1 |
| Last changed | 2026-12-06 |
| Related rules | IF-10, IF-11 |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.

## What it means

On fibre, one strand is broken or the strands are crossed. One side sees
light, the other does not. This is dangerous: it can cause Spanning Tree loops.

## Data NA needs

- UDLD status / syslog
- Rx and Tx frame counters on the port
- LLDP neighbour on both ends
- DOM Rx power on both ends

## Trigger

| Level | Condition |
|---|---|
| critical | UDLD event, **or** Rx frames = 0 while Tx frames grow for 5 min on an up port |
| clear | traffic both ways for 30 min |

## What NA can do

- Check LLDP: seen on one side only = strong evidence.
- Compare Rx power on both ends.

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | Broken fibre strand | Rx power very low / none on one end only | Both ends see light |
| 2 | Tx / Rx crossed in patching | Happened right after re-patching | No recent work |
| 3 | Faulty SFP | Swap fixes it | Swap doesn't help |

## Prediction

Low.

## Physical check

Yes.

## Recommended action

1. Check fibre polarity and both strands.
2. Swap the SFP.
3. Enable UDLD on all fibre uplinks.

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-06 | Split from `architecture/rules.md` | Claude (draft) |
