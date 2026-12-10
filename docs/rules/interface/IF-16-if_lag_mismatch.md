# IF-16 · `if_lag_mismatch` — Link aggregation (LAG / LACP) mismatch

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | warn / critical (by role and traffic) |
| Prediction | none — but found in minutes, at the moment the cable is plugged in |
| Physical check | No |
| Run mode | background *(Claude's view; D2 still open)* |
| Device actions | suggest only — fixing it is a config change (see ADR-54, proposed) |
| Status | draft |
| Version | 0.2 |
| Last changed | 2026-12-10 |
| Related rules | IF-01, IF-04, IF-15 |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.
> **Source:** owner's real site case, 10 Dec 2026 (see "Field case" below).

## What it means

The two ends of a link disagree about **link aggregation**. One end is set to
bundle ports into one logical link (a LAG, port-channel or "bond"). The other
end treats the port as a normal single port.

The light is on and the port shows **up**, but traffic does not pass. Ping fails.
Nothing on the switch side looks broken, which is why this takes a long time to
find by hand.

> 🎓 **Teacher note — what LACP does.** LACP (Link Aggregation Control Protocol,
> IEEE 802.1AX) lets both ends agree: "these cables are one logical link". Each
> end sends small hello frames called **LACPDUs**, every 1 or 30 seconds.
> If one end is set to LACP and **gets no answer**, it refuses to send normal
> traffic on that port. This is on purpose: it stops loops. So the port is up,
> but no data moves. That is exactly what happened at the site.

## Field case (10 Dec 2026)

- **Firewall:** LAN ports set as a LAG (aggregation). Only **one** cable connected.
- **Switch:** normal access port. No LACP. The team did not know the firewall's setup.
- **Symptom:** link up, **no ping**.
- **Fix:** configured the matching LAG on the switch port → traffic started.
- **What NA should have said:** *"The device on Gi1/0/24 is asking for link
  aggregation, but this port is not in a LAG. Configure a port-channel, or
  remove the LAG on the far end."*

## Data NA needs

| Data | Source | Why |
|---|---|---|
| Neighbour says "I am aggregating" | LLDP-EXT-DOT3-MIB `lldpXdot3RemLinkAggStatus` / `…PortId`, **or** LLDP-EXT-DOT1-V2-MIB `lldpV2Xdot1RemLinkAggStatus` / `…PortId` | Strong evidence **when present**. The far end announces it is in a LAG. See "When is this evidence available?" below. |
| Local port: in a LAG or not | IF-MIB `ifStackTable`; IEEE8023-LAG-MIB `dot3adAggPortAttachedAggID` | Is this port a member of any port-channel? |
| Local LACP state, if the port *is* in a LAG | IEEE8023-LAG-MIB `dot3adAggPortActorOperState`, `dot3adAggPortPartnerOperSystemID` | Partner ID = 0 means "nobody answering". |
| MAC learned from the neighbour | BRIDGE-MIB / Q-BRIDGE-MIB per port | No MAC learned = no real traffic (links to IF-15). |
| ARP entry for the neighbour's IP | ARP table on the gateway / L3 switch | Ping fails because ARP never completes. |
| Port traffic counters | IF-MIB in/out unicast and multicast | Only small, regular multicast in = LACPDUs and nothing else. |
| Syslog | Vendor pack maps the messages (e.g. "suspended", "LACP not enabled on remote port", "individual") | Direct reason, when the switch logs it. |
| **Optional, approval-gated:** short capture on the port (Tier B) | Frames with EtherType `0x8809`, destination `01:80:C2:00:00:02` | **Proof.** These are LACPDUs. Use when LLDP is off. |

If the far end does not send LLDP (some firewalls have it off by default), NA
cannot see the first row. Then the rule reports a **weaker** finding and
suggests the capture. It must say so; it must not guess.

### When is the "neighbour is aggregating" evidence available?

NA **never polls the far-end device**. It reads **our own switch's LLDP
neighbour table**, which the switch fills from the LLDP frames it receives.
SNMP counters on the far end don't matter, and neither does whether SNMP is on there.

All three must be true:

| # | Condition | If missing |
|---|---|---|
| 1 | Far end **sends LLDP** on that port | No neighbour entry at all |
| 2 | Far end **includes the Link Aggregation TLV** in its LLDP frames. This is optional. Many devices send it by default, but it can be turned off, and some devices never send it. | Neighbour entry exists, but no aggregation info |
| 3 | **Our switch exposes it over SNMP** | Visible only in the CLI (`show lldp neighbors detail`) |

**Two places in the MIB** (the vendor pack checks both):

| Standard | TLV | MIB object |
|---|---|---|
| Older (802.1AB-2005) | 802.3 TLV, OUI `00-12-0F` | LLDP-EXT-DOT3-MIB `lldpXdot3RemLinkAggStatus`, `lldpXdot3RemLinkAggPortId` |
| Newer (802.1AB-2009 onward) | moved to 802.1 TLV, OUI `00-80-C2`, subtype 7 | LLDP-EXT-DOT1-V2-MIB `lldpV2Xdot1RemLinkAggStatus`, `lldpV2Xdot1RemLinkAggPortId` |

**How to read it:** the status is a small bitmap — *capable* and *currently
aggregating*. Port ID = the far end's LAG (port-channel) number, or 0 when
not aggregating. "Capable" alone means nothing. Only "currently
aggregating" is evidence for this rule.

**Honest limit:** a far end with LACP set but **no partner** may report
"not aggregating", because its LAG is not up yet — which is exactly the field
case. Whether a device reports *configured* or *active* differs by vendor.
The vendor pack must record this, and the lab must test it with a real
firewall. Until it is tested, the rule treats "no MAC learned + only small
regular multicast + nothing else" as the main evidence, and LLDP as
supporting evidence when present.

## Trigger

| Level | Condition *(Claude's view — tune in lab)* |
|---|---|
| **critical** | Neighbour says "aggregating" (LLDP) **and** local port is not in any LAG **and** no MAC learned from that port for > 2 min |
| **critical** | Local port is in an LACP LAG **and** partner system ID = 0 (or port shows suspended / individual) for > 60 s **and** port role is uplink / firewall / trunk |
| warn | Neighbour says "aggregating", local port not in a LAG, but traffic flows (works today, breaks when a 2nd cable is added or the far end changes mode) |
| warn | Same as the 2nd critical row, on a user / access port |
| warn | Port up > 2 min, no MAC learned, **only** small regular multicast frames received, no LLDP from neighbour → "possible LAG mismatch, capture to confirm" |
| clear | Both ends agree (both in a LAG with a known partner, or neither in a LAG) and MACs are learned |

## What NA can do

- Compare **what the neighbour says** (LLDP) with **what this port is** (LAG member or not).
- Check if any MAC is learned on the port, and if the gateway has an ARP entry for the neighbour.
- Look at the traffic pattern: one small multicast frame every 1 s or 30 s, and nothing else, matches LACP hellos.
- For a port that *is* in a LAG: read the partner ID. Different partner IDs on members of one LAG = cables go to two different devices.
- If evidence is weak: **ask for approval** to capture the port for 60 s, and look for EtherType `0x8809`.

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | **Far end uses LACP, this port does not** (the field case) | LLDP: neighbour aggregating; local port in no LAG; no MAC learned; LACPDUs in capture | MAC learned and traffic flowing; LLDP says "not aggregating" |
| 2 | **This port uses LACP, far end does not** | Local port suspended / individual; partner ID = 0; switch syslog "LACP not enabled on remote port" | Partner ID present and matches the neighbour |
| 3 | **Static LAG ("mode on") one end, LACP the other end** | Local LAG static (sends no LACPDUs); neighbour aggregating but stuck waiting | Both ends LACP with a known partner |
| 4 | **Members of one LAG go to different devices** (no MLAG / stack) | Different partner system IDs across members | Same partner ID on all members |
| 5 | **Not a LAG problem** — wrong VLAN, NAC blocking, far-end interface shut | LLDP says "not aggregating"; VLAN differs from working ports; auth state unauthorized (see IF-15) | LLDP says "aggregating" |

## Prediction

None in the usual sense. But NA finds it **within minutes of the cable being
plugged in**, before anyone opens a ticket. At the site, finding it by hand
took far longer.

A **warn** finding (works now, mismatch present) is a real early warning: it
will break later, when a second cable is added or the far end is changed.

## Physical check

No. Everything needed is in LLDP, the LAG and MAC tables, and (if needed) a short capture.

## Recommended action

1. **Agree the design first:** should this link be a LAG or not? Ask the
   owner of the far-end device (here: the firewall team).
2. If it **should be** a LAG: create a port-channel on the switch with the
   **same mode** as the far end (LACP active/passive vs static) and add the port.
3. If it **should not** be a LAG: remove aggregation on the far end.
4. Verify: MAC learned on the port, ARP entry present, ping works, and (for
   LACP) partner ID shown on the switch.

NA recommends these steps. It does not change the config itself (ADR-54, proposed).

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-10 | First draft, from the owner's field case (firewall LAG, switch plain port) | Claude (draft) |
| 0.2 | 2026-12-10 | Added when LLDP aggregation info is available (3 conditions), the newer 802.1 MIB location, and the "configured vs active" limit. LLDP is now supporting evidence until lab-tested | Owner's question, written by Claude |
