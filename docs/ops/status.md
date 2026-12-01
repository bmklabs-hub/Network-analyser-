# Network Analyser — Project Status

**Owner:** Murali Krishna Bonu
**Status date:** 30 Nov 2026 (wrap-up)
**Supersedes:** the 26 Nov status
**Sources:** `architecture/decisions.md` (ADR-01…40), `architecture/decisions-41-onward.md` (ADR-41…54), `architecture/decisions-55-onward.md` (ADR-55…57), `architecture/ml-engine-requirements.md`, `ops/agent-deployment-tiers.md`

> **Naming (ADR-47):** `na-agent` (was `wd-probe`), `na-controller` (was
> `wd-server`), `na-client` (was the old `wd-agent`). Docs use the new names.
> **The code still uses `wd-`** — the code rename is pending.

---

## 1. One-line summary

The product changed shape on 28 Nov (ADR-41). It is no longer a laptop that
captures during a site visit. It is a **permanent agent at every site** that
collects, analyses and keeps data on site. The design for this new shape is
written down (ADR-41…58). **Very little of it is built yet.**

---

## 2. What the product is now

| | Before 28 Nov | **From 28 Nov (ADR-41)** |
|---|---|---|
| Shape | Engineer visits with a laptop. Works in **sessions**. | **Permanent `na-agent`** at each site. Runs all the time. |
| Data sources | Wi-Fi capture; wired pcap planned | SNMP, gNMI, sFlow/NetFlow, syslog, LLDP/CDP, ARP/CAM, wired SPAN capture, wireless monitor capture |
| Where analysis runs | Reduce on probe, findings on server | **Everything in the agent** |
| Central server | Ingest + analysis + UI | `na-controller`: **management and UI only, no business logic** |
| What leaves the site | Small logs | Findings, rollups, logs, health. **Nothing raw, ever.** |

**Deployment tiers** (`ops/agent-deployment-tiers.md`):
- **Tier A** — management VLAN only: SNMP, gNMI, sFlow, syslog, topology, utilisation, errors, prediction. Estimated ~70% of the value.
- **Tier B** — + wired packet capture (SPAN/TAP), approval-gated per incident.
- **Tier C** — + wireless monitor capture, approval-gated per incident.

**Licence (ADR-55):** one licence per agent, which means per site. Price bands are set by measured endpoint count.

---

## 3. Built vs decided

| Area | Status |
|---|---|
| Wireless capture + tshark reduce + SQLite spool + CLI (old Phase 1-W) | ✅ Built |
| FastAPI ingest server, uploader, auth seam, session pages (old Phase 2) | ✅ Built 13 Oct, CI green |
| Server on its own VM, probe uploads over the LAN (ADR-32) | ✅ Built 19 Oct |
| `ZeekReducer` for wired pcap | 🟡 Stub — **progress since 26 Nov not recorded** |
| Code rename `wd-` → `na-` (ADR-47) | ⬜ Pending. Do it **before** the control channel is built. |
| Control channel: outbound-only, SSE down / POST up (ADR-42) | ⬜ Design only |
| Enrollment and three key pairs (ADR-43) | ⬜ Design only |
| Config / firmware channels (ADR-44) | ⬜ Design only |
| Four interfaces, standalone as a setting (ADR-45) | ⬜ Design only |
| Rule format, three states (ADR-48) | ⬜ Design only |
| Licence state machine, offline behaviour (ADR-49, ADR-55) | ⬜ Design only |
| Support layers L0–L3 (ADR-50) | ⬜ Design only |
| Tenant tree (ADR-51) | ⬜ Design only |
| Recommendations + verification loop, baselines (ADR-53) | ⬜ Design only |
| Passive discovery, bulk onboarding (ADR-56) | ⬜ Design only |
| Endpoint inventory privacy (ADR-57) | ⬜ Design only |
| **SNMP / gNMI / sFlow collectors (Tier A)** | ⬜ **Not started — no ADR yet for the first collector** |
| ML engine (ADR-58 proposed) | ⬜ Requirements drafted 30 Nov |

> 🎓 **About 80% of the built code survives the pivot** (ADR-41). The Envelope,
> spool, uploader, ingest and auth seam are unchanged. What is new is mostly
> *around* them, not *instead of* them.

---

## 4. Decisions since the last status (26 Nov)

| Date | ADR | In one line |
|---|---|---|
| 28 Nov | 41 | **The pivot:** analysis at the edge; controller is management only |
| 28 Nov | 42–45 | No inbound connections; three key pairs; two update channels; four interfaces |
| 28 Nov | 46–47 | Vendor cloud with no raw data; rename `wd-` → `na-` |
| 28 Nov | 48–50 | Rules as data with three states; offline licence; support is a menu, not a shell |
| 28 Nov | 51–53 | MSP tenant tree; approval-gated capture; verified recommendations and baselines |
| 28 Nov | 54 | *Proposed:* the agent recommends, it never changes config |
| 29 Nov | 55–57 | Licence per agent; analyse everything observed, poll only what is credentialed; endpoint inventory is personal data |
| 30 Nov | 58 | *Proposed:* ML runs in the agent; it produces evidence, rules decide (`architecture/ml-engine-requirements.md`) |

---

## 5. The lab

| Role | Machine | Detail |
|------|---------|--------|
| **Author** | MacBook | Chat with Claude, commit, push. No code runs here. |
| **Agent (today)** | Kali ThinkPad | TP-Link dongle (monitor) + Ethernet. zsh. Pull-only. |
| **Controller (today)** | `wd-server-lab` VM | Ubuntu 24.04 on Proxmox, `192.168.40.102`, port **8088**. Pull-only. |
| **Hypervisor** | `bmklab` (Proxmox) | NTP active; guest uses `kvm-clock` |
| **Wired capture box** | Lab server (1 GbE SPAN) | OS not installed yet |
| **Lab switch** | — | Needed for the first SNMP collector and the ML proof of concept |

Recommended for the agent VM: **PCI passthrough** of the capture NIC
(`ops/agent-deployment-tiers.md` §6).

---

## 6. Phase plan after the pivot — **Proposed, needs your approval**

The old phase list (1-W … 7) was written for the laptop shape. This is a
suggested re-ordering for the agent shape *(Claude's view)*.

| # | Phase | Why here |
|---|---|---|
| P0 | Finish `ZeekReducer` + seam test | Already in progress; the seam result informs everything after it |
| P1 | Code rename `wd-` → `na-` | Cheap now, expensive once the control channel and installers exist (ADR-47) |
| P2 | **First Tier A collector: SNMP (IF-MIB)** on the lab switch | ~70% of the value; ML and topology both need it |
| P3 | Rules engine with three states (ADR-48) + first findings | Every later feature produces findings through it |
| P4 | ML proof of concept: interface baseline in shadow mode | Needs P2 data (2–3 weeks of collection) and P3 |
| P5 | Control channel + enrollment (ADR-42, ADR-43) | Turns the lab setup into a real agent/controller pair |
| P6 | Discovery and topology (ADR-56) | LLDP/CDP + ARP/CAM, also from SNMP |
| P7 | Wireless × wired correlation | Still the unique value; needs P0 and P2 data |

Tip *(Claude's view)*: start P2 data collection **early**, even before P3 is
done. A baseline needs weeks of history, and that time can run in parallel.

---

## 7. Next steps (until the next wrap-up)

1. **Check where things really stand.** No work is recorded since 26 Nov.
   - Mac: `git log --oneline -10`, check CI.
   - VM: is the server a systemd service yet?
   - Zeek: was it installed and run by hand? Reduction ratio noted?
2. **Approve or change the phase plan in §6.**
3. **Accept, change or reject ADR-58** (ML in the agent).
4. Continue the `ZeekReducer` work (old two-week plan, Week 2).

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
| 9 | RTL8821AU dongle reports no MCS rates | 🟢 | Before `legacy_rate_drag` rule |
| 10 | Lab SPAN server OS not installed | 🟢 | Needed for Tier B work |
| 11 | Wired `dns.log` / `ssl.log` are sensitive | 🟠 | Keep fixtures to own lab traffic only |
| 12 | 🆕 Code still uses `wd-` names | 🟢 | P1 in §6 |
| 13 | 🆕 No ADR yet for the first SNMP collector (library, poll interval, MIBs) | 🟠 | Needed before P2 |
| 14 | 🆕 ADR-07 frontend choice (htmx) should be re-opened before UI work (ADR-51 note) | 🟢 | Before any UI work |
| 15 | 🆕 This status file went stale across the pivot and caused confusion (30 Nov) | 🟢 | Fixed by the wrap-up habit in §9 |

---

## 9. How this file is kept up to date — the "wrap-up" habit

At the end of a working session, say **"wrap-up"**. Claude then:

1. Reads this file, the ADR index files and any doc changed in the session.
2. Updates §1 (summary), §3 (built vs decided), §4 (new decisions),
   §7 (next steps) and §8 (open issues).
3. Moves the status date and the "Supersedes" line forward.
4. Marks anything it could not confirm as **"not confirmed"** rather than guessing.

**Rule:** if this file and the ADR log disagree, **the ADR log wins.** Fix this file.
