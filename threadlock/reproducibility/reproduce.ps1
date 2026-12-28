param(
 [ValidateSet('check','smoke','demo','primary','extensions','negative','repair')][string]$Stage='check',
 [string]$PythonPath='',
 [ValidateRange(1,2)][int]$Workers=1
)
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if(-not $PythonPath){$PythonPath=(Get-Command python -ErrorAction Stop).Source}
$PythonPath=(Resolve-Path -LiteralPath $PythonPath).Path
function Invoke-ThreadlockPython {
    & $PythonPath -B @args
    if($LASTEXITCODE -ne 0){throw "THREADLOCK failed with exit code $LASTEXITCODE"}
}
$prev=@{}
foreach($n in 'OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','PYTHONDONTWRITEBYTECODE','PYTHONUTF8','TMP','TEMP'){
    $prev[$n]=[Environment]::GetEnvironmentVariable($n)
}
Push-Location -LiteralPath $root
try{
    $env:OPENBLAS_NUM_THREADS=$env:MKL_NUM_THREADS=$env:OMP_NUM_THREADS='1'
    $env:PYTHONUTF8=$env:PYTHONDONTWRITEBYTECODE='1'
    if($Stage -eq 'check'){Invoke-ThreadlockPython reproducibility/verify.py;return}
    $work=Join-Path $root ('tmp/replica_'+$Stage+'_'+(Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
    if(Test-Path -LiteralPath $work){throw 'Output exists'}
    [void](New-Item -ItemType Directory -Path $work)
    Write-Output "Replica $work"
    Get-ChildItem -File -Filter '*.py' | Copy-Item -Destination $work
    foreach($name in 'assets','hand','research','protocols'){Copy-Item -LiteralPath $name -Destination $work -Recurse}
    foreach($name in 'trajectories','results','audit','tmp'){[void](New-Item -ItemType Directory -Path (Join-Path $work $name))}
    $env:TEMP=$env:TMP=Join-Path $work 'tmp'
    if($Stage -eq 'primary'){
        Copy-Item -LiteralPath 'trajectories/catalog.json' -Destination (Join-Path $work 'trajectories')
        Get-ChildItem -LiteralPath 'trajectories' -File -Filter 'D_*.json' | Copy-Item -Destination (Join-Path $work 'trajectories')
    }
    if($Stage -eq 'negative'){
        Get-ChildItem -LiteralPath 'experiments/D' -File -Filter '*.py' | Copy-Item -Destination $work -Force
        # D predates P1. Keep the frozen protocol out of its working directory.
        Rename-Item -LiteralPath (Join-Path $work 'protocols/P1.lock.json') -NewName 'P1.unused.json'
    }
    Set-Location -LiteralPath $work
    if($Stage -eq 'negative'){Invoke-ThreadlockPython paired.py dev $Workers;return}
    Invoke-ThreadlockPython paired.py verify
    Invoke-ThreadlockPython -c "from fullcycle import *; assert identity()==json.loads(HLOCK.read_text())['data']; m=hook_model(); assert m.nu==31;print('H3 verified. Actuators',m.nu)"
    switch($Stage){
        smoke {
            Invoke-ThreadlockPython -c "from opening import *; t=Hook(1,debug=False);t.unlock();assert not t.collisions and 95<np.rad2deg(t.frames[-1]['latch_angle'])<110"
        }
        demo {
            Invoke-ThreadlockPython opening.py H02 1 cycle
            Invoke-ThreadlockPython reintegrate.py H02
            Invoke-ThreadlockPython -c "import json; x=json.load(open('audit/H02_replay.json')); assert x['steps']==24940 and max(x['max_error'].values())<1e-8"
        }
        primary {
            Invoke-ThreadlockPython paired.py P1 $Workers
            Invoke-ThreadlockPython statistics_p1.py
            Invoke-ThreadlockPython reintegrate.py P1_29010_fixed P1_29010_late
        }
        extensions {
            Invoke-ThreadlockPython fullcycle.py $Workers
            Invoke-ThreadlockPython refine.py
            Invoke-ThreadlockPython landing.py 39101 39102 39103 7211 7212 7213
            Invoke-ThreadlockPython servo.py
            Invoke-ThreadlockPython fixture_v2.py 40231 40232 7512 7513
            Invoke-ThreadlockPython reinforced.py 42170 42171 7224 7225
            Invoke-ThreadlockPython evidence.py
        }
        repair {
            Invoke-ThreadlockPython recovery.py R01 1
            Invoke-ThreadlockPython rework.py W01 1
            Invoke-ThreadlockPython audit_rework.py W01
            Invoke-ThreadlockPython rework_batch.py
            Invoke-ThreadlockPython score_rework.py
            Invoke-ThreadlockPython soft_regrip.py 49501 49502 7731 7732
            Invoke-ThreadlockPython score_soft.py
            Invoke-ThreadlockPython whole_repair.py
            Invoke-ThreadlockPython guarded_repair.py
            Invoke-ThreadlockPython audit_rework.py W5_51801
        }
    }
} finally {
   Pop-Location
   foreach($n in $prev.Keys){[Environment]::SetEnvironmentVariable($n,$prev[$n],'Process')}
}
