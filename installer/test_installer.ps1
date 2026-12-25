# Installs the app the way a user would and checks it. For a throwaway computer only (GitHub Actions): it uninstalls at the end.
param([string]$Setup)
$ErrorActionPreference = 'Stop'
if (-not $env:GITHUB_ACTIONS) { throw 'only for GitHub Actions: this would remove your installed copy' }
$root = "$env:LOCALAPPDATA\Programs\Rising Stocks"; $app = "$root\app"; $py = "$root\python\python.exe"
$link = "$([Environment]::GetFolderPath('Desktop'))\Rising Stocks.lnk"
# hide every other Python and git: a normal computer has neither
$env:PATH = "$env:SystemRoot\System32;$env:SystemRoot;$env:SystemRoot\System32\WindowsPowerShell\v1.0"

function Install-App {
    $t = Get-Date
    $p = Start-Process $Setup '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG=setup.log' -Wait -PassThru
    if ($p.ExitCode) { Get-Content setup.log -Tail 40; throw "setup failed: $($p.ExitCode)" }
    "installed in $([int]((Get-Date) - $t).TotalSeconds) s"
}
function Wait-App {
    $t = Get-Date
    while (((Get-Date) - $t).TotalSeconds -lt 120) {
        try { $r = Invoke-WebRequest http://127.0.0.1:8501/_stcore/health -TimeoutSec 2; if ($r.StatusCode -eq 200) { return "answered after $([int]((Get-Date) - $t).TotalSeconds) s" } } catch {}
        Start-Sleep 1
    }
    Get-Content "$app\data\app.log" -ErrorAction SilentlyContinue | Out-Host
    throw 'the app did not open'
}
function Stop-App {
    Get-Process python, pythonw, msedge -ErrorAction SilentlyContinue | Where-Object { $_.Name -eq 'msedge' -or $_.Path -like "$root*" } | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep 3
}
function Test-Page {  # the whole page runs without an error
    $code = 'import sys; from streamlit.testing.v1 import AppTest; a = AppTest.from_file(sys.argv[1], default_timeout=240).run(); ' +
            'print([e.value for e in a.exception], [b.label for b in a.button]); sys.exit(bool(a.exception) or not a.button)'
    Push-Location $app
    & $py -c $code "$app\app.py"
    if ($LASTEXITCODE) { throw 'the page has errors' }
    Pop-Location
}
function Test-Trades($what) { if ((Get-Content "$app\data\trades.csv" -Raw) -ne $trades) { throw "$what changed the trades" } }

'--- install'; Install-App
"size on disk: $([int]((Get-ChildItem $root -Recurse -File | Measure-Object Length -Sum).Sum / 1MB)) MB"
if (-not (Test-Path $link)) { throw 'no desktop shortcut' }

'--- open from the desktop shortcut'; Start-Process $link; Wait-App
for ($i = 0; -not ($windows = Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" | Where-Object CommandLine -match 'app=http://localhost:8501'); $i++) {
    if ($i -gt 20) { throw 'the app window did not open' }
    Start-Sleep 1
}
"the app window opened"
'--- the page'; Test-Page

'--- packages come only from the installed copy'
& $py -c "import sys, streamlit; bad = [p for p in sys.path if p and not p.lower().startswith(sys.prefix.lower())]; print(bad); sys.exit(bool(bad))"
if ($LASTEXITCODE) { throw 'uses packages from elsewhere' }

'--- the Update button''s work: this copy pretends to be 0.0.1 and updates to a release served on this computer'
$trades = "date,time,symbol,side,qty,price,exchange,trade_id,source`n2026-01-05,10:00:00,INFY,buy,2,1500,NSE,1,example`n"
Set-Content "$app\data\trades.csv" $trades -NoNewline
& $py "$PSScriptRoot\test_installed_update.py" $app
$ok = $LASTEXITCODE -eq 0
Get-Content "$app\data\app_update\update.log" -ErrorAction SilentlyContinue
if (-not $ok) { throw 'update failed' }
Wait-App; Test-Trades 'updating'

'--- install again while the app is open: it is replaced, the data stays'; Install-App
Test-Trades 'reinstalling'
Stop-App; Start-Process $link; Wait-App; Test-Page

'--- the first data download: 3 minutes of it'
$p = Start-Process $py '-u rising.py update' -WorkingDirectory $app -PassThru -NoNewWindow -RedirectStandardOutput update.txt -RedirectStandardError update.err
if (-not $p.WaitForExit(180000)) { $p.Kill($true); $p.WaitForExit() }
$out = Get-Content update.txt, update.err; $out | Select-Object -Last 25
# the sites may refuse this computer: that isn't the app's fault. any other crash is
if (($out -match 'Traceback') -and -not ($out -match 'requests\.exceptions|HTTPError|ConnectionError|Timeout')) { throw 'updating the data crashed' }

'--- uninstall: the app goes, the data stays'; Stop-App
Start-Process "$root\unins000.exe" '/VERYSILENT /SUPPRESSMSGBOXES' -Wait; Start-Sleep 5
if ((Test-Path "$app\app.py") -or (Test-Path "$root\python") -or (Test-Path $link)) { Get-ChildItem $root, $app; throw 'files left behind' }
Test-Trades 'uninstalling'
'installer ok'
