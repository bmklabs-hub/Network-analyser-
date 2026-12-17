"""Collectors — layer L2 (ADR-61).

A collector owns the conversation with one kind of source (SNMP today; gNMI,
sFlow and syslog later) and turns what it hears into `Envelope` objects.

Import rule, enforced later by import-linter in CI:
    collectors may import  wd_probe.contracts   (L0)
    collectors may NOT import analysis, rules, ML, the CLI or the uploader.
The store is handed in from outside, so a collector never chooses a database.
"""
