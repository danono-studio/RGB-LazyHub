; RGB Hub installer (Inno Setup 6). Built by build.ps1, which passes AppVersion, DistDir, OpenRGBDir and LicenseDir.

#define AppName "RGB Hub"
#define AppExe "RGB Hub.exe"
#define AppGuid "{8C3F2A51-6D2B-4E8A-9B7C-2F1E5D4A3B60}"
#ifndef AppVersion
  #error Run build.ps1 instead of compiling this file directly
#endif

[Setup]
AppId={{#AppGuid}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppName}
VersionInfoVersion={#AppVersion}
; RGB Hub and OpenRGB can run as administrator, so they must be where only administrators can change
; them. helper.ps1 checks the chosen folder and creates it with those permissions.
PrivilegesRequired=admin
; An update goes to the folder of the installed version: see FindInstalled
DisableDirPage=no
UsePreviousAppDir=no
DirExistsWarning=no
AllowNetworkDrive=no
AllowUNCPath=no
DefaultDirName={code:DefaultFolder}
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
en.ConfirmUninstall=Are you sure you want to remove %1?

[CustomMessages]
en.DesktopIcon=Create a desktop shortcut
en.Shortcuts=Shortcuts:
en.LaunchApp=Start RGB Hub now
en.Uninstall=Uninstall RGB Hub
en.UpdateFound=RGB Hub is already installed in:%n%n%1%n%nIt will be updated to version %2 in the same folder. Your settings are kept.
en.KeepTitle=Uninstall RGB Hub
en.KeepText=The program, its shortcuts and the automatic start are removed completely. What about your data?
en.KeepSettings=Keep my lighting settings and profiles
en.KeepOpenRGB=Keep the OpenRGB settings (also used by OpenRGB if you installed it yourself)
en.KeepHint=Data without a check mark is deleted for good.
en.KeepNext=Continue
en.DataLeft=This folder could not be deleted completely. You can delete it yourself:%n%n%1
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
; Also what was added to these folders after the installation
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\openrgb"
Type: filesandordirs; Name: "{app}\licenses"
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
  DriveFixed = 3;

var
  Installed: String;  // folder of the installed version, or empty
  DeleteSettings, DeleteOpenRGB: Boolean;

function GetDriveType(Root: String): Cardinal;
external 'GetDriveTypeW@kernel32.dll stdcall setuponly';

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

function IsInstalledIn(const Folder: String): Boolean;
begin
  Result := (Folder <> '') and FileExists(AddBackslash(Folder) + '{#AppExe}') and (RunHelper('-Folder "' + Folder + '"') = 0);
end;

// Windows' list of programs knows the folder. If that entry is lost, look in the usual places of every built-in drive
function FindInstalled: String;
var
  Letter: Integer;
  Drive: String;
begin
  if RegQueryStringValue(HKLM64, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#AppGuid}_is1', 'Inno Setup: App Path', Result) then
  begin
    Result := RemoveBackslashUnlessRoot(Result);
    if IsInstalledIn(Result) then
      exit;
  end;
  Result := ExpandConstant('{autopf}\{#AppName}');
  if IsInstalledIn(Result) then
    exit;
  for Letter := Ord('A') to Ord('Z') do
  begin
    Drive := Chr(Letter) + ':\';
    if GetDriveType(Drive) <> DriveFixed then
      continue;
    Result := Drive + 'Program Files\{#AppName}';
    if IsInstalledIn(Result) then
      exit;
    Result := Drive + '{#AppName}';
    if IsInstalledIn(Result) then
      exit;
  end;
  Result := '';
end;

function InitializeSetup: Boolean;
begin
  Installed := FindInstalled;
  Result := True;
end;

function DefaultFolder(Param: String): String;
begin
  Result := Installed;
  if Result = '' then
    Result := ExpandConstant('{autopf}\{#AppName}');
end;

function IsUpdate: Boolean;
begin
  Result := (Installed <> '') and (CompareText(RemoveBackslashUnlessRoot(WizardDirValue), Installed) = 0);
end;

procedure InitializeWizard;
begin
  if IsUpdate then
    WizardForm.WelcomeLabel2.Caption := FmtMessage(CustomMessage('UpdateFound'), [Installed, '{#AppVersion}']);
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := (PageID = wpSelectDir) and IsUpdate;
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
    if RunHelper('-Close') <> 0 then Result := FmtMessage(CustomMessage('FolderFailed'), [Folder]);
end;

function SettingsFolder: String;
begin
  Result := ExpandConstant('{userappdata}\{#AppName}');
end;

function OpenRGBFolder: String;
begin
  Result := ExpandConstant('{userappdata}\OpenRGB');
end;

function HasParameter(const Name: String): Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 1 to ParamCount do
    if CompareText(ParamStr(I), Name) = 0 then
      Result := True;
end;

function AddCheck(Form: TSetupForm; const Text, Folder: String; var Top: Integer): TNewCheckBox;
var
  Path: TNewStaticText;
begin
  Result := TNewCheckBox.Create(Form);
  Result.Parent := Form;
  Result.SetBounds(ScaleX(20), Top, Form.ClientWidth - ScaleX(40), ScaleY(20));
  Result.Caption := Text;
  Result.Checked := True;
  Path := TNewStaticText.Create(Form);
  Path.Parent := Form;
  Path.Left := ScaleX(38);
  Path.Top := Top + ScaleY(21);
  Path.Caption := Folder;
  Path.Font.Color := clGrayText;
  Top := Top + ScaleY(50);
end;

function AddText(Form: TSetupForm; const Text: String; Top: Integer): TNewStaticText;
begin
  Result := TNewStaticText.Create(Form);
  Result.Parent := Form;
  Result.AutoSize := False;
  Result.WordWrap := True;
  Result.SetBounds(ScaleX(20), Top, Form.ClientWidth - ScaleX(40), ScaleY(34));
  Result.Caption := Text;
end;

function AddButton(Form: TSetupForm; const Text: String; Left, Top, Answer: Integer): TNewButton;
begin
  Result := TNewButton.Create(Form);
  Result.Parent := Form;
  Result.SetBounds(Left, Top, ScaleX(96), ScaleY(26));
  Result.Caption := Text;
  Result.ModalResult := Answer;
end;

// Asks what to keep; Windows' usual question follows. A silent uninstall keeps the data, unless it is
// started with /DELETESETTINGS or /DELETEOPENRGB
function InitializeUninstall: Boolean;
var
  Form: TSetupForm;
  Settings, OpenRGB: TNewCheckBox;
  Top: Integer;
begin
  Result := True;
  DeleteSettings := HasParameter('/DELETESETTINGS');
  DeleteOpenRGB := HasParameter('/DELETEOPENRGB');
  if UninstallSilent or not (DirExists(SettingsFolder) or DirExists(OpenRGBFolder)) then
    exit;
  Form := CreateCustomForm(ScaleX(480), ScaleY(250), False, False);
  try
    Form.Caption := CustomMessage('KeepTitle');
    AddText(Form, CustomMessage('KeepText'), ScaleY(18));
    Top := ScaleY(64);
    if DirExists(SettingsFolder) then
      Settings := AddCheck(Form, CustomMessage('KeepSettings'), SettingsFolder, Top);
    if DirExists(OpenRGBFolder) then
      OpenRGB := AddCheck(Form, CustomMessage('KeepOpenRGB'), OpenRGBFolder, Top);
    AddText(Form, CustomMessage('KeepHint'), Top);
    Form.ClientHeight := Top + ScaleY(76);
    AddButton(Form, CustomMessage('KeepNext'), Form.ClientWidth - ScaleX(220), Top + ScaleY(38), mrOk).Default := True;
    AddButton(Form, SetupMessage(msgButtonCancel), Form.ClientWidth - ScaleX(116), Top + ScaleY(38), mrCancel).Cancel := True;
    Result := Form.ShowModal = mrOk;
    if Settings <> nil then
      DeleteSettings := not Settings.Checked;
    if OpenRGB <> nil then
      DeleteOpenRGB := not OpenRGB.Checked;
  finally
    Form.Free;
  end;
end;

procedure DeleteData(const Folder: String);
begin
  // Does not follow links that lead out of the folder
  if DirExists(Folder) and not DelTree(Folder, True, True, True) and not UninstallSilent then
    MsgBox(FmtMessage(CustomMessage('DataLeft'), [Folder]), mbInformation, MB_OK);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep <> usPostUninstall then  // RGB Hub is closed by then and cannot save again
    exit;
  if DeleteSettings then
    DeleteData(SettingsFolder);
  if DeleteOpenRGB then
    DeleteData(OpenRGBFolder);
end;
