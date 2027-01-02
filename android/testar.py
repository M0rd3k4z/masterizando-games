#!/usr/bin/env python3
"""Usa o aplicativo como uma pessoa usaria, num celular virtual já ligado, com jogos inventados.

Uso: testar.py NOVO.apk PASTA_DAS_FOTOS [ANTIGO.apk]
Com o ANTIGO (a 1.6, em Qt, a 1.7, a 2.0 ou a 2.0.1), instala primeiro ele, põe os jogos e atualiza por cima: nada pode se perder.
"""
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ID = "io.github.m0rd3k4z.masterizandogames"
DADOS = f"/data/data/{ID}/files/dados"
ADB = str(Path(os.environ["ANDROID_HOME"]) / "platform-tools" / "adb")
APK, FOTOS = Path(sys.argv[1]), Path(sys.argv[2])
ANTIGO = Path(sys.argv[3]) if len(sys.argv) > 3 else None
FOTOS.mkdir(parents=True, exist_ok=True)
TRABALHO = Path(tempfile.mkdtemp())
problemas, vez = [], [0]


def adb(*c, ok=True):
    r = subprocess.run([ADB, *map(str, c)], capture_output=True, timeout=180)
    if ok and r.returncode:
        raise SystemExit(f"adb {c}: {r.stdout.decode()} {r.stderr.decode()}")
    return r.stdout


def shell(comando):
    return adb("shell", comando, ok=False).decode("utf-8", "replace").strip()


def foto(nome):
    vez[0] += 1
    (FOTOS / f"{vez[0]:02d}-{nome}.png").write_bytes(adb("exec-out", "screencap -p"))


def quedas():
    return shell("logcat -b crash -d -v raw")


def itens():
    texto = ""
    for _ in range(5):
        shell("uiautomator dump /sdcard/tela.xml")
        texto = adb("exec-out", "cat /sdcard/tela.xml", ok=False).decode("utf-8", "replace")
        if "<hierarchy" in texto:
            break
        time.sleep(1)
    achados = []
    for no in ET.fromstring(texto[texto.index("<?xml"):]).iter("node"):
        a, b, c, d = map(int, re.findall(r"-?\d+", no.get("bounds")))
        achados += [(r, (a + c) // 2, (b + d) // 2) for r in {no.get("text"), no.get("content-desc")} - {"", None} if c > a and d > b]
    return achados


def procurar(texto, inteiro=False, ultimo=False, vistos=None):
    vistos = vistos or itens()
    for i in reversed(vistos) if ultimo else vistos:
        if i[0].lower() == texto.lower() if inteiro else texto.lower() in i[0].lower():
            return i
    return None


def achar(texto, tempo=20, inteiro=False, ultimo=False):
    fim, vistos = time.monotonic() + tempo, []
    while time.monotonic() < fim:
        vistos = itens()
        if i := procurar(texto, inteiro, ultimo, vistos):
            return i
        time.sleep(.5)
    foto("nao-achei-" + re.sub(r"\W+", "-", texto)[:30])
    raise SystemExit(f"ERRADO: não achei “{texto}”. Havia: {[i[0][:40] for i in vistos][:60]}\nQuedas: {chr(10).join(l for l in quedas().splitlines() if not l.strip().startswith('at android.'))[:3500] or 'nenhuma'}")


def tocar(texto, **o):
    i = achar(texto, **o)
    shell(f"input tap {i[1]} {i[2]}")
    time.sleep(1)
    return i


def rolar(para_cima=False, vezes=1):
    for _ in range(vezes):
        a, b = (.35, .75) if para_cima else (.75, .35)
        shell(f"input swipe {L // 2} {int(A * a)} {L // 2} {int(A * b)} 300")
        time.sleep(.6)


def rolar_ate(texto, inteiro=False, vezes=14):
    for _ in range(vezes):
        i = procurar(texto, inteiro)
        if i and A * .12 < i[2] < A * .84:
            return i
        rolar()
    return achar(texto, 3, inteiro)


def rolar_e_tocar(texto, **o):
    i = rolar_ate(texto, **o)
    shell(f"input tap {i[1]} {i[2]}")
    time.sleep(1)


def escolher_arquivo(nome):
    """Na janela de arquivos do Android, que às vezes perde o primeiro toque ou ainda não achou os arquivos novos."""
    for tentativa in range(5):
        i = procurar(nome, inteiro=True)
        if i:
            shell(f"input tap {i[1]} {i[2]}")
            time.sleep(3)
            if not procurar(nome, inteiro=True):
                return
        elif tentativa == 2:
            tocar("Show roots")
            tocar("Downloads", inteiro=True)
        else:
            time.sleep(3)
    achar(nome, 3)


def conferir(certo, texto):
    print(("   certo: " if certo else "   ERRADO: ") + texto, flush=True)
    if not certo:
        problemas.append(texto)
        foto("errado")


def passo(nome):
    print("== " + nome, flush=True)


def banco(consulta):
    destino = TRABALHO / "lido.db"
    adb("pull", f"{DADOS}/backlog.db", destino)
    c = sqlite3.connect(destino)
    try:
        return c.execute(consulta).fetchall()
    finally:
        c.close()


def abrir():
    print("   abriu:", shell(f"am start -W -n {ID}/mg.Tela | grep TotalTime"), "ms", flush=True)
    time.sleep(2)


CRIAR = """
import struct, sys, zlib
sys.path[:0] = [sys.argv[1], sys.argv[1] + '/vendor', sys.argv[1] + '/testes']
import amostras, servico, store
def png(n):
    def b(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    linhas = b''.join(b'\\0' + b''.join(bytes([(x * 3 + n * 40) % 256, (y + n * 17) % 256, 90]) for x in range(300)) for y in range(450))
    return b'\\x89PNG\\r\\n\\x1a\\n' + b(b'IHDR', struct.pack('>IIBBBBB', 300, 450, 8, 2, 0, 0, 0)) + b(b'IDAT', zlib.compress(linhas, 6)) + b(b'IEND', b'')
modelos = [png(n) for n in range(12)]
s = servico.Servico(sys.argv[2] + '/pc')
from datetime import date, timedelta
def dia(n): return (date.today() - timedelta(days=n)).isoformat()
for n in range(166):
    sit = ('played', 'backlog', 'playing', 'dropped', 'wishlist')[n % 5] if n > 10 else ('played', 'playing', 'backlog')[n % 3]
    if sit == 'playing' and n > 20: sit = 'backlog'
    d = {'name': f'Jogo inventado {n}', 'status': sit, 'console': ('PS5', 'PC', 'Switch 1/2')[n % 3], 'genre': ('RPG', 'Tiro', 'Luta', 'Corrida')[n % 4]}
    if sit in ('played', 'dropped'): d.update(started_on=dia(n * 3 + 9), finished_on=dia(n * 3), score=str(n % 11 + 1), playtime=f'{n % 40 + 1}:20:05', review='Opinião inventada.')
    if sit == 'played' and n % 4 == 0: d['hundred'] = '1'
    if sit == 'playing': d.update(started_on=dia(20), playtime='6h', estimate='20h')
    if sit in ('backlog', 'wishlist'): d.update(estimate='20h' if n % 2 else '', interest='high' if n % 7 == 0 else '')
    capa = amostras.JPG if n % 9 == 0 else amostras.WEBP if n % 9 == 1 else modelos[n % 12]
    s.add_game(d, cover_file=s.save_cover_bytes(capa) if n % 40 != 39 else None, confirm_dup=True)
with s.db() as db: na_fila = [r[0] for r in db.execute("SELECT id FROM games WHERE status = 'backlog' LIMIT 3")]
for i in na_fila: s.queue_add(i)
s.add_favorite(1) if hasattr(s, 'add_favorite') else None
s.set_goal('12')
s.make_backup(sys.argv[2] + '/copia-inventada.zip')
"""

for _ in range(6):                 # o celular virtual recém-ligado às vezes ainda recusa
    adb("root", ok=False)
    time.sleep(3)
    adb("wait-for-device")
    if shell("id -u") == "0":
        break
for a in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
    shell(f"settings put global {a} 0")
L, A = map(int, re.findall(r"\d+", shell("wm size").splitlines()[-1]))
API = int(shell("getprop ro.build.version.sdk"))
print(f"Android de API {API}, tela {L} x {A}")
subprocess.run([sys.executable, "-c", CRIAR, str(RAIZ), str(TRABALHO)], check=True)
shell("mkdir -p /sdcard/Download")
adb("push", TRABALHO / "copia-inventada.zip", "/sdcard/Download/")
(TRABALHO / "outra-coisa.zip").write_bytes(b"PK\x05\x06" + b"\0" * 18)
adb("push", TRABALHO / "outra-coisa.zip", "/sdcard/Download/")
for f in ("copia-inventada", "outra-coisa"):
    shell(f"am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file:///sdcard/Download/{f}.zip")

if ANTIGO:
    passo("Atualizar por cima da versão antiga")
    adb("install", "--no-incremental", ANTIGO)
    time.sleep(15)
    shell(f"monkey -p {ID} -c android.intent.category.LAUNCHER 1")      # a tela de abertura mudou de nome entre as versões
    for _ in range(90):
        if shell(f"ls {DADOS}/backlog.db 2>/dev/null"):
            break
        time.sleep(1)
    time.sleep(12)
    foto("versao-antiga")
    shell(f"am force-stop {ID}")
    # os jogos entram pela área do próprio aplicativo antigo, com o dono certo
    dono = shell(f"stat -c %U:%G {DADOS}")
    adb("push", TRABALHO / "pc" / "backlog.db", f"{DADOS}/backlog.db")
    adb("push", f"{TRABALHO}/pc/capas/.", f"{DADOS}/capas/")
    shell(f"rm -f {DADOS}/backlog.db-journal {DADOS}/backlog.db-wal; chown -R {dono} {DADOS}; restorecon -R {DADOS}")
    antes = banco("SELECT id, name, status, score, playtime_seconds, cover, review FROM games ORDER BY id")
    peso = shell(f"du -s /data/data/{ID} | cut -f1")
    adb("install", "--no-incremental", "-r", APK)
    time.sleep(12)
    abrir()
    foto("inicio-atualizado")
    conferir(banco("SELECT id, name, status, score, playtime_seconds, cover, review FROM games ORDER BY id") == antes, f"os {len(antes)} jogos continuam iguais depois de atualizar")
    conferir(bool(procurar("Em andamento")), "o Início mostra os jogos que já estavam no aparelho")
    print(f"   espaço no aparelho: {int(peso) // 1024} MB antes, {int(shell(f'du -s /data/data/{ID} | cut -f1')) // 1024} MB depois")
    conferir(ID not in quedas(), "nenhuma queda")
    print("Tudo certo" if not problemas else f"Problemas: {problemas}")
    sys.exit(bool(problemas))

passo("Instalar e abrir")
adb("install", "--no-incremental", APK)
pedidas = set(re.findall(r"android\.permission\.\w+", shell(f"dumpsys package {ID}")))
conferir("android.permission.INTERNET" not in pedidas, f"não pede internet (permissões: {sorted(pedidas) or 'nenhuma'})")
time.sleep(15)                 # depois de instalar, o Android ainda refaz a tela dos aplicativos
abrir()
foto("vazio")

passo("Restaurar uma cópia feita no computador")
tocar("Restaurar cópia de segurança")
rolar_e_tocar("Restaurar uma cópia")
escolher_arquivo("outra-coisa.zip")
tocar("Restaurar", inteiro=True)
conferir(bool(achar("Não encontrei o arquivo backlog.db")), "arquivo errado é recusado com explicação")
rolar_e_tocar("Restaurar uma cópia")
escolher_arquivo("copia-inventada.zip")
tocar("Restaurar", inteiro=True)
conferir(bool(achar("Cópia restaurada: 166 jogos", 60)), "a cópia entrou")
conferir(banco("SELECT COUNT(*) FROM games")[0][0] == 166, "os 166 jogos estão guardados")
time.sleep(5)

passo("Passear pelas telas")


def aba_da_tela(nome):
    """As abas de Estatísticas não cabem todas: arrasta até a certa aparecer."""
    for _ in range(4):
        i = procurar(nome, inteiro=True)
        if i and L * .04 < i[1] < L * .96:
            shell(f"input tap {i[1]} {i[2]}")
            time.sleep(1)
            return
        y = (procurar("Gêneros", inteiro=True) or procurar("Consoles", inteiro=True) or procurar("Seu jeito", inteiro=True))[2]
        shell(f"input swipe {int(L * .8)} {y} {int(L * .25)} {y} 300")
        time.sleep(.6)
    achar(nome, 3, inteiro=True)


tocar("Início", inteiro=True, ultimo=True)
for n in range(4):
    foto(f"inicio-{n + 1}")
    rolar()
tocar("Biblioteca", inteiro=True, ultimo=True)
foto("biblioteca")
rolar(vezes=2)
foto("biblioteca-rolada")
tocar("Diário", inteiro=True, ultimo=True)
foto("diario")
tocar("Estatísticas", inteiro=True, ultimo=True)
for aba, telas in (("Visão geral", 5), ("Seu jeito", 3), ("Gêneros", 2), ("Consoles", 2), ("Fila", 2), ("Infinitos", 1), ("Perpétuas", 4)):
    if aba != "Visão geral":
        aba_da_tela(aba)
    for n in range(telas):
        foto(f"estatisticas-{aba.split()[0]}-{n + 1}")
        rolar()
    rolar(True, telas + 1)
ano = str(time.localtime().tm_year)
aba_da_tela("Consoles")
tocar(str(int(ano) - 1), inteiro=True)
foto("estatisticas-ano-passado")
conferir(procurar("Fila", inteiro=True) is None, "a fila é só do ano de agora")
tocar(ano, inteiro=True)
tocar("Ajustes", inteiro=True, ultimo=True)
for aba in ("Personalizar", "O aplicativo", "Seus dados"):
    tocar(aba, inteiro=True)
    foto(f"ajustes-{aba.split()[-1]}")
conferir(ID not in quedas(), "nenhuma queda nas telas")

passo("Adicionar um jogo escrevendo")
tocar("Adicionar jogo", inteiro=True)
tocar("Nome do jogo", inteiro=True, ultimo=True)
for _ in range(4):
    shell("input text Castelo%sNovo")
    time.sleep(1)
    if procurar("Castelo Novo"):
        break
    shell("input keyevent " + "67 " * 24)      # o corretor do teclado às vezes troca a palavra: apaga e escreve de novo
foto("adicionar")
shell("input keyevent BACK")
tocar("Jogando", inteiro=True)
rolar_e_tocar("Adicionar à biblioteca")
conferir(bool(achar("adicionado em Jogando")), "o aviso aparece")
conferir(banco("SELECT status, started_on IS NOT NULL FROM games WHERE name = 'Castelo Novo'") == [("playing", 1)], "o jogo foi gravado, com a data de hoje")
foto("jogo")

passo("Cronômetro com o aplicativo fechado pelo Android")
tocar("Iniciar", inteiro=True)
time.sleep(3)
foto("contando")
shell("input keyevent HOME")
time.sleep(2)
shell(f"am kill {ID}")
time.sleep(1)
if shell(f"pidof {ID}"):
    shell(f"kill -9 $(pidof {ID})")
conferir(not shell(f"pidof {ID}"), "o aplicativo foi mesmo fechado")
time.sleep(12)
abrir()
conferir(bool(procurar("Pausar")), "voltou contando")
tocar("Concluir a jogatina")
foto("concluir")
tocar("Guardar no histórico")
time.sleep(1)
r = banco("SELECT s.seconds, g.playtime_seconds FROM sessions s JOIN games g ON g.id = s.game_id WHERE g.name = 'Castelo Novo'")
conferir(len(r) == 1 and r[0][0] == r[0][1] and 15 <= r[0][0] < 200, f"o tempo com o aplicativo fechado entrou na conta: {r}")

passo("Zerar, desfazer e procurar")
tocar("Procurar jogo")
time.sleep(1)
shell("input text castelo")
time.sleep(1.5)
conferir(bool(achar("1 de 167 jogos")), "a busca acha o jogo")
foto("busca")
shell("input keyevent BACK")
tocar("Castelo Novo", inteiro=True)
rolar_e_tocar("Dropar", inteiro=True)
achar("Por que abandonou")
foto("abandonei")
tocar("Marcar como abandonado")
achar("passou para Abandonado")
conferir(banco("SELECT status, finished_on IS NOT NULL FROM games WHERE name = 'Castelo Novo'") == [("dropped", 1)], "ficou abandonado, com a data")
tocar("Desfazer", inteiro=True)
time.sleep(1)
conferir(banco("SELECT status, finished_on FROM games WHERE name = 'Castelo Novo'") == [("playing", None)], "“Desfazer” devolveu o jogo para Jogando")
rolar_e_tocar("Zerado", inteiro=True)
foto("zerar")
tocar("Nota 9", inteiro=True)
rolar_e_tocar("Ex.: Terminar a hist")
shell("input text Tudo")
time.sleep(1)
shell("input keyevent BACK")
time.sleep(1)
foto("condicao")
tocar("Marcar como zerado")
conferir(bool(achar("zerado. É o seu")), "o aviso de zerado aparece")
conferir(banco("SELECT status, score, finished_on IS NOT NULL FROM games WHERE name = 'Castelo Novo'") == [("played", 9, 1)], "ficou zerado, com nota e data")
conferir(bool(banco("SELECT completion FROM games WHERE name = 'Castelo Novo'")[0][0]), "guardou a condição de zeramento")
antes = banco("SELECT playtime_seconds FROM games WHERE name = 'Castelo Novo'")
rolar_e_tocar("Anotar tempo", inteiro=True)
achar("Depois de zerar")
tocar("Tempo jogado, horas")
shell("input text 1")
time.sleep(1)
shell("input keyevent BACK")
foto("pos-zeramento")
tocar("Guardar", inteiro=True)
time.sleep(1)
conferir(banco("SELECT MAX(s.seconds) FROM sessions s JOIN games g ON g.id = s.game_id WHERE g.name = 'Castelo Novo' AND s.post = 1") == [(3600,)], "o pós-zeramento foi anotado")
conferir(banco("SELECT playtime_seconds FROM games WHERE name = 'Castelo Novo'") == antes, "o tempo para zerar não mudou")
rolar(True, 3)
foto("pos-zeramento-na-pagina")
rolar(True, 3)
tocar("Editar", inteiro=True)
foto("editar")
rolar_e_tocar("Remover da biblioteca")
achar("saiu da biblioteca")
conferir(banco("SELECT COUNT(*) FROM games")[0][0] == 166, "saiu da biblioteca")
tocar("Desfazer", inteiro=True)
achar("voltou para a biblioteca")
conferir(banco("SELECT status, score FROM games WHERE name = 'Castelo Novo'") == [("played", 9)], "“Desfazer” trouxe de volta")

passo("Um jogo infinito")
tocar("Castelo Novo", inteiro=True)
tocar("Editar", inteiro=True)
rolar_e_tocar("Infinito", inteiro=True)
time.sleep(1)
conferir(banco("SELECT status FROM games WHERE name = 'Castelo Novo'") == [("endless",)], "virou infinito")
rolar(True, 4)
tocar("Pronto", inteiro=True)
rolar_e_tocar("Voltar a jogar", inteiro=True)      # estava zerado, com a data do fim: veio já finalizado
time.sleep(1)
conferir(banco("SELECT status, finished_on FROM games WHERE name = 'Castelo Novo'") == [("endless", None)], "“Voltar a jogar” tirou a data do fim")
rolar_e_tocar("Anotar tempo", inteiro=True)
tocar("Tempo jogado, horas")
shell("input text 2")
time.sleep(1)
shell("input keyevent BACK")
tocar("Guardar", inteiro=True)
time.sleep(1)
conferir(banco("SELECT MAX(s.seconds) FROM sessions s JOIN games g ON g.id = s.game_id WHERE g.name = 'Castelo Novo'") == [(7200,)], "a jogatina foi anotada")
foto("infinito")
tocar("Início", inteiro=True, ultimo=True)
rolar_ate("Infinitos", inteiro=True)
foto("inicio-infinitos")
tocar("Estatísticas", inteiro=True, ultimo=True)
aba_da_tela("Infinitos")
conferir(bool(achar("nos jogos infinitos")), "as Estatísticas têm a parte deles")
foto("estatisticas-infinitos")
tocar("Início", inteiro=True, ultimo=True)
rolar_ate("Infinitos", inteiro=True)
rolar_e_tocar("Castelo Novo")
rolar_e_tocar("Finalizar", inteiro=True)
achar("Parou de jogar em")
foto("finalizar")
tocar("Marcar como finalizado")
achar("finalizado. Ele fica em")
conferir(banco("SELECT status, finished_on FROM games WHERE name = 'Castelo Novo'") != [("endless", None)], "ficou finalizado")
foto("finalizado")
tocar("Desfazer", inteiro=True)
time.sleep(1)
conferir(banco("SELECT status, finished_on FROM games WHERE name = 'Castelo Novo'") == [("endless", None)], "“Desfazer” reabriu o jogo")
tocar("Estatísticas", inteiro=True, ultimo=True)
aba_da_tela("Infinitos")
y = achar("Infinitos", inteiro=True)[2]      # a altura das abas: as outras podem estar fora da tela
for _ in range(3):
    shell(f"input swipe {int(L * .25)} {y} {int(L * .8)} {y} 300")
    time.sleep(.6)
tocar("Visão geral", inteiro=True)

passo("Fazer uma cópia e abrir no computador")
tocar("Ajustes", inteiro=True, ultimo=True)
rolar_e_tocar("Fazer cópia de segurança (.zip)")
time.sleep(2)
tocar("Save", inteiro=True)
conferir(bool(achar("Cópia feita, com 167 jogos", 40)), "a cópia foi gravada")
nome = next(iter(re.findall(r"masterizando-games-copia\S+\.zip", shell("ls /sdcard/Download"))), "")
adb("pull", f"/sdcard/Download/{nome}", TRABALHO / "volta.zip")
VOLTA = "import sys; sys.path[:0]=[sys.argv[1],sys.argv[1]+'/vendor']; import servico; s=servico.Servico(sys.argv[2]); print(s.restore(sys.argv[3])['message']); s.home(); s.stats()"
r = subprocess.run([sys.executable, "-c", VOLTA, str(RAIZ), str(TRABALHO / "outro-pc"), str(TRABALHO / "volta.zip")], capture_output=True, text=True)
conferir("167 jogo" in r.stdout, f"o computador abriu a cópia do celular: {(r.stdout or r.stderr)[-200:].strip()}")

passo("Retrospectiva, sorteio, favoritos e filtros")
tocar("Estatísticas", inteiro=True, ultimo=True)
rolar(True, 3)
tocar("Visão geral", inteiro=True)
if time.localtime().tm_mon != 12:      # a do ano de agora só é oferecida em dezembro
    tocar(str(int(ano) - 1), inteiro=True)
rolar_e_tocar("Retrospectiva")
achar("Salvar imagem")
for n in range(6):
    foto(f"retrospectiva-{n + 1}")
    rolar()
rolar(True, 12)
tocar("Salvar imagem")
time.sleep(2)
tocar("Save", inteiro=True)
conferir(bool(achar("Imagem salva", 40)), "a Retrospectiva virou imagem")
imagem = next(iter(re.findall(r"meu-\d+-nos-jogos\S*\.png", shell("ls /sdcard/Download"))), "")
adb("pull", f"/sdcard/Download/{imagem}", FOTOS / "90-imagem-da-retrospectiva.png")
tocar("O que jogar agora", inteiro=True)
achar("jogos combinam com essas escolhas")
foto("sorteio")
tocar("Sortear outro")
tocar("Fechar", inteiro=True)
tocar("Estatísticas", inteiro=True, ultimo=True)
rolar_e_tocar("Os seus favoritos", inteiro=True)
foto("favoritos")
tocar("Escolher o 1º favorito" if procurar("Escolher o 1º favorito") else "Escolher", inteiro=True)
achar("Qual jogo vai no")
foto("escolher")
tocar("Jogo inventado", ultimo=False)
time.sleep(1)
conferir(banco("SELECT COUNT(*) FROM top10")[0][0] >= 1, "o favorito foi guardado")
tocar("Biblioteca", inteiro=True, ultimo=True)
if procurar("Tirar o filtro Busca"):
    tocar("Tirar o filtro Busca")
tocar("Filtros", inteiro=True)
foto("filtros")
tocar("Qualquer um", ultimo=False)
tocar("PS5 (")
conferir(bool(achar("Ver ")), "o filtro diz quantos jogos aparecem")
tocar("Ver ")
conferir(bool(achar("Tirar o filtro PS5")), "a etiqueta do filtro aparece")
foto("filtrado")
tocar("Tirar o filtro PS5")
tocar("Ver em lista")
time.sleep(1)
foto("em-lista")
tocar("Ver as capas")
conferir(ID not in quedas(), "nenhuma queda")

passo("Limpar tudo e trazer de volta")
tocar("Ajustes", inteiro=True, ultimo=True)
rolar_e_tocar("Exportar planilha (.xlsx)")
time.sleep(2)
tocar("Save", inteiro=True)
conferir(bool(achar("Planilha gravada", 40)), "a planilha foi gravada")
rolar_e_tocar("Limpar tudo", inteiro=True)
tocar("Para confirmar, escreva LIMPAR", ultimo=True)
shell("input text LIMPAR")
time.sleep(1)
shell("input keyevent BACK")
foto("limpar")
tocar("Limpar tudo", inteiro=True, ultimo=True)
achar("Tudo limpo", 40)
conferir(banco("SELECT COUNT(*) FROM games")[0][0] == 0, "ficou vazio")
tocar("Desfazer", inteiro=True)
achar("Cópia restaurada: 167 jogos", 60)
conferir(banco("SELECT COUNT(*) FROM games")[0][0] == 167, "“Desfazer” trouxe os 167 jogos")

passo("Reabrir, girar e rolar")
shell(f"am force-stop {ID}")
abrir()
shell("settings put system accelerometer_rotation 0; settings put system user_rotation 1")
time.sleep(2)
foto("deitado")
shell("settings put system user_rotation 0")
time.sleep(2)
tocar("Biblioteca", inteiro=True, ultimo=True)
rolar(vezes=8)
tocar("Todos", inteiro=True)      # a Biblioteca abre no ano de agora; "Todos" junta os outros
conferir(bool(achar("166 jogos")), "a Biblioteca continua inteira, com o infinito à parte")
foto("biblioteca-todos-os-anos")
conferir(ID not in quedas(), "nenhuma queda")
shell("input keyevent 3")      # o ícone na lista de aplicativos do aparelho
time.sleep(2)
shell("input swipe 540 1900 540 500 300")
time.sleep(3)
foto("icone-no-aparelho")
print("Tudo certo" if not problemas else f"Problemas: {problemas}")
sys.exit(bool(problemas))
