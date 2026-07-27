; ============================================================================
;  KeyAxis installer  (Inno Setup 6)
;
;  Build order:
;     1)  pyinstaller --noconfirm --clean KeyAxis.spec      -> dist\KeyAxis\
;     2)  iscc installer\KeyAxis.iss                        -> installer\Output\KeyAxis-Setup.exe
;
;  What it does:
;     * installs the one-folder PyInstaller build,
;     * offers to install ViGEmBus (needed for the virtual controller) if the
;       driver isn't already present,
;     * offers to run the Game Bar popup fix,
;     * Start Menu + optional desktop shortcut,
;     * leaves %LOCALAPPDATA%\KeyAxis (calibration + settings) alone on
;       uninstall unless the user ticks the box.
;
;  ViGEmBus: no separate download needed. The vgamepad package already ships the
;  official ViGEmBus MSI, and PyInstaller collects it, so it lands inside the
;  build at _internal\vgamepad\win\vigem\install\x64\. The installer just runs
;  that. (ViGEmBus is MIT-licensed and vgamepad already redistributes it.)
; ============================================================================

#define AppName        "KeyAxis"
#define AppVersion     "1.0.0"
#define AppPublisher   "KeyAxis"
#define AppURL         "https://github.com/RigZeeel/KeyAxis"
#define AppExe         "KeyAxis.exe"
#define SrcDir         "..\dist\KeyAxis"

; The ViGEmBus MSI that ships inside vgamepad, relative to the install dir.
#define ViGEmMsi "_internal\vgamepad\win\vigem\install\x64\ViGEmBusSetup_x64.msi"

[Setup]
AppId={{8F3C1A62-5D74-4E9B-9C21-7A4E2B6D1F08}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppSupportURL={#AppURL}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputBaseFilename=KeyAxis-Setup
SetupIconFile=..\keyaxis.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
ArchitecturesAllowed=x64compatible
; Per-machine install so the driver step can elevate once.
PrivilegesRequired=admin
LicenseFile=..\LICENSE

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; \
    GroupDescription: "Shortcuts:"
Name: "gamebarfix"; Description: "Stop the Windows ""ms-gamebar"" popup appearing when the virtual controller connects"; \
    GroupDescription: "Recommended fixes:"
Name: "vigem"; Description: "Install the ViGEmBus driver (required for pedal output)"; \
    GroupDescription: "Required driver:"; Check: not ViGEmInstalled

[Files]
Source: "{#SrcDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\fix_gamebar.bat";  DestDir: "{app}"; Flags: ignoreversion
Source: "..\undo_gamebar.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md";        DestDir: "{app}"; Flags: ignoreversion isreadme

[Icons]
Name: "{group}\{#AppName}";              Filename: "{app}\{#AppExe}"
Name: "{group}\Uninstall {#AppName}";    Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}";        Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
; Driver first - it ships inside the app folder we just installed.
Filename: "msiexec.exe"; Parameters: "/i ""{app}\{#ViGEmMsi}"" /qb"; \
    StatusMsg: "Installing the ViGEmBus driver..."; Tasks: vigem; \
    Flags: waituntilterminated
; Run the Game Bar fix as the LOGGED-IN user - it writes to HKCU, and the
; installer itself runs elevated (possibly as a different account).
Filename: "{app}\fix_gamebar.bat"; Parameters: "/silent"; \
    StatusMsg: "Applying the Game Bar popup fix..."; Tasks: gamebarfix; \
    Flags: runasoriginaluser runhidden waituntilterminated
Filename: "{app}\{#AppExe}"; Description: "Launch {#AppName}"; \
    Flags: nowait postinstall skipifsilent runasoriginaluser

[UninstallRun]
; Reverse the Game Bar registry fix BEFORE the app folder is removed (the script
; lives in it). No-ops harmlessly if the fix was never applied.
; NOTE: [UninstallRun] does not support "runasoriginaluser", so this runs as the
; uninstalling (elevated) user. On a normal single-admin PC that's the same
; account that installed it, so HKCU matches. If someone installed under a
; different admin, they can simply run undo_gamebar.bat themselves.
Filename: "{app}\undo_gamebar.bat"; Parameters: "/silent"; \
    RunOnceId: "UndoGameBar"; Flags: runhidden waituntilterminated

[UninstallDelete]
; Only the app's own folder. User data in %LOCALAPPDATA%\KeyAxis is deliberately
; preserved (see CurUninstallStepChanged for the opt-in wipe).
Type: filesandordirs; Name: "{app}"

[Code]
function ViGEmInstalled: Boolean;
begin
  { The driver registers a service named ViGEmBus. }
  Result := RegKeyExists(HKLM, 'SYSTEM\CurrentControlSet\Services\ViGEmBus');
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  { Remember whether WE installed the driver, so uninstall can be honest about
    it. We never auto-remove it: ViGEmBus is shared, and other software
    (DS4Windows, other pad emulators) may depend on it. }
  if CurStep = ssPostInstall then
    if WizardIsTaskSelected('vigem') then
      RegWriteDWordValue(HKCU, 'Software\{#AppName}', 'InstalledViGEmBus', 1);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: String;
  WeInstalledDriver: Cardinal;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    { 1) User data - opt-in wipe, defaulting to KEEP so a reinstall doesn't
         cost them the calibration wizard again. }
    DataDir := ExpandConstant('{localappdata}\{#AppName}');
    if DirExists(DataDir) then
      if MsgBox('Also delete your saved calibration and settings?' + #13#10 + #13#10 +
                DataDir + #13#10 + #13#10 +
                'Choose No to keep them for a future reinstall.',
                mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(DataDir, True, True, True);

    { 2) The driver - tell them it's still there and how to remove it. }
    WeInstalledDriver := 0;
    RegQueryDWordValue(HKCU, 'Software\{#AppName}', 'InstalledViGEmBus', WeInstalledDriver);
    if (WeInstalledDriver = 1) and ViGEmInstalled then
      MsgBox('The ViGEmBus driver that KeyAxis installed has been LEFT IN PLACE.' + #13#10 + #13#10 +
             'That is deliberate - it is a shared component and other software ' +
             '(DS4Windows and similar) may rely on it, so removing it automatically ' +
             'could break them.' + #13#10 + #13#10 +
             'If nothing else uses it, remove it via:' + #13#10 +
             'Settings > Apps > Installed apps > ViGEm Bus Driver > Uninstall',
             mbInformation, MB_OK);

    { 3) Our own registry footprint goes last - undo_gamebar.bat has already
         run and restored the Game Bar settings. }
    RegDeleteKeyIncludingSubkeys(HKCU, 'Software\{#AppName}');
  end;
end;

{ Driver + Game Bar fix are both handled by [Tasks]/[Run] above, so there is
  nothing to warn about here. Kept as the hook for future pre-flight checks. }
