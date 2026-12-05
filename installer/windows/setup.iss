#ifndef MyAppVersion
  #define MyAppVersion "1.0.0"
#endif
#ifndef MyAppArch
  #define MyAppArch "x64"
#endif
#ifndef MyBinaryPath
  #define MyBinaryPath "..\..\dist\ProjectileMotionStudio-windows-x64-portable.exe"
#endif

[Setup]
AppId={{8F9B3C21-7A1E-4E2A-9B0D-5C6A7E123456}
AppName=Projectile Motion Studio
AppVersion={#MyAppVersion}
AppPublisher=alim0820
AppPublisherURL=https://github.com/alim0820/projectile-motion-simulator
AppSupportURL=https://github.com/alim0820/projectile-motion-simulator/issues
DefaultDirName={autopf}\Projectile Motion Studio
DefaultGroupName=Projectile Motion Studio
DisableProgramGroupPage=yes
OutputDir=..\..\dist
OutputBaseFilename=ProjectileMotionStudio-windows-{#MyAppArch}-setup
SetupIconFile=..\..\assets\icon.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
#if MyAppArch == "arm64"
ArchitecturesAllowed=arm64
ArchitecturesInstallIn64BitMode=arm64
#else
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
#endif

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#MyBinaryPath}"; DestDir: "{app}"; DestName: "ProjectileMotionStudio.exe"; Flags: ignoreversion

[Icons]
Name: "{group}\Projectile Motion Studio"; Filename: "{app}\ProjectileMotionStudio.exe"
Name: "{autodesktop}\Projectile Motion Studio"; Filename: "{app}\ProjectileMotionStudio.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ProjectileMotionStudio.exe"; Description: "{cm:LaunchProgram,Projectile Motion Studio}"; Flags: nowait postinstall skipifsilent
