# Paused checkpoint — 2026-10-29

Paused immediately at the user's request. No agents remain active.

PCB is NOT ready to order. No order, commit, routing, or hardware operation was performed.

Resume notes:
- A0-11 research documents hold BOM/input/capacitor findings. Existing README and project status describe resumed work; this checkpoint supersedes the running state.
- U11 DCTR footprint and coarse component separation were integrated; ERC passed. Latest J1 library silkscreen clipping fix still needs regeneration/checking. Last measured board had 395 unrouted connections; not release-ready.
- tools/make_protection_footprints.py has new proposed lands not yet generated/integrated. Fix duplicate attr on through-hole footprint writer before running it.
- Source alternatives, enlarged C24, extra AP63203 input capacitance, LM5146 alternative and >=35V raw output capacitors are proposals pending integration and validation.
- Fault review identifies TPS3700 detection as too slow in modeled Q3-short cases; complete U9 cutoff delay lacks a guaranteed maximum. Raw output capacitors before U9 also need higher voltage rating. These are release blockers.
- Input-front-end replacement is documented in INPUT-ENGINEERING-A0-11.md but not integrated.
- Capacitor agent was interrupted while preparing OUTPUT-CAPACITOR-REVISION-A0-11.md/JSON; verify whether files are complete. Proposed Panasonic EEHZK1V221UP size-F exact pads: 4.0 x 2.0 mm, centres X +/-3.55 mm. Initial ESR limit 27mohm each at20C; endurance cold limit 0.4ohm each at-40C. Typical curves are not guaranteed bounds.
- All existing uncommitted work retained. Leave unrelated DragonV1Simplified/ and shipping-review document alone.

## Mechanical guidance from user — 2026-10-29

- A four-sided PCB outline is acceptable; a standard rectangular outline is preferred where practical. This describes board shape, not a four-layer stack-up decision.
- The baseplate can be extended/adapted to the resulting PCB area. Do not constrain PCB area to the current baseplate unnecessarily.
- Existing screw locations on the two sides are the lateral mechanical constraints. PCB mounting holes at those locations are acceptable if the board extends across them.
- The current assembly also has screw posts on either side of the USB connector; include these in the mechanical review.
- Exact hole/post coordinates, diameters, heights and clearances must come from verified CAD/measurements before release; do not infer them from this description.
- Enclosure design remains deferred until PCBs and other parts arrive. PCB work remains paused pending user resumption.

## Latest pause — 2026-10-29, supersedes earlier running state

User explicitly paused again. All agents completed; no active PCB operation remains.
Hard size requirement: strictly UNDER100x100mm, prefer substantially smaller. Previous110x125 outline abandoned. 40x40 does not fit this single-face integrated182-component architecture; independent area review is COMPACT-LAYOUT-REVIEW-A0-11.md. 80x80 fit components but failed free-space label placement after fast cutoff additions; current85x85 trial regenerates cleanly. This is provisional component separation, NOT a routed or thermally validated floorplan. Do not claim final minimum size.

Current executed CAD:182 components,95 nets,9 schematic pages;ERC0,geometryDRC0,451unconnected. pre-route automated screens pass; circuit/sourcing/routing gates remain false. Do not order. No physical tests, firmware flashes, orders or commits.

Integrated this run:
- Exact manufacturer lands and reviewed sourcing for shunts,L1,J8,LDR,U11; LM5146QRGYTQ1 replaces unavailableLM5145. U4pin15EP tiedAGNDsameasthermalpad21; nativefootprintEP corrected1.7x2.7.
- C1/C24 enlarged4.7u50V1210; AP63203inputC55/C56 added; activeSamsungC10/C11.
- Front end TPS26631PWPR with external60V CSD18540Q5B and exactDiodes2N7002, alwayson,MODEopenlatchoff,PGTHground suppresses2xpulse. ProtectedPDsupply/sense,47u50Vbulk. RemovedoldPMOSgatenetwork. R7/R8 nowparallel3k1206 quarterwatt discharge; no midpoint. R63is178k,not177k;R65exact3.32k0.5%.
- Raw output capacitors7x10u50V+2NichiconPCR220u35V,C38/C57. Panasonic proposal retained as historical research, superseded by COMPENSATION-REVIEW-A0-11. C27=1u,C31(R31)=49.9R (actual resistorR31). C48/C49 now50V because before cutoff.
- TLV3201+REF3312+LVC1G07 clears independent latch; LTC7001 with dedicated12V TLV76012 and Q7CSD18540 isolates LED rail afterU9. U9OUTnetLED_5V_PRECUT; Q7sourceLED_5V. R55same31.2k0.1%25ppm now0805 C865399; R66omitted becauseR60alreadyLEDRUNpulldown. C62/C65 increased1u50V0805. Exactpin assertions added. D7/D8 BAV199 uses1anode3cathode ONE junction,2NC per Nexperia Table2. Q7EP9DRAIN, same controlledQ5Bland asQ1.
- J2DNP UARTheader replaced compact2x3 exposedfactorypogopads (no paste). Nativeorientation/polarity silk restored; compactJ/U/TPreferenceIDs placed; mountrefs hidden. D1K andU9pin1markers visible.

Remaining engineering:
- Circuit safety/procurement still open. Fast cutoff0.7us and80nC gate charge are sensitivity targets, not guaranteed maxima. OVP-FAST-REVIEW-A0-11 documents threshold budget, cable energy and clamps. LTC7001 LCSC55/JLC35 available supports pilot but not110; DigiKey2705 is separate channel requiring user preference decision before procurement, no purchase authorized.
- Actual matrix electrical rating/voltage tolerance, harness and power-injection remain unverified. Cable-energy behavior needs physical assessment; board cannot guarantee matrix-terminal5.5V from simple delay sum.
- Investigate powered-off3V3 injection together with U13Ioff/maxLEDRUNleakage and R60pulldown; comparatorbranch1kbleedalone does not establish every source. No new issue verified yet; audit pending.
- Compensation typical analytical margins improve; arbitrary3MHzamp/one-cycle-delaystress gainmargin~2.85dB remains hold, despitePM~50.4deg. Canonical loop_screen currently idealamp; extended owned tools/loop_compensation_review.py and JSON include stress/finiteamp. Need integrate that result into authoritative pre-route report, no false stability claim.
- Input surge complete cutoff/charge and STUSB28V ceiling,USB5V cable boot/inrush,PDdownshift,hotparts/pilotthermal,USBlocator0.60NPTH process need verification.
- True power-stage placement/routing, thermalvias/currentcopper,RF/USB,assemblyrotations,releaseGerbers/BOM/PnP not done. Do not autoroute high-currentpower stage blindly.
- Current80->85 layout is nearest-grid coarse placement, not functional loop optimization. Holecoordinates provisional; user side screw datums not yet measured. Mounts nearUSB optional, decide in finalmechanicalreview. Need enforce<100mm in board checks and update README/docs status/librarynotices (currently stale historical counts) on resume.

Source backups/review scripts in ignored .tools/v2-reference. Leave unrelated DragonV1Simplified/ and shipping review untouched. Entirev2untracked; all work retained.

## Final size constraint — user clarification, 2026-10-29

Absolute final PCB maximum is60mmWIDE alongtheUSBedge x50mmHIGH. USBmay beoffcentre. This supersedes85mmtrial,under100mmpolicyandallprevioussizeassumptions. Ifcircuitcannotfit, returntouserspecificationreview;donotexpandboard. Current85mmCADnotacceptedfinalsize. Userrequests reviewofcurrents,powerblocksandmodulesbeforefurtherdesign. WorkremainsPAUSED; recordingconstraintandread-onlyspecificationreviewonly.

## Power review direction — 2026-10-29

User suggests maximum45W and asks whether12Vsupplies simplifyelectronics. Clarify whether45W means totalinputpower orLEDoutputalone beforefixingrating. Previous2.4A/64LED was powersupplyratingandfirmwarelimit,notmeasuredconsumption. No3Aor10Afinaltargetaccepted. Consideringfixed12VDCvsUSB-PD45W; currentmatrixremains5V andneedsbuckconversionifinput12V. Workstillpaused;noCADchangesauthorizedbythisdiscussion.

## Power brief revision — 2026-10-29

User reduced total product power to a45WUSB-C brick forambientlight withbrightermorningmode. Treat45WasTOTALINPUT,not45WLEDoutput. Initialengineeringallocationabout7A LED at5V (~35W,33.6Watcurrent4.8Vsetpoint),withloss/controller/peripheralheadroom;exactlimitpendingrevisedbudget. Target15V3APDcontract isdesignproposalrequiringactualadapterPDOverification. Former100Winput/15ALED/75Woutputbriefsuperseded. Old2.4ALEDcurrentat5V is12Wreference,notnewlimit. Lumensnotverified.

Finalsize remains60W USBedge x50H mm,USBmayoffcentre. Updateconverterarchitecture,UVLO(current~17.6Vblocks15V),inputlimit,LEDcurrentlimit,fuses,inductor,capacitors,connectors/protectionandthermalbudget beforecompactplacement. Do notmerelychangefirmwareceilingorassumeexisting15Acircuitfits. Current85mmCADhistoricalnotacceptedfinal. Thisturnupdatedbriefonly;electricalCADnotchanged. Pausepersistsuntilresumption;donotdescribebriefrevisionasimplementedhardware.

## Confirmed revised brief and optical assumption — 2026-10-29

User explicitly confirms final maximum60mm across USBedge x50mmheight, USBoffcentreallowed;45WtotalUSB-Cinput;initial35W/7ALEDallocation;ambientlightandbrightermorningmode. This is a power-stage redesign, not miniaturization of the superseded15Acircuit. Existing generatedCAD/checks are historical and do not establish fit/function of revised brief. Pause remains in force; this update records the brief only.

Illustrative budget only:35WLED/90%conversion+3Wcontroller/peripherals=41.9Winput, leaving3.1W under45W. Actual efficiency,peripheralconsumption,transients and thermalderating require the new design. At4.8V7Ais33.6W rather than35W.

Spreading a fixed total electrical power over more LEDs does not itself guarantee more total light or perceived brightness. It changes per-pixel drive, lit area and uniformity; LED efficacy/optics/colour/diffuser determine actual improvement. 35Wvs12W is~2.9x electrical budget, not a predicted luminous/perceptual multiplier.

## Matrix harness direction — 2026-10-29

User selects24AWG feeding both sides ofmatrix, following10cmwire discussion. Interpret as TWO independent +5V/GNDpairs fromPCB tooppositesides ofsame5Vmatrix, notdaisychain,notseparatesupplies. Assume10cmeachconductor untilharnessdrawingconfirms. Expected7Atotal/~3.5Aeachifequalsharing, notguaranteed. Calculatedroomtemperaturecopperonly:eachpair~0.017ohm,~0.06Vdrop/~0.21Wat3.5A;bothpairs~0.42Wtotal, excludingcontacts. Originalsinglepair7Acase~0.83W. SharedPCBpathstillcarries7Atotal.

24AWGdualfeedisuserpreference,notthermallyqualifiedapproval. Verifyactualwire/contactratings, unequalsharing,matrixcopperdistribution andsingle-feed-disconnection behavior. Remainingpaircouldcarryfull7A;branchprotection/deratingorfaultshutdownneedsreview. Do notassume7Atotalcurrentlimitprotectseachbranch. Workremainspaused; noCADimplementationinthisdiscussion.
