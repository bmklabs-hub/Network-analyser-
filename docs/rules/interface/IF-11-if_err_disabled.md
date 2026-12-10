# IF-11 · `if_err_disabled` — Switch blocked the port

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | critical |
| Prediction | none |
| Physical check | Sometimes |
| Device actions | with approval (re-enable port) |
| Status | draft |
| Version | 0.2 |
| Last changed | 2026-12-06 |
| Related rules | IF-02, IF-12, IF-14 |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.

## What it means

The switch shut the port by itself to protect the network ("err-disabled").

## Data NA needs

- Syslog err-disable messages (they include the reason)
- Vendor port-status MIB, where available

## Trigger

| Level | Condition |
|---|---|
| critical | any err-disable event |
| clear | port re-enabled and stays up for 30 min |

## What NA can do

- Read the reason from the log and link to the matching rule.

## Possible causes (ranked)

The log reason usually names the cause directly.

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | BPDU guard — someone plugged a switch into an access port | Reason = bpduguard | — |
| 2 | Port security — too many / wrong MACs | Reason = psecure-violation | — |
| 3 | Link flap (see IF-02) | Reason = link-flap | — |
| 4 | UDLD (see IF-12) | Reason = udld | — |
| 5 | Storm control (see IF-14) | Reason = storm-control | — |

## Prediction

None.

## Physical check

Sometimes — to find the rogue device or bad cable.

## Recommended action

1. Fix the reason first.
2. Then re-enable the port. **Never just re-enable** — it will block again.
   NA can re-enable the port only after approval (owner decision D3).

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-06 | Split from `architecture/rules.md` | Claude (draft) |
| 0.2 | 2026-12-06 | Re-enable marked as approval-only action (owner's D3) | Owner decision, written by Claude |
