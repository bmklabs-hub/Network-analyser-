# IF-15 · `if_up_no_mac` — Port up, but no MAC address learned

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | warn |
| Prediction | none |
| Physical check | Sometimes |
| Device actions | with approval (port bounce) |
| Status | draft |
| Version | 0.3 |
| Last changed | 2026-12-06 |
| Related rules | IF-13, IF-16 |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.

## What it means

The link is up, but the switch has not learned any device on it. The light
is on, but no traffic flows.

## Data NA needs

- `ifOperStatus`
- MAC table per port (BRIDGE-MIB / Q-BRIDGE-MIB)
- VLAN assignment on the port
- LLDP neighbour
- 802.1X / port-security state

## Trigger

| Level | Condition *(Claude's view)* |
|---|---|
| warn | port `oper up` for > 5 min with zero MACs learned, **and** this port normally has ≥ 1 MAC |
| clear | at least one MAC learned |

## What NA can do

- Compare VLAN config with the port's baseline and with similar working ports.
- Check LLDP: a neighbour seen but no MAC learned is a strong clue.

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | Device stuck while booting | LLDP neighbour seen but no MAC | MAC appears after some minutes |
| 2 | Wrong / missing VLAN on port or trunk | VLAN differs from baseline; native VLAN mismatch | VLAN matches working ports |
| 3 | 802.1X / NAC blocking the port | Auth state = unauthorized; RADIUS reject logs | Port in open / no-auth mode |
| 4 | Port security violation (restrict mode) | Violation counter rising | Counter zero |
| 5 | NIC has link but sends nothing | No LLDP, no MAC | LLDP present |
| 6 | Far end expects a LAG / LACP, this port is not in one (see IF-16) | LLDP says neighbour is aggregating; only LACP hello frames received | LLDP says not aggregating |

## Prediction

None.

## Physical check

Sometimes — console to the device.

## Recommended action

1. Check VLAN and auth state first.
2. Then bounce the port, or reboot the device. Both interrupt service, so NA
   does them only after approval (owner decision D3).

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-06 | Split from `architecture/rules.md` | Claude (draft) |
| 0.2 | 2026-12-06 | Port bounce / reboot marked as approval-only actions (owner's D3) | Owner decision, written by Claude |
| 0.3 | 2026-12-10 | Added cause 6: LAG mismatch, links to new IF-16 | Claude (draft) |
