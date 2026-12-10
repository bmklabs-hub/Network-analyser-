# Vendor Packs

**Status:** draft · **Last changed:** 2026-12-06
**Decision:** owner decision D4 — same approach as MV Controller.

> Items marked *(Claude's view)* are suggestions, not decisions.

## The idea

**Rules never mention a vendor.** A rule asks for "CRC errors on this port" or
"err-disable reason". A **vendor pack** knows how to get that from a Cisco,
Aruba or Ruckus switch, and turns it into one common format.

```
  Cisco switch ─┐
  Aruba switch ─┼─► vendor pack ─► common data ─► rules (vendor-neutral)
  Ruckus switch ┘   (translator)     (store)
```

This matches the agent design: collectors talk to devices, the store holds
**normalised data with vendor differences already removed**, and rules only
read the store.

## Why this helps

- **One rule works on every vendor.** No "Cisco version" of IF-02.
- **Adding a vendor = adding a pack.** No rule changes.
- **Vendor packs can be updated on their own**, like a signature update.

## What a vendor pack holds *(Claude's view — check against MV Controller)*

| Part | Example |
|---|---|
| Device match | how to know it is this vendor / model / OS version (sysObjectID, sysDescr) |
| MIB map | vendor MIB object for optic power, PoE, CPU → common name |
| Syslog patterns | `%LINK-3-UPDOWN` (Cisco) vs the Aruba / Ruckus text → common event `link_down` |
| Reason map | err-disable reason names → common reasons used by IF-11 |
| Quirks | known bugs, counters that are wrong on some versions |
| Action menu | the vendor's exact commands for approved actions (port bounce, TDR) — used only after approval |
| Recommendation text | where exactly to change a setting on this vendor (ADR-53 part 2) |
| Tests | sample SNMP walks and syslog lines from real devices, with expected output |

## Open questions

1. Which vendor pack first — Cisco, Aruba, Ruckus, or the lab switch?
2. Can the MV Controller vendor integrations be reused or shared here?
3. Who can add a vendor pack — only us, or also partners?
