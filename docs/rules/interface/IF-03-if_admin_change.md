# IF-03 · `if_admin_change` — Port shut / no shut by a person

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | info |
| Prediction | none |
| Physical check | No |
| Status | draft |
| Version | 0.1 |
| Last changed | 2026-12-06 |
| Related rules | IF-01, IF-02 |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.

## What it means

Someone changed the port's admin state. This is not a fault, but it explains
many "the port went down" tickets.

## Data NA needs

- `ifAdminStatus` changes
- Config-change syslog / AAA accounting (who and when)

## Trigger

| Level | Condition |
|---|---|
| info | any change of `ifAdminStatus` |

## What NA can do

- Record who, when and which port.
- Attach this event to any outage finding in the same time window, so the
  engineer sees "this was a planned shut".

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | Planned change | Matching change ticket / maintenance window | No ticket |
| 2 | Human mistake | Wrong port next to the intended one also changed | Change matches the ticket |
| 3 | Automation script | Change made by a service account | Made by a named user |

## Prediction

None.

## Physical check

No.

## Recommended action

1. Confirm with the change ticket or the person named in the log.

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-06 | Split from `architecture/rules.md` | Claude (draft) |
