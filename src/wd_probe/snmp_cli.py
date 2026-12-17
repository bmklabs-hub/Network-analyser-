"""`wd-probe snmp ...` commands (ADR-65).

This file is layer L5 (io): it is allowed to wire the collector to the spool.
The collector itself never imports the spool.
"""

from __future__ import annotations

import asyncio
import json
import logging
import signal
from collections import Counter

import typer
from rich.console import Console
from rich.table import Table

from wd_probe.collectors.snmp.config import ConfigError, load_targets
from wd_probe.collectors.snmp.poller import run_pollers
from wd_probe.contracts import SampleType
from wd_probe.spool import Spool

snmp_app = typer.Typer(add_completion=False, help="SNMP collector (ADR-65).")
console = Console()

DEFAULT_SPOOL = "~/.wd-probe/spool.db"
DEFAULT_TARGETS = "~/.wd-probe/snmp-targets.toml"


def _load(targets_file: str):
    try:
        return load_targets(targets_file)
    except ConfigError as exc:
        console.print(f"[red]config error:[/red] {exc}")
        raise typer.Exit(2) from exc


@snmp_app.command("check")
def check(
    targets_file: str = typer.Option(DEFAULT_TARGETS, "--targets", "-t"),
) -> None:
    """Read the targets file and show what would be polled. No network."""
    targets = _load(targets_file)
    table = Table(title="SNMP targets")
    for col in ("name", "host", "site", "user", "auth/priv", "interval"):
        table.add_column(col)
    for t in targets:
        c = t.credentials
        table.add_row(t.name, f"{t.host}:{t.port}", t.site_id, c.username,
                      f"{c.auth_protocol}/{c.priv_protocol}", f"{t.poll_interval_s}s")
    console.print(table)
    console.print("[green]keys found in the environment for every target[/green]")


@snmp_app.command("poll")
def poll(
    targets_file: str = typer.Option(DEFAULT_TARGETS, "--targets", "-t"),
    spool_path: str = typer.Option(DEFAULT_SPOOL, "--spool"),
    once: bool = typer.Option(False, "--once", help="One poll per target, then exit."),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Poll every target until Ctrl-C (or once with --once)."""
    logging.basicConfig(level=logging.INFO if verbose else logging.WARNING,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    targets = _load(targets_file)
    sp = Spool(spool_path)

    async def main() -> None:
        stop = asyncio.Event()
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, stop.set)
            except NotImplementedError:
                pass
        await run_pollers(targets, sp, once=once, stop=stop)

    console.print(f"polling {len(targets)} target(s) → {spool_path}"
                  + (" (once)" if once else " — Ctrl-C to stop"))
    try:
        asyncio.run(main())
    finally:
        sp.close()


@snmp_app.command("show")
def show(
    spool_path: str = typer.Option(DEFAULT_SPOOL, "--spool"),
    limit: int = typer.Option(60, "--limit", "-n"),
) -> None:
    """Print the latest interface samples from the spool."""
    sp = Spool(spool_path)
    try:
        rows = [(r["ts"], r["sample_type"], r["payload"]) for r in
                sp.latest([SampleType.IF_SAMPLE, SampleType.SNMP_DEVICE_POLL], limit)]
    finally:
        sp.close()

    table = Table(title=f"latest {len(rows)} SNMP samples")
    for col in ("time", "target", "interface", "oper", "in Mb/s", "out Mb/s",
                "util %", "errors", "note"):
        table.add_column(col)
    kinds: Counter[str] = Counter()
    for ts, st, payload in rows:
        p = json.loads(payload)
        kinds[st] += 1
        if st == SampleType.SNMP_DEVICE_POLL.value:
            note = "reachable" if p["reachable"] else f"[red]{p['error']}[/red]"
            table.add_row(ts[11:19], p["target"], "(device)", "", "", "", "", "", note)
            continue
        mb = lambda v: "-" if v is None else f"{v / 1e6:.2f}"  # noqa: E731
        util = max(filter(None, [p.get("in_util_pct"), p.get("out_util_pct")]), default=None)
        errs = [p.get(k) for k in ("in_errors", "out_errors", "fcs_errors")]
        err_txt = "-" if all(e is None for e in errs) else str(sum(e or 0 for e in errs))
        table.add_row(ts[11:19], p["target"], p["name"], p.get("oper_status") or "?",
                      mb(p.get("in_bps")), mb(p.get("out_bps")),
                      "-" if util is None else f"{util:.1f}", err_txt,
                      p.get("unavailable_reason") or "")
    console.print(table)
