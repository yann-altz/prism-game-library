#define AppName "Aether"
#define AppVersion "1.0.0"
#define AppPublisher "Aether"
#define AppExeName "Aether.exe"

[Setup]
AppId={{A18A88D6-63C2-4F60-AB9A-AE7E00000001}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\Aether
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=Aether_Setup
SetupIconFile=..\assets\aether.ico
UninstallDisplayIcon={app}\{#AppExeName}
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
Uninstallable=yes

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "Créer un raccourci sur le Bureau"; GroupDescription: "Raccourcis :"; Flags: unchecked

[Files]
Source: "..\dist\Aether.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Aether"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\Aether"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon
Name: "{group}\Désinstaller Aether"; Filename: "{uninstallexe}"

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "Aether"; Flags: uninsdeletevalue

[UninstallDelete]
Type: files; Name: "{app}\Aether.exe"

