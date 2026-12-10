# Common Data Guards — apply to every rule

**Last changed:** 2026-12-06

These checks run **before** any rule looks at the data. They stop false
alarms caused by bad or missing data.

## Three states, not two

Every rule reports one of:

| State | Meaning |
|---|---|
| `fired` | The problem is present. |
| `clear` | We have good data, and the problem is not present. |
| `unavailable` | We don't have enough good data to say. **Never shown as "all good".** |

## Guards

| Guard | Why |
|---|---|
| Use 64-bit `ifHC*` counters where possible | 32-bit counters wrap (restart from zero) very fast on 1G+ links. |
| Detect and correct a 32-bit counter wrap | Older devices may only have 32-bit counters. |
| Check `sysUpTime` before computing a rate | A reboot resets counters. Drop that interval. |
| Never fill a polling gap with zero | Missing data → `unavailable`, not "no traffic". |
| Skip ports with `ifAdminStatus = down` | They are switched off on purpose. Only IF-03 watches admin changes. |
| Start a new baseline when link speed changes | Old "normal" no longer applies. |
| Tag the interface role (uplink / trunk / AP / server / user) | Severity depends on role. An uplink down is critical; a user port down is info. |
| Use rates, not raw counts | 100 errors on a busy uplink is tiny; on a quiet port it is serious. |

## Threshold policy (owner decision D1, 2026-12-06)

| Error count | Result |
|---|---|
| 0 | clear |
| > 0 | `info` — recorded and visible, no alert |
| > 100 | alert (`warn`) |

- **Count new errors in a time window, not the total counter.** Counters only
  go up, so the total would stay above 100 for ever.
  *(Claude's view: start with a 15-minute window.)*
- **Every threshold is a parameter, not code** (ADR-37). It can change
  without a software release.
- **Tune during friendly (pilot) deployments.** Record what is normal at real
  sites, then change the numbers. Note each change in the rule's change log.
- *(Claude's view, for the pilot to check:)* 100 errors is a lot on a quiet
  user port but tiny on a busy 10G uplink. Show the error **rate** next to the
  count. If the pilot proves it's needed, add a rate trigger later.

## Action safety (owner decision D3, 2026-12-06)

Some fixes change a device: bounce a port, re-enable an err-disabled port, run
a cable test (TDR), change a config.

| Action type | Example | What NA may do |
|---|---|---|
| Read only | poll counters, read logs, read MAC table | Run by itself, any time |
| Interrupts service | port bounce, cable test, re-enable port, config change | **Never by itself.** Only after approval. |

Rules for an approved action (from ADR-52 and ADR-50):
- Picked from a **fixed menu** of actions. Never a free command line.
- Approval is **signed**, **scoped** (which device, which port), **time-limited**,
  and states the reason, the requester and the approver.
- The agent enforces the expiry itself.
- Every action is recorded, and the customer can read the record.

## Evidence rule

Every finding must carry its **evidence**: the numbers, time window and
source behind it. Each possible cause shows evidence **for** and **against**.
