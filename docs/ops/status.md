# Network Analyser — Project Status

**Owner:** Murali Krishna Bonu
**Status date:** 10 Dec 2026 (wrap-up)
**Supersedes:** the 30 Nov status
**Sources:** `architecture/decisions.md` (ADR-01…40), `architecture/decisions-41-onward.md` (ADR-41…54), `architecture/decisions-55-onward.md` (ADR-55…57), `architecture/decisions-58-onward.md` (ADR-58…63), `architecture/decisions-64-onward.md` (ADR-64), `architecture/ml-engine-requirements.md`, `architecture/agent-service-architecture.md`, `ops/agent-deployment-tiers.md`, `rules/rule_index.md`

> **Naming (ADR-47):** `na-agent` (was `wd-probe`), `na-controller` (was
> `wd-server`), `na-client` (was the old `wd-agent`). Docs use the new names.
> **The code still uses `wd-`** — the code rename is pending.

> **Scope note (10 Dec):** this is the owner's personal learning and
> development project. **No employer is involved.** See open issue 16.

---

## 1. One-line summary

The design is far ahead of the code. Since 30 Nov the work was all design:
agent architecture (ADR-60…62), the database (ADR-63, accepted), sensor
hardware (ADR-64) and the **first rule catalog** (15 interface rules). **No
build progress has been recorded since 26 Nov.**

---

## 2. What the product is now

| | Before 28 Nov | **From 28 Nov (ADR-41)** |
|---|---|---|
| Shape | Engineer visits with a laptop. Works in **sessions**. | **Permanent `na-agent`** at each site. Runs all the time. |
| Data sources | Wi-Fi capture; wired pcap planned | SNMP, gNMI, sFlow/NetFlow, syslog, LLDP/CDP, ARP/CAM, wired SPAN capture, wireless monitor capture |
| Where analysis runs | Reduce on probe, findings on server | **Everything in the agent** |
| Central server | Ingest + analysis + UI | `na-controller`: **management and UI only, no business logic** |
| What leaves the site | Small logs | Findings, rollups, logs, health. **Nothing raw** (ADR-59 proposes an opt-in exception for counters) |

**Agent shape (proposed, 1 Dec):** one modular Python program, not
microservices (ADR-60). Layers with no circular imports, checked in CI
(ADR-61). Shipped as a locked-down Debian VM image, no SSH, A/B OS slots
(ADR-62). PostgreSQL inside (ADR-63, **accepted**).

**Deployment tiers** (`ops/agent-deployment-tiers.md`):
- **Tier A** — management VLAN only: SNMP, gNMI, sFlow, syslog, topology, utilisation, errors, prediction. Estimated ~70% of the value.
- **Tier B** — + wired packet capture (SPAN/TAP), approval-gated per incident.
- **Tier C** — + wireless monitor capture, approval-gated per incident. Uses **our own listen-only sensor** (ADR-64, proposed).

**Licence (ADR-55):** one licence per agent, which means per site. Price bands are set by measured endpoint count.

---

## 3. Built vs decided

| Area | Status |
|---|---|
| Wireless capture + tshark reduce + SQLite spool + CLI (old Phase 1-W) | ✅ Built |
| FastAPI ingest server, uploader, auth seam, session pages (old Phase 2) | ✅ Built 13 Oct, CI green |
| Server on its own VM, probe uploads over the LAN (ADR-32) | ✅ Built 19 Oct |
| `ZeekReducer` for wired pcap | 🟡 Stub — **progress since 26 Nov not confirmed** |
| Code rename `wd-` → `na-` (ADR-47) | ⬜ Pending. Do it **before** the control channel is built. |
| Spool moves from SQLite to PostgreSQL (ADR-63) | ⬜ Decided 1 Dec, not started |
| Control channel, enrollment, update channels (ADR-42…44) | ⬜ Design only |
| Agent process layout + CI import check (ADR-60, ADR-61) | ⬜ Design only (proposed) |
| Appliance image, A/B slots (ADR-62) | ⬜ Design only (proposed) |
| Rule format, three states (ADR-48) | ⬜ Design only |
| **Rule catalog — Interface family (IF-01…IF-15)** | 📝 **Written 5–6 Dec, status draft** (`rules/`) |
| Rule families L2, NS, L3, DEV, WF, XD | ⬜ Planned in `rules/rule_index.md` |
| Vendor packs | 📝 Approach written (`rules/_vendor-packs.md`) |
| Licence, support layers, tenant tree, recommendations, discovery, privacy (ADR-49…57) | ⬜ Design only |
| **SNMP / gNMI / sFlow collectors (Tier A)** | ⬜ **Not started — no ADR yet for the first collector** |
| ML engine (ADR-58 proposed) | ⬜ Requirements drafted 30 Nov |
| Own Wi-Fi sensor (ADR-64 proposed) | ⬜ Lab adapter shortlist only |

> 🎓 **About 80% of the built code survives the pivot** (ADR-41). The Envelope,
> uploader, ingest and auth seam are unchanged. The spool's database changes
> (ADR-63), but behind the same store interface.

---

## 4. Decisions since the last status (30 Nov)

| Date | Item | In one line | Status |
|---|---|---|---|
| 30 Nov | ADR-59 | Customers may opt in to share counters and learning data; endpoint data never leaves | Proposed |
| 1 Dec | ADR-60 | Modular monolith, not microservices; collectors versus consumers | Proposed |
| 1 Dec | ADR-61 | Module graph is acyclic, CI enforces it; approval gate is the only door to capture | Proposed |
| 1 Dec | ADR-62 | Appliance: minimal Debian, systemd isolation, no SSH, OS-as-firmware with A/B slots | Proposed |
| 1 Dec | ADR-63 | **PostgreSQL on every agent; TimescaleDB deferred; pin the Postgres major version** | ✅ Accepted |
| 5 Dec | ADR-64 | Own listen-only Wi-Fi sensor, not repurposed vendor APs; locked channels by default | Proposed |
| 5–6 Dec | Rules | Rule catalog started: one file per rule, family-wise `rules/rule_index.md`, 15 IF rules | Draft |
| 6 Dec | Rules D1 | Error thresholds: > 0 = info, > 100 = alert (per 15-min window); tune in pilot deployments | Owner decision |
| 6 Dec | Rules D2 | Some rules run in the background, some on demand — split to be discussed | Owner decision (open) |
| 6 Dec | Rules D3 | NA never runs a service-interrupting command by itself; with approval it may (fits ADR-50, ADR-52) | Owner decision |
| 6 Dec | Rules D4 | Vendor packs (same approach as MV Controller); rules stay vendor-neutral | Owner decision |

---

## 5. The lab

| Role | Machine | Detail |
|------|---------|--------|
| **Author** | MacBook | Chat with Claude, commit, push. No code runs here. |
| **Agent (today)** | Kali ThinkPad | TP-Link dongle (monitor) + Ethernet. zsh. Pull-only. |
| **Controller (today)** | `wd-server-lab` VM | Ubuntu 24.04 on Proxmox, `192.168.40.102`, port **8088**. Pull-only. |
| **Hypervisor** | `bmklab` (Proxmox) | NTP active; guest uses `kvm-clock` |
| **Wired capture box** | Lab server (1 GbE SPAN) | OS not installed yet |
| **Lab switch** | — | Needed for the first SNMP collector, IF rules and the ML proof of concept |
| **Wi-Fi 6E / 7 adapter** | — | Not bought. Shortlist in ADR-64 (ALFA AWUS036AXML first choice) |

Recommended for the agent VM: **PCI passthrough** of the capture NIC
(`ops/agent-deployment-tiers.md` §6).

---

## 6. Phase plan after the pivot — **Proposed, needs your approval**

*(Claude's view.)* Unchanged since 30 Nov, with the rules catalog now feeding P3.

| # | Phase | Why here |
|---|---|---|
| P0 | Finish `ZeekReducer` + seam test | Already in progress; the seam result informs everything after it |
| P1 | Code rename `wd-` → `na-` | Cheap now, expensive once the control channel and installers exist (ADR-47) |
| P2 | **First Tier A collector: SNMP (IF-MIB)** on the lab switch | ~70% of the value; IF rules, ML and topology all need it |
| P3 | Rules engine with three states (ADR-48) + **first IF rules** (start with IF-01, IF-02, IF-06) | Every later feature produces findings through it; rules are already written |
| P4 | ML proof of concept: interface baseline in shadow mode | Needs P2 data (2–3 weeks of collection) and P3 |
| P5 | Control channel + enrollment (ADR-42, ADR-43) | Turns the lab setup into a real agent/controller pair |
| P6 | Discovery and topology (ADR-56) | LLDP/CDP + ARP/CAM, also from SNMP |
| P7 | Wireless × wired correlation | Still the unique value; needs P0 and P2 data |

Tip *(Claude's view)*: start P2 data collection **early**. A baseline needs
weeks of history, and that time can run in parallel with P3.

---

## 7. Next steps (until the next wrap-up)

1. **Check where the code really stands.** Nothing confirmed since 26 Nov.
   - Mac: `git log --oneline -10`, check CI.
   - VM: is the server a systemd service yet?
   - Zeek: installed and run by hand? Reduction ratio noted?
2. **Approve or change the phase plan in §6.**
3. **Decide the proposed ADRs:** 58 (ML in agent), 59 (opt-in data sharing —
   largest sales impact), 60–62 (agent shape), 64 (own sensor).
4. **Write the ADR for the first SNMP collector** (library, poll interval, MIB
   list). It unblocks P2, the IF rules and the ML baseline.
5. **Rule questions:** background vs on-demand split (D2); who sets the
   interface role; which vendor pack first.
6. Add ADR-64 to the master index in `decisions.md` (manual step).

---

## 8. Open issues

| # | Issue | Severity | Status |
|---|-------|----------|--------|
| 1 | No TLS between probe and server — token in clear text on the LAN | 🟠 lab / 🔴 outside | Later. ADR-42/43 replace this design anyway. |
| 2 | Server runs from a shell, not systemd | 🟠 | **Not confirmed** since 26 Nov |
| 3 | Empty-state page hardcodes `:8000` | 🟠 | **Not confirmed** |
| 4 | tshark tests error instead of skip | 🟠 | **Not confirmed** |
| 5 | Default port 8000 collides with other services | 🟢 | Needs an ADR, later |
| 7 | Probe credential is a hand-copied shared secret | 🟢 now / 🔴 first customer | Replaced by enrollment (ADR-43) |
| 8 | `docs/decisions.md` in the repo duplicates the Project ADR log | 🟢 | Decide which is the master copy |
| 9 | RTL8821AU dongle reports no MCS rates | 🟢 | Before `legacy_rate_drag` rule; ADR-64 shortlist replaces it |
| 10 | Lab SPAN server OS not installed | 🟢 | Needed for Tier B work |
| 11 | Wired `dns.log` / `ssl.log` are sensitive | 🟠 | Keep fixtures to own lab traffic only |
| 12 | Code still uses `wd-` names | 🟢 | P1 in §6 |
| 13 | No ADR yet for the first SNMP collector (library, poll interval, MIBs) | 🟠 | Needed before P2 — §7 step 4 |
| 14 | ADR-07 frontend choice (htmx) should be re-opened before UI work | 🟢 | Before any UI work |
| 15 | Status file went stale across the pivot (30 Nov) | 🟢 | Fixed by the wrap-up habit in §9 |
| 16 | 🆕 ADR-64 open question mentions Quantum AP firmware and raising it with a PLM. **This is a personal project; no employer is involved.** | 🟠 | Reword or drop that open question when ADR-64 is decided |
| 17 | 🆕 ADR-64 not yet in the master index in `decisions.md` | 🟢 | Manual step, §7 step 6 |
| 18 | 🆕 Rule thresholds are starting guesses; 0 / 100 count may not fit busy uplinks | 🟢 | Check with real data in pilot / lab (rules D1) |
| 19 | 🆕 `architecture/rules.md` is now only a pointer to `rules/` | 🟢 | Keep as pointer; edit rules only in `rules/` |

---

## 9. How this file is kept up to date — the "wrap-up" habit

At the end of a working session, say **"wrap-up"**. Claude then:

1. Reads this file, the ADR index files and any doc changed in the session.
2. Updates §1 (summary), §3 (built vs decided), §4 (new decisions),
   §7 (next steps) and §8 (open issues).
3. Moves the status date and the "Supersedes" line forward.
4. Marks anything it could not confirm as **"not confirmed"** rather than guessing.

**Rule:** if this file and the ADR log disagree, **the ADR log wins.** Fix this file.
