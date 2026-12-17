"""SNMP collector (ADR-65).

Files, in the order to read them:

    oids.py      the MIB objects we ask for, and why each one is there
    config.py    targets and SNMPv3 credentials (keys come from env vars)
    client.py    the ONLY file that knows pysnmp exists
    ifmib.py     turns raw walk results into a typed DeviceSnapshot
    rates.py     two snapshots -> rates; counter wrap, reboot and reset rules
    poller.py    the loop: poll, compare, emit Envelopes to a sink

Teacher note: `client.py` is an *adapter*. Everything else works on plain
Python dicts, so every test runs with no switch and no network.
"""
