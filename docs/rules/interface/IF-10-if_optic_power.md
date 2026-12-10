# IF-10 · `if_optic_power` — Optical light level / temperature out of range

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | warn / critical |
| Prediction | high |
| Physical check | Yes |
| Status | draft |
| Version | 0.1 |
| Last changed | 2026-12-06 |
| Related rules | IF-02, IF-06, IF-12 |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.

## What it means

The SFP's own sensors (DOM — Digital Optical Monitoring) report that the
light is too weak, too strong, or the module is too hot.

## Data NA needs

- Rx power, Tx power, temperature, voltage, bias current (ENTITY-SENSOR-MIB or vendor MIB)
- The module's own warning and alarm thresholds

## Trigger

| Level | Condition |
|---|---|
| warn | any value crosses the module's **warning** threshold, **or** Rx power drops > 2 dB from its own baseline *(Claude's view on 2 dB)* |
| critical | any value crosses the module's **alarm** threshold |
| clear | values back inside warning limits for 1 hour |

## What NA can do

- Trend Rx power per port. A slow drop is a strong early warning.
- Compare Tx power at the far end with Rx power here, to tell "fibre loss"
  from "weak far-end laser".

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | Dirty / damaged connector | Sudden Rx drop after someone touched the patch | Rx steady for months |
| 2 | Fibre bend or too-long patch | Rx low but far-end Tx normal | Short, direct patch |
| 3 | Aging far-end laser | Far-end Tx power slowly falling | Far-end Tx normal |
| 4 | SR / LR mismatch | Different SFP types on the two ends | Types match |
| 5 | Overheating | Temperature high; fans / room hot | Temperature normal |

## Prediction

**High.** Power usually falls slowly before the link fails.

## Physical check

Yes — clean, inspect, swap.

## Recommended action

1. Clean both connectors.
2. Check far-end Tx power.
3. Replace the SFP if values don't recover.

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-06 | Split from `architecture/rules.md` | Claude (draft) |
