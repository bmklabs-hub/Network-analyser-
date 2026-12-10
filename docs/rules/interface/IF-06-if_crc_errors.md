# IF-06 · `if_crc_errors` — CRC / FCS input errors

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | info / warn |
| Prediction | high |
| Physical check | Yes |
| Status | draft |
| Version | 0.2 |
| Last changed | 2026-12-06 |
| Related rules | IF-02, IF-04, IF-05, IF-10 |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.

## What it means

Frames arrive damaged, and the port throws them away. This is almost always
physical: cable, connector, SFP, electrical noise, or a duplex mismatch.

## Data NA needs

- `ifInErrors`
- EtherLike-MIB `dot3StatsFCSErrors`, `dot3StatsAlignmentErrors`
- `ifHCInUcastPkts` (to compute an error **rate**, not just a count)

## Trigger

Owner decision D1 (see `../_common-guards.md` §Threshold policy). Window is *(Claude's view)*.

| Level | Condition |
|---|---|
| info | any new CRC / FCS error (> 0) in 15 min |
| warn | > 100 new errors in 15 min, **or** errors rising for 3+ polling intervals in a row |
| clear | 0 new errors for 1 hour |

The error **rate** (errors ÷ frames) is shown with every finding, so the
pilot can check if 100 is right for busy uplinks.

## What NA can do

- Show the error **rate** (errors ÷ frames), not just the raw number.
- Trend it. A slow rise is NA's best early warning for physical problems.

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | Bad cable / crimp | Copper port; errors steady or rising | Errors stop after a cable swap test elsewhere |
| 2 | Dirty fibre connector / weak SFP | Fibre port; low Rx power (IF-10) | Rx power normal |
| 3 | Duplex mismatch | Late collisions; half duplex (IF-04) | Full duplex both ends |
| 4 | Electrical noise (EMI) | Errors match times when machines / motors run | No time pattern |
| 5 | Faulty port | Errors follow the port, not the cable | Errors follow the cable |

## Prediction

**High.** This is the main early warning for IF-02 (flapping) and IF-05
(speed downgrade).

## Physical check

Yes.

> 🎓 **Teacher note:** Errors on the **receive** side point to the cable or to
> the **far-end** transmitter. A port only sees damage that arrives at it. If
> switch A reports CRC errors, also check the device sending to it.

## Recommended action

1. Replace the patch lead or clean / replace the SFP.
2. Check duplex on both ends.
3. Check the cable route for power lines or motors.

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-06 | Split from `architecture/rules.md` | Claude (draft) |
| 0.2 | 2026-12-06 | Trigger changed to owner's D1: > 0 = info, > 100 = warn. Rate % kept as display, not trigger | Owner decision, written by Claude |
