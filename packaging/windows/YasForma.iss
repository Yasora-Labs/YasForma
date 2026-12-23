#define MyAppName "YasForma"
#define MyAppVersion "0.4.0"
#define MyExe "YasForma.exe"
[Setup]
AppId={{9BC4BC38-9D82-4AA7-B4C9-D3AC34727071}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=Yasora-Labs
AppPublisherURL=https://github.com/Yasora-Labs/YasForma
AppSupportURL=https://github.com/Yasora-Labs/YasForma/issues
DefaultDirName={localappdata}\Programs\YasForma
DefaultGroupName=YasForma
OutputDir=..\..\dist\release
OutputBaseFilename=YasForma-Windows-x64-Setup
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#MyExe}
ChangesAssociations=yes
DisableDirPage=no
WizardStyle=modern
[Tasks]
Name: desktopicon; Description: "Create desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked
Name: openwith; Description: "Show YasForma in the Open with list for the document types it converts"; GroupDescription: "Windows Explorer integration:"; Flags: checkedonce
Name: contextmenu; Description: "Add 'Convert to Markdown (YasForma)' to Explorer right-click menus"; GroupDescription: "Windows Explorer integration:"; Flags: checkedonce
[Files]
Source: "..\..\dist\YasForma\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{userprograms}\YasForma"; Filename: "{app}\{#MyExe}"; WorkingDir: "{app}"
Name: "{userdesktop}\YasForma"; Filename: "{app}\{#MyExe}"; Tasks: desktopicon
[Registry]
#include "openwith.iss"
Root: HKCU; Subkey: "Software\Classes\*\shell\YasForma"; ValueType: string; ValueName: ""; ValueData: "Convert to Markdown (YasForma)"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\*\shell\YasForma"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyExe},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\*\shell\YasForma\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#MyExe}"" --convert ""%1"""; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Directory\shell\YasForma"; ValueType: string; ValueName: ""; ValueData: "Convert folder to Markdown (YasForma)"; Flags: uninsdeletekey; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Directory\shell\YasForma"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\{#MyExe},0"; Tasks: contextmenu
Root: HKCU; Subkey: "Software\Classes\Directory\shell\YasForma\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#MyExe}"" --convert ""%1"""; Tasks: contextmenu
[Run]
Filename: "{app}\{#MyExe}"; Description: "Launch YasForma"; Flags: nowait postinstall skipifsilent
