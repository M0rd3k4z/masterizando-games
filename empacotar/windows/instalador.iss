; Instalador do Masterizando Games para Windows (Inno Setup 6). Instala só para a pessoa, sem pedir senha de administrador.
; Uso: iscc /DVersao=1.2 /DPasta=C:\saida\MasterizandoGames instalador.iss
#ifndef Versao
  #error Falta /DVersao
#endif
#ifndef Pasta
  #error Falta /DPasta
#endif

[Setup]
; Este código identifica o Masterizando Games no Windows: se mudar, a versão nova não substitui a antiga.
AppId={{B96DCED6-60EA-4302-9E63-CAEF7D382B94}
AppName=Masterizando Games
AppVersion={#Versao}
AppVerName=Masterizando Games {#Versao}
AppPublisher=Masterizando Games
VersionInfoVersion={#Versao}
DefaultDirName={localappdata}\Programs\Masterizando Games
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputBaseFilename=Masterizando-Games-Instalador
SetupIconFile=icone.ico
UninstallDisplayIcon={app}\MasterizandoGames.exe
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
Name: "{autoprograms}\Masterizando Games"; Filename: "{app}\MasterizandoGames.exe"; AppUserModelID: "BacklogLocal.MasterizandoGames"; Comment: "Seu diário de jogos, sem internet"
Name: "{autodesktop}\Masterizando Games"; Filename: "{app}\MasterizandoGames.exe"; AppUserModelID: "BacklogLocal.MasterizandoGames"; Tasks: areadetrabalho

[Run]
Filename: "{app}\MasterizandoGames.exe"; Description: "Abrir o Masterizando Games"; Flags: nowait postinstall skipifsilent
