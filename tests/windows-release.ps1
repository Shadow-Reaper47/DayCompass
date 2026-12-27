# Run only on a fresh, disposable Windows GitHub runner.
$ErrorActionPreference = 'Stop'
if ($env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or $env:GITHUB_ACTIONS -ne 'true') {
    throw 'Requires a GitHub-hosted Windows runner'
}
$install = Join-Path $env:LOCALAPPDATA 'Programs/DayCompass'
$log = Join-Path $env:LOCALAPPDATA 'DayCompass/startup.log'
$portable = Resolve-Path 'downloads/DayCompass.exe'
$installed = Join-Path $install 'DayCompass.exe'
$version = (Get-Content downloads/VERSION).TrimStart('v')
if (Test-Path $install) { throw 'Expected a clean install directory' }

function Test-PlannerStartup([string]$exe) {
    if (Test-Path $log) { Move-Item $log "$log.previous" -Force }
    $app = Start-Process -FilePath $exe -PassThru
    try {
        $deadline = (Get-Date).AddSeconds(60)
        do {
            Start-Sleep -Milliseconds 500
            if ($app.HasExited) { throw "Early exit $($app.ExitCode)" }
            if ((Test-Path $log) -and (Select-String -Path $log -SimpleMatch 'Planner ready' -Quiet)) {
                if (!(Select-String -Path $log -SimpleMatch "Starting DayCompass $version" -Quiet)) {
                    throw 'Unexpected planner version'
                }
                Write-Output "Planner ready on $exe"
                return
            }
        } while ((Get-Date) -lt $deadline)
        throw 'Startup timed out'
    } finally {
        if (Test-Path $log) { Get-Content $log -Tail 10 }
        if (!$app.HasExited) { Stop-Process -Id $app.Id -Force }
        $app.WaitForExit()
    }
}

Test-PlannerStartup $portable
$setup = Start-Process '.\downloads\DayCompass-Setup.exe' -ArgumentList '/S' -Wait -PassThru
if ($setup.ExitCode -ne 0) { throw "Installer exit $($setup.ExitCode)" }
if ((Get-FileHash $installed).Hash -ne (Get-FileHash $portable).Hash) { throw 'Different payloads' }
$registry = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\DayCompass'
if ((Get-ItemProperty $registry).DisplayVersion -ne $version) { throw 'Wrong installed version' }
Test-PlannerStartup $installed
$remove = Start-Process (Join-Path $install 'Uninstall.exe') -ArgumentList '/S' -Wait -PassThru
if ($remove.ExitCode -ne 0 -or (Test-Path $installed) -or (Test-Path $registry)) {
    throw 'Uninstall failed to remove the application'
}
if (!(Test-Path $log)) { throw 'Uninstall unexpectedly removed local app data' }
