# Render the portable Blender scene, or finish/verify an interrupted rerender.
[CmdletBinding()]
param(
 [string]$Blender = "blender",
 [string]$FFmpeg = "ffmpeg",
 [string]$Python = "python",
 [string]$Name = "G_rerender",
 [switch]$EncodeOnly,
 [switch]$Resume
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if ($Name -notmatch '^[A-Za-z0-9_-]+$') {throw 'Use an ASCII output stem without extension.'}
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
foreach ($ext in '.mp4','_silent.mp4','.encoding.mp4','.mux.mp4') {
 if (Test-Path -LiteralPath ($Name+$ext)) {throw 'Select a new -Name for the output movies.'}
}
if (!(Test-Path -LiteralPath checks)) {New-Item -Path checks -ItemType Directory | Out-Null}
if (!$EncodeOnly) {
 if (!$Resume -and (Test-Path -LiteralPath frames) -and (Get-ChildItem -LiteralPath frames -Filter 'G_*.png' | Select-Object -First 1)) {
   throw 'Existing PNG files. Use -Resume only for the same unchanged scene, or render in a fresh copy.'
 }
 & $Blender --background --factory-startup --disable-autoexec THREADLOCK_G.blend -t 3 --python-exit-code 1 -P check.py
 if ($LASTEXITCODE -ne 0) {throw 'Scene check failed.'}
 & $Blender --background --factory-startup --disable-autoexec THREADLOCK_G.blend -t 3 --python-exit-code 1 -P render.py -- frames 100 14 1 768
 if ($LASTEXITCODE -ne 0) {throw 'Render interrupted. Check Blender output.'}
}
& $Python encode.py $FFmpeg --stem $Name
if ($LASTEXITCODE -ne 0) {throw 'Encode failed.'}
& $Python verify.py $FFmpeg --stem $Name --pngs
if ($LASTEXITCODE -ne 0) {throw 'Verification failed.'}

