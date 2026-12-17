"""MIB objects polled by the first SNMP collector (ADR-65).

Each entry is a *column*: the OID without the final index. A walk of the
column returns one value per interface, and the last number of each returned
OID is the ifIndex.

Why each object is here — the rule IDs are from docs/rules/interface/.
"""

from __future__ import annotations

# ── SNMPv2-MIB  system group — scalars, read with GET ────────────────────────
SYS_DESCR = "1.3.6.1.2.1.1.1.0"
SYS_OBJECT_ID = "1.3.6.1.2.1.1.2.0"       # vendor/model — picks the vendor pack
SYS_UPTIME = "1.3.6.1.2.1.1.3.0"          # reboot detection + device-side clock
SYS_NAME = "1.3.6.1.2.1.1.5.0"

SYSTEM_SCALARS: dict[str, str] = {
    "sys_descr": SYS_DESCR,
    "sys_object_id": SYS_OBJECT_ID,
    "sys_uptime": SYS_UPTIME,
    "sys_name": SYS_NAME,
}

# ── IF-MIB  ifTable (1.3.6.1.2.1.2.2.1) ──────────────────────────────────────
IF_TABLE = "1.3.6.1.2.1.2.2.1"
# ── IF-MIB  ifXTable (1.3.6.1.2.1.31.1.1.1) ──────────────────────────────────
IF_X_TABLE = "1.3.6.1.2.1.31.1.1.1"
# ── EtherLike-MIB  dot3StatsTable (1.3.6.1.2.1.10.7.2.1) ─────────────────────
DOT3_TABLE = "1.3.6.1.2.1.10.7.2.1"

# field name -> column OID.  Field names match IfCounters in ifmib.py.
INTERFACE_COLUMNS: dict[str, str] = {
    # identity
    "descr": f"{IF_TABLE}.2",                  # ifDescr
    "if_type": f"{IF_TABLE}.3",                # ifType (6 = ethernet, 161 = LAG)
    "name": f"{IF_X_TABLE}.1",                 # ifName  "Gi1/0/1"
    "alias": f"{IF_X_TABLE}.18",               # ifAlias — the port description
    # state  (IF-01 oper down, IF-02 flapping, IF-03 admin change)
    "admin_status": f"{IF_TABLE}.7",
    "oper_status": f"{IF_TABLE}.8",
    "last_change": f"{IF_TABLE}.9",            # TimeTicks of last state change
    # speed  (IF-05 speed downgrade, IF-09 utilisation)
    "speed_bps": f"{IF_TABLE}.5",              # ifSpeed — caps at 4.29 Gb/s
    "high_speed_mbps": f"{IF_X_TABLE}.15",     # ifHighSpeed — use this first
    # traffic, 64-bit  (IF-09 utilisation, IF-14 broadcast/multicast storm)
    "hc_in_octets": f"{IF_X_TABLE}.6",
    "hc_in_ucast": f"{IF_X_TABLE}.7",
    "hc_in_mcast": f"{IF_X_TABLE}.8",
    "hc_in_bcast": f"{IF_X_TABLE}.9",
    "hc_out_octets": f"{IF_X_TABLE}.10",
    "hc_out_ucast": f"{IF_X_TABLE}.11",
    "hc_out_mcast": f"{IF_X_TABLE}.12",
    "hc_out_bcast": f"{IF_X_TABLE}.13",
    # traffic, 32-bit fallback — only used when the HC column is missing
    "in_octets_32": f"{IF_TABLE}.10",
    "out_octets_32": f"{IF_TABLE}.16",
    # errors and drops, 32-bit only in IF-MIB  (IF-06, IF-07, IF-08)
    "in_discards": f"{IF_TABLE}.13",
    "in_errors": f"{IF_TABLE}.14",
    "out_discards": f"{IF_TABLE}.19",
    "out_errors": f"{IF_TABLE}.20",
    # counter reset marker — if it changes, the counters restarted
    "discontinuity_time": f"{IF_X_TABLE}.19",
    # EtherLike — many devices support it, some do not (then: null, never 0)
    "fcs_errors": f"{DOT3_TABLE}.3",           # CRC errors   (IF-06)
    "duplex_status": f"{DOT3_TABLE}.19",       # 1 unknown 2 half 3 full (IF-04)
}

ADMIN_OPER_STATUS = {
    1: "up", 2: "down", 3: "testing", 4: "unknown",
    5: "dormant", 6: "notPresent", 7: "lowerLayerDown",
}

DUPLEX_STATUS = {1: "unknown", 2: "half", 3: "full"}
