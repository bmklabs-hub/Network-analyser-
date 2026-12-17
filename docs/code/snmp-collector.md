# SNMP collector — how to run it (ADR-65)

**Phase:** P2 · **Code:** `src/wd_probe/collectors/snmp/` · **Tests:** `tests/test_snmp_collector.py`

## What it does

Every 60 s it asks each switch for interface counters and state over SNMPv3.
It writes **one `if_sample` per interface per poll** (rates, utilisation,
error counts, up/down) and **one `snmp_device_poll`** (did the switch answer?)
into the spool.

## 1. On the switch — a read-only SNMPv3 user

Give the agent a user that can read **only** the MIBs it needs.

Example for Cisco IOS-XE *(Claude's view — check the exact syntax and the
SHA-2 support on your model and software version)*:

```
snmp-server view NA-VIEW 1.3.6.1.2.1.1   included   ! system
snmp-server view NA-VIEW 1.3.6.1.2.1.2   included   ! ifTable
snmp-server view NA-VIEW 1.3.6.1.2.1.31  included   ! ifXTable
snmp-server view NA-VIEW 1.3.6.1.2.1.10.7 included  ! EtherLike
snmp-server group NA-RO v3 priv read NA-VIEW
snmp-server user na-ro NA-RO v3 auth sha <AUTH-PASS> priv aes 128 <PRIV-PASS>
snmp-server group NA-RO v3 priv access <ACL-allowing-only-the-agent>
```

On older Cisco software, `auth sha` means SHA-1. Then set
`auth_protocol = "sha"` in the targets file.

## 2. On the agent (Kali today)

```bash
git pull
pip install -e ".[dev]"                     # pulls in pysnmp
mkdir -p ~/.wd-probe
cp config/snmp-targets.example.toml ~/.wd-probe/snmp-targets.toml
# edit host / username / protocols

export NA_SNMP_LAB_AUTH='...'               # keys only in the environment
export NA_SNMP_LAB_PRIV='...'

wd-probe snmp check                         # reads the file, no network
wd-probe snmp poll --once -v                # one poll, see what happens
wd-probe snmp poll -v                       # keep polling, Ctrl-C to stop
wd-probe snmp show                          # latest samples
```

The first poll always shows `first_poll` (nothing to compare with yet). Rates
appear from the second poll, 60 s later.

## 3. What the "unavailable" reasons mean

| Reason | Meaning |
|---|---|
| `first_poll` | No earlier reading for this interface yet |
| `device_rebooted` | sysUpTime went backwards |
| `counters_reset` | Counters were cleared (`clear counters`) or a 64-bit counter went down |
| `bad_interval` | The device clock did not move between polls |

Unavailable is **never** shown as zero (ADR-48).

## 4. Common errors

| Message | Likely cause |
|---|---|
| `No SNMP response received before timeout` | Wrong IP/port, ACL, firewall, or wrong user name on some platforms |
| `Wrong SNMP PDU digest` | Wrong auth key or auth protocol |
| `Decryption error` / `unknownUserName` | Wrong privacy key/protocol, or user not created |

## 5. Tested so far

- 42 unit tests with a fake device (no network)
- Real pysnmp client against `snmpsim` with SNMPv3 SHA-256 / AES-128 —
  walk, parsing, wrong-key error
- **Not yet tested on a real switch.** That is the next step.
