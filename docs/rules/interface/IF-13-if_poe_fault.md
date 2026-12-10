# IF-13 · `if_poe_fault` — PoE power problem

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | warn / critical |
| Prediction | medium |
| Physical check | Sometimes |
| Status | draft |
| Version | 0.1 |
| Last changed | 2026-12-06 |
| Related rules | IF-01, IF-02, IF-15 |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.

## What it means

A powered device (AP, phone, camera) did not get enough power, or lost it.
The port may look like it is flapping.

## Data NA needs

- POWER-ETHERNET-MIB `pethPsePortDetectionStatus`, power class, power drawn
- Switch PoE budget: used vs total
- PoE syslog messages

## Trigger

| Level | Condition |
|---|---|
| critical | port status `fault`, `denied` or `otherFault` |
| warn | switch PoE budget > 90% used *(Claude's view)* |
| clear | port delivering power normally for 30 min; budget < 85% |

## What NA can do

- Track PoE budget use over time.
- Link PoE faults to flaps and device reboots.

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | Switch power budget used up | Budget near 100%; status `denied` | Plenty of budget left |
| 2 | Device needs more than the port gives (e.g. Wi-Fi 6/7 AP needs PoE+ or PoE++) | Device class higher than port supports; AP in low-power mode | Classes match |
| 3 | Bad cable breaks power negotiation | CRC errors; only this port | Many ports affected |
| 4 | Faulty PSU in the switch | PSU alarm; budget suddenly smaller | PSUs healthy |

## Prediction

Medium — budget use can be tracked before it runs out.

## Physical check

Sometimes.

> 🎓 **Teacher note:** After a site power cut, all PoE devices boot at once and
> ask for power together. If the budget is tight, some ports lose. This rule
> plus IF-15 helps explain "some APs did not come back after power restore."

## Recommended action

1. Check the switch PoE budget.
2. Set PoE priority so critical ports (APs, phones) win.
3. Check the AP's power class matches the port.

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-06 | Split from `architecture/rules.md` | Claude (draft) |
