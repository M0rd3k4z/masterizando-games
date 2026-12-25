"""Instala o Masterizando Games neste Windows, usa e remove, com dados inventados. Só para o computador de testes do GitHub.

Uso: python conferir.py INSTALADOR.exe PASTA_DE_FOTOS COPIA_FEITA_NO_LINUX.zip RESUMO_DO_LINUX.json
"""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

INSTALADOR, FOTOS, COPIA, RESUMO = (Path(a).resolve() for a in sys.argv[1:5])
LOCAL = Path(os.environ["LOCALAPPDATA"])
PROGRAMA, DADOS = LOCAL / "Programs" / "Masterizando Games", LOCAL / "BacklogLocal"
MENU = Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Masterizando Games.lnk"
FOTOS.mkdir(parents=True, exist_ok=True)


def passo(texto):
    print("==", texto, flush=True)


def instalar():
    subprocess.run([INSTALADOR, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/LOG={FOTOS / 'instalador.txt'}"], check=True, timeout=300)


def abrir(nome, dados=None, espera=4000, **ambiente):
    env = os.environ | {"BACKLOG_SCREENSHOT": str(FOTOS / f"{nome}.png"), "BACKLOG_SCREENSHOT_DELAY": str(espera)} | ambiente
    if dados:
        env["BACKLOG_DATA_DIR"] = str(dados)
    return subprocess.Popen([PROGRAMA / "MasterizandoGames.exe"], env=env)


def usar(nome, dados=None, **ambiente):
    inicio = time.monotonic()
    codigo = abrir(nome, dados, **ambiente).wait(timeout=90)
    registro = ((dados or DADOS) / "backlog.log").read_text("utf-8")
    assert codigo == 0, (codigo, registro)
    assert (FOTOS / f"{nome}.png").stat().st_size > 5000
    ruins = [n for n in registro.splitlines() if " WARNING " in n or " ERROR " in n]
    print(f"   {nome}: {time.monotonic() - inicio:.1f}s", *ruins, sep="\n   ", flush=True)
    return registro, ruins


def tela(nome):
    comando = ("Add-Type -AssemblyName System.Windows.Forms,System.Drawing; $b=[Windows.Forms.Screen]::PrimaryScreen.Bounds;"
               "$i=New-Object Drawing.Bitmap $b.Width,$b.Height; [Drawing.Graphics]::FromImage($i).CopyFromScreen(0,0,0,0,$i.Size);"
               f"$i.Save('{FOTOS / nome}')")
    subprocess.run(["powershell", "-NoProfile", "-Command", comando], check=False, timeout=60)


assert not DADOS.exists() and not PROGRAMA.exists()
passo("a tela do instalador")
assistente = subprocess.Popen([INSTALADOR])
time.sleep(6)
tela("instalador.png")
subprocess.run(["taskkill", "/F", "/T", "/PID", str(assistente.pid)], check=False, capture_output=True, timeout=30)
time.sleep(1)
assert not PROGRAMA.exists()

passo("instalar")
instalar()
assert (PROGRAMA / "MasterizandoGames.exe").exists() and MENU.exists()

passo("primeira abertura, na pasta normal")
registro, ruins = usar("primeira")
assert not ruins and (DADOS / "backlog.db").exists() and f"dados em {DADOS}" in registro

passo("sem o caminho do Python deste computador")
limpo = {"PATH": r"C:\Windows\System32;C:\Windows", "PYTHONHOME": r"C:\nada", "PYTHONPATH": r"C:\nada"}
assert not usar("isolado", **limpo)[1]

passo("pasta com espaço e acento, e a cópia feita no Linux")
pessoa = FOTOS.parent / "João da Silva" / "meus dados"
codigo = ("import sys, os; sys.path[:0] = [sys.argv[1], sys.argv[1] + '/vendor']; import servico; s = servico.Servico(sys.argv[2]);"
          "s.restore(sys.argv[3]); s.make_backup(sys.argv[4]); print('restaurada')")
subprocess.run([sys.executable, "-B", "-c", codigo, PROGRAMA / "app", pessoa, COPIA, FOTOS / "copia-do-windows.zip"], check=True)
esperado = json.loads(RESUMO.read_text("utf-8"))
banco = sqlite3.connect(pessoa / "backlog.db")
for tabela, linhas in esperado["tabelas"].items():
    assert sorted(repr(r) for r in banco.execute(f'SELECT * FROM "{tabela}"')) == linhas, tabela
banco.close()
for nome, soma in esperado["capas"].items():
    assert hashlib.sha256((pessoa / "capas" / nome).read_bytes()).hexdigest() == soma, nome
print("   tabelas e capas iguais às do Linux:", len(esperado["tabelas"]), len(esperado["capas"]))
for cara in ("retro", "futurista"):
    banco = sqlite3.connect(pessoa / "backlog.db")
    banco.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('ui_cara', ?)", (cara,))
    banco.commit()
    banco.close()
    assert not usar(cara, pessoa)[1]

passo("tamanho de letra que não cabe na tela: o aplicativo se reabre")
banco = sqlite3.connect(pessoa / "backlog.db")
banco.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('ui_scale', '1.5')")
banco.commit()
banco.close()
antes = (pessoa / "backlog.log").read_text("utf-8").count(" aberto (dados em")
abrir("reaberto", pessoa).wait(timeout=60)
for _ in range(60):
    registro = (pessoa / "backlog.log").read_text("utf-8")
    if registro.count(" aberto (dados em") > antes and (FOTOS / "reaberto.png").exists():
        break
    time.sleep(1)
print("   " + "\n   ".join(registro.splitlines()[-3:]))
assert registro.count(" aberto (dados em") == antes + 1, registro
time.sleep(3)

passo("abrir duas vezes: só uma janela")
um = abrir("janela-unica", espera=25000)
time.sleep(6)
tela("area-de-trabalho.png")
rede = subprocess.run(["powershell", "-NoProfile", "-Command",
                       f"@(Get-NetTCPConnection; Get-NetUDPEndpoint | Where-Object OwningProcess -eq {um.pid}) | "
                       f"Where-Object OwningProcess -eq {um.pid} | Format-List"], capture_output=True, text=True, timeout=60)
assert rede.returncode == 0 and not rede.stdout.strip() and not rede.stderr.strip(), (rede.stdout, rede.stderr)
print("   nenhuma ligação de rede com o aplicativo aberto")
dois = abrir("segunda", espera=3000)
assert dois.wait(timeout=20) == 0 and um.poll() is None and not (FOTOS / "segunda.png").exists()
assert "Já estava aberto" in (DADOS / "backlog.log").read_text("utf-8")
assert um.wait(timeout=40) == 0

passo("abrir a pasta dos dados")
subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import desktop; assert desktop.open_path(sys.argv[2])",
                PROGRAMA / "app", pessoa], check=True, timeout=30)
time.sleep(4)
tela("pasta-dos-dados.png")

passo("antivírus do Windows")
defender = Path(r"C:\Program Files\Windows Defender\MpCmdRun.exe")
for alvo in (INSTALADOR, PROGRAMA):
    try:
        fim = subprocess.run([defender, "-Scan", "-ScanType", "3", "-File", alvo, "-DisableRemediation"], capture_output=True,
                             text=True, errors="replace", timeout=60)
        print("  ", alvo.name, fim.returncode, " ".join(fim.stdout.split())[-200:])
    except (OSError, subprocess.TimeoutExpired) as exc:
        print("  ", alvo.name, "não deu para verificar:", exc)

passo("instalar por cima, com o aplicativo aberto")
(PROGRAMA / "app" / "sobra-da-versao-antiga.py").write_text("x")
aberto = abrir("durante", espera=60000)
time.sleep(5)
instalar()
aberto.wait(timeout=70)
assert not (PROGRAMA / "app" / "sobra-da-versao-antiga.py").exists() and not usar("depois")[1]

passo("remover: o programa sai e os dados ficam")
soma = hashlib.sha256((DADOS / "backlog.db").read_bytes()).hexdigest()
subprocess.run([PROGRAMA / "unins000.exe", "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], check=True, timeout=120)
for _ in range(30):
    if not PROGRAMA.exists():
        break
    time.sleep(1)
assert not MENU.exists() and not PROGRAMA.exists(), list(PROGRAMA.rglob("*"))[:20]
assert hashlib.sha256((DADOS / "backlog.db").read_bytes()).hexdigest() == soma
shutil.copy(DADOS / "backlog.log", FOTOS / "registro.txt")
passo("tudo certo")
