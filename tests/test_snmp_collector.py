"""SNMP collector tests (ADR-65). No switch, no network: a FakeSnmpClient
holds the device's answers in a dict, and each test changes a few numbers."""

from __future__ import annotations

import ast
import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from wd_probe.collectors.snmp import oids
from wd_probe.collectors.snmp.client import SnmpClient, SnmpError
from wd_probe.collectors.snmp.config import ConfigError, load_targets
from wd_probe.collectors.snmp.ifmib import build_snapshot
from wd_probe.collectors.snmp.poller import TargetPoller
from wd_probe.collectors.snmp.rates import (
    COUNTERS_RESET,
    DEVICE_REBOOTED,
    FIRST_POLL,
    WRAP_32,
    counter_delta,
    interval_samples,
)
from wd_probe.contracts import SampleType
from wd_probe.spool import Spool

T0 = datetime(2026, 12, 17, 10, 0, tzinfo=timezone.utc)
COL = oids.INTERFACE_COLUMNS


# ─────────────────────────────────────────────────────────────────────────────
# A tiny fake device
# ─────────────────────────────────────────────────────────────────────────────

def port(**over) -> dict:
    """One interface's values, field name -> value. Gi1/0/1, 1 Gb/s, up."""
    base = dict(
        descr="GigabitEthernet1/0/1", name="Gi1/0/1", alias="uplink",
        if_type=6, admin_status=1, oper_status=1, last_change=500,
        speed_bps=1_000_000_000, high_speed_mbps=1000,
        hc_in_octets=1_000_000, hc_out_octets=2_000_000,
        hc_in_ucast=1000, hc_in_mcast=10, hc_in_bcast=5,
        hc_out_ucast=2000, hc_out_mcast=20, hc_out_bcast=1,
        in_errors=0, out_errors=0, in_discards=0, out_discards=0,
        discontinuity_time=0, fcs_errors=0, duplex_status=3,
    )
    base.update(over)
    return {k: v for k, v in base.items() if v is not None}


def columns(ports: dict[int, dict]) -> dict[str, dict[str, int | str]]:
    """{ifIndex: port()}  ->  walk results per field, as the client returns them."""
    out: dict[str, dict] = {f: {} for f in COL}
    for idx, fields in ports.items():
        for f, v in fields.items():
            out[f][f"{COL[f]}.{idx}"] = v
    return out


def snap(uptime: int, ports: dict[int, dict], ts: datetime):
    return build_snapshot(ts, {"sys_uptime": uptime, "sys_name": "lab-sw1"}, columns(ports))


# ─────────────────────────────────────────────────────────────────────────────
# Rule 2 — counter arithmetic
# ─────────────────────────────────────────────────────────────────────────────

def test_delta_normal():
    assert counter_delta(100, 250, 64) == 150


def test_delta_32bit_wrap_is_corrected():
    assert counter_delta(WRAP_32 - 10, 5, 32) == 15


def test_delta_64bit_going_down_is_a_reset_not_a_wrap():
    assert counter_delta(1000, 5, 64) is None


def test_delta_missing_value_is_unknown_not_zero():
    assert counter_delta(None, 5, 64) is None


# ─────────────────────────────────────────────────────────────────────────────
# Rates — the normal case
# ─────────────────────────────────────────────────────────────────────────────

def test_rates_use_device_uptime_not_agent_clock():
    prev = snap(10_000, {1: port()}, T0)
    # Agent clock says 63 s (slow poll). Device says exactly 60 s.
    cur = snap(16_000, {1: port(hc_in_octets=1_000_000 + 7_500_000)},
               T0 + timedelta(seconds=63))
    (s,) = interval_samples(prev, cur)
    assert s.rates_status == "ok"
    assert s.interval_s == 60.0
    assert s.in_bps == 7_500_000 * 8 / 60       # 1 Mb/s
    assert s.in_util_pct == 0.1                  # of 1000 Mb/s


def test_packet_rates_and_error_counts():
    prev = snap(0, {1: port()}, T0)
    cur = snap(6000, {1: port(hc_in_bcast=5 + 600, in_errors=7, fcs_errors=3)},
               T0 + timedelta(seconds=60))
    (s,) = interval_samples(prev, cur)
    assert s.in_bcast_pps == 10.0
    assert s.in_errors == 7          # a COUNT for the interval (rules D1)
    assert s.fcs_errors == 3


def test_32bit_octet_fallback_when_no_hc_counters():
    p1 = port(hc_in_octets=None, hc_out_octets=None, in_octets_32=WRAP_32 - 100,
              out_octets_32=0)
    p2 = port(hc_in_octets=None, hc_out_octets=None, in_octets_32=500, out_octets_32=0)
    prev, cur = snap(0, {1: p1}, T0), snap(6000, {1: p2}, T0 + timedelta(seconds=60))
    assert cur.interfaces[1].counter_bits == 32
    (s,) = interval_samples(prev, cur)
    assert s.in_bps == 600 * 8 / 60


def test_speed_prefers_ifhighspeed():
    # A 10G port: ifSpeed is capped at 4,294,967,295 b/s.
    s = snap(0, {1: port(speed_bps=4_294_967_295, high_speed_mbps=10_000)}, T0)
    assert s.interfaces[1].speed_mbps == 10_000


def test_unknown_speed_gives_unknown_utilisation_not_zero():
    prev = snap(0, {1: port(high_speed_mbps=0, speed_bps=0)}, T0)
    cur = snap(6000, {1: port(high_speed_mbps=0, speed_bps=0, hc_in_octets=9_000_000)},
               T0 + timedelta(seconds=60))
    (s,) = interval_samples(prev, cur)
    assert s.in_bps is not None
    assert s.in_util_pct is None


def test_unsupported_etherlike_column_is_null_not_zero():   # rule 8
    prev = snap(0, {1: port(fcs_errors=None, duplex_status=None)}, T0)
    cur = snap(6000, {1: port(fcs_errors=None, duplex_status=None)},
               T0 + timedelta(seconds=60))
    (s,) = interval_samples(prev, cur)
    assert s.fcs_errors is None
    assert s.duplex is None


# ─────────────────────────────────────────────────────────────────────────────
# Rules 3, 4, 6, 7 — when the honest answer is "unavailable"
# ─────────────────────────────────────────────────────────────────────────────

def test_first_poll_has_state_but_no_rates():
    (s,) = interval_samples(None, snap(0, {1: port()}, T0))
    assert s.rates_status == "unavailable"
    assert s.unavailable_reason == FIRST_POLL
    assert s.oper_status == "up"
    assert s.in_bps is None


def test_device_reboot_makes_every_port_unavailable():
    prev = snap(9_000_000, {1: port(), 2: port(name="Gi1/0/2")}, T0)
    cur = snap(3000, {1: port(hc_in_octets=10), 2: port(name="Gi1/0/2", hc_in_octets=10)},
               T0 + timedelta(seconds=60))
    out = interval_samples(prev, cur)
    assert {s.unavailable_reason for s in out} == {DEVICE_REBOOTED}
    assert all(s.in_bps is None for s in out)


def test_sysuptime_wrap_after_497_days_is_not_a_reboot():
    prev = snap(WRAP_32 - 3000, {1: port()}, T0)
    cur = snap(3000, {1: port(hc_in_octets=1_000_000 + 600)}, T0 + timedelta(seconds=60))
    (s,) = interval_samples(prev, cur)
    assert s.rates_status == "ok"
    assert s.interval_s == 60.0


def test_discontinuity_time_change_marks_port_reset():
    prev = snap(0, {1: port()}, T0)
    cur = snap(6000, {1: port(discontinuity_time=4000, hc_in_octets=50)},
               T0 + timedelta(seconds=60))
    (s,) = interval_samples(prev, cur)
    assert s.unavailable_reason == COUNTERS_RESET


def test_hc_counter_going_down_without_marker_is_still_a_reset():
    prev = snap(0, {1: port()}, T0)
    cur = snap(6000, {1: port(hc_in_octets=50)}, T0 + timedelta(seconds=60))
    (s,) = interval_samples(prev, cur)
    assert s.unavailable_reason == COUNTERS_RESET
    assert s.in_bps is None          # never a giant fake number, never zero


def test_new_interface_mid_run_starts_as_first_poll():
    prev = snap(0, {1: port()}, T0)
    cur = snap(6000, {1: port(), 9: port(name="Te1/1/1")}, T0 + timedelta(seconds=60))
    by_idx = {s.if_index: s for s in interval_samples(prev, cur)}
    assert by_idx[1].rates_status == "ok"
    assert by_idx[9].unavailable_reason == FIRST_POLL


def test_oper_changed_flag_follows_iflastchange():          # IF-02 input
    prev = snap(0, {1: port()}, T0)
    cur = snap(6000, {1: port(last_change=5500)}, T0 + timedelta(seconds=60))
    (s,) = interval_samples(prev, cur)
    assert s.oper_changed is True


# ─────────────────────────────────────────────────────────────────────────────
# Config — no secrets in files, v3 only
# ─────────────────────────────────────────────────────────────────────────────

GOOD = """
[[target]]
name = "sw1"
host = "10.0.0.1"
username = "na-ro"
auth_key_env = "T_AUTH"
priv_key_env = "T_PRIV"
"""


def test_config_reads_keys_from_env(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("T_AUTH", "authpass123")
    monkeypatch.setenv("T_PRIV", "privpass123")
    f = tmp_path / "t.toml"
    f.write_text(GOOD)
    (t,) = load_targets(f)
    assert t.credentials.auth_key.get_secret_value() == "authpass123"
    assert "authpass123" not in repr(t)          # SecretStr hides it in logs
    assert t.poll_interval_s == 60


def test_config_missing_env_var_has_a_helpful_message(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("T_AUTH", raising=False)
    f = tmp_path / "t.toml"
    f.write_text(GOOD)
    with pytest.raises(ConfigError, match="export T_AUTH"):
        load_targets(f)


@pytest.mark.parametrize("bad_line", [
    'auth_key = "inthefile123"', 'community = "public"', 'version = "v2c"'])
def test_config_refuses_secrets_in_file_and_v2c(tmp_path: Path, monkeypatch, bad_line):
    monkeypatch.setenv("T_AUTH", "authpass123")
    monkeypatch.setenv("T_PRIV", "privpass123")
    f = tmp_path / "t.toml"
    f.write_text(GOOD + bad_line + "\n")
    with pytest.raises(ConfigError):
        load_targets(f)


def test_config_refuses_md5(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("T_AUTH", "authpass123")
    monkeypatch.setenv("T_PRIV", "privpass123")
    f = tmp_path / "t.toml"
    f.write_text(GOOD + 'auth_protocol = "md5"\n')
    with pytest.raises(Exception):
        load_targets(f)


# ─────────────────────────────────────────────────────────────────────────────
# Poller — end to end into the real spool
# ─────────────────────────────────────────────────────────────────────────────

class FakeSnmpClient:
    def __init__(self) -> None:
        self.uptime = 10_000
        self.ports = {1: port(), 2: port(name="Gi1/0/2", oper_status=2)}
        self.down = False

    async def get(self, want):
        if self.down:
            raise SnmpError("lab-sw1: No SNMP response received before timeout")
        return {oids.SYS_UPTIME: self.uptime, oids.SYS_NAME: "lab-sw1"}

    async def walk(self, column_oid):
        field = next(f for f, c in COL.items() if c == column_oid)
        return columns(self.ports)[field]

    async def close(self):
        pass


@pytest.fixture
def target(tmp_path, monkeypatch):
    monkeypatch.setenv("T_AUTH", "authpass123")
    monkeypatch.setenv("T_PRIV", "privpass123")
    f = tmp_path / "t.toml"
    f.write_text(GOOD)
    return load_targets(f)[0]


def test_fake_client_satisfies_the_protocol():
    assert isinstance(FakeSnmpClient(), SnmpClient)


def test_poller_writes_if_samples_and_device_health(tmp_path, target):
    sp = Spool(tmp_path / "spool.db")
    dev = FakeSnmpClient()
    p = TargetPoller(target, dev, sp)

    asyncio.run(p.poll_once())                       # first poll: baseline
    dev.uptime += 6000
    dev.ports[1] = port(hc_in_octets=1_000_000 + 750_000)
    asyncio.run(p.poll_once())

    rows = list(sp.samples(p.session.id, SampleType.IF_SAMPLE))
    assert len(rows) == 4                            # 2 ports x 2 polls
    import json
    latest_gi1 = [json.loads(r["payload"]) for r in rows
                  if json.loads(r["payload"])["name"] == "Gi1/0/1"][-1]
    assert latest_gi1["in_bps"] == 100_000.0
    health = [json.loads(r["payload"]) for r in
              sp.samples(p.session.id, SampleType.SNMP_DEVICE_POLL)]
    assert all(h["reachable"] for h in health)
    sp.close()


def test_unreachable_device_is_recorded_not_hidden(tmp_path, target):
    sp = Spool(tmp_path / "spool.db")
    dev = FakeSnmpClient()
    dev.down = True
    p = TargetPoller(target, dev, sp)
    asyncio.run(p.poll_once())
    import json
    (h,) = [json.loads(r["payload"]) for r in
            sp.samples(p.session.id, SampleType.SNMP_DEVICE_POLL)]
    assert h["reachable"] is False
    assert "timeout" in h["error"]
    assert list(sp.samples(p.session.id, SampleType.IF_SAMPLE)) == []
    sp.close()


# ─────────────────────────────────────────────────────────────────────────────
# ADR-61 — collectors import contracts only. A stand-in until import-linter.
# ─────────────────────────────────────────────────────────────────────────────

def test_collectors_do_not_import_store_cli_or_analysis():
    root = Path(__file__).resolve().parents[1] / "src" / "wd_probe" / "collectors"
    allowed = ("wd_probe.contracts", "wd_probe.collectors")
    for py in root.rglob("*.py"):
        for node in ast.walk(ast.parse(py.read_text())):
            if isinstance(node, ast.ImportFrom) and node.module and \
                    node.module.startswith("wd_probe"):
                assert node.module.startswith(allowed), f"{py.name} imports {node.module}"
