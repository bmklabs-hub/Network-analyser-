# IF-17 · `if_stack_fault` — Switch stack problem (stack link, member or split)

| Field | Value |
|---|---|
| Family | Interface (IF) |
| Severity | warn / critical |
| Prediction | medium — a broken stack ring is an early warning before a full split |
| Physical check | Sometimes (stack cable seating, member power) |
| Run mode | background *(Claude's view; D2 still open)* |
| Device actions | suggest only; a member reload is approval-only (owner decision D3) |
| Status | draft |
| Version | 0.1 |
| Last changed | 2026-12-11 |
| Related rules | IF-01, IF-02, IF-13, IF-16 |

> Common data checks: see [`../_common-guards.md`](../_common-guards.md).
> Items marked *(Claude's view)* are suggestions, not decisions.
> Vendor names for MIBs and log messages live in the vendor pack (`../_vendor-packs.md`). Names below are examples.

## What it means

Several switches are joined by stack cables and work as **one logical switch**
(one management IP, one config). One switch is the **master** (also called
active or conductor). The stack cables form a **ring**: if one cable fails,
traffic goes the other way round.

Problems this rule finds:

| Problem | What users feel |
|---|---|
| **Ring broken** — one stack link down | Nothing yet. But there is no backup path, and stack bandwidth is lower. **The next failure splits the stack.** |
| **Stack link flapping** | Short drops, MAC table churn, slow network |
| **Member down / removed** | Every port on that member goes down: users, APs, phones, uplinks |
| **Member not joining** (firmware or license mismatch, member number conflict) | A new or replaced switch sits there with all ports dead |
| **Master switchover** | A few seconds to minutes of disruption; sometimes unplanned |
| **Stack split ("split-brain")** | Two halves each think they are the master, with the **same IP and MAC**. ARP and MAC tables upstream jump between them. Very confusing outages. |

> 🎓 **Teacher note:** a stack is like a ring of fibre between floors. One cut
> fibre, and traffic goes the other way — nobody notices. That is exactly why
> it is dangerous: the network keeps working, so nobody fixes it, until the
> second cut. A good monitoring tool shouts at the **first** cut.

## Data NA needs

| Data | Example source | Why |
|---|---|---|
| Stack members, role (master / member / standby), state (ready / removed / version-mismatch / provisioned) | Cisco `CISCO-STACKWISE-MIB` `cswSwitchState`, `cswSwitchRole`; other vendors via the vendor pack | Who is in the stack and healthy |
| Stack port status per member | Cisco `cswStackPortOperStatus`; vendor pack | Which stack link is down |
| Ring redundancy | Cisco `cswRingRedundant` (true / false) | Is the ring complete? |
| Stack traps | Cisco `cswStackPortChange`, `cswStackNewMaster`, `cswStackMemberRemoved`, `cswStackMismatch` | Immediate events, between polls |
| Syslog | e.g. Cisco `%STACKMGR-…` messages; vendor pack maps others | Reason text (link change, removed, mismatch) |
| Member hardware list | ENTITY-MIB (each member is a chassis entry) | Members that disappear from the list |
| Software version per member | ENTITY-MIB `entPhysicalSoftwareRev` or vendor MIB | Firmware mismatch |
| Ports per member | IF-MIB (interface names like `Gi2/0/x` = member 2) | Many ports down on one member = member down |
| Upstream view | ARP / MAC tables and LLDP on the upstream switch or router | Split-brain sign: the stack's MAC / IP seen on two ports, or two LLDP neighbours with the same name |

If the switch does not expose stack data over SNMP, the rule reports
`unavailable` for the stack-specific checks. It can still find a **member
down** from "all ports on member 2 went down together".

## Trigger

| Level | Condition *(Claude's view — tune in lab)* |
|---|---|
| **critical** | Member state not ready / removed, **or** member missing from the list it was in yesterday |
| **critical** | Member stuck not joining (version / license mismatch, member number conflict) for > 5 min |
| **critical** | **Split-brain signs:** two masters reported, **or** stack MAC / IP seen on two upstream ports, **or** ARP for the stack IP flapping between two ports |
| warn | Ring not redundant (one stack link down) for > 2 min |
| warn | Stack port flapping: ≥ 3 changes in 10 min (same idea as IF-02) |
| warn | Master switchover with no change ticket / maintenance window |
| info | Planned master switchover (inside a maintenance window), or a new member joined |
| clear | All members ready, ring redundant, one master, no stack port change for 30 min |

## What NA can do

- Keep the **expected stack shape** (members, serial numbers, versions, ring
  complete) as a baseline, and compare every poll against it.
- Point to the **exact stack cable**: "member 2, stack port 1 ↔ member 3, stack port 2".
- For a member down: list everything that lost service — users, APs, phones,
  uplinks — using LLDP and the MAC table from before the failure.
- Watch the **upstream switch** for split-brain signs, because a split stack
  may not report itself correctly.
- Check LAGs that span stack members (cross-stack port-channels). After a split,
  members of one LAG suddenly have **different partners** — see IF-16 cause 4.

## Possible causes (ranked)

| # | Cause | Evidence for | Evidence against |
|---|---|---|---|
| 1 | **Stack cable loose or faulty** | One stack port down or flapping; both members still up | All stack ports up |
| 2 | **Member lost power / hardware fault** | Member missing; **all** its ports down at the same time; PoE devices on it lost (IF-13); PSU alarm | Member still in the list and ready |
| 3 | **Firmware / license mismatch** | New or replaced member; state = version mismatch; its version differs from the master | All versions equal |
| 4 | **Member crash / reload** | Member uptime reset; crash log in syslog; member comes back on its own | No uptime reset |
| 5 | **Member number or priority conflict after a swap (RMA)** | Member just replaced; duplicate member number; unexpected master | No recent swap |
| 6 | **Stack split** | Two stack links down (ring cut in two places); two masters; stack MAC / IP on two upstream ports | Only one stack link down; one master |

## Prediction

**Medium.** The best early warning is **"ring not redundant"**: the stack still
works, but one more failure will split it or cut off members. A stack port
that flaps is also an early sign of a failing cable. A sudden power loss
cannot be predicted.

## Physical check

Sometimes. Reseating or replacing a stack cable, or checking a member's power,
needs a person on site. A firmware mismatch or number conflict can be fixed remotely.

## Recommended action

1. **Ring broken:** reseat or replace the named stack cable soon, before a second failure.
2. **Member down:** check power and the member's LEDs; check the stack cables on both sides of it.
3. **Member not joining:** match the firmware to the master (many vendors can
   auto-upgrade a new member); check the member number and priority.
4. **Split-brain:** treat as an outage. Fix the stack cables, then reload the
   half that should not be master. **A reload interrupts service, so NA does it
   only after approval** (owner decision D3).
5. **Unplanned switchover:** look for the reason (crash log, power) on the old master.

## Change log

| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | 2026-12-11 | First draft, owner request: stacking rule in the IF family | Claude (draft) |
