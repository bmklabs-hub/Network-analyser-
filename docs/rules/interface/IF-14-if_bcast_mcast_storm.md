# IF-14 · `if_bcast_mcast_storm` — Broadcast / multicast storm on a port

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | critical |
| Prediction | medium |
| Physical check | No |
| Status | draft |
| Version | 0.1 |
| Last changed | 2026-12-06 |
| Related rules | IF-09, IF-11, L2 loop rule (planned) |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.

## What it means

One port is sending a flood of broadcast or multicast frames. Every device in
the VLAN must look at each broadcast, so the whole VLAN slows down.

## Data NA needs

- `ifHCInBroadcastPkts`, `ifHCInMulticastPkts`, `ifHCInUcastPkts`
- ML baseline (normal for this hour)
- STP topology change counters

## Trigger

| Level | Condition *(Claude's view)* |
|---|---|
| critical | broadcast packets/sec above a fixed limit, **or** far above this port's normal for this hour, **or** broadcast share > 20% of traffic |
| clear | back to normal for 15 min |

## What NA can do

- Find the source port (highest broadcast **input**).
- Check for STP changes and MAC moves at the same time (loop sign).

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | Layer 2 loop | STP topology changes; same MAC seen on many ports | STP stable |
| 2 | Faulty NIC | One source MAC; constant flood | Many sources |
| 3 | Chatty discovery protocols (e.g. mDNS) | Multicast, not broadcast; known device types | Broadcast flood |
| 4 | DHCP / ARP storm | Packets are DHCP / ARP | Other packet types |

## Prediction

Medium — slow growth yes; a loop is sudden.

## Physical check

No — but someone may need to unplug the source.

## Recommended action

1. Find the source port.
2. Enable storm control.
3. Check for loops.

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-06 | Split from `architecture/rules.md` | Claude (draft) |
