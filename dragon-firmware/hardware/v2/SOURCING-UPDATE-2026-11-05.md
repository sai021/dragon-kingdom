# Assembly inventory snapshot — 5 November 2026

The fresh public JLC component-detail API matches all 54 populated MPN/C-code
pairs exactly. No query failed. The retained, sanitized responses and timestamps
are in `checks/assembly-inventory-2026-11-05.json`; no stock has been reserved.

One code does not cover the planning quantity for 100 boards plus 10% allowance:
U2 **AP63203WU-7 / C780769** reports warehouse 114 but **available 0**, against
110 required. Do not treat warehouse quantity as available assembly stock.
This is a JLC assembly sourcing hold. It does not establish that LCSC retail
or PCBWay procurement is unavailable, and does not justify a blind substitution.
Retail availability and the selected assembler's actual allocation remain open.

Other low-margin or notable JLC available snapshots:

| Part | Available | Planning quantity |
|---|---:|---:|
| TPS56838RPAR / C37533416 | 129 | 110 |
| TPS259480AYWPR / C22421991 | 298 | 110 |
| XAL7070-332MEC / C3911435 | 322 | 110 |
| PTS810SJM250SMTRLFS / C116501 | 426 | 220 |

These are inventory observations, not allocation, lifecycle approval or a
PCBWay quotation. Verify stock again when a pilot/production purchase is
actually prepared. The API can report available quantities exceeding its
warehouse field; retain both fields rather than silently reconciling them.

Source: [JLC exact component detail endpoint for U2](https://jlcpcb.com/api/overseas-pcb-order/v1/smtComponentShopCart/getComponentDetail?componentCode=C780769).
The JSON records the equivalent exact endpoint for every populated code.
