; Hivemind Next Inno Setup script
; Build with: iscc installer\HivemindNext.iss
; Requires the PyInstaller onedir output in dist\HivemindNext.
;
; Design goals (spec section 12):
;   * per-user install, no administrator rights required
;   * Windows 10/11 x64 only
;   * shortcuts, logging, clean uninstall
;   * user settings/replays/logs outside {app} are preserved on uninstall

#define MyAppName "Hivemind Next"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "Hivemind Next contributors"
#define MyAppURL "https://github.com/allahadgubar-design/Hivehard_BSS"
#define MyAppExeName "HivemindNext.exe"

[Setup]
AppId={{B7A5F4C2-3E6D-4F1B-9A8C-2D5E7F1A3C94}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
VersionInfoVersion={#MyAppVersion}
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription={#MyAppName} installer
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}
LicenseFile=..\LICENSE
DefaultDirName={localappdata}\HivemindNext
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
DisableDirPage=auto
UsePreviousAppDir=yes
OutputDir=..\dist\installer
OutputBaseFilename=HivemindNext-{#MyAppVersion}-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
CloseApplications=yes
RestartApplications=no
SetupLogging=yes
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}

[Messages]
WelcomeLabel2=This will install {#MyAppName} on your computer.%n%nThe application observes the Roblox window and can send keyboard/mouse input only after you explicitly enable automation.%n%nF12 is always the emergency stop.

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Files]
Source: "..\dist\HivemindNext\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Only remove build caches inside {app}; never touch user data in %APPDATA%.
Type: filesandordirs; Name: "{app}\_internal\__pycache__"
