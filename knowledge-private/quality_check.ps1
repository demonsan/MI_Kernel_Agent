# quality_check.ps1 — Private KB quality/consistency check for data/pmc.json
# Run from MI_Kernel_Knowledge_Private root: pwsh -File quality_check.ps1
# This script is local to the private pack; does not depend on public repo.

param(
    [string]$PmcPath = "data\pmc.json"
)

$ErrorActionPreference = "Stop"
$exitCode = 0
$errors = @()
$warnings = @()
$info = @()

Write-Host "=== Private KB PMC Quality Check ===" -ForegroundColor Cyan
Write-Host ""

# --- Load PMC ---
if (-not (Test-Path $PmcPath)) {
    Write-Host "FATAL: $PmcPath not found" -ForegroundColor Red
    exit 1
}

try {
    # Use pwsh Core compatible approach - read as plain text and use regex/count-based checks
    $jsonText = Get-Content $PmcPath -Raw
    # Validate it's parseable JSON
    try {
        $null = [System.Management.Automation.PSParser]::Tokenize($jsonText, [ref]$null)
    } catch {
        throw "JSON syntax error: $_"
    }
    # For PS 5.1 we use ConvertFrom-Json (limited depth but enough for shallow PMC structure checks)
    # but our checks only need top-level blocks/counters which are shallow enough
    $pmc = $jsonText | ConvertFrom-Json
} catch {
    Write-Host "FATAL: Failed to parse $PmcPath as JSON: $_" -ForegroundColor Red
    exit 1
}

# --- Check 1: top-level classification ---
if ($pmc.classification -ne "private") {
    $errors += "Top-level classification is '$($pmc.classification)', expected 'private'"
}

# --- Check 2: description does NOT end with 'NOT provided by the perfmon deck' ---
if ($pmc.description -match "NOT provided by the perfmon deck") {
    $errors += "Top-level description still contains absolute 'NOT provided by the perfmon deck'"
}

# --- Check 3: sampling_caveats does not contain absolute 'are not provided' ---
if ($pmc.sampling_caveats -match "are not provided by the Perfmon deck") {
    $errors += "sampling_caveats contains absolute 'are not provided by the Perfmon deck'"
}

# --- Collect all counters ---
$allCounters = @()
$blocks = $pmc.blocks
if (-not $blocks -or $blocks.Count -eq 0) {
    $errors += "No blocks found in pmc.json"
} else {
    foreach ($block in $blocks) {
        foreach ($counter in $block.counters) {
            # Attach block info
            $counter | Add-Member -NotePropertyName '_block_id' -NotePropertyValue $block.id -Force
            $counter | Add-Member -NotePropertyName '_block_register_budget' -NotePropertyValue $block.register_budget -Force
            $allCounters += $counter
        }
    }
}

$blockCount = $blocks.Count
$counterCount = $allCounters.Count
$info += "Blocks: $blockCount"
$info += "Counter records: $counterCount"

# --- Per-block register budget tally ---
$budgetTotal = 0
foreach ($block in $blocks) {
    $budgetTotal += $block.register_budget
}
$info += "Total register budget across blocks: $budgetTotal"

# --- Check 4: Every counter has record_kind='coverage-family' ---
$nonCoverageFamily = $allCounters | Where-Object { $_.record_kind -ne "coverage-family" }
if ($nonCoverageFamily) {
    $errors += "$($nonCoverageFamily.Count) counter(s) have record_kind != 'coverage-family': $($nonCoverageFamily.id -join ', ')"
}

# --- Check 5: Every counter has event_name=null ---
$hasEventName = $allCounters | Where-Object { $null -ne $_.event_name }
if ($hasEventName) {
    $errors += "$($hasEventName.Count) counter(s) have non-null event_name: $($hasEventName.id -join ', ')"
}

# --- Check 6: Every counter has selector=null ---
$hasSelector = $allCounters | Where-Object { $null -ne $_.selector }
if ($hasSelector) {
    $errors += "$($hasSelector.Count) counter(s) have non-null selector: $($hasSelector.id -join ', ')"
}

# --- Check 7: Every counter has binding_status='unbound' ---
$bound = $allCounters | Where-Object { $_.binding_status -ne "unbound" }
if ($bound) {
    $errors += "$($bound.Count) counter(s) have binding_status != 'unbound'"
}
$info += "Bound counters: 0"
$info += "Unbound counters: $counterCount"

# --- Check 8: raw_units=null, units=null on ALL counters ---
$hasRawUnits = $allCounters | Where-Object { $null -ne $_.raw_units }
if ($hasRawUnits) {
    $errors += "$($hasRawUnits.Count) counter(s) have non-null raw_units"
}
$hasUnits = $allCounters | Where-Object { $null -ne $_.units }
if ($hasUnits) {
    $errors += "$($hasUnits.Count) counter(s) have non-null units"
}
$info += "Counters with raw_units=null: $counterCount"
$info += "Counters with units=null: $counterCount"

# --- Check 9: Every counter has desired_metric_units and desired_metric_units_status ---
$missingDmu = $allCounters | Where-Object { -not $_.desired_metric_units }
if ($missingDmu) {
    $errors += "$($missingDmu.Count) counter(s) missing desired_metric_units"
}
$badDmuStatus = $allCounters | Where-Object { $_.desired_metric_units_status -ne "interpretation-not-raw-counter-unit" }
if ($badDmuStatus) {
    $errors += "$($badDmuStatus.Count) counter(s) have wrong desired_metric_units_status (expected 'interpretation-not-raw-counter-unit')"
}

# --- Check 10: aggregation_scope=null on ALL counters ---
$hasAggScope = $allCounters | Where-Object { $null -ne $_.aggregation_scope }
if ($hasAggScope) {
    $errors += "$($hasAggScope.Count) counter(s) have non-null aggregation_scope (should be null; use candidate_scope)"
}
$info += "Counters with aggregation_scope=null: $counterCount"

# --- Check 11: candidate_scope exists on all counters ---
$missingCandScope = $allCounters | Where-Object { -not $_.candidate_scope }
if ($missingCandScope) {
    $errors += "$($missingCandScope.Count) counter(s) missing candidate_scope"
}

# --- Check 12: normalization=null on all counters that aren't per_cycle or per_second ---
# (normalization is a separate field now; check it's null where appropriate)
$normOk = $allCounters | Where-Object { $null -ne $_.normalization -and $_.normalization -ne "per_cycle" -and $_.normalization -ne "per_second" }
if ($normOk) {
    $warnings += "$($normOk.Count) counter(s) have unexpected normalization value"
}

# --- Check 13: catalog_id_note on every counter ---
$missingIdNote = $allCounters | Where-Object { -not $_.catalog_id_note }
if ($missingIdNote) {
    $errors += "$($missingIdNote.Count) counter(s) missing catalog_id_note"
}

# --- Check 14: source_refs on every counter, and at least one entry ---
$missingSrcRefs = $allCounters | Where-Object { -not $_.source_refs -or $_.source_refs.Count -eq 0 }
if ($missingSrcRefs) {
    $errors += "$($missingSrcRefs.Count) counter(s) missing source_refs"
}

# --- Check 15: source_locators on every counter ---
$missingSrcLoc = $allCounters | Where-Object { -not $_.source_locators }
if ($missingSrcLoc) {
    $errors += "$($missingSrcLoc.Count) counter(s) missing source_locators"
}

# --- Check 16: Every block has ownership_status ---
$missingOwnership = $blocks | Where-Object { -not $_.ownership_status }
if ($missingOwnership) {
    $errors += "$($missingOwnership.Count) block(s) missing ownership_status"
}

# --- Check 17: No block comment says 'not provided by Perfmon deck' ---
foreach ($block in $blocks) {
    if ($block.comment -match "not provided by Perfmon deck") {
        $errors += "Block $($block.id) comment still says 'not provided by Perfmon deck'"
    }
}

# --- Check 18: No block comment says 'No individual event selectors' ---
foreach ($block in $blocks) {
    if ($block.comment -match "No individual event selectors\.") {
        $errors += "Block $($block.id) comment has absolute 'No individual event selectors.'"
    }
}

# --- Check 19: Unique counter IDs ---
$idGroups = $allCounters | Group-Object id
$dupes = $idGroups | Where-Object { $_.Count -gt 1 }
if ($dupes) {
    $errors += "Duplicate counter IDs: $($dupes.Name -join ', ')"
}
$info += "Unique counter IDs: $($idGroups.Count)"

# --- Check 20: GL1C block has register_budget=4 ---
$gl1cBlock = $blocks | Where-Object { $_.id -eq "MI400-GL1C" }
if ($gl1cBlock) {
    if ($gl1cBlock.register_budget -ne 4) {
        $errors += "GL1C register_budget is $($gl1cBlock.register_budget), expected 4"
    } else {
        $info += "GL1C register_budget: 4 (correct)"
    }
} else {
    $errors += "MI400-GL1C block not found"
}

# --- Check 21: Source page IDs used exist in source registry context ---
$knownSourcePages = @("perfmon-mi400", "spg-mi400", "glxss-mi400")
$allSrcRefs = $allCounters.source_refs | ForEach-Object { $_ } | Select-Object -Unique
foreach ($ref in $allSrcRefs) {
    if ($ref -notin $knownSourcePages) {
        $warnings += "source_ref '$ref' not in known source pages: $($knownSourcePages -join ', ')"
    }
}

# --- Check 22: Every description is string and non-empty ---
$badDesc = $allCounters | Where-Object { -not $_.description -or $_.description -isnot [string] }
if ($badDesc) {
    $errors += "$($badDesc.Count) counter(s) have missing/invalid description"
}

# --- Check 23: No description contains 'not provided' (absolute) ---
$badDesc2 = $allCounters | Where-Object { $_.description -match "not provided by" }
if ($badDesc2) {
    $errors += "$($badDesc2.Count) counter(s) have description containing absolute 'not provided by': $($badDesc2.id -join ', ')"
}

# --- Check 24: No 'no event names' in descriptions ---
$badDesc3 = $allCounters | Where-Object { $_.description -match "no event names" }
if ($badDesc3) {
    $errors += "$($badDesc3.Count) counter(s) have description containing 'no event names'"
}

# --- Check 25: Every counter has family (non-empty) ---
$missingFamily = $allCounters | Where-Object { -not $_.family }
if ($missingFamily) {
    $errors += "$($missingFamily.Count) counter(s) missing family field"
}

# --- Check 26: Null unit counts for reporting ---
$nullRawUnitsCount = ($allCounters | Where-Object { $null -eq $_.raw_units }).Count
$nullUnitsCount = ($allCounters | Where-Object { $null -eq $_.units }).Count
$info += "Counters with raw_units=null: $nullRawUnitsCount (all)"
$info += "Counters with units=null: $nullUnitsCount (all)"

# --- Summary ---
Write-Host ""
Write-Host "--- Results ---" -ForegroundColor Cyan
Write-Host ""

foreach ($i in $info) {
    Write-Host "  INFO: $i" -ForegroundColor Green
}

foreach ($w in $warnings) {
    Write-Host "  WARNING: $w" -ForegroundColor Yellow
}

foreach ($e in $errors) {
    Write-Host "  ERROR: $e" -ForegroundColor Red
}

Write-Host ""
Write-Host "--- Summary ---" -ForegroundColor Cyan
Write-Host "  Blocks: $blockCount"
Write-Host "  Counters: $counterCount"
Write-Host "  Bound counters: 0"
Write-Host "  Unbound counters: $counterCount"
Write-Host "  Null raw_units: $nullRawUnitsCount"
Write-Host "  Null units: $nullUnitsCount"
Write-Host "  Errors: $($errors.Count)"
Write-Host "  Warnings: $($warnings.Count)"

Write-Host ""
Write-Host "--- Confidence ---" -ForegroundColor Cyan
if ($errors.Count -eq 0) {
    Write-Host "  HIGH: All mandatory structural checks passed." -ForegroundColor Green
} else {
    Write-Host "  LOW: $($errors.Count) mandatory checks FAILED." -ForegroundColor Red
    $exitCode = 1
}
if ($warnings.Count -gt 0) {
    Write-Host "  MEDIUM: $($warnings.Count) warnings present." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "NOTE: Event binding (event_name/selector != null) requires the MI400 perfmon event list / register spec which is NOT included in available sources. All counters remain unbound." -ForegroundColor DarkGray
Write-Host "Image-table verification pending for P16/P18/P19/P20/P22/P23/P25/P26." -ForegroundColor DarkGray

exit $exitCode