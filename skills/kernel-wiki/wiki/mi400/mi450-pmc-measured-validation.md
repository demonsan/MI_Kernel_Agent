---
{
  "id": "mi450-pmc-measured-validation",
  "title": "MI450 PMC measured validation: scope, exact WMMA weights and remaining gaps",
  "type": "counter",
  "arch": "mi400",
  "classification": "private",
  "confidence": "measured",
  "tags": [
    "pmc",
    "measured",
    "validation",
    "gfx1250",
    "wmma",
    "ea-bytes",
    "latency",
    "level",
    "scoped-zero",
    "no-corpus"
  ],
  "ip_blocks": [
    "SQ",
    "TCP",
    "GL1A",
    "GL1C",
    "GLARBA",
    "GLARBC",
    "GL2C"
  ],
  "sources": [
    "mi450-pmc-reference",
    "perfmon-mi400",
    "spg-mi400"
  ],
  "related": [
    "mi400-pmc-records",
    "mi400-attribution-rules",
    "mi400-event-accum-prev-level",
    "mi400-event-wmma-cycles",
    "mi400-gl2-ea",
    "mi400-lds-gl0",
    "mi400-corrections-ledger"
  ],
  "performance_claims": [
    {
      "env": "E13 2026-10-08 d07-2 MI450B0/gfx1250/wave32 HIP7.16.26315, config8c40fc64, full frozenhost/SO/CO+matchingCK/PREPOST/rawaudit",
      "gpu": "MI450B0/gfx1250",
      "dtype": "FP32/FP32acc",
      "shape": "WMMA16x16x4,1024waves,4distinctaccchains,R16/64/256",
      "metric": "rawtypedWMMAFLOPconversion and vec32issue count",
      "value": "raw×128=2×16×16×4×Nwmma exactly every primarysample/pass; vec32=Nwmma/control0",
      "source_id": "stage0_pmc_atlas/design/PMCAB/E13_D160_WMMA_FP32_FLOP_VERIFICATION.json",
      "source": "ab8ce03950122a3215a306817bdee39572db450634edf5f437abf4d910f1d908"
    },
    {
      "env": "E13 2026-10-08 d07-2 MI450B0/gfx1250/wave32 HIP7.16.26315, config8c40fc64, full frozenhost/SO/CO+matchingCK/PREPOST/rawaudit",
      "gpu": "MI450B0/gfx1250",
      "dtype": "FP16/FP32acc",
      "shape": "WMMA16x16x32,1024waves,4distinctaccchains,R16/64/256",
      "metric": "rawtypedWMMAFLOPconversion and vec32issue count",
      "value": "raw×2048=2×16×16×32×Nwmma exactly every primarysample/pass; vec32=Nwmma/control0",
      "source_id": "stage0_pmc_atlas/design/PMCAB/E13_D160_WMMA_FP16_FLOP_VERIFICATION.json",
      "source": "3ccebc748e1697dd8d005f35839fb8e8eb336c0014245fe066ee0ca83c8c5c17"
    },
    {
      "env": "E13 2026-10-08 d07-2 MI450B0/gfx1250/wave32 HIP7.16.26315, config8c40fc64, full frozenhost/SO/CO+matchingCK/PREPOST/rawaudit",
      "gpu": "MI450B0/gfx1250",
      "dtype": "BF16/FP32acc",
      "shape": "WMMA16x16x32,1024waves,4distinctaccchains,R16/64/256",
      "metric": "rawtypedWMMAFLOPconversion and vec32issue count",
      "value": "raw×2048=2×16×16×32×Nwmma exactly every primarysample/pass; vec32=Nwmma/control0",
      "source_id": "stage0_pmc_atlas/design/PMCAB/E13_D160_WMMA_BF16_FLOP_VERIFICATION.json",
      "source": "d993da98f27e9c444af3994edea5441926c3847c1a1477a6fb7f3ed4345cfb21"
    },
    {
      "env": "E13 2026-10-08 d07-2 MI450B0/gfx1250/wave32 HIP7.16.26315, config8c40fc64, full frozenhost/SO/CO+matchingCK/PREPOST/rawaudit",
      "gpu": "MI450B0/gfx1250",
      "dtype": "FP8/FP32acc",
      "shape": "WMMA16x16x64,1024waves,4distinctaccchains,R16/64/256",
      "metric": "rawtypedWMMAFLOPconversion and vec32issue count",
      "value": "raw×4096=2×16×16×64×Nwmma exactly every primarysample/pass; vec32=Nwmma/control0",
      "source_id": "stage0_pmc_atlas/design/PMCAB/E13_D160_WMMA_FP8_FLOP_VERIFICATION.json",
      "source": "62cec24ac1d607a9e9b7124e9d1c6a409f9a01679354ad9488c43dcbe53dfe8e"
    },
    {
      "env": "E13 2026-10-08 d07-2 gfx1250/wave32/HIP7.16.26315, separatederived2PMCwindow SHA-boundcombinedconfig",
      "gpu": "MI450B0/gfx1250",
      "dtype": "u32pointer/trace",
      "shape": "B1WG32lane0/F4KiB/H64,512,4096",
      "metric": "reduce(accumulate(LEVEL_WAVES,HIGH_RES),sum)",
      "value": "all19PMC samples= samewindowWAVE_CYCLES+1; WAVES1",
      "source_id": "stage0_pmc_atlas/design/PMCAB/E13_D163_LEVEL_DIAG_DERIVED2_EXACT_CELLS.json",
      "source": "567b8c4be0bd77466f2d08646caae027ac781cc91642152b26be65c0408ad77b"
    }
  ],
  "source_kind": "benchmark-log",
  "source_locator": "stage0_pmc_atlas/design/PMCAB/REV11_FINAL_VERIFICATION.json",
  "source_version": "D165/consolidatedthroughrev11/2026-10-08",
  "evidence_scope": "Only named captured synthetickernels/shape/host/epoch, not real-kernel optimizationcorpus/full physicalcounter semantics"
}
---

# MI450 PMC measured validation

**INTERNAL-ONLY.** Measured confidence belongs to the explicit claims below, not every PMC semantic or bottleneck recipe. Human paused real-kernel corpus on2026-10-08; no production optimization certification. Updated underD165 improvementloop; exactpre-existingworktree preserved and independentreview required.

## Scope / admission

- MI450B0/gfx1250/wave32; HIP7.16.26315/clang23; pinnedOpus cb671fc4…; canonicalgfx1250 configSHA8c40fc64… . Hosts b8-2 (earlieracceptedepochs), d01-3(E12), d07-2(E13); everyfamilycomplete ononehost, no crosshost/epoch/dose/pass/role pooling. A0 sourceclaims are NOT E13B0 measurements.
- OriginalD92selected246targets:245collected=179response+66scoped-zero,1MSGsafetyblocked. Canonical5768definitions are not5768validatedcounters. 74conceptualcoverageIDs indata/pmc.json remainunbound; their absenceofmapping does NOT negate namedconfigeventcollection.
- Instrumentadmission precedesformulas: actualsymbol/agent/geometry/one dispatch/fullcounterset/finitevalues/fullmatchingCK, frozenhost+deviceSO+embeddedCO/sourceinitialBASE/currentGO percasePREfinallyPOST, independentn3+ownAA, transportsSHA. Ledgerok/rc0/aCSVfile/positivecompanion alonecannotproveatargetwascollected.

## Per-block latest selected targets
|Block|Selected|Response|Scoped-zero|Blocked|Measured levers / qualification|
|---|---:|---:|---:|---:|---|
|SQ|21|18|2|1|dependencywait/usefulgap/SALU64packet/IFETCHfootprint/typedWMMA; no MSG/fuseforcing|
|TX/TCP|24|18|6|0|coalescedmemory/THpolicy/knownboundsLFIFO V2/async/LDSRAW-vsbank/input-outputarbitration|
|GL1A|78|54|24|0|legalread/write/atomicbursts/portandchannelcandidate; physicalVA→PApinningnotproved|
|GL1C|15|9|6|0|clusterC4completeparticipants/typedfull-pairmask/N1,16,64/returnpressure; EARLY/TRACKER/DOWNGRADE remain0|
|GLARBA|54|42|12|0|requestports/arb/inflightdose; noownbytegranulecounter|
|GLARBC|49|33|16|0|SMEM/VMEM/TDMrequestsize/levels; READ32/256descriptionvspecconflictnotresolvedbyname|
|GL2C|5|5|0|0|read/write/RW64MiB..2GiB/hot32MiB, WB/INV, taggedreadpolicies; HBMabsoluteunitsnotclosed|

**Every selectedcounter + latestlever/value/evidence:** [consolidatedstatus](<../../../../../stage0_pmc_atlas/design/PMCAB/PMC_VALIDATION_STATUS.md>) and [latestview](<../../../../../stage0_pmc_atlas/design/PMCAB/PMCAB_LATEST.md>) (fullinputSHA inprovenancetablebelow). Responsemeansnonzerointhatvalidscope, notnecessarilycleanmechanismseparation. Scoped-zeroisnot“good,”“bad,”“nohardware,”or“codeineffective.”

## Exact compute relations now usable (native shapes only)

Nwmma=1024waves×4chains×R; R16/64/256. Full4×256matrixoutputs/wave and operand/LDS/input/guardoracles passed. No-WMMAcontrol has matchedloops/LDS/VALU witness/outputlayout butC0—not an equal-mathsoftwareGEMM.

|dtype / accumulator|shape|rawweight q|TheoreticalFLOP atR16/64/256|Verified|
|---|---|---:|---|---|
|FP32/FP32|16×16×4|128|134217728 / 536870912 / 2147483648|raw×q=2MNK×Nwmma every primarysample/pass; vec32=Nwmma, control0|
|FP16/FP32|16×16×32|2048|1073741824 / 4294967296 / 17179869184|sameexactrelationship|
|BF16/FP32|16×16×32|2048|1073741824 / 4294967296 / 17179869184|sameexactrelationship|
|FP8/FP32|16×16×64|4096|2147483648 / 8589934592 / 34359738368|sameexactrelationship|

**Notvalidated:** arbitrarylayout/K/sparse/scaled/FP4/FP6/BF8mixed/FP64/I8, peakutilization, physicalinstancebinding. I8instructionexists butpinnedOpuswrapperdoesnotdispatchit; nohardwareabsenceconclusion. A0halfthroughputisnotauthoritytobothhalveanyFLOPweight. Work-sentcycle/vec32ratioisnotwalltimeorrepeat-rateinstrument; keepoldATTsingleopcode8cyclescope separate.

## Memory: known source bytes ≠ physical HBM bytes
|Candidate / measuredscope|Observation|Permitteduse / refusal|
|---|---|---|
|EA_WRREQwrite/RW, **P2 only**, B256WG128b128DEV|logicalwrite/request127.8237..128.0624(write),127.7417..127.9411(RW); P3 is a separate window and extends the upper bounds|~128Blogical/request empiricalinthiscoalescedscope, NOTuniversalwritepacket/HBMunit|
|Σ32/64/128/256×EA_RDREQ_*B|weighted/logical1.197927..1.198079(read/RW)|candidateweightedrequestquantity; doesnot equalsoftwarepayloadorprovepacketpartition|
|32×EA_RDREQ_DRAM|readonly/logical1.1921..1.1977; RW0.7845..0.8154|vendorbyte-modelnotuniversalphysicalHBMsourcebyteformula|
|32×EA_WRREQ_DRAM|write/RWwrite/logical~1.4374..1.4378|protocol/cache/writeback/population/reductionunresolved; noachievedHBMBWcertificate|
|SECTORS_WRITTEN / EA_RDDATA_32B|all0 in valid largepayloadwindows|nottriggeredhere; doNOTimputenoactualwrites/reads|
|EA_WRREQ_64B|absentfromsearchedcanonicalconfig5768names|do notinvent; _64existingvariantisinstance64selectnot64Bsize|

ReadM plusfixed512KiBwitnesswrite; writeW=M/nopayloadload; RWA→B/R=W=M; M64/256/1024/2048MiB. Controlre-reads/re-writeshot32MiB atsameinstructions/logicalbytes. Differentpassrequests/sizebuckets notsimultaneouspartition; HIT+MISSdoesnotnecessarilycountREADsamepopulation. Sourcebytesexactdoesnotcertifybusbytes.

## Latency / LEVEL diagnostic

- Dependentlane0pointerchase versusindependentbatch8 loads samesequence/H1024,4096,16384/F4KiB..2GiB/WGP-DEV. Actualtraceandinputunchanged verified. **L1 pass only**, WGP chaseWAIT/H atH16384:4KiB298.2,128KiB324,16MiB774.1,256MiB815.8,2GiB819.9; DEVsmallF651.3/785.3then~790. **The separate L2 pass** has DEV662.9/802.2then~806; do not pool or substitute the windows. Relativeorderingwithinexplicitcohortonly.
- SamewindowGL1C/GLARBC/EA readLEVEL/requestcandidate ratios remainpartial: denominator0undefined; fewsmallWGPtransactionsmaybeprologuebackground; matchingrequestsincludeatomic/NOPpopulationwhereapplicable. No crossblockclockconversion/ns/cachetierlandingproof; footprint/LCG/fullperiodnotguaranteedallHBMlatency. τfitwithinterceptdescriptive, wholeWAVEcyclesincludetracewrites/compute.
- RawSQ_LEVEL_WAVES/ACCUM_PREVvalidRAW22 both0 whileWAVES/WAVE_CYCLESpositive. RawSQlevelcannotbeassumedalreadyintegrated; do notdoubleintegrateGL1/EAfieldsalreadydefinedcyclesinflight.
- FirstAPPENDderiveddiagnostic:3CKpass/19PMCmissingtarget, **NOT_ADMITTED / not0**; installedSDKdidnotreadAPPENDvariable. NewD163combinedconfigdirectory=canonicalbase+exactly1uniqueD160deriveddefinition/APPENDunset/newdiag2copy/GOhashbindings preservedoldbase/tools. SuccessfulDERIVED2all19PMC: `reduce(accumulate(LEVEL_WAVES,HIGH_RES),sum) = samewindowWAVE_CYCLES +1`, WAVES1. Thisvalidatessinglewaveintegrationroute, notmultiwave occupancyorslot/instancecoordinates.

## Rules corrected from measured/spec evidence

- No-suffixTCPdoesnotuniversallymeanRow0+Row1: LFIFO_STALLspecsaysRow0; bankconflictbase saysLDS0+LDS1. Readfullselectorqualification. ROWisdualportnot6physicalLDSsegments; diagramSIMDlabels/WGwaveordinal/hardwareSIMD_IDdifferent, no universalwaveidparity→profilerrow.
- 251.55cyclefitandcounterequalitydescriptive, not256physicalinstanceproof/samephysicalwire. SourceTable1states64-bitnormalperfmoncounts; apparent32-bitceilingdoesnotprovehardwarewidth/clamp.
- Positivecompanion+VMPstatecorroboratescollectionbutdoesnotproveparticulartargetselector/units; checktargetsetandmissingwarningsfirst. No fixed5%2sigma portableeffectfloor; ownAAmaxnotCIorduration-matchedambientbound.
- HistoricalprofilerhangrecorddoesNOTlicensebroadnamepkill/foreigncleanup. StrictauthorizedownPIDtoken/starttimeboundedTERM/KILL+STOP_ALL/POST applies; noexecutionauthorityfromwiki.

## Private evidence index (path + full SHA256)

BulkR6/source/binariesstayinstage0privateworkspace, notcopiedintowiki/Git. Locationsbelowareworkspace-relative; retention: existingacceptedstage0archive+currentR6; backupowner: Lead/runner privateproject, no newbackup/publicationclaim. Linkportabilityrequiresbothsiblingrepos; missingcloneartifactmustbereportedasmissingnot0.

|Evidence workspace path|SHA256|
|---|---|
|[stage0_pmc_atlas/design/PMCAB/PMC_VALIDATION_STATUS.md](<../../../../../stage0_pmc_atlas/design/PMCAB/PMC_VALIDATION_STATUS.md>)|`b42e9d680b65bc4ed3581d91ddc8ae74837ea043b1b1b354499347a2b2c9235b`|
|[stage0_pmc_atlas/design/PMCAB/PMCAB_LATEST.md](<../../../../../stage0_pmc_atlas/design/PMCAB/PMCAB_LATEST.md>)|`3a29174e289dd1563f884195e85f286eb33e99a502fb0174edda7af5a0013415`|
|[stage0_pmc_atlas/design/PMCAB/PMCAB_LATEST_VERIFICATION.json](<../../../../../stage0_pmc_atlas/design/PMCAB/PMCAB_LATEST_VERIFICATION.json>)|`93d9e6df55ecd6d9c17ccc3e294455165bf9fab9d9f180640748d506d332c4c1`|
|[stage0_pmc_atlas/design/PMCAB/REV11_EVIDENCE_ROWS.json](<../../../../../stage0_pmc_atlas/design/PMCAB/REV11_EVIDENCE_ROWS.json>)|`0322181581c9b2eb1bf68732a9dd32b835e75b84bd39a5ceb45199e3e2004493`|
|[stage0_pmc_atlas/design/PMCAB/REV11_FINAL_VERIFICATION.json](<../../../../../stage0_pmc_atlas/design/PMCAB/REV11_FINAL_VERIFICATION.json>)|`3c4490f921d217428c2be561fa2548b4bfc7cf4105340c351e5d06725d8ec88a`|
|[stage0_pmc_atlas/design/PMCAB/D160_BOUND_READINESS.md](<../../../../../stage0_pmc_atlas/design/PMCAB/D160_BOUND_READINESS.md>)|`b69a4f5049bef1954e28a69767cf1503eec136fa56d67af4275e0286522e0f3d`|
|[stage0_pmc_atlas/design/PMCAB/REV10_FINAL_VERIFICATION.json](<../../../../../stage0_pmc_atlas/design/PMCAB/REV10_FINAL_VERIFICATION.json>)|`1b32612406908e80a621216465785e3f76b6b5004d0030915dc9b29fd0bc07a1`|
|[stage0_pmc_atlas/design/PMCAB/D165_WIKI_AUDIT.md](<../../../../../stage0_pmc_atlas/design/PMCAB/D165_WIKI_AUDIT.md>)|`517617a89b095f1684ea955a23c5ef364821c1a0e3c121f215d0306de4b4e55e`|
|[stage0_pmc_atlas/design/PMCAB/perfmon_spec/WIKI_VS_SPEC.md](<../../../../../stage0_pmc_atlas/design/PMCAB/perfmon_spec/WIKI_VS_SPEC.md>)|`1952dc56557110097cae78a6513961b75189d2aef0d3c0d13c39d91f26d000ca`|
|[stage0_pmc_atlas/design/PMCAB/E13_D160_MEMORY_BYTES_BYTE_MODELS.json](<../../../../../stage0_pmc_atlas/design/PMCAB/E13_D160_MEMORY_BYTES_BYTE_MODELS.json>)|`3b94ed54f5d2ddaca45e10337ed9229c6c5d1538d49be2f2ccd25854106b4f19`|
|[stage0_pmc_atlas/design/PMCAB/E13_D160_LATENCY_CHAIN_LEVEL_MODELS.json](<../../../../../stage0_pmc_atlas/design/PMCAB/E13_D160_LATENCY_CHAIN_LEVEL_MODELS.json>)|`1f1963970a8d2624b66df68eccf34eb78a02a2cb4878111d91ad8767ce0f3da1`|
|[stage0_pmc_atlas/design/PMCAB/E13_D163_LEVEL_DIAG_DERIVED2_EXACT_CELLS.json](<../../../../../stage0_pmc_atlas/design/PMCAB/E13_D163_LEVEL_DIAG_DERIVED2_EXACT_CELLS.json>)|`567b8c4be0bd77466f2d08646caae027ac781cc91642152b26be65c0408ad77b`|
|[stage0_pmc_atlas/design/PMCAB/E13_D160_WMMA_FP32_FLOP_VERIFICATION.json](<../../../../../stage0_pmc_atlas/design/PMCAB/E13_D160_WMMA_FP32_FLOP_VERIFICATION.json>)|`ab8ce03950122a3215a306817bdee39572db450634edf5f437abf4d910f1d908`|
|[stage0_pmc_atlas/design/PMCAB/E13_D160_WMMA_FP16_FLOP_VERIFICATION.json](<../../../../../stage0_pmc_atlas/design/PMCAB/E13_D160_WMMA_FP16_FLOP_VERIFICATION.json>)|`3ccebc748e1697dd8d005f35839fb8e8eb336c0014245fe066ee0ca83c8c5c17`|
|[stage0_pmc_atlas/design/PMCAB/E13_D160_WMMA_BF16_FLOP_VERIFICATION.json](<../../../../../stage0_pmc_atlas/design/PMCAB/E13_D160_WMMA_BF16_FLOP_VERIFICATION.json>)|`d993da98f27e9c444af3994edea5441926c3847c1a1477a6fb7f3ed4345cfb21`|
|[stage0_pmc_atlas/design/PMCAB/E13_D160_WMMA_FP8_FLOP_VERIFICATION.json](<../../../../../stage0_pmc_atlas/design/PMCAB/E13_D160_WMMA_FP8_FLOP_VERIFICATION.json>)|`62cec24ac1d607a9e9b7124e9d1c6a409f9a01679354ad9488c43dcbe53dfe8e`|

### Actual code / binary / recipe scope (do not replace with page confidence)
|family|Frozen host / deviceSO / embeddedCO SHA256|CaseSPEC / raw identity evidence|
|---|---|---|
|D160_MEMORY_BYTES|`device_library=4f84767521a205893641579a11b9aaabc422bf00f8d6af7af2e1a594aec619ee; elf=de73a8176e53e46032e0d668f0abcfd43dda8fcf010372f69c54e6d261df114f; host=fe6cf27a0a67fb2bde96a7a07156d34d6e35b276aa4436df26069a15b05bc5d8`|[actualSPEC](<../../../../../stage0_pmc_atlas/measure/PMCAB_E13/D160_MEMORY_BYTES_R6/E6_SPEC.json.used>) SHA`f9ee4b509a49d24d685c482b6f803a5fc2e1e462c51dd006b008e0cedf362981`; [exactcells](<../../../../../stage0_pmc_atlas/design/PMCAB/E13_D160_MEMORY_BYTES_EXACT_CELLS.json>) SHA`4b36039ccbfacac01f4cc738d11e9b46b84f95aae6d21216efdde6283208438b`|
|D160_LATENCY_CHAIN|`device_library=b60553729f9e2a1a618ade65aaa92a56e983755d888a9cfeb9672733b2a89a26; elf=923db6e60ba58466f69cf738653d87ffebdcbcae6824c45d1cb7cbb8af1a6516; host=359e3d61a2872498d5feac526be0ee2bc32136e2d429abded97b021060bd9065`|[actualSPEC](<../../../../../stage0_pmc_atlas/measure/PMCAB_E13/D160_LATENCY_CHAIN_R6/E6_SPEC.json.used>) SHA`1d350c8957ef6630989670d706aa605ef8a7a0ea3f9428af4ced6897f1cd2554`; [exactcells](<../../../../../stage0_pmc_atlas/design/PMCAB/E13_D160_LATENCY_CHAIN_EXACT_CELLS.json>) SHA`5e18d6422a8f3a99f0ea57d28851de1243e430e7e60cce2bd70147ee5f71ae85`|
|D160_LEVEL_DIAG|`device_library=f1d82da9af0525353c14788e61290ec0b3334fe4300e56a4005ac711971ee658; elf=923db6e60ba58466f69cf738653d87ffebdcbcae6824c45d1cb7cbb8af1a6516; host=5c5a0765c2ea4f9593891f5bd80dad2d72bf06521c44d8f8ceffe63e887ea5d0`|[actualSPEC](<../../../../../stage0_pmc_atlas/measure/PMCAB_E13/D160_LEVEL_DIAG_R6/E6_SPEC.json.used>) SHA`1890f13c0819ff8a8358620442813f2077800dacdf59acba755af31f36e58e45`; [exactcells](<../../../../../stage0_pmc_atlas/design/PMCAB/E13_D160_LEVEL_DIAG_EXACT_CELLS.json>) SHA`5af2110d0d2db3ab800af3cafc9d9bd584deed921a7ff4ea6bd2e51d48426826`|
|D160_WMMA_FP32|`device_library=4ef5ec468fed44ea74eca44dad386558cbc2b7eb74f394ba36acf9badcd45b3f; elf=3aa10214fec24ea1dea40eda685cf0cdde226497ac76c8561e71a1c1ceca078a; host=7ca5fb7839d50436a2257599d9ed632aaec52801ff8b13f8592e6409c3fbe8ba`|[actualSPEC](<../../../../../stage0_pmc_atlas/measure/PMCAB_E13/D160_WMMA_FP32_R6/E6_SPEC.json.used>) SHA`d75cafd83da8f5e165c18182c338d5a6702839f1a123e798dcbb77984ea44dd9`; [exactcells](<../../../../../stage0_pmc_atlas/design/PMCAB/E13_D160_WMMA_FP32_EXACT_CELLS.json>) SHA`6e1ed05e7e258053fe007e1afc1533cb4067aca8b5e47fd96b738ec68317dd71`|
|D160_WMMA_FP16|`device_library=a9fd74e37ca306c3bf8569259df4fa8fce14cce47dd91c0981e1d5db92d559c2; elf=82c63a595e1fd77753600ab47e2ba13f770b0dbbded44eb8d013f98e776b99c4; host=b47ef776bbd414543f6ecab7111db65a570186ef0496ab9c5183fc5313a7f0af`|[actualSPEC](<../../../../../stage0_pmc_atlas/measure/PMCAB_E13/D160_WMMA_FP16_R6/E6_SPEC.json.used>) SHA`45dd98de5415b99696bf5443374f679570c3e758518b727de0945e41138094fe`; [exactcells](<../../../../../stage0_pmc_atlas/design/PMCAB/E13_D160_WMMA_FP16_EXACT_CELLS.json>) SHA`8d9c58812f6fe3b39f4bd0ac478462f736e19fe83d9077e50ed4705be566e820`|
|D160_WMMA_BF16|`device_library=13afcd134769fcb2f41594e64369eb3782f5ac745700738a6751c53a2ac204d5; elf=753ad73c9b8387b52469d9a387bae05bc98dfdc7653a29f868c4f05df5a456bd; host=ebffeeb8b48b3ce0889a6a64b8ece95f4e9195f708ad77ef2be6f527f0c2f1bb`|[actualSPEC](<../../../../../stage0_pmc_atlas/measure/PMCAB_E13/D160_WMMA_BF16_R6/E6_SPEC.json.used>) SHA`09e2c77322d3307aa09569da6e221b5797013e8d7fd391faed70d3c4fe2d7f7a`; [exactcells](<../../../../../stage0_pmc_atlas/design/PMCAB/E13_D160_WMMA_BF16_EXACT_CELLS.json>) SHA`b15e29fb7c3ebb2095576b9401aa8b68a4ae0389e9b79aac1ac518c48f2fa0bf`|
|D160_WMMA_FP8|`device_library=17ccfb7d86165b6fbcb4465454028f17e45afce176d48d058ede4a2a3428147c; elf=8e33cf29fb5405bf617b68811af7132ed07c54f316b7fadb1629e3a275897531; host=a74316b6f5a8d18dfcfa7f3a6d5b374c36bfcf4f46725e053603d29c405bfddd`|[actualSPEC](<../../../../../stage0_pmc_atlas/measure/PMCAB_E13/D160_WMMA_FP8_R6/E6_SPEC.json.used>) SHA`2361b4c58b75231f6223d61de5b79e80c85676065954975b81ebf3e879cf48a5`; [exactcells](<../../../../../stage0_pmc_atlas/design/PMCAB/E13_D160_WMMA_FP8_EXACT_CELLS.json>) SHA`3b31d9bdddfa179a6fffa2ebb5093866b27142e3e49cf62993bd6961aa002227`|
|D163_LEVEL_DIAG_DERIVED2|`device_library=f1d82da9af0525353c14788e61290ec0b3334fe4300e56a4005ac711971ee658; elf=923db6e60ba58466f69cf738653d87ffebdcbcae6824c45d1cb7cbb8af1a6516; host=5c5a0765c2ea4f9593891f5bd80dad2d72bf06521c44d8f8ceffe63e887ea5d0`|[actualSPEC](<../../../../../stage0_pmc_atlas/measure/PMCAB_E13/D163_LEVEL_DIAG_DERIVED2_R6/E6_SPEC.json.used>) SHA`8033efc81b12797a26b3ca605e2b24340a2a7238510fc722bae6028d0ca4e3a2`; [exactcells](<../../../../../stage0_pmc_atlas/design/PMCAB/E13_D163_LEVEL_DIAG_DERIVED2_EXACT_CELLS.json>) SHA`567b8c4be0bd77466f2d08646caae027ac781cc91642152b26be65c0408ad77b`|

E13admitted8families1876cases=114matchingCK+1762PMC/440AA; separateoldAPPENDfailure3CK+19missingPMCnotcountedasvalidatedcounterdata. rev10prefix/historypreserved. No corpus/GPUtask/SDKswap/forcingrun byD165; no sourceunitclaim inferredfromfilename.
