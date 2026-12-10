# IF-09 · `if_high_utilisation` — Link nearly full

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | warn / critical |
| Prediction | high |
| Physical check | No |
| Status | draft |
| Version | 0.1 |
| Last changed | 2026-12-06 |
| Related rules | IF-07 |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.

## What it means

The link is busy most of the time. Users will soon feel delay and drops.

## Data NA needs

- `ifHCInOctets`, `ifHCOutOctets`, `ifHighSpeed`
- ML baseline: hour-of-week normal for this interface
- sFlow for top talkers

## Trigger

| Level | Condition *(Claude's view)* |
|---|---|
| warn | > 70% for 15 min |
| critical | > 90% for 5 min |
| unusual | ML score high compared with normal for this hour (even below 70%) |
| clear | below 60% for 30 min |

## What NA can do

- Forecast when the link will reach 90%, based on the trend (`slope` / `forecast` in the rule vocabulary).
- Show top talkers via sFlow.

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | Normal growth (more users / apps) | Slow rise over weeks | Sudden jump |
| 2 | One top talker (backup, update, video) | sFlow shows one host dominating | Traffic spread across many hosts |
| 3 | Loop or storm | Broadcast share high (IF-14) | Mostly unicast |

## Prediction

**High.** Slow growth is the easiest thing to predict.

## Physical check

No.

## Recommended action

1. Find and limit the top talker, or schedule it off-peak.
2. Plan capacity: port-channel or faster link.
3. Apply QoS.

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-06 | Split from `architecture/rules.md` | Claude (draft) |
