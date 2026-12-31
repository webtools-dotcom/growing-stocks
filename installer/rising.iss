; Windows installer (Inno Setup 6). Built by .github/workflows/installer.yml, which puts these in installer\build first:
;   python\  a private Python with every package    app\  the app's own code
; Everything goes in one per-user folder, so no admin rights are needed and the app's own Update button can replace files.
#ifndef Version
  #error pass /DVersion=1.2.3
#endif

[Setup]
AppId=RisingStocksTerminal
AppName=Rising Stocks
AppVersion={#Version}
AppVerName=Rising Stocks
AppPublisher=webtools-dotcom
AppPublisherURL=https://github.com/webtools-dotcom/growing-stocks
DefaultDirName={localappdata}\Programs\Rising Stocks
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
DisableDirPage=yes
DisableProgramGroupPage=yes
CloseApplications=force
RestartApplications=no
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=rising.ico
UninstallDisplayIcon={app}\rising.ico
OutputDir=build
OutputBaseFilename=Rising-Stocks-Setup

[InstallDelete]
; installing over an older copy: start with clean packages. app\data is never touched
Type: filesandordirs; Name: "{app}\python"

[Dirs]
Name: "{app}\app\data"; Flags: uninsneveruninstall

[Files]
Source: "rising.ico"; DestDir: "{app}"
Source: "build\python\*"; DestDir: "{app}\python"; Flags: recursesubdirs ignoreversion
Source: "build\app\*"; DestDir: "{app}\app"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{userdesktop}\Rising Stocks"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\launch.pyw"""; WorkingDir: "{app}\app"; IconFilename: "{app}\rising.ico"
Name: "{userprograms}\Rising Stocks"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\launch.pyw"""; WorkingDir: "{app}\app"; IconFilename: "{app}\rising.ico"

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\launch.pyw"""; WorkingDir: "{app}\app"; Description: "Open Rising Stocks"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
; files added later by app updates. app\data (trades, notes, prices) stays
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\app\__pycache__"

[Messages]
FinishedLabel=Rising Stocks is installed, with a shortcut on your desktop.%n%nThe first time, click "Update data" in the app. It takes a little over an hour, once.
ConfirmUninstall=Remove %1?%n%nYour trades, notes and prices stay on this computer, in the folder AppData\Local\Programs\Rising Stocks\app\data. Delete that folder yourself if you don't want them.
