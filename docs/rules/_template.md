# <ID> · `<rule_name>` — <Short title>

| Field | Value |
|---|---|
| Family | <Family name> (<PREFIX>) |
| Severity | info / warn / critical |
| Prediction | none / low / medium / high |
| Physical check | No / Sometimes / Yes |
| Run mode | background / on-demand / both — TBD (see index D2) |
| Device actions | none / suggest only / with approval (see `_common-guards.md`) |
| Status | draft |
| Version | 0.1 |
| Last changed | YYYY-MM-DD |
| Related rules | <IDs, or none> |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.

## What it means

One or two plain sentences. What is wrong, and why users care.

## Data NA needs

- Counter / trap / log 1 (name the MIB object or log message)
- ...

If any required data is missing, the rule reports `unavailable`, never `clear`.

## Trigger

| Level | Condition |
|---|---|
| warn | ... |
| critical | ... |
| clear | ... |

## What NA can do

What the agent collects and analyses by itself.

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | ... | ... | ... |

## Prediction

Can NA warn before users feel it? Explain why or why not.

## Physical check

Does a person need to go on site? What can software not see here?

## Recommended action

1. ...
2. ...

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | YYYY-MM-DD | First draft | ... |
