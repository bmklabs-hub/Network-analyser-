# Rule Index — Network Analyser

**Last updated:** 2026-12-11
**Owner:** Murali Krishna

This is the **single list of every rule**, grouped by family. Each rule has
its own file. Open the link to see the full rule.

> Items marked *(Claude's view)* are suggestions, not decisions.

---

## How to read this index

| Column | Meaning |
|---|---|
| **ID** | Family prefix + number, e.g. `IF-02`. Never reused, even if the rule is retired. |
| **Rule name** | The short name the code and UI use. |
| **Severity** | `info`, `warn` or `critical`. |
| **Prediction** | Can NA warn *before* users feel it? `none` / `low` / `medium` / `high`. |
| **Physical check** | Does a person usually need to go on site? |
| **Status** | `draft` → `review` → `approved` → `active` → `retired`. |

Shared files:
- [`_template.md`](_template.md) — the shape every rule file must follow
- [`_common-guards.md`](_common-guards.md) — data checks, threshold policy and action safety for all rules
- [`_vendor-packs.md`](_vendor-packs.md) — how vendor differences are kept out of rules

---

## Families

| Prefix | Family | Folder | Rules | Status |
|---|---|---|---|---|
| `IF` | Interface (Layer 1 / port) | `interface/` | 17 | draft |
| `L2` | Layer 2 (STP, MAC, VLAN, loops) | `layer2/` | 0 | planned |
| `NS` | Network services (ARP, DHCP, DNS) | `services/` | 0 | planned |
| `L3` | Layer 3 (routing, gateway, MTU) | `layer3/` | 0 | planned |
| `DEV` | Device health (CPU, memory, PSU, fan, reboot) | `device/` | 0 | planned |
| `WF` | Wi-Fi (RF, roaming, airtime) | `wifi/` | 0 | planned — ideas in design v0.1–v0.3 |
| `XD` | Cross-domain (wired + Wi-Fi together) | `cross-domain/` | 0 | planned — ideas in design v0.3 §7.3 |

*(Claude's view on the order: IF → L2 → NS → L3 → DEV → WF → XD.)*

---

## IF — Interface rules

| ID | Rule name | What it detects | Severity | Prediction | Physical check | Status |
|---|---|---|---|---|---|---|
| [IF-01](interface/IF-01-if_oper_down.md) | `if_oper_down` | Port down | warn → critical (by role) | none | Sometimes | draft |
| [IF-02](interface/IF-02-if_flapping.md) | `if_flapping` | Port keeps going up and down | warn / critical | low–medium | Yes, often | draft |
| [IF-03](interface/IF-03-if_admin_change.md) | `if_admin_change` | Someone shut / no-shut a port | info | none | No | draft |
| [IF-04](interface/IF-04-if_speed_duplex_mismatch.md) | `if_speed_duplex_mismatch` | Two ends disagree on speed or duplex | info / warn | none | Sometimes | draft |
| [IF-05](interface/IF-05-if_speed_downgrade.md) | `if_speed_downgrade` | 1G port running at 100M | warn | medium | Yes | draft |
| [IF-06](interface/IF-06-if_crc_errors.md) | `if_crc_errors` | CRC / FCS input errors | info / warn | **high** | Yes | draft |
| [IF-07](interface/IF-07-if_output_drops.md) | `if_output_drops` | Output discards (congestion) | warn | medium | No | draft |
| [IF-08](interface/IF-08-if_input_drops.md) | `if_input_drops` | Input discards | warn | low | No | draft |
| [IF-09](interface/IF-09-if_high_utilisation.md) | `if_high_utilisation` | Link nearly full | warn / critical | **high** | No | draft |
| [IF-10](interface/IF-10-if_optic_power.md) | `if_optic_power` | SFP light level / temperature out of range | warn / critical | **high** | Yes | draft |
| [IF-11](interface/IF-11-if_err_disabled.md) | `if_err_disabled` | Switch blocked the port | critical | none | Sometimes | draft |
| [IF-12](interface/IF-12-if_unidirectional.md) | `if_unidirectional` | Traffic flows one way only | critical | low | Yes | draft |
| [IF-13](interface/IF-13-if_poe_fault.md) | `if_poe_fault` | PoE power denied or overloaded | warn / critical | medium | Sometimes | draft |
| [IF-14](interface/IF-14-if_bcast_mcast_storm.md) | `if_bcast_mcast_storm` | Broadcast / multicast storm on a port | critical | medium | No | draft |
| [IF-15](interface/IF-15-if_up_no_mac.md) | `if_up_no_mac` | Port up, but no MAC learned | warn | none | Sometimes | draft |
| [IF-16](interface/IF-16-if_lag_mismatch.md) | `if_lag_mismatch` | One end uses a LAG / LACP, the other doesn't — link up, no traffic | warn / critical | none (found in minutes) | No | draft |
| [IF-17](interface/IF-17-if_stack_fault.md) | `if_stack_fault` | Stack link down / ring broken, member down or not joining, master switchover, stack split | warn / critical | medium | Sometimes | draft |

**Related rules (one predicts another):**
- IF-06 (CRC) and IF-10 (optic power) are early warnings for IF-02 (flapping) and IF-05 (downgrade).
- IF-13 (PoE) and IF-15 (no MAC) together explain many "devices did not come back after power restore" cases.
- IF-14 (storm) often comes with an L2 loop rule (planned).
- IF-15 (no MAC) is often the first visible sign of IF-16 (LAG mismatch). IF-16 explains *why*.
- IF-17 (stack): a member down shows as many IF-01 (port down) at once. A stack split breaks cross-stack LAGs (IF-16 cause 4).

---

## L2 — Layer 2 rules *(planned)*

Ideas to write: STP topology change storm · MAC flapping between ports ·
VLAN mismatch on trunk · loop detection.

## NS — Network services rules *(planned)*

Ideas to write: duplicate IP · ARP storm · DHCP pool nearly full · DHCP no
offer · rogue DHCP server · DNS slow / failing.

## L3 — Layer 3 rules *(planned)*

Ideas to write: gateway unreachable · routing neighbour down (OSPF/BGP) ·
asymmetric routing · MTU black hole.

## DEV — Device health rules *(planned)*

Ideas to write: high CPU / memory · high temperature · fan / PSU failure ·
unexpected reboot (`sysUpTime` reset).

## WF — Wi-Fi rules *(planned)*

Ideas from design v0.1–v0.3: low SNR · weak signal · sticky client ·
excessive roaming · co-channel congestion · airtime saturation · high retry rate.

## XD — Cross-domain rules *(planned)*

Ideas from design v0.3 §7.3: RF causes TCP retransmits · roam breaks session ·
"it isn't the Wi-Fi" · "it is the Wi-Fi".

---

## How to add a new rule

1. Pick the family. Take the **next free number** in that family (never reuse an old one).
2. Copy [`_template.md`](_template.md) to `<folder>/<ID>-<rule_name>.md`.
   Example: `interface/IF-16-if_mtu_mismatch.md`.
3. Fill every section. If you don't know something yet, write `TBD` — don't delete the section.
4. Add one row to that family's table in this index, with status `draft`.
5. Add a line to the rule's change log.

## How to add a new family

1. Choose a short prefix (2–3 capital letters) that isn't used yet.
2. Create the folder.
3. Add a row to the **Families** table above.
4. Add a new section `## <PREFIX> — <Family> rules` with an empty rules table.
5. Add rules using the steps above.

## How to change a rule

1. Edit only that rule's file.
2. Raise the version (0.1 → 0.2) and add a line to its change log: what changed and why.
3. If severity, prediction or status changed, update the row in this index too.

---

## Decisions — owner, 2026-12-06

| # | Topic | Decision | Where it is applied |
|---|---|---|---|
| D1 | **Error thresholds** | Start at **0**: any error is recorded. **Above 100** errors → alert. Tune with real numbers during friendly (pilot) customer deployments. | [`_common-guards.md`](_common-guards.md) §Threshold policy · IF-04 · IF-06 |
| D2 | **Run mode** | Some rules run in the **background** with no human. Some are run **on demand** by an engineer / admin. **Which rule is which: to be discussed.** | `Run mode` field added to [`_template.md`](_template.md) |
| D3 | **Actions on devices** | NA **never** runs a command that interrupts service on its own. **With approval**, NA may run it. Matches ADR-52 (approval-gated) and ADR-50 (fixed menu, no shell). | [`_common-guards.md`](_common-guards.md) §Action safety · IF-02 · IF-11 · IF-15 |
| D4 | **Vendor support** | Use **vendor packs**, the same approach as MV Controller. Rules stay vendor-neutral. | [`_vendor-packs.md`](_vendor-packs.md) |

## Open questions

1. **Run mode (D2):** which rules run in the background, which on demand?
   *(Claude's view to start the talk: all IF rules only read counters, so
   they can run in the background. On-demand = deeper checks an engineer asks
   for, e.g. "run a cable test", "capture this port for 5 min".)*
2. **Interface role:** who sets it — auto (from LLDP: "far end is an AP") or the
   engineer? *(Claude's view: auto-guess, engineer confirms.)*
3. **First vendor pack:** Cisco, Aruba, Ruckus, or the lab switch first?
