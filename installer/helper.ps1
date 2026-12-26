# Used by the installer and the uninstaller, which both run as administrator.
# -Folder      checks that only administrators can change or replace this folder. Exit code: 0 good, 2 wrong
#              kind of drive, 3 others can change it, 4 it contains something else, 1 anything unexpected
# -Create      also creates it, with permissions that let only administrators change it
# -Close       closes RGB Hub and OpenRGB so that their files can be replaced or removed
# -Uninstall   also removes the scheduled task that starts RGB Hub with Windows
param([string]$Folder, [switch]$Create, [switch]$Close, [switch]$Uninstall)
$ErrorActionPreference = 'Stop'

# Only Windows' own modules: a module in the user's folder would run as administrator
$env:PSModulePath = "$PSHOME\Modules"

# SYSTEM, Administrators, TrustedInstaller
$trusted = 'S-1-5-18', 'S-1-5-32-544', 'S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464'
$sid = [Security.Principal.SecurityIdentifier]
# Rights with which somebody could take over a folder. GENERIC_WRITE and GENERIC_ALL are not translated by Windows
$control = 0x40000 -bor 0x80000 -bor 0x40000000 -bor 0x10000000  # change permissions, take ownership
$deleteChildren, $delete, $write = 0x40, 0x10000, 0x116          # write: files, folders, attributes

function Test-Protected($Path, $Rights) {
    $item = [IO.DirectoryInfo]$Path
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { return $false }  # leads somewhere else
    $acl = $item.GetAccessControl()
    if ($acl.GetOwner($sid).Value -notin $trusted) { return $false }  # an owner can always change permissions
    foreach ($rule in $acl.GetAccessRules($true, $true, $sid)) {
        if ($rule.AccessControlType -eq 'Allow' -and $rule.IdentityReference.Value -notin $trusted -and
            -not ($rule.PropagationFlags -band [Security.AccessControl.PropagationFlags]::InheritOnly) -and
            ([int]$rule.FileSystemRights -band $Rights)) { return $false }
    }
    return $true
}

if ($Folder) {
    $target = [IO.DirectoryInfo][IO.Path]::GetFullPath($Folder)
    if ($target.FullName -notmatch '^[A-Za-z]:\\.') { exit 2 }
    $drive = [IO.DriveInfo]$target.Root.FullName
    if ($drive.DriveType -ne 'Fixed' -or $drive.DriveFormat -notin 'NTFS', 'ReFS') { exit 2 }

    # Whoever can rename a folder above it can put another one in its place
    for ($above = $target.Parent; $above; $above = $above.Parent) {
        $rights = $control -bor $deleteChildren
        if ($above.Parent) { $rights = $rights -bor $delete }  # a drive itself cannot be renamed like that
        if (-not $above.Exists -or -not (Test-Protected $above.FullName $rights)) { exit 3 }
    }
    $all = $control -bor $deleteChildren -bor $delete -bor $write
    if ([IO.File]::Exists($target.FullName)) { exit 4 }
    if ($target.Exists) {
        if ($target.GetFileSystemInfos().Count) {
            if (-not [IO.File]::Exists("$($target.FullName)\RGB Hub.exe")) { exit 4 }
            if (-not (Test-Protected $target.FullName $all)) { exit 3 }
            exit 0  # an update
        }
        # An empty folder is replaced: a program could have opened it before the permissions change
        if ($Create) { $target.Delete() }
    }
    if ($Create) {
        $security = New-Object Security.AccessControl.DirectorySecurity
        $security.SetSecurityDescriptorSddlForm('O:BAG:SYD:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)')
        [void][IO.Directory]::CreateDirectory($target.FullName, $security)
        if (-not (Test-Protected $target.FullName $all)) { exit 3 }
    }
    exit 0
}

$ErrorActionPreference = 'Continue'
if ($Close) {
    # Migrate only this product's existing logon task. Leave disabled tasks disabled.
    if (!$Uninstall) {
        $old = Get-ScheduledTask -TaskName 'RGB Hub' -TaskPath '\' -ErrorAction SilentlyContinue
        if ($old -and $old.Principal.RunLevel -eq 'Highest' -and
            $old.Actions.Count -eq 1 -and (Split-Path $old.Actions[0].Execute -Leaf) -eq 'RGB Hub.exe') {
            $old.Principal.RunLevel = 'Limited'
            Set-ScheduledTask -InputObject $old -ErrorAction Stop | Out-Null
        }
    }
    # RGB Hub goes first: it would start OpenRGB again
    foreach ($name in 'RGB Hub', 'OpenRGB') {
        Stop-Process -Name $name -Force -ErrorAction SilentlyContinue
        Start-Sleep -Milliseconds 500
    }
}
if ($Uninstall -and (Get-ScheduledTask -TaskName 'RGB Hub' -ErrorAction SilentlyContinue)) {
    Unregister-ScheduledTask -TaskName 'RGB Hub' -Confirm:$false
}
exit 0
