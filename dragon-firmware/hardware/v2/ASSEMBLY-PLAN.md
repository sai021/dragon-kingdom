# Pilot assembly planning

User preference, 28 October 2026: **PCBWay preferred; JLCPCB alternative**.
The user has deferred enclosure design until receipt of PCBs and other parts.
Prioritise controller circuit review, sourcing, placement and routing. Final
enclosure-dependent harness lengths and LDR lead forming may follow the pilot
hardware; they need not block a PCB-only pilot with suitable test connections.
No assembler has been selected or contacted and no order is authorised by this
document. The intended 100-board batch follows a validated small pilot.

The all-LCSC purchased-PCB-component requirement remains. An LCSC C-number does
not establish either assembler's procurement or assembly acceptance. Supply
manufacturer, exact MPN and C-number together; prohibit unreviewed substitutions.

Before pilot release, obtain the selected fabricator's actual four-layer construction,
copper weights, dielectric dimensions/material, 90-ohm USB geometry, finished
drill/slot capabilities and minimum copper-to-NPTH spacing. The existing JLC
impedance calculation is only a candidate construction; do not relabel it as a
PCBWay stackup. Keep present DRC rules until a reviewed process supports a change.
The compact design now uses the reviewed JAE DX07S016JA1R1500 land; the
historical USB4105 conflict is superseded. JAE locator-slot process acceptance
remains open. MANUFACTURING-NOTES-A0-12.md records the three intentionally
filled, copper-capped U4 vias, PowerWCSP stencil proposal and current geometry.

Prepare the eventual quote around these explicit operations:

- Main PCB SMT assembly, through-hole connectors and GL5528 installation.
- LDR lead forming, orientation and support defined by the enclosure window.
- Module-side connector fitting and prepared harnesses per MODULE-HARNESSES.md,
  including the PN532 auxiliary reset connection; no household soldering step.
- Power harness wire/contact derating, both matrix feeds and polarity marking.
- STUSB4500 configuration, V2-specific firmware and serialised factory tests.
- First-article inspection of custom lands, solder paste, polarity and mating.
- Electrical pilot checks from CIRCUIT-VERIFICATION.md before production release.

Panel electrical identity/limits, exact mating components and process quotes
remain PCB review work. Matrix mounting-hole coordinates, microphone mounting
geometry and final enclosure cable lengths are deferred mechanical work.
This is a quote-preparation checklist, not evidence of supplier
capability, pricing, allocation or acceptance.
