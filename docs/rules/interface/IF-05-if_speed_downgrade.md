# IF-05 · `if_speed_downgrade` — Port running slower than normal

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | warn |
| Prediction | medium |
| Physical check | Yes |
| Status | draft |
| Version | 0.1 |
| Last changed | 2026-12-06 |
| Related rules | IF-02, IF-04, IF-06 |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.

## What it means

A 1G port now links at 100M (or 10G at 1G). Usually one of the four copper
pairs is broken. 100M needs only two pairs, so the link still comes up — just
slower.

## Data NA needs

- `ifHighSpeed` history
- The port's normal speed (baseline)
- LLDP neighbour capability

## Trigger

| Level | Condition *(Claude's view)* |
|---|---|
| warn | current speed lower than the speed this port normally ran at in the last 7 days |
| clear | back to normal speed for 1 hour |

## What NA can do

- Keep a speed history per port.
- Link the downgrade time to CRC errors and flaps.

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | Broken pair in cable / bad crimp | CRC errors; flaps before the downgrade | Clean counters |
| 2 | Far-end NIC changed | New MAC / LLDP neighbour on the port | Same device as before |
| 3 | Far end set to a lower fixed speed | Config change on far end | Far end on auto |

## Prediction

Medium — a downgrade is often an early sign before flapping starts (IF-02).

## Physical check

Yes — a cable test is needed.

## Recommended action

1. Run a cable test.
2. Re-terminate or replace the cable.
3. Check the far-end NIC speed setting.

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-06 | Split from `architecture/rules.md` | Claude (draft) |
