# Downloads the raw datasets to the data drive.
# Usage: .\scripts\download_data.ps1  (defaults: E:\DS8003-data\raw, years 2000-2025)
param(
    [string]$DataDir = "E:\DS8003-data\raw",
    [int]$FirstYear = 2000,
    [int]$LastYear = 2025
)
$ErrorActionPreference = "Stop"

$cmapss = Join-Path $DataDir "cmapss"
$sdr = Join-Path $DataDir "sdr"
New-Item -ItemType Directory -Force $cmapss, $sdr | Out-Null

function Get-File($url, $out) {
    if (Test-Path $out) { Write-Host "skip (exists) $out"; return }
    Write-Host "downloading $url"
    curl.exe -L --fail --silent --show-error -A "Mozilla/5.0" -o $out $url
    if ($LASTEXITCODE -ne 0) {
        Remove-Item $out -ErrorAction SilentlyContinue
        throw "download failed: $url"
    }
}

# NASA C-MAPSS: one zip with train/test/RUL files for FD001-FD004
$zip = Join-Path $cmapss "CMAPSSData.zip"
Get-File "https://data.nasa.gov/docs/legacy/CMAPSSData.zip" $zip
Expand-Archive -Force $zip $cmapss

# FAA Service Difficulty Reports: one CSV per year
foreach ($year in $FirstYear..$LastYear) {
    Get-File "https://external.apic4e.faa.gov/sdrs/retrieve/SDR-$year.csv" (Join-Path $sdr "SDR-$year.csv")
}

Get-ChildItem $cmapss, $sdr -File | Measure-Object Length -Sum |
    ForEach-Object { "{0} files, {1:N0} MB" -f $_.Count, ($_.Sum / 1MB) }
