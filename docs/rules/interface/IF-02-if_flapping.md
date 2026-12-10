# IF-02 · `if_flapping` — Interface flapping

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | warn / critical |
| Prediction | low–medium |
| Physical check | Yes, often |
| Device actions | with approval (TDR cable test, port bounce) |
| Status | draft |
| Version | 0.2 |
| Last changed | 2026-12-06 |
| Related rules | IF-04, IF-05, IF-06, IF-10, IF-11, IF-13 |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.
> This rule started from the owner's sample rule.

## What it means

The port keeps going up and down. Each flap breaks sessions. On a switch it
can also trigger Spanning Tree topology changes that flush MAC tables across
the whole VLAN — so one bad port can slow many users.

## Data NA needs

- `linkUp` / `linkDown` traps and syslog link messages (the **count** comes from here)
- `ifLastChange` (backup if traps are lost)
- EtherLike-MIB: `dot3StatsFCSErrors`, `dot3StatsAlignmentErrors`, `dot3StatsLateCollisions`
- `ifHighSpeed` and duplex after each link-up (did it come back at a different speed?)
- Optical DOM values for fibre ports (Rx/Tx power, temperature) — ENTITY-SENSOR-MIB or vendor MIB
- PoE port status (POWER-ETHERNET-MIB) if the far end is powered
- Far-end `sysUpTime`, if NA also monitors that device
- STP topology change counters

## Trigger

| Level | Condition *(Claude's view — tune in lab)* |
|---|---|
| warn | ≥ 3 down→up cycles in 10 minutes |
| critical | ≥ 10 cycles in 1 hour, **or** port role is uplink / trunk |
| clear | no flap for 30 minutes |

Reference point: many switches can err-disable a port that flaps too fast
(Cisco's `link-flap` err-disable default is 5 flaps in 10 seconds). NA should
alarm well before that.

**Rule as data (ADR-37 format) — draft:**

```yaml
id: if_flapping
needs: [link_events, if_role]
window: 10m
compute:
  flaps: count(link_down_events)
when: flaps >= flap_limit
for: 0m
params: { flap_limit: 3 }
severity: warn
escalate:
  - when: if_role in [uplink, trunk]
    severity: critical
message: >
  {interface} on {device} went down {flaps} times in 10 minutes.
```

## What NA can do

- Count flaps per port per hour and per day, and keep the history.
- Show a timeline: each flap next to CRC errors, speed, optical power, PoE
  events and far-end reboots.
- Read the **pattern**:
  - regular interval (e.g. every 30 s) → often keepalive, PoE or power-saving
  - random, more in working hours → often a cable being moved / bad patch lead
  - after temperature rises → transceiver or overheating
- Check if many ports flap together (points to switch or power, not cables).
- Show how many STP MAC flushes the flapping caused.

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | Bad cable / poor crimp / damaged jack | CRC/FCS errors rise between flaps; link comes back at 100M instead of 1G | CRC = 0 and same speed every time |
| 2 | Transceiver (SFP) fault or mismatch | Rx power near low threshold; high temperature; "unsupported transceiver" log; SFP type differs from far end (SR vs LR, 1G vs 10G) | Copper port; DOM values normal and steady |
| 3 | Far-end device rebooting / PoE problem | Far-end `sysUpTime` resets match flaps; PoE "denied" / "overload" logs; PoE budget near full | Far end has long uptime; not a PoE port |
| 4 | Speed / duplex negotiation problem | Speed or duplex changes between link-ups; one side fixed, other side auto | Same speed and duplex after every link-up |
| 5 | Power-saving (Energy Efficient Ethernet / NIC sleep) *(Claude's view)* | Regular flaps in quiet hours on user ports; known NIC model | Flaps during busy traffic |
| 6 | Someone doing shut / no shut | Config-change syslog with a user name (see IF-03) | No config log at flap times |
| 7 | Switch port hardware fault | Flaps continue after cable and SFP swap; nearby ports affected | Moving the device to another port stops the flaps |

**How NA ranks:** each cause gains points for evidence for and loses points
for evidence against. The engineer marks the real cause after the fix — that
becomes a training label later (`ml-engine-requirements.md` §13).

## Prediction

Low to medium.
- A pure cable cut: no warning.
- A dying cable or optic: **yes** — CRC errors (IF-06) and falling optical
  power (IF-10) often appear hours or days before flapping starts.

## Physical check

**Yes, often.** NA can narrow it to "cable side" or "device side", but a person
usually has to re-crimp, re-patch or swap the SFP. If the switch supports a
cable test (TDR), it shows the distance to the fault. A TDR test can drop the
link for a few seconds, so **NA runs it only after approval** (owner decision
D3, see `../_common-guards.md` §Action safety).

## Recommended action

1. Follow the top-ranked cause first.
2. Swap the patch lead / re-terminate. For fibre: clean connectors, check SFP types match on both ends.
3. Fix speed/duplex on **both** ends only if auto-negotiation keeps failing.
4. Move the device to another port to tell "port fault" from "cable / device fault".

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-06 | Split from `architecture/rules.md`; based on owner's sample rule | Claude (draft) |
| 0.2 | 2026-12-06 | TDR: "suggest only" → NA may run it after approval (owner's D3) | Owner decision, written by Claude |
