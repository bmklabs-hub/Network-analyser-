# IF-07 · `if_output_drops` — Output discards

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | warn |
| Prediction | medium |
| Physical check | No |
| Status | draft |
| Version | 0.1 |
| Last changed | 2026-12-06 |
| Related rules | IF-09 |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.

## What it means

The port had more to send than it could. Its buffer filled up and frames
were dropped. This is congestion, not a cable problem.

## Data NA needs

- `ifOutDiscards`, `ifHCOutOctets`, `ifHighSpeed`
- QoS queue drops, if the vendor exposes them
- sFlow for top talkers

## Trigger

| Level | Condition *(Claude's view)* |
|---|---|
| warn | drop rate > 0.1% over 15 min |
| clear | drop rate ~0 for 1 hour |

## What NA can do

- Compare drops with utilisation (IF-09).
- **High drops with a low 5-minute average** usually means **microbursts** —
  short spikes that the average hides. This is a very common "graphs look fine
  but users complain" case.

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | Link too small for the traffic | High average utilisation | Utilisation low |
| 2 | Microbursts (many-to-one) | Drops high while average is low; server / storage uplink | Drops follow average load |
| 3 | Speed step-down (10G in, 1G out) | Faster ingress ports feeding this port | Same speeds |
| 4 | QoS queue too small | Drops in one queue only | Drops spread across queues |

## Prediction

Medium. Slow growth can be forecast; bursts cannot.

## Physical check

No.

## Recommended action

1. Find top talkers (sFlow).
2. Upgrade the link or add a port-channel.
3. Review QoS queue settings.

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-06 | Split from `architecture/rules.md` | Claude (draft) |
