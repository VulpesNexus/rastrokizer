# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Vixen420
#
# Rastrokizer is free software: you may redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later
# version. It comes with ABSOLUTELY NO WARRANTY. See the file LICENSE, or
# <https://www.gnu.org/licenses/>, for the full text.

param(
    [string]$Batch = 'refuse',      # a | b | c | k | k2 | after | refuse
    [string]$OutRoot = (Join-Path $PSScriptRoot 'out')
)
# Sends verify.jsx to the running Photoshop over COM, one job per call. It creates and
# closes only its own throwaway documents and restores the active document afterward.
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$fix  = Join-Path (Split-Path $here -Parent) 'Rastrokizer.jsx'
$out = Join-Path $OutRoot ("out-" + $Batch)
New-Item -ItemType Directory -Force -Path $out | Out-Null

$os = Get-CimInstance Win32_OperatingSystem
$free = [math]::Round($os.FreePhysicalMemory / 1024)
Write-Output ("start {0}  free RAM {1} MB  batch={2}" -f (Get-Date -Format HH:mm:ss), $free, $Batch)
if ($free -lt 2500) { Write-Output "NOT STARTED: free RAM below 2500 MB"; exit 1 }
$running = @(Get-Process Photoshop -ErrorAction SilentlyContinue)
if ($running.Count -eq 0) { throw 'Open Photoshop first.' }
if ($running.Count -gt 1) { throw 'More than one Photoshop is running. Close all but one.' }
# Each version has its own COM name: 200 for 2026 (27.x), 210 for 2027 (28.x).
$major = [Diagnostics.FileVersionInfo]::GetVersionInfo($running[0].Path).FileMajorPart
$app = [Runtime.InteropServices.Marshal]::GetActiveObject('Photoshop.Application.' + (($major - 7) * 10))
Write-Output ("Photoshop {0}, documents open = {1}" -f $app.Version, $app.Documents.Count)
Get-ChildItem $out -Filter *.png -ErrorAction SilentlyContinue | Remove-Item -Force

$js = Get-Content -Raw -Encoding UTF8 (Join-Path $here 'verify.jsx')
$js = $js.Replace('//@OUTDIR@',  "var OUTDIR = '"  + $out.Replace('\', '\\') + "';")
$js = $js.Replace('//@FIXFILE@', "var FIXFILE = '" + $fix.Replace('\', '\\') + "';")
$js = $js.Replace('//@BATCH@',   "var BATCH = '$Batch';")
$ok = $false
for ($t = 1; $t -le 60; $t++) {
    try { $r = $app.DoJavaScript($js); Write-Output "accepted attempt ${t}: $r"; $ok = $true; break }
    catch {
        $ex = $_.Exception
        while ($ex.InnerException -and -not ($ex -is [System.Runtime.InteropServices.COMException])) { $ex = $ex.InnerException }
        $code = '{0:X8}' -f $ex.HResult
        if ($code -eq '8001010A' -or $code -eq '80010001') { Start-Sleep -Seconds 2 } else { throw }
    }
}
if (-not $ok) { Write-Output "NOT ACCEPTED: Photoshop stayed busy"; exit 1 }
Write-Output ("end {0}" -f (Get-Date -Format HH:mm:ss))
Get-Content -Encoding UTF8 (Join-Path $out 'report.txt')
Write-Output "--- grade ---"
python (Join-Path $here 'grade.py') $out
exit $LASTEXITCODE
