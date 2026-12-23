; RGB Hub installer (Inno Setup 6). Built by build.ps1, which passes AppVersion, DistDir, OpenRGBDir and LicenseDir.

#define AppName "RGB Hub"
#define AppExe "RGB Hub.exe"
#ifndef AppVersion
  #error Run build.ps1 instead of compiling this file directly
#endif

[Setup]
AppId={{8C3F2A51-6D2B-4E8A-9B7C-2F1E5D4A3B60}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppName}
VersionInfoVersion={#AppVersion}
; RGB Hub and OpenRGB can run as administrator, so they must be where only administrators can change
; them. helper.ps1 checks the chosen folder and creates it with those permissions.
PrivilegesRequired=admin
; An update goes to the folder of the installed version
DisableDirPage=auto
UsePreviousAppDir=yes
DirExistsWarning=no
AllowNetworkDrive=no
AllowUNCPath=no
DefaultDirName={autopf}\{#AppName}
DisableWelcomePage=no
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=RGB_Hub_Setup_{#AppVersion}
SetupIconFile=..\rgbhub.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=no
; Preselects the language of Windows
ShowLanguageDialog=yes

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "zh"; MessagesFile: "compiler:Default.isl,ChineseTraditional.isl"
Name: "cn"; MessagesFile: "compiler:Default.isl,ChineseSimplified.isl"

[Messages]
en.WelcomeLabel2=This will install [name/ver] on your computer.%n%nRGB Hub uses OpenRGB to control the lighting of your motherboard, graphics card, memory, mouse and more from one window.%n%nBefore you continue, turn off lighting control in other RGB software such as Armoury Crate.
en.ConfirmUninstall=Are you sure you want to remove %1?%n%nYour lighting settings are kept, in case you install it again.

[CustomMessages]
en.DesktopIcon=Create a desktop shortcut
en.Shortcuts=Shortcuts:
en.LaunchApp=Start RGB Hub now
en.Uninstall=Uninstall RGB Hub
en.FolderDrive=RGB Hub can only be installed on a built-in drive that uses NTFS.%n%nPlease choose another folder.
en.FolderShared=Other programs can change this location:%n%n%1%n%nRGB Hub can run as administrator, so it must be in a protected folder.
en.FolderSuggest=Install to this folder instead?%n%n%1
en.FolderNotEmpty=This folder already contains other files:%n%n%1%n%nPlease choose a new or empty folder.
en.FolderFailed=This folder cannot be used:%n%n%1%n%nPlease choose another one.

[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopIcon}"; GroupDescription: "{cm:Shortcuts}"

[InstallDelete]
; Remove libraries of the previous version
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\licenses"

[Files]
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "{#OpenRGBDir}\*"; DestDir: "{app}\openrgb"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "..\rgbhub.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "..\THIRD_PARTY.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#LicenseDir}\*"; DestDir: "{app}\licenses"; Flags: ignoreversion
Source: "..\licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion
Source: "helper.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "helper.ps1"; Flags: dontcopy

[Dirs]
; Created by helper.ps1 and not by Setup, which would therefore leave it behind
Name: "{app}"; Flags: uninsalwaysuninstall
Name: "{app}\openrgb-config"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\openrgb-config"

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"; IconFilename: "{app}\rgbhub.ico"
; The uninstaller itself is called unins000.exe, which nobody recognizes
Name: "{app}\{cm:Uninstall}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; IconFilename: "{app}\rgbhub.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchApp}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""{app}\helper.ps1"" -Close -Uninstall"; Flags: runhidden waituntilterminated; RunOnceId: "StopRGBHub"

[Code]
const
  FolderDrive = 2;
  FolderShared = 3;
  FolderNotEmpty = 4;

function RunHelper(const Parameters: String): Integer;
begin
  ExtractTemporaryFile('helper.ps1');
  if not Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'), '-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "' + ExpandConstant('{tmp}\helper.ps1') + '" ' + Parameters,
              '', SW_HIDE, ewWaitUntilTerminated, Result) then
    Result := -1;
end;

function FolderMessage(Code: Integer; const Folder: String): String;
begin
  case Code of
    0: Result := '';
    FolderDrive: Result := CustomMessage('FolderDrive');
    FolderShared: Result := FmtMessage(CustomMessage('FolderShared'), [Folder]);
    FolderNotEmpty: Result := FmtMessage(CustomMessage('FolderNotEmpty'), [Folder]);
  else
    Result := FmtMessage(CustomMessage('FolderFailed'), [Folder]);
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Folder, Suggested: String;
  Code: Integer;
begin
  Result := True;
  if (CurPageID <> wpSelectDir) or WizardSilent then
    exit;
  Folder := RemoveBackslashUnlessRoot(WizardDirValue);
  Code := RunHelper('-Folder "' + Folder + '"');
  if Code = 0 then
    exit;
  Result := False;
  Suggested := AddBackslash(ExtractFileDrive(Folder)) + '{#AppName}';
  if CompareText(ExtractFileDrive(Folder), ExpandConstant('{sd}')) = 0 then
    Suggested := ExpandConstant('{autopf}\{#AppName}');
  if (Code = FolderShared) and (CompareText(Suggested, Folder) <> 0) then
  begin
    if MsgBox(FolderMessage(Code, Folder) + #13#10#13#10 + FmtMessage(CustomMessage('FolderSuggest'), [Suggested]), mbConfirmation, MB_YESNO) = IDYES then
      WizardForm.DirEdit.Text := Suggested;
  end
  else
    MsgBox(FolderMessage(Code, Folder), mbError, MB_OK);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Folder: String;
begin
  Folder := RemoveBackslashUnlessRoot(WizardDirValue);
  Result := FolderMessage(RunHelper('-Folder "' + Folder + '" -Create'), Folder);
  // Close RGB Hub and OpenRGB, because files in use cannot be replaced
  if Result = '' then
    RunHelper('-Close');
end;
