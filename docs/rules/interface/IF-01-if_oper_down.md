# IF-01 · `if_oper_down` — Port down

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | warn → critical (by interface role) |
| Prediction | none |
| Physical check | Sometimes |
| Status | draft |
| Version | 0.1 |
| Last changed | 2026-12-06 |
| Related rules | IF-02, IF-03, IF-13 |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.

## What it means

The port is enabled (`admin up`) but has no link (`oper down`). Whatever is
connected to it is cut off.

## Data NA needs

- IF-MIB `ifAdminStatus`, `ifOperStatus`, `ifLastChange`
- SNMP traps `linkDown` / `linkUp`
- Syslog link messages (e.g. `%LINK-3-UPDOWN`, `%LINEPROTO-5-UPDOWN` on Cisco)
- LLDP / CDP neighbour table (who *was* connected)

## Trigger

| Level | Condition *(Claude's view)* |
|---|---|
| warn | `admin = up` and `oper = down` for > 60 s, and the port was up at some point in the last 7 days |
| critical | same, and the port role is uplink / trunk / server |
| clear | port back up |

The "up in the last 7 days" check stops unused ports from alarming.

## What NA can do

- Record the exact time it went down and the last LLDP neighbour.
- Check if other ports on the same switch went down at the same time (power event? line card?).
- Check if the far-end device is still reachable another way.

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | Far-end device off / rebooting | LLDP neighbour gone; far-end `sysUpTime` resets later; PoE device | Far end still answers on another path |
| 2 | Cable unplugged or cut | Single port only; no errors before the drop | CRC errors were rising before (points to cause 3) |
| 3 | Bad cable / transceiver | CRC errors or low optical power before the drop | Clean counters right up to the drop |
| 4 | Switch line-card / ASIC fault | Many ports on one module down together | Only one port affected |

## Prediction

None. A sudden cut gives no warning.

## Physical check

Sometimes — when the far-end device can't be reached any other way.

## Recommended action

1. Check far-end power.
2. Check the patch lead.
3. Check the wall jack / patch panel.

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-06 | Split from `architecture/rules.md` | Claude (draft) |
