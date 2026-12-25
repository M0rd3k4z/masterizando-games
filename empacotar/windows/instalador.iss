; Instalador do Zerei para Windows (Inno Setup 6). Instala só para a pessoa, sem pedir senha de administrador.
; Uso: iscc /DVersao=1.2 /DPasta=C:\saida\Zerei instalador.iss
#ifndef Versao
  #error Falta /DVersao
#endif
#ifndef Pasta
  #error Falta /DPasta
#endif

[Setup]
; Este código identifica o Zerei no Windows: se mudar, a versão nova não substitui a antiga.
AppId={{6E0B2C57-5A0E-4B0F-9C53-7B1D2F4A9E61}
AppName=Zerei
AppVersion={#Versao}
AppVerName=Zerei {#Versao}
AppPublisher=Zerei
VersionInfoVersion={#Versao}
DefaultDirName={localappdata}\Programs\Zerei
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputBaseFilename=Zerei-Instalador
SetupIconFile=zerei.ico
UninstallDisplayIcon={app}\Zerei.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Messages]
ConfirmUninstall=Quer remover o %1 deste computador?%n%nSeus jogos, capas e cópias de segurança não são apagados.

[Tasks]
Name: "areadetrabalho"; Description: "Criar um atalho na área de trabalho"

[InstallDelete]
; Ao atualizar, sai o programa antigo inteiro. Os dados da pessoa ficam noutra pasta: {localappdata}\BacklogLocal
Type: filesandordirs; Name: "{app}\app"
Type: filesandordirs; Name: "{app}\Lib"
Type: filesandordirs; Name: "{app}\DLLs"

[Files]
Source: "{#Pasta}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Zerei"; Filename: "{app}\Zerei.exe"; AppUserModelID: "BacklogLocal.Zerei"; Comment: "Seu diário de jogos, sem internet"
Name: "{autodesktop}\Zerei"; Filename: "{app}\Zerei.exe"; AppUserModelID: "BacklogLocal.Zerei"; Tasks: areadetrabalho

[Run]
Filename: "{app}\Zerei.exe"; Description: "Abrir o Zerei"; Flags: nowait postinstall skipifsilent
