# Builds dist\RGB_Hub_Setup_<version>.exe. See "Build it yourself" in README.md.
param(
    # Folder that contains OpenRGB.exe (the official Windows 64-bit build, unpacked)
    [string]$OpenRGBDir = "$PSScriptRoot\openrgb\OpenRGB Windows 64-bit",
    [string]$Iscc,
    [string]$Python = 'py',
    [string]$SigningThumbprint = $env:RGBHUB_SIGNING_THUMBPRINT,
    [switch]$RequireSigning
)
$ErrorActionPreference = 'Stop'

if (-not (Test-Path "$OpenRGBDir\OpenRGB.exe")) { throw "OpenRGB.exe not found in $OpenRGBDir" }
if (-not $Iscc) {
    $Iscc = "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" |
        Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $Iscc) { throw 'Inno Setup 6 was not found. Pass its ISCC.exe with -Iscc' }

function Protect-RgbBinary([string]$Path) {
    if (!$SigningThumbprint) {
        if ($RequireSigning) { throw 'A trusted code signing certificate is required.' }
        Write-Warning "Unsigned local preview: $Path"
        return
    }
    $cert = Get-ChildItem Cert:\CurrentUser\My,Cert:\LocalMachine\My -CodeSigningCert |
        Where-Object { $_.Thumbprint -eq $SigningThumbprint -and $_.HasPrivateKey } | Select-Object -First 1
    if (!$cert) { throw 'Signing certificate unavailable' }
    $signed = Set-AuthenticodeSignature -LiteralPath $Path -Certificate $cert -HashAlgorithm SHA256 -TimestampServer 'http://timestamp.digicert.com'
    $verified = Get-AuthenticodeSignature -LiteralPath $Path
    if ($signed.Status -ne 'Valid' -or $verified.Status -ne 'Valid' -or !$verified.TimeStamperCertificate -or
        $verified.SignerCertificate.Thumbprint -ne $cert.Thumbprint) { throw "Signature check failed: $Path" }
}

$version = [regex]::Match((Get-Content "$PSScriptRoot\engine.py" -Raw -Encoding UTF8), 'APP_VERSION = "([\d.]+)"').Groups[1].Value
# A short path: PyInstaller output in a deep folder can exceed the Windows path limit
$out = Join-Path $env:TEMP 'rgbhub-v2-build'

Push-Location $PSScriptRoot
try {
    & $Python -m unittest discover tests
    if ($LASTEXITCODE) { throw 'Tests failed' }
    & $Python -m PyInstaller --noconfirm --clean --log-level WARN --windowed --name 'RGB Hub' --icon "$PSScriptRoot\rgbhub.ico" `
        --collect-data customtkinter --exclude-module numpy --exclude-module PIL `
        --distpath "$out\dist" --workpath "$out\work" --specpath $out "$PSScriptRoot\rgb_hub.pyw"
    if ($LASTEXITCODE) { throw 'PyInstaller failed' }
    Protect-RgbBinary "$out\dist\RGB Hub\RGB Hub.exe"
    $check = Start-Process -FilePath "$out\dist\RGB Hub\RGB Hub.exe" -ArgumentList '--check-ui' -WindowStyle Hidden -PassThru
    if (!$check.WaitForExit(30000) -or $check.ExitCode -ne 0) { throw "Packaged UI smoke test failed: $($check.ExitCode)" }
    # The license texts of the Python packages; those of the other programs are in licenses\
    & $Python installer\collect_licenses.py "$out\licenses"
    if ($LASTEXITCODE) { throw 'Collecting the licenses failed' }
    & $Iscc /Q "/DAppVersion=$version" "/DDistDir=$out\dist\RGB Hub" "/DOpenRGBDir=$OpenRGBDir" "/DLicenseDir=$out\licenses" installer\RGBHub.iss
    if ($LASTEXITCODE) { throw 'Inno Setup failed' }
    Protect-RgbBinary "$PSScriptRoot\dist\RGB_Hub_Setup_$version.exe"
} finally {
    Pop-Location
}
Get-Item "$PSScriptRoot\dist\RGB_Hub_Setup_$version.exe" | Select-Object Name, Length
