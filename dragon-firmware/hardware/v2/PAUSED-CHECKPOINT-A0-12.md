# A0-12 paused checkpoint — 29 October 2026 (Brisbane)

User explicitly paused; root stopped active buck/protection agents. Work remains paused until resumption. No hardware/order/flash/commit performed.

Accepted immutable brief: requirements.json; PCB60mmUSBedgewidth x50mmheight MAX;45WtotalUSBinput;initialLED~35W/7A;USBoffcentreallowed. Prior85mm182-componentCAD superseded and NOT a valid compact design. HistoricalCAD remains in kicad/; root has not regenerated compactCAD. Backup .tools/v2-reference/a0-11-before-45w preserves oldnativeboard,generator,data.

Completed this run:
- requirements.json created;README/docsstatus markedresumed (now superseded bythispause).
- tools/compact_components.py partialnewpopulation written;NOT YETintegrated into build_design.py. It references compact_power_components.py which DOESNOTEXISTyet;do not run ascompletedgenerator. Historicalbuild_design.py stillownsold85mmCAD. No sizefitclaim.
- COMPACT-SOURCING-A0-12.md/json contains43freshstockrecords andexactheaders/inductor/proposals. Sources distinguishLCSC/JLC/external; noallocation.
- NewmainbuckproposalTPS56838RPAR/C37533416 FCCM8A3x3mm (158JLCavailable; TPS56837Ecoalternate1909). Mode30.1k selectsHIGHvalleycurrentlimit min8A;low10kMODEcantrip7Aload. CoilcraftXAL7070-332MEC/C3911435 7.5x7.2x7mm,9.42mohmmax,Isat19.4Aavailable461;lowerheightXAL7030has~1Wcopperlossat7A vs7070~.47W.
- tools/make_compact_buck_footprints.py written byagent: TI_RPA0010A_TPS5683x and Coilcraft_XAL7070_Exact. Agenttestedonlyignoredverify.pretty;rootmustgenerateintosource-footprints andindependentlyinspect. NoEPfiction: pin8VINcomb,pin6SW,pin9PGNDcomplexlands exactmanufacturer.
- Mainbuckproposed6xCL32B106KBJNNNE/C13868710u50V rawoutputcaps(~56.8utypbias),3xinputsame(~19.7utyp15V),SS47n,BOOT100n,Cff150pC0G(C37298),MODE30.1k(C23000). PrimaryD-CAP3appmax~175ueffective; attachedmatrixbulkcanremainvisiblethrougheFuse12mohm andmustbeincluded. Old2x220polymerbankCANNOTcarryover.
- RootchosenDEFAULT~4.7874V usingseries68.1k0.1%25ppm(C861521)+1.69k0.1%25ppm(C861204),bottom10k0.1%(C95204). Spare1.69kcanbefactorychanged0Rfor4.686V IFmatrixminimumvoltagepermits. Agentinitial1%69.8kchoice superseded. BuckagentwasinterruptedwhileupdatingselectedJSON;verifywhichJSON/docfilesactuallycompleted.
- Rootrejectedblindlyloweringto4.686justtofitassumed250mVloadstep: atlowDCcorner+hotoutputeFuse+wireLEDmayfallbelow4.5VlegacyWS2812min. Actualmoduleminunverified. NewOVLOmaytarget5.25nom ratherthan5.2fornuisancemargin;exactbudgetpending. No5.5Vguaranteedfaultpeakclaim.
- SingleJSTVH B2P-VH(LF)(SN)/C160315+16AWG10AratedSVH41contact/C160350,VHR2housing/C495204;factoryYharnessto2matrixfeeds saves~340mm2overdualMiniFit. NativeVH2pinlandreviewed1.7drill vsmanufacturer1.65+.10.
- JSTGH1.25mmMIC6pC133065,NFC8pC265111,TOUCH3pC514175 strongJLCstock;saves~179mm2. FactoryGH-to-moduleharness;retainMODULE-HARNESSESfunctionalpinmaps. TouchGHR03housingJLC6onlybutDigiKey10232;PCBheaderample. CheckmechanicalpadnumbersMPwhenusingnativeGH: rootnotyetchecked;mustnotleavegenericConn symbolmissingnumberedanchorpad.
- LogicAP63203 is2A, not3A. CurrentpartialcompactfileRETainsreviewedSPM6530T4.7u6.2Asat land; smallerTDKVLS5045EX-4R7M-H/C448581available1067,Isat4.4minat30%drop/4.8typ,Itemp3.2typ,body5.3x5x4.5. Manufacturer-Hfilletland2x4padsinnergap2.1,notcommercialnon-H. APHSpeakmax3.1A,LSvalleymax3.9A;hot/faultsaturationcheckpendingbeforeL1swap.

Protection direction at pause:
- InputTPS25947 familytrueRCB5.5A2x2RPW,OVLO~17.5Vfor15V+5%PD,current~3.2A,USB5Vboot;exactvariant/pin/resvaluespendingagentJSON. TI TVS1800DRVR/C2649846 (2x2SON) primarymax24.7Vat35A125C vsfront28Vabs;NOTESDA17P20(whichstand-off15Vcan'thold15.75Vnormal).
- OutputTPS259480AYWPR/C22421991 (8AtrueRCB28Vabs/23Vop) favored overTPS25981(20Vabs insufficientidealrawLCring26.7V) andTPS25983(OVthreshold1.10..1.25V tooimprecisefor5.2tripwithoutdetector). FreshoutputWLCSPavailable358;1usOVLOresponse TYPICALonly,notguaranteedmax. Deviceauto-recoversOVandshort,notlatching;recordfirmwarefault-offpolicy,don'tclaimhardwarelatch. Approx7Aloss.60Wtyp/.98Whotmax.
- TPS259480YWP0012A is12landlayoutwith4innerpowerpads(same-netcolumnsIN5/12andOUT6/11)and8outer signals;canmergepowercolumnstoescapeup/down,noinner-signal/microviaburden. Mincoppergap.225mm meets.2rule.0.075mmstencil/assemblyquoteacceptancepending.
- tools/make_compact_protection_footprints.py generatedsource-footprints TI_YWP0012A_TPS25948,TI_RPW0010A_TPS25947,TI_RSV0016A_TMUX1511,TI_DRV0006A_TVS1800. Agentvisuallychecked;rootindependentpinmappingstillneeded. TVS1-3+EP7GND,4-6IN; doNOTcopygenericDRVneckcreatingnetshort.
- TMUX1511RSVR/C2673275 powered-offprotectedquadanalogswitch replacesINA226+shunt withADCcurrent/voltagetelemetry safely. IntendedchannelsoutputILM,outputVdivider,inputILM;fourthunused. 3V3VCC/control,10kseriesisolatesILMfromADCfilterC,100kMCU-sidepulldowns. LoadednetworksMUSTbeinmodels:
  InputTPS25947IMONgain182uA/Atyp(165..200),RILM1k||(10k+100k)990.99ohm,ADC~.16396V/Atyp.
  OutputTPS25948gain133uA/Atyp,RILM604||(110k)600.70ohm,ADC~.07264V/Atyp;accuracy~12.8%,not6%;calibrateandmargin.
  VLED100k/15kwith100kADCpulldown ratio8.6667 (4.8V→.5538V,26V→3.0V),not100/15divideralone. IncludeRon/leakage/cross-railramp audit.
- InputF1likely4Acompactfuse;outputF2could10A451oromittedonlyifprotectionreviewjustifies. Parentrequestedbutagentinterruptedbeforeconclusion.
- RemoveoldLTC7001,12Vbias,extcomparator/reference/latchchainandINAshuntifnewprotectionfullyreviewed. OldU9TPS25983cannotmerelybeOVLOre-rated:thresholdminwouldnuisancetripat4.73Vfor5.2nom. Neednewpowercomponentpopulation.

Important partial-file corrections on resume:
- compact_components.py U3currentlyaccidentallySWAPPEDoldI2C: usespad4SCL5SDA; oldcorrectmapping4SDA5SCL. Fixbeforegenerationorindependentassertpinmap.
- VerifiedKiCadESP32S3modulepadmap:39GPIO1LEDIMON_ADC;38GPIO2NTC;12GPIO8LDR;17GPIO9LEDVADC;18GPIO10INPUTIMON;33GPIO40NFCSCK;34GPIO41NFCMOSI;35GPIO42EFUSEPG;GPIO35/36/37modulepads28/29/30NCPSRAM;15GPIO3/16GPIO46/26GPIO45strapsunused;27GPIO0BOOT. RetainedUSB13/14.
- CommonCautoselectionoldbuildonlytranslates22u10V->active25V;partialcompactfilealready22u25VneedsMPNexplicitCL21A226MAYNNNE. Same10u25CL21A106KAYNNNE;1u50C0805CL21B105KBFNNNE;1u0603CL10B105KA8NNNC. UseexistingmasterpartsdatawithnewCOMPACTsourcing;guardonlynewrefsnotremovedlegacyrefselections.
- Neednewcompact_power_components.py actualreviewedblocksandgenericbuilddispatch/refactor;60x50nativeoutlinefunctionalplacement,harddimensionassertions,sourceandpinvalidation,updatedscreens. DoNOTscale85mmplacementorclaimcoarsegridpower-looplayoutisfinished. StillunroutedoldCADonly.
- Newcompactchecks mustreplaceoldLM5146/INA/LTClatch-specificscreens; don'treportstaleA0-11passasA0-12evidence. Physicalpilotstillrequiredforstability(actualmatrixC),15V3Aboot/downshift/inrush,7Atemperature,cutoffandcableenergy/OVpeaks.
- Userenclosuredeferreduntilpartsreceived;PCBmustnotgrowbeyond60x50. Sideholedatumsstillunverified;postsbesideUSBoptional. Noorders/approvalrequested.

## Latest pause: compact routing work, supersedes earlier A0-12 pause

User explicitly paused again. All child agents completed; no background work remains. No order, external message, commit, or physical hardware operation.

IMPLEMENTED currentnativeCAD nowIS60mmwideUSBedge x50mmhigh,127designobjects,73nets,8pages. Allcompactblocksareintegrated. Earlier85mmCADhistorical. build_design.py nowexecutes compact_components.py,compact_power_components.py,compact_protection_components.py,compact_layout.py. Optional --route-critical adds compact_critical_routing.py. Builderrecreatesboard: preserveSES/manualroutingbeforegeneration.

CurrentauthoritativeCADstate: schematicERC0;370pin-netintentions/415physicalpads verified beforelatestcriticalrouting (reportcommandoutputs current); latestnativeDRC13geometryviolations and179unconnected. DO NOTstatecleanDRCnow. Earlierunrouted60x50placementpassed0geometryDRC/300unconnected. Latestcommand build_design.py --replace-generated --route-critical thenpre_route_check.py completed. checks/drc.rpt/pre-route-results.json reflect13/179. Noautoroutingofmainboardhasbeenperformedyet.

Completed sincepreviouspause:
- IntegratedcompactTPS56838,outputTPS259480,inputTPS259470/TVS1800,TMUX1511telemetry,U12supervisor, nolegacyLTC/INA/externalMOSbuckchain. ExactprotectionJSON37parts allMPN/Ccodes.
- FixedESP I2Cpad4SDA5SCL. U12TLV803EA29VDBZR/C5797611 resetsESP_EN andgatesTMUXchannels;C12removed. VLED150k/10k/100kADCpulldown ratio17.5on16off. ThreeADC100nfiltersSOURCEsideofTMUXafter10kIMONseries,notADCside. FirmwarefaultOFF/manualrecoveryrequired;protectionsauto-recover,notlatched.
- Mastercompactsource merge tool+lcsc-compact-sourcing.json. BOMauditall54purchasingcodesexactidentityAPI match;onlyoldswitchquantitygap. ReplacedSW1/SW2withC&KPTS810SJM250SMTRLFS/C116501 (592JLCavailablevs220needed),nativeSW_SPST_PTS810primarylandverified,savesarea. Noallocation.
- Addedverify_compact_design.py independentpinmaps,outlineassert60x50 inverify_board_mapping.py,updatedpre_route_check.py toONLYcompactanalyticals,updatedsourcing_report.py separatesJLCsnapshotsfromretail. OldA0-11screenssuperseded.
- Factory_TestPoint_D1.5mm localpad:1.5mmexposed,2.1mmcourtyard,1.0mmprobetip+/-0.15alignmentproposal. TPpositionsfunctionallyfixedandfrontlabelsadjacent;TP9nowNTC_ADC (notoldBUCK_EN). J2factorypogo6padsunfitted. GHMPmechanicalpadnumbersclearedONLY,anchorsretainedfloating.
- Fixedcritical8Abuckislandcoordinates fromindependentCOMPACT-POWER-LAYOUT-A0-12.md. Corebootstrap,HFinput,FB/SS/AGND/MODEandUSBnowhandrouted/lockedincompact_critical_routing.py. Groundzonesonall4layers;In1reservedGND,In2USBreferencecorridortrackkeepoutbutzonefillallowed.
- U4PGND9uses3drill0.20/land0.45VIAsat77.79,69.15/69.85/70.55,filled+cappedflagsSET. ThisREQUIRESfilledcopper-cappedVIPfactoryacceptance,notclaimmanufacturerEVMfillmethod. TIprimarydrawing/EVMshow3viasbutnotprocess. Addmanufacturingnotesexplicitbeforeanypilotrelease.
- API pad.SetLocalZoneConnection usedforSMTfullgroundpours;THTthermal0.5spokes. Explicitglobalmintrack.15/clearance.15 (Defaultnetclassclearance.2),viasmin.4/drill.2. Factoryprocess/impedanceapprovalstillopen.
- Currentpreview/a0-12/Dragon-V2-top.svg/.png isOLDERUNROUTEDpreview (beforelatestfunctionalchanges);doNOTpresentascurrentrouting. NativeSVGexportworksmode-singlewithFILEoutput,notdirectory. BundledNode sharp availableforSVGtoPNG (runtimefromload_workspace_dependencies);rootviewedolderpreview.
- README/docsprojectstatus updatedcompactcircuit;COMPACT-CHECKPOINT-A0-12.md existsbutstilldescribesunroutedstate;onresumeupdatewithactualroutingstatuscounts/limits. kicad/LIBRARY-NOTICES.md stillneedsnewlandprovenanceandrestoredsilk/referenceformatnotes. Noorderoutputsreleased.

LATEST13DRCissues(seeactualreport):
- C58 FRONT_DVDT autoplacedat86.75,66.5 overlapsnewGNDvias85.25,66.4/67.1 andGNDtrace. MoveC58closetoU14,notarbitrarilyremovelegitGNDstitchvias.
- NT1GNDvia76.25,74.2 too close to nativeunnettedFabnettiebridgepolygon:holeclearance.15<.25. Movevia~0.15furtherdownorleftwhileavoidingL2SWpadtop74.875;queryactualgeometry,doNOTwaiveclearance. Couldlargerfanout/capnote ifneeded.
- TP6frontlabel54.8,72.2 overlapSW2silk;TP8label64,75overlapU12silk/ESP_ENpad. MoveONLYlabelsnearactualprobe/considerU12relocation. Nofalsepass.
- NewhighcurrentVBUS/VIN/RAW/protectedLEDmainbusesnotroutedyet; criticalroutingonlylocalconverterandUSB+grounds. Total179unconnectedatpause.

ACTIVEplacementatpause(fixedincompact_layout.py):
U3(70,53.2),USBJ1(52,86.9),J3VH(93,82),J5data(92.7,74.5,90),J7(43.7,57,270),J6(43.7,71,270),J8(96.3,53,90),LDR97,63;
U4(78,70.5),L2(78.4,78.25,270);C21(78.35,67.6,180),C15(82.7,70.5),C16(82.7,67.1),C17(87.9,69),C18(78.1,73.3,180),R21(74.2,67.6,180),C20(74.2,69.25),R26(74.2,70.95),R23(74.2,72.6,180),R22(70.8,69.25),NT1(75.75,73.7),C19(72,74.5,180),R30(71.5,82.7,180);C31(78.4,84.2),C32(83.5,84.2),C33(88.4,87,90),C34(73.5,86.5),C35(78.4,87.7),C36(83.5,87.7).
U9(88.3,75.3),U14(65.2,80),D1(60.8,81.8),F1(59.6,77.5);D3(53,81.65),R5(57.8,64.8),R6(57.8,63.1);SW1(51.4,78.7),SW2(52,70),J2(64,86).
Logicstagewasfixedlate: L1(55.75,56),U2(49.1,61.8),C8(52.5,61.325,270),C9(49.3,65.8),C10(49.2,49.2),C11(49.2,52.3),C13(54.7,50.7),C14(58.2,49.2,180),U6(53.8,64.7),C61(55.3,61.325),U12(65.5,76.2),C65(69,76.2,90). TheseallspatiallyfitbutLOGIC_SW/BOOTand3.3Vnotyetmanualrouted.
TP1(43.5,87),TP2VIN(68.5,80.5),TP3(58.8,67),TP4(96,88.45),TP5(68,68.2),TP6(54.8,74),TP7(62.5,68.2),TP8(64,73.3),TH1(71.8,79.3),TP9NTC(69.5,85). MountsH1(43,82),H2(97,44)M2PROVISIONAL,notverifiedpostpositions.

Nextunimplementedplacementthinking(DO NOTassumeapplied):
Auto-packhasmanyprotectionRCsfarfromownICbecausegreedyspacepacking;needsfixedfunctionalblocksBEFOREautorouting. CurrentC58at86.75,66.5shouldnearU14pin7x66.1,80.7;R65IMONcurrently50,55shouldnearU14pin9;outputR48currently90,65.5shouldnearU9pin9 at89.36,75.075. Avoidshippingautopackasfinalfunctionalplacement.
A feasibleinputblockproposalnotyetcollision-tested: moveU12/C65awayfromcrampedinputcluster to(86,56)/(89,56,90);R61(65.3,75.5),R62(65.3,77.25),R63/R64rightcolumn(68.5,77.75)/(68.5,76),R65(68.5,79.5),C58(68.5,81.25),C59input1u0805(65.2,82.575),C60output1u0805(68.95,82.575);C0805actualbbox+-1.725x+-1.005 (earlierrough2.8heightestimateswerewrong).
ThisrequiresmoveTP2from68.5,80.5 to(92,68)withlabel(92,66.2),TP9NTCfrom69.5,85 to(83,59.5)label(83,61.3),andR30to(72.5,83.1,180). UpdateR30FBSENSEviafrom69.9,82.7 (wouldshortC60GND) to(72,84.1),bottomKelvinpaththen(69.2,81.3)->69.2,69.25;pickupRAWstillC31.
Candidateinputpowerescape: U14OUTstrip6x65.45,y78.8..81.2 escapeUPto2vias(65.45,78.3)/(66.2,78.3),.6/.3;routeVIN3AonIn2eastY78.3tomainbuck(crossingB-FBsenseavoided). F1VBUSFUSEDpad2(62.055,77.5)canfeed2smallvias(63.55,76.5)/(63.55,75.8),.45/.2outsidepaste;INstrip5x64.95escapeDOWNto(64.95,81.65),.45/.2theninputbypassC59VINleft64.25,82.575. NeedactualDRCnottrustthoughtgeometry. ThesecandidatesNOTcodedyet.

Preparedroutingtoolchain:
- ROUTING-TOOLCHAIN-A0-12.md primary-supportedworkflow/checksums.
- Useignored.tools/routing/java25/jdk-25.0.5+8-jre/bin/java.exe +freerouting-2.5.0.jar;officialnativeCLIcrasheskeepouts,doNOTuseit.
- Nativepcbnew ExportSpecctraDSN(board,path)/ImportSpecctraSES(originalBoard,path). Lockedtracks/viaspreserved;unlockedoldroutingdeleted;sessioncanmoveplacements,socomparealltransforms. Zonesretainedrefillafterimport.
- ToautofanoutGNDwhilekeepingIn1continuous:alllayersgloballyactive;NON-GNDclasses`(circuit(use_layer F.Cu In2.Cu B.Cu))`;GNDallowsall4. TestedignoredsyntheticGNDvias,0In1tracks,keepout,lockedobject/zonespreserved. GlobalIn1offpreventsGNDfanout.
- Markmanualpower+USBclassesignoreforautorouter;don'troute7Ablindly. ExactCLIcommandinreport. Defaultautoneckdowncanproduce.15mmsegmentsallowedbychosenmin.15;stillDRCcheck. --router.automatic_neckdown=falsecanleavecongestednetunrouted. NoactualboardDSN/SESyet.

Remainingholdsexplicit: actualmatrixcapacitancestability/voltage,ramptransients/OVPnuisance,maxfaultvoltage1usTYPnotguaranteed,source15V3Acablebrownout/inrushandfirmwarepowerlimit/thermalderating,7Atemperature/WCSP75umstencil/VIPprocess/USBslots/stackupimpedance,harnessmates,sourcingallocation,fullroutingandoutputinspection. Distinguishpilotordergatesfromphysicalproductionqualification;can'tphysicallytestunbuiltPCBbeforeorderingpilot. Don'tplaceordersorcontactfactorywithoutauthorization. Existinglampfirmwareunchanged.

## Routing continuation — active, 4 November 2026 (Brisbane)

This section supersedes the paused state above. The user resumed and said continue.
The design brief remains 60 x 50 mm maximum,45 W total input,initial ~7 A LEDs.
Current authoritative generator PCB has ERC0,geometryDRC0,133 unconnected after
new local PD bypasses,near-IC eFuse analog parts,large upper B.Cu3V3 distribution,
mainpower andUSB locked routing. Full compact pin/pad/outline/screens pass.

Two real isolated Freerouting jobs now exist. Job01 imported with231locked items,
129placements andallzones preserved after restoring only1nm export-rounding on2
positions; native28DRC/56unconnected,NOTpromoted. Job02 uses0.15signaltracks and
noautoneckdown; afternative-shape groundstitching:3danglingvia warnings and23open.
Bothworkdirectories remain ignored under .tools/routing/. Noorders orflashing.

Working integration baseline .tools/routing/dragon-a0-12-job02/ground-finish.kicad_pcb
nowhas21open and3oldwarnings,allGNDconnected. tools/finish_ground_routes.py reroutes
ONLY2unlockedFRONT_OV In2segments andadds2ordinarygroundvias,toavoidnewVIP.
AlloriginalmanualLOCKEDgeometryunchanged. DoNOT regenerate/overwrite it withbuilder.

Three agents doing isolated repairs on OWNcopies:
- ovp_review: tools/finish_pd_routes.py forlocalPD SDA,RESET,DISCH,VDD; maymoveonly
  specifiedunlockedroutergroundvia/SCLsegment ifneededfortightSDAescape.
- usb_sourcing: tools/finish_signal_routes.py forMIC_SD/LR,BOOT,EFUSEEN/PGOOD,
  INPUT_IMON_FILTERED andsafeNFCdanglingfanoutcleanup; fournets repairedsofar.
- bom_completion: tools/finish_supply_routes.py genericPIL/layeredAstar restricted
  to3V3,VIN_PD,VBUS_FUSED; baseground-finish; maycreategroundfillislandstostitchlater.
ThesehelpersCLIinput/output andmustbeapplied/integratedsequentiallywithnativeDRC.
NoagenteditingcommonnativeCAD. Rejectedrootfinish_power_branches.py wasdeleted;
itsignoredpower-finish/power-stitchedtrialfileshaveerrors andmustNOTbepromoted.

tools/stitch_ground_islands.py usesnativefilledpolygons andexactforeignshapes,
ordinaryviasoutsideallpads/paste. Default0.45/0.20mm at0.25mmgrid;--fine uses
0.40/0.20mm at0.05mmgrid. Itfixed8islandsinj02and1additionalnarrowU7island.
R62requiredmovingunlockedFRONT_OVroute;finish_ground_routesdoesbothgroundsites.

tools/routing_exchange.py export/import preservesstaticmainPCB,snapshotsDSN/SES,
assertslockedtracks/viasincludingfillcapflags,placements,zones andnoIn1tracks.
ItrestoresONLY<=2nm positionrounding thenrequiresEXACTmatches;notrealplacementwaiver.
Mainbuildernowprotectedbychecks/routed-candidate-promoted.json sentinel oncea
routedcandidateispromoted;anexplicit--discard-promoted-routingflagwouldberequired
foranylaterdestructiverebuild. Sentinelnotyetcreated.

Remainingrootwork: integrateallhelpers onground-finish;fullnativeDRC/ERC/padmap,
stitchnewislands,cleanupdanglingunlockedfanoutstubswithoutlosingconnectivity;
independentcompleteboardpower/RF/USBgroundreview;promoteonlyhonestcurrentcandidate
andprotectit;renderactualroutedpreviewsandupdatecheckpoints. MANUFACTURING-NOTES-
A0-12.md andlibrarynoticesupdated. 3filled/cappedU4viasremainexplicitfactoryhold;
allnewrepairviasordinaryandoutsidepaste. Matrixelectricalidentity/processacceptance,
pilotstability/OVPpeak/temperature/inputbudgetremainopen;pilotordergatesandphysical
productionqualificationareseparate.Noorderreadyclaim.

## Latest user pause — integration work saved

The user explicitly paused. All three child agents are interrupted or completed.
A process check found no matching running routing/Python/KiCad repair process.
Stop design work until the user resumes. No orders, factory messages, commits,
firmware changes, hardware power operations or flashes occurred.

AUTHORITATIVE main kicad/Dragon-V2.kicad_pcb remains the clean generated critical-
routing base:60x50mm,ERC0,geometryDRC0,133unconnected. checks/pre-route-results.json
was refreshed and compact pin/pad/outline/screens pass. NO signal candidate was
promoted. checks/routed-candidate-promoted.json sentinel is NOT created. Builder
now refuses to rebuild when that sentinel exists unless explicit discard flag.

Important isolated candidates and helpers (all route scratch under ignored.tools):
1. dragon-a0-12-job02/stitched.kicad_pcb:3danglingwarnings,23opens.
2. ground-finish.kicad_pcb:allGNDconnected,3oldwarnings,21opens.
   tools/finish_ground_routes.py handles2ordinaryGNDvias anddetoursONLY2unlocked
   FRONT_OV In2segments. No additional filled/capped vias beyond U4's original3.
3. pd-finish/final.kicad_pcb:tools/finish_pd_routes.py closesall5PDlinks,SDA/RESET2/
   VDD/DISCH;0geometryerrors,3oldwarnings,18opens from23. Adds170objects,14vias,
   movesoneunlockedGNDvia58.709957,74.661160→59.7,75.2. Provenancefinal.pd-routes.json.
4. signal-finish/rework.kicad_pcb:tools/finish_signal_routes.py INPUT OUTPUT
   --local-rework closesMIC_SD/MIC_LR/BOOT/EFUSE_EN/INPUT_IMON_FILTERED,removesNFC
   redundantvia;0DRC(including0warnings),22opensincluding4newGNDfillislands.
   Replaces3unlockedESP_ENunderbodysegments and1LED_VOLT_SENSE Bdiagonal. Locked
   sourcepreserved.19newviasoutsidepaste,minholemargin0.150mm. EFUSE_PGOODomitted.
5. pgood-finish/final.kicad_pcb:tools/finish_pgood_route.py closesPGOOD onrework
   baseline:0DRC,22→21opens,othernetcountsunchanged. Usesordinary0.40/0.20via under
   R54 BODYcentre84.7,76.25 (notinpad;drilloutsidepaste),4newvias;replaces9UNLOCKED
   POWER_ALERT/EFUSE_ENrouteitems,alllockedpreserved. final.pgood-routes.json.
6. supply-finish/final.kicad_pcb:tools/finish_supply_routes.py closes7+3V3opens
   and2VBUS_FUSEDopens withnonewgeometryerrors; final.supply.json recordsVIN_PD1
   stillopen. Agenthadfoundshorter~23mm0.5mmVINlogicfeed,butnativeIn2USBshield
   thermalstarvedsoitwasrolledback. A75mm0.2mmVINtrialwasrejectedforroutequality.
   AgentwasinterruptedwhileallowingbroadB3V3planeclear/refill (notabsoluteoutline
   keepout) tofindwider/shorterVIN. DoNOTmistakerejectedtrialforacceptedVINrating.

INTEGRATION experiments,notready/notpromoted:
- merge_routing_candidate.py BASE VARIANT CURRENT OUTPUT preservesalllockedbase,
  parts/padnets/zones andmergesroutingUUIDs. Itworkedforrootground+PD→merged-pd
  (3oldwarnings,16opens). ThenSignalreworkmerge→merged-signals had36DRCviolations
  fromindependentPD_RESET/PD_VDDroutes crossingBOOT/IMON;NEVERpromotethatfile.
- PGmergefromBASEsignal-finish/rework andVARIANTpgood-final onto merged-signals→
  merged-pgood.kicad_pcb. Itretainsintegrationcrosses;alsoNOTready.
- prepare_pd_integration.py removesONLYnewPD_RESET/PD_VDDobjects listedinoriginal
  pd-finish/final.pd-routes.json,frommerged-pgood→pd-replay-base.kicad_pcb. SaveWITHOUT
  refillandloadfreshinthenextprocess:bulkRemove+ZoneFill ontheSAMEnativeboard caused
  aKiCadPythonaccessviolation. Fileitselfsavesandloads;existingmanualcopperuntouched.
- finish_pd_integration.py reusesdefinitions/native-shapeenginefromPDhelperbefore
  itsrelocationsection,andreroutes2netsagainstcombinedsignalgeometry. Currentorder
  VDDfirst closesVDDbutRESET2linksunresolved;RESETfirstclosedbothRESETlinksbutVDD
  unresolved. Latestpd-replayed-vdd-first.kicad_pcb has16opens and1clearanceerror:
  existingPD_DISCHvia59.8,74.5 vsBOOT Btrack58.5,74.1 (actual0.1<0.2).
  ThatPD_DISCHintegrationconflictmustalsoresolvebeforeanypromotion. Wrappercurrently
  doesnotrerouteDISCH. Itdoesnotfalselythrowonunresolvedroutes;nativeDRCisauthority.
- Allpower-finish/power-stitchedtrialfileswereREJECTED;finish_power_branches.py
  wasdeleted. DoNOTuseanyrejectedfilejustbecauseitsopen-countislower.

Nextworkonresume: finishcombinedrouteintegration,notmechanicaldesign. Re-route
conflictingPDcentralescapesonactualcombinedgeometry (includingDISCHconflict), apply/
replaySupplyhelperoncombinedsignals,finishVINlogicfeedwithacceptablewidth/length,
stitchnewGNDfillislands,nativewholeboard/ERC/pad/outlinechecksandindependentpower/
USBreference/groundreview. Preserve285originalmanualLOCKEDitemsincludingU4VIPflags.
DoNOTchangeC4MPN/footprint/positionfromunfinishedroutingthoughts;nocircuitchange
wasmadeorreviewedthere. Otheragentisolatedrepairsaretested;combinedfitmustbetested.

Newsourcefiles:thisrunrouting_exchange.py,compact_power_routing.py,
stitch_ground_islands.py(with--fine0.40/0.20vias),merge_routing_candidate.py,
finish_ground_routes.py,finish_pd_routes.py,finish_pd_integration.py,
prepare_pd_integration.py,finish_signal_routes.py,finish_supply_routes.py,
finish_pgood_route.py. LocalNumPy3.11existsinKiCadLib/site-packages;DO NOTprepend
.tools/v2-pythonwhenusingit(containsdifferentversionandshadowsit). PILavailable.

DocsMANUFACTURING-NOTES-A0-12.md,LIBRARY-NOTICES,assemblyplan,README,statusupdated.
Currentpreview/a0-12topPNG/SVGiscriticalroutingbaseBEFORElatestPD/C5/C6/U7changes,
notcompletedrouting;regenerateactualpreviewafterpromotion. NoGerberorderrelease.
FactoryVIP/WCSP/stackup/slots,actualmatrixelectricalidentityandpilotqualification
remainopen. Keep60x50max,45Wtotal,initial7Atarget. Userenclosuredeferred.

## Active continuation — 5 November 2026

User resumed; workACTIVE, notpaused. CommonnativeCADstillcleanmanualbase133opens;
no candidate promoted/order/firmware/physicaloperation. Refreshed all54publicJLC
identitiesexact;checks/assembly-inventory-2026-11-05.json (sanitizedfields). OnlyU2
AP63203C780769 hasJLCavailable0vs110planning;warehouse114isNOTavailable. PCBWay/LCSC
retailsourcingseparate/lifecycleunverified. SOURCING-UPDATE-2026-11-05.md and
sourcing_report.py nowdistinguishfreshJLCsnapshot fromoldretail;all116placements
showexactidentityconfirmed. No blindpartsubstitution.

BestintegratedOLDlogiccandidate .tools/routing/integrated-current/ground-combined.
kicad_pcb has0nativeDRC,4opens:1oldL1underbody3V3fragment+3GND. BuiltfromPDfinal
candidate8 + dynamicSupplyreplay + VDDshort3waymerge + finegroundstitch. Supply
replayended1trapped3V3;VIN0.5mm long~66mm;newlogicislandwillprovide0.7mmshorterfeed.
PDqualityfix .tools/routing/pd-integrated-final/vdd-short.kicad_pcb native0DRC14opens;
shorten_pd_vdd.py removesold43–45mmVDDroute andreconnects viaordinary0.40/.20site
57.95,68.95,SDA Bdetourx58.55adding.736mm;U1→C4~7mm instead45. Alllockedpreserved.

ImportantLAYOUTqualityfinding: AP63203oldSW9.53mm+outputcaps10–12mmremote. Root
acceptedlocalizedF-side15-partrelayoutwithin60x50,noBOMchanges. Agentusb_sourcing
completed tools/propose_logic_island.py, ownproof .tools/routing/logic-refinement/
candidate.kicad_pcb native0DRC131opens frommanual133. Moves15refs,sourceproof33old
logicroutesremoved. L1(54,53.3,90),U2(54.5,60),C8(57.8,59.525,270),C9(50,60,180),
C10(52.9,47.8,180),C11(56.6,47.8),C13(58.8,53.5,90),C14(59.3,49.2,90),C61(51.2,64,270),
R18(48.8,50.9),C45(48.3,53.6,270),R67(48.8,49.2),R19(48.6,56.4),R68(48.55,63.5),
R69(48.55,65.2). LocalF SWpolygonunderSOTbody(noEP) gives~3.55mmpadedgepath;
COUTedgegap1.075mm. NewB.GNDpriority20pocket47..59/57.5..62.2. NoBcomponents.
Primaryproofallpowerlinks+padmaps+noenvelopeoverlaps+outsidepastepassed.

Roottriedhelperonfullyroutedground-combined;powerproofFAILSbecausedenseoldsignal
routesCUTnewSW/3V3zones. Nosavedlogic-integratedcandidateyet. Agentusb_sourcing
isCURRENTLY adding explicitintegrationpartial flag andselectivecleanupofOLD
conflictingautorouter/supplytracks/moved-padpastvias, plusoldtrackintrusionsinto
newLOGIC_SWpolygon. Willreturn0NEWgeometryerrors/newgapsreport, notclaimcompleted.
Originalmain7Abuck/USB/RF/connectorsremainfixed;onlyspecificoldLOGICroutesandlow-
currentroutingaffectedby15partsmayberemoved,recorded. Needgenericgaprouterthen.

Agentbom_completion finished tools/route_candidate_gaps.py (explicit--netslist,
signal.15,.05grid,.45/.2vias;power.5→.3fallbackreport;mainpower/USB/SW/GNDguards).
ActualPDRESETproof21→19opens0newerrors. ItrejectsBOOT_Nbecausecurrentguardmatches
allBOOT;fixguardtoallowESPBOOT_NwhileprotectingbootstrapnetsbeforeusingonR19.
Roothasnotmodifiedthatguardyet. OthercriticalquietFB/main7Anetsmuststaymanual.

Agentovp_review CURRENTLY fixing3remainingGNDsitesonowncopyofground-combined.
InputU14GND8siteblockedbyC60VINcapIn2branchx67. RootEXPLICITLYauthorizedlocalized
LOCKEDexceptionmoveonlyC60bypassbranchfrom(69,84)->67,82->67,78.3->66.2,78.3 to
x68vertical(closealternativerouteallowed),notmain3AVINtrunk/7A/USB. OrdinaryGND
viaaround66.7,80.25canthenfitoutsidepaste;exactnativeproofneeded. TMUXGND15thin
islandblockedbymicroampU6VDDvia53.2,62.9 .45. RootauthorizedSECONDlocalizedLOCKED
exceptionshrinkthatviato.40/.20(sameprocessasSS/PG)andmoveunlockedESPENvia/stubs
53.9,62.7→54.25,62.2togroundescapevia54.5,62.78. NewlogichelperRETAINSthatVDDvia
becauseitsold3V3removalboundsendy62.5. Bothlockedexceptionsneedsourceupdateand
explicitprovenancepreservationexclusions;doNOTsilentlywaivealllockedguards.
ThirdGNDupperrightR41/etc84..88/51..53mayquietstub/externalvia;nomoreVIP.

Aftergroundfixandlogiccleanup,applynewlogiccandidate+genericrouteronlyaffected
lowcurrentgaps,stitchGND,fullnativeDRC/ERC/pad/outline+independentfinalpower/USB/
RFreview;updategeneratorplacement/logicrouteswithoutregeneratingoverfinalboard;
protectpromotedCADsentinel. Needactualroutedpreviews+reviewpack,notorderclaim.
FactoryVIP/WCSP/stackup/slotsandactualmatrix/moduleidentity/pilotphysicalgatesopen.
MicmoduleMUSTlocal100n;C44mainboard43mmfromheadercannotcountasharnessbypass.
R41MICLR77mmstatictraceunnecessarybutnotprovedfunctionalblocker,leaveunlesseasy.
ADCcapsBEFOREU6intentionalpowered-offisolation;doNOTaddpost-switchcapswithout
backpowerreview. ADCroutes35–61mmaccuracy/settlingpilotmeasurementhold,notsole
hardwareOV/OCpath. Noenclosureworkorboardenlargementauthorized.

## LATEST USER PAUSE — 5 November 2026, after logic-layout integration work

User explicitly paused. All3agents interrupted/completed. Processcheck foundno
matchingPython/Java/KiCadrepair/routingprocesses. DoNOTcontinuedesignuntilresume.
Noorders,externalmessages,commits,firmwareedits,flashingorphysicaltests.

COMMONNATIVECADstillmanualbaseERC0/geometryDRC0/133opens;notpromoted. No sentinel
checks/routed-candidate-promoted.json created. Allcompletedrepairworkisincandidate
filesandCLIhelpers. Max60x50,45Wtotal,initial7A unchanged;noenclosurework.

BESTOLD-LOGICcandidate .tools/routing/ground-final/final.kicad_pcb hasNATIVEDRC0,
ONEremainingold3V3connectionunderL1,allothernets/GNDconnected. Sourceforitwas
.tools/routing/integrated-current/ground-combined.kicad_pcb (0DRC4opens),which
alreadyintegratesPD/SIG/PGOOD+Supplyreplay+VDDshort+finegroundstitches.
finish_ground_final.py completes3GNDsiteswith4explicitLOCKEDexceptions only:
3C60VINbypassIn2segments now69,84→67.5,82.5→67.5,78.3→66.2,78.3;microampTMUXVDD
via53.2,62.9 shrunk.45→.40/.20. Other5unlockedlocaleditsandnewGNDsitesdocumented
final.ground-final.json/final-drc.json. Groundsites66.7,80.25;54.5,62.78;84.95,51.0.
ESP_ENvia54.135,62.28 .40/.20 withIn2endpoint53.92,62.28 leftofUSBkeepout. MICLR
upperrightcorner84.8,50.6→84.7,50.5. Allothernetsoriginalcountsunchanged.
ThiscandidateisstillNOTreleasedbecauseoldlogicbucklayoutrequiresrefinement.

PDqualityfixshorten_pd_vdd.py succeeded: .tools/routing/pd-integrated-final/vdd-short
native0DRC14opens, U1→C4~7mminstead45mm. Ordinary.40/.20via57.95,68.95 fitsafter
oneunlockedSDA Btrackdetoursrightx58.55around68.69..69.5(adds.736mm).95removed,
23addedrecorded;noLOCKED/manual/C5/C6/placement/zonechange. Itwasmergedintoactual
Supplycombinedcandidatebeforeaboveground-finalbaseline. DoNOTreverttolongVDD.

SUPPLYhelperdynamicreplayonPDcandidate8 .tools/routing/integrated-current/supply-
combined.kicad_pcb accepted265objects,.5mmVINlong~66mm,allVBUS+VINclosed,1trapped
old-L13V3stillopen;zeroNEWgeometryerrors. VDDshortmerge→vdd-combined, fineground
stitch→ground-combined(0DRC4opens), thenfinish_ground_final→final0DRC1openabove.

LOGICREFINEMENTONGOING(importantnextstep):
- propose_logic_island.py F-only15relocations/BOMunchanged,newlocalSWpolygon/Cout
  closeandBGNDwindow;isolatedmanual-baseproof0DRC131opens(alllocalpowerlinksproved).
- Explicit--allow-partial-connectivity flag nowwritesintegrationINTERMEDIATE_NOT_
  APPROVEDevenwhenoldautotracescutnewSW/3V3zones. NEVERtreatthisflagascircuitpass.
- Applytorealnearcompleteinput ground-final/final.kicad_pcb ONRESUME,notoldmanual
  base. Agent'scurrentproofinputwasground-combined(before3groundfixes),soneedfresh
  replaytogetallgroundrepairsretained.
- cleanup_logic_integration.py deletesONLYoldremovablerouteitemsclashing15moved
  parts/newlogicroutesandproactivelyintrudingnewcriticalSW/Coutzones. Someoldlocal
  3V3/VINsupplytrackslockedareauthorizedlogic-refinementexceptions;preservemain7A,
  USB,RF,connectors,U3andPDlockedroutes. Recordallremoved/changeditems.
- Nativewxfillwarningafter8iterationswasreported,NOTignored. FlatteningnewBGND
  pocketresolvedconvergence: nowHOLEinexistingB3V3polygon[47,57.5..59,62.2] and
  originalpriority0BGNDfillsit;noextraoverlappingpriority20BGNDzone. Latestfresh
  fillmessagesempty/native_fill_convergedtrue. Thisauthorizedlocalzonechangeonly.
- Agentreported~160initialpad/routeclashes;cleanupremoved93oldconflictingitems
  after10proactiveSW/Coutintrusions. Lastmessagebeforepause:downonly2protected
  conflicts+manyobsolete danglingfragments. ProtectedconflictscamefromnewGLOBAL
  VINfeedcrossinglockedPD/I2C/VBUSgeometry. Agentwaschangingintegration-onlymode
  toOMITthatglobalVINfeed(localU2/C9VINstillintact/open);genericgaproutershould
  findlegalfeedinsteadofdeletingprotectedtracks. Normalisolatedproofkeepsitsfeed.
- Agentwasincreasingboundedcleanupdanglingfragmentpassesbecauseold77mmMICLR
  serpentinehasmanysegments. SourceeditsmaybecompletedbutNOTverifiedafterpause.
  Inspectsyntax/latestflagsandactualnativeDRCbeforeanyreplay. Scratchoutputs
  .tools/routing/logic-refinement/integration*.kicad_pcb and*-drc-1..13.json are
  INTERMEDIATES,mayretainprotectedconflicts;doNOTpromotefilename"clean"blindly.
- Afterlegalcleanup,routeaffectedLOWCURRENTgapsusingroute_candidate_gaps.py;
  criticalLOGIC_SW/BOOTmustmanualandnativepowerproofpass. MainCADsourceplacement/
  critical-logicroutesstillneedupdateandfinalstaticboardprotectionbeforerelease.

Genericgaphelperrootguardupdated: BOOT_N(ESPstrap)isALLOWED;bootstrapnetsstill
blocked. AddedcriticalLED_5V/RAWandquietbuckFB/MODE/SSguardstoforbidautomaticmain
power/analogrerouting. CLIexplicit--nets mandatory;defaultsignal.15/.05grid/.45-.2,
power.5→.3fallbacklogged;noGND/USB/SW/BSTrouting. ActualnativeproofPD_RESETdone.
Finalsourcefinish_supply_routes.py writescandidatesonlyandvalidatesrealDRC;
7newordinaryviasholesoutsideALLsolderpads,filled-cappedflagspreserved.

Othercompletedwork:
- FreshpublicJLCsnapshot54/54exactidentities,116fittedplacementsconfirmed,APIerrors0.
  U2AP63203C780769JLCavailable0,warehouse114,required110;PCBWay/LCSCretail/lifecycle
  unverified,separatefromJLC. C37533416available129;C22421991available298;C3911435
  available322;C116501available426for220switches. SourceSOURCING-UPDATE-2026-11-05.md,
  checks/assembly-inventory-2026-11-05.json;nostockreservation. Don'tblindsubstitute.
- ManufacturingnotesnowrecordnativeU3thermalpattern3.9mmgroundland+12×0.2drilled
  groundconnections,tentedB.Mask,nine0.9mmpastewindows. Distinctfrom3U4filled/capped
  VIPs;newrepairviasremainoutsidepaste. Stillfactoryassemblyprocessacceptancehold.
- ADCcapsBEFORETMUXintentionalbackpowersafety;noafter-switchcapsadded. LongADC
  routesnoise/settlingpilotmeasurementsneeded,notsolehardwareOV/OCprotection.
- INMP441modulemusthaveown100nlocalbypass;C44farfromheadercannotcountacrossharness.
  R41MICLRstatic77mmunnecessarybutnotdemonstratedfunctionalblocker.
- EspressifprimaryRFguideprefersantennaoutsideboard/boardcutoutand15mmend-product
  clearance;existingRFkeepoutpreserved,noclaimRFthroughput/rangequalification.

Workerstateatpause:usb_sourcinginterruptedlogiccleanup;ovp_reviewcompletedground
final;bom_completioninterruptedREADONLYUSBreference/return-viareview(notyetreported).
ResumeUSBreviewifneeded:checkIn2GNDunderBpair55.4/55.8,y65..78excludingviaends;
existingD3transitiongroundnear53,80.75;IC-sidegroundreturnviashavenotbeenfully
qualified.Candidates55.25,62.3and56.7,65.75(.45/.2)wereROOTIDEASONLY,notchecked/added.

Remaining: finishlogicintegration/reconnectgaps/stitchground;fullnative0DRC/0open,
ERC/padmap/outline,independentpower/USB/RFreview;actualnewroutedpreviews;update
source/checkpoints/guardandreviewpack. FactoryVIP/WCSP/stackup/slots,actualmatrix/
moduleidentityandpilotphysicaltestsremainopen. Noorderreadyclaim.

## COMPLETED CAD ROUTING & LOGIC-BUCK INTEGRATION — 7 November 2026

Full backup of `hardware/v2` and `.tools/routing` before final integration is
preserved in `.tools/v2-reference/backup-before-final-2026-11-07/`.

Completed steps:
1. Applied `tools/propose_logic_island.py --allow-partial-connectivity` and
   `tools/cleanup_logic_integration.py` onto `.tools/routing/ground-final/final.kicad_pcb`
   to relocate the 15-part 3.3 V logic-buck (`U2` AP63203) island (`L1`, `U2`, `C8`,
   `C9`, `C10`, `C11`, `C13`, `C14`, `C61`, `R18`, `C45`, `R67`, `R19`, `R68`, `R69`)
   with a compact `LOGIC_SW` front polygon (~3.55 mm pad-to-pad path), close output
   capacitors, and the `B.Cu` `GND` window under `U2`, while preserving all 80 other
   footprints and all main 7 A buck, USB, RF, connector, `U3` and PD locked routes.
2. Updated `tools/finish_supply_routes.py` and `tools/route_candidate_gaps.py` with
   fine-pitch same-net pad unblocking around `U6` (`TMUX1511RSVR`), multi-profile
   clearance/inflation retries, and SWIG object retention during DRC rollbacks.
3. Routed all remaining open connections (`VIN_PD`, `LOGIC_EN`, `PG_3V3`, `+3V3`,
   `LED_VOLT_SENSE`, `BOOT_N`, `MIC_SD`, `LED_IMON_ADC`, `LED_IMON_FILTERED`, and
   `LED_5V` sense tap to `R68:1`) and stitched the remaining 2 `GND` islands using
   `tools/stitch_ground_islands.py --fine` (`.tools/routing/final-integration/final-stitched.kicad_pcb`).
4. Verified all invariants on `final-stitched.kicad_pcb` (`2,935` tracks/vias):
   - Native KiCad DRC: **0 violations (0 errors, 0 warnings), 0 unconnected items**.
   - 0 signal/power tracks on `In1.Cu` (`GND` plane).
   - 0 ordinary via conflicts with pads/solder paste (`ordinary_via_pad_conflicts: []`).
   - 0 intrusions into protected power polygons or rule areas (`protected_polygon_conflicts: []`).
5. Updated `tools/compact_layout.py` (all 127 components locked at their final
   coordinates) and `tools/compact_power_routing.py` (updated logic-island local
   routing), promoted `final-stitched.kicad_pcb` to `kicad/Dragon-V2.kicad_pcb`,
   and created `checks/routed-candidate-promoted.json` so `build_design.py` refuses
   accidental overwrite unless `--discard-promoted-routing` is explicitly passed.
6. Re-ran `tools/pre_route_check.py`: `checks/pre-route-results.json` records
   `native_erc_violations: 0`, `native_pcb_drc_violations: 0`,
   `native_pcb_unconnected: 0`, `automated_schematic_and_screen_checks_passed: true`,
   and `cad_connectivity_gate_passed: true`.
7. Exported updated 2D SVGs and 3D renders in `preview/a0-12/` and
   `preview/board-placement.png`.

Remaining pre-pilot manufacturing & physical qualification holds (not CAD routing):
- PCBWay process acceptance for the 3 filled/capped `U4` PGND vias, `U9` PowerWCSP
  75 µm stencil, `J1` 0.60 mm NPTH locator slots, and 4-layer stackup/USB impedance.
- `U2` (`AP63203`, `C780769`) assembly stock allocation (0 available at JLCPCB;
  verify PCBWay/retail stock before pilot order).
- Physical pilot board testing: D-CAP3 stability with actual matrix capacitance,
  OVP transient/fault peaks, 15 V / 3 A USB-PD boot/downshift/inrush, ADC telemetry
  settling/calibration, and 7 A sustained thermal measurements.


## PCBWay quotation export review — 7 November 2026

Prepared the pilot quotation package in ignored local output/local/pcbway/Dragon-V2-A0-12-pilot-quote/. Generated Gerbers, separate plated/non-plated drill/slot files, 54-line BOM for 116 purchased placements, 113-entry SMT centroid CSV, THT position reference, assembly drawings and manufacturing notes. Native ERC and board DRC pass with zero unconnected items. The separate schematic comparison has 163 recorded warnings for metadata, mechanical footprints and intentionally unused nets.

Export visual review found the J5 silk beside the light sensor. Corrected only its coordinate from (94.25,60.75) to (96.6,64.75), updated compact_layout.py and promotion provenance, and reran native DRC to zero. Routed copper and placements compare unchanged by an exact text diff. Current PCB SHA256 6e8d5858c986ef5d7919c2c15a497bb44a7aa46ca6f24efa4299936352621a19.

Factory process acceptance, AP63203 procurement, final factory CAM approval, STUSB4500 NVM/V2 firmware/test procedure and physical pilot qualification remain open. Pilot quantity is left for the customer to enter. No factory contact or order was made.
