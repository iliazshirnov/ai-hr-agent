; Установщик AI HR Agent
; Компиляция: ISCC.exe installer.iss

[Setup]
AppId={{8F3A9C2E-4B7D-4E1A-9C5F-2D6B8A1E3F70}
AppName=AI HR Agent
AppVersion=1.2.0
AppPublisher=AI HR Agent
DefaultDirName={localappdata}\AI HR Agent
DefaultGroupName=AI HR Agent
DisableProgramGroupPage=yes
OutputDir=installer_out
OutputBaseFilename=AI-HR-Agent-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayName=AI HR Agent
UninstallDisplayIcon={app}\AI-HR-Agent.exe

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon"; Description: "Создать ярлык на рабочем столе"; GroupDescription: "Ярлыки:"
Name: "autostart"; Description: "Запускать при входе в Windows"; GroupDescription: "Автозапуск:"; Flags: unchecked

[Files]
Source: "dist_onedir\AI-HR-Agent\AI-HR-Agent.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist_onedir\AI-HR-Agent\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "README_для_клиента.md"; DestDir: "{app}"; Flags: ignoreversion isreadme

[Icons]
Name: "{group}\AI HR Agent"; Filename: "{app}\AI-HR-Agent.exe"
Name: "{group}\Инструкция"; Filename: "{app}\README_для_клиента.md"
Name: "{autodesktop}\AI HR Agent"; Filename: "{app}\AI-HR-Agent.exe"; Tasks: desktopicon
Name: "{userstartup}\AI HR Agent"; Filename: "{app}\AI-HR-Agent.exe"; Tasks: autostart

[Run]
Filename: "{app}\AI-HR-Agent.exe"; Description: "Запустить AI HR Agent"; Flags: nowait postinstall skipifsilent
