#!/usr/bin/env python3
"""Usa o aplicativo como uma pessoa usaria, num celular virtual já ligado, com dados inventados.

Uso: python empacotar/android/conferir.py ARQUIVO.apk PASTA_DAS_FOTOS
Toca nos botões pelo nome que eles têm para o leitor de tela, passa pelas janelas de arquivo do próprio Android e confere o
resultado nos dados. Só funciona em celular virtual: precisa ler a área particular do aplicativo.
"""
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ID = "io.github.m0rd3k4z.masterizandogames"
DADOS = f"/data/data/{ID}/files/dados"
ADB = str(Path(os.environ["ANDROID_HOME"]) / "platform-tools" / "adb")
APK, FOTOS = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
FOTOS.mkdir(parents=True, exist_ok=True)
TRABALHO = Path(tempfile.mkdtemp())
problemas = []


def adb(*comando, ok=True, bruto=False):
    r = subprocess.run([ADB, *map(str, comando)], capture_output=True, timeout=180)
    if ok and r.returncode:
        raise RuntimeError(f"adb {' '.join(map(str, comando))}: {r.stdout.decode()} {r.stderr.decode()}")
    return r.stdout if bruto else r.stdout.decode("utf-8", "replace")


def shell(comando, ok=False):
    return adb("shell", comando, ok=ok).strip()


def foto(nome):
    (FOTOS / f"{nome}.png").write_bytes(adb("exec-out", "screencap -p", bruto=True))


def pontos(cor, folga=12):
    """Quantos pontos da tela têm essa cor."""
    crua = adb("exec-out", "screencap", bruto=True)
    corpo = crua[len(crua) - LARGURA * ALTURA * 4:]
    return sum(abs(corpo[i] - cor[0]) <= folga and abs(corpo[i + 1] - cor[1]) <= folga and abs(corpo[i + 2] - cor[2]) <= folga
               for i in range(0, len(corpo), 4 * 7)) * 7


def itens():
    """O que está na tela, como o leitor de tela vê: [(texto, x, y, largura, altura)]."""
    for _ in range(4):
        shell("uiautomator dump /sdcard/tela.xml")
        texto = adb("exec-out", "cat /sdcard/tela.xml", ok=False)
        if "<hierarchy" in texto:
            break
        time.sleep(1)
    achados = []
    for no in ET.fromstring(texto[texto.index("<?xml"):]).iter("node"):
        a, b, c, d = map(int, re.findall(r"-?\d+", no.get("bounds")))
        for rotulo in {no.get("text"), no.get("content-desc")} - {"", None}:
            achados.append((rotulo, (a + c) // 2, (b + d) // 2, c - a, d - b))
    return achados


def achar(*textos, tempo=25, inteiro=False, ultimo=False):
    """Espera aparecer um item com um desses textos."""
    fim, vistos = time.monotonic() + tempo, []
    while time.monotonic() < fim:
        vistos = itens()
        for texto in textos:
            for item in reversed(vistos) if ultimo else vistos:
                if item[3] > 0 and item[4] > 0 and (item[0].lower().split(",")[0] == texto.lower() if inteiro else texto.lower() in item[0].lower()):
                    return item
        time.sleep(1)
    foto("nao-achei-" + re.sub(r"\W+", "-", textos[0])[:30])
    raise RuntimeError(f"não achei {textos} na tela. Havia: {[i[0][:40] for i in vistos][:60]}")


def tocar(*textos, **opcoes):
    item = achar(*textos, **opcoes)
    shell(f"input tap {item[1]} {item[2]}")
    time.sleep(1.5)
    return item


FILEIRAS = (("qwertyuiop", 55, 1712), ("asdfghjkl", 112, 1847), ("zxcvbnm", 222, 1980))      # o Gboard numa tela de 1080 x 2340


def digitar(texto):
    """Toca nas teclas da tela, como uma pessoa.

    "input text" não serve: finge ser um teclado físico, e o que ele escreve chega ao aplicativo metade pelo teclado da tela e metade por
    fora, fora de ordem.
    """
    for letra in texto:
        fileira, x, y = next(f for f in FILEIRAS if letra in f[0])
        shell(f"input tap {x + 107 * fileira.index(letra)} {y}")


def escolher_arquivo(nome):
    """Na janela de arquivos do Android, que às vezes ainda está se arrumando e perde o primeiro toque."""
    tocar(nome, inteiro=True)
    for _ in range(3):
        if not any(i[0] == nome for i in itens()):
            return
        time.sleep(2)
        tocar(nome, inteiro=True)


def rolar_ate(texto, vezes=8, inteiro=False):
    for _ in range(vezes):
        try:
            item = achar(texto, tempo=2, inteiro=inteiro)
            if item[2] < ALTURA * .84:
                return item
        except RuntimeError:
            pass
        shell(f"input swipe {LARGURA // 2} {int(ALTURA * .7)} {LARGURA // 2} {int(ALTURA * .4)} 400")
        time.sleep(1)
    return achar(texto, inteiro=inteiro)


def banco(consulta):
    """Consulta uma cópia dos dados do aplicativo."""
    destino = TRABALHO / "lido"
    destino.mkdir(exist_ok=True)
    for nome in ("backlog.db", "backlog.db-wal", "backlog.db-shm"):
        (destino / nome).unlink(missing_ok=True)
        adb("pull", f"{DADOS}/{nome}", destino / nome, ok=False)
    conexao = sqlite3.connect(destino / "backlog.db")
    try:
        return conexao.execute(consulta).fetchall()
    finally:
        conexao.close()


def registro():
    return shell(f"cat {DADOS}/backlog.log")


def abrir():
    antes = registro().count("aberto (dados em")
    inicio = time.monotonic()
    shell(f"am start -W -n {ID}/org.kivy.android.PythonActivity")
    while registro().count("aberto (dados em") <= antes:
        if time.monotonic() - inicio > 100:
            foto("nao-abriu")
            linhas = adb("logcat", "-d", ok=False).splitlines()
            raise RuntimeError("o aplicativo não abriu\n" + "\n".join([l for l in linhas if re.search(
                r"QtLoader|python  :|Python|AndroidRuntime|DEBUG   :|Qt JAVA| E Qt", l) and "extracting" not in l][-60:]))
        time.sleep(1)
    print(f"   abriu em {time.monotonic() - inicio:.0f} s", flush=True)
    time.sleep(3)


def conferir(certo, texto):
    print(("   certo: " if certo else "   ERRADO: ") + texto, flush=True)
    if not certo:
        problemas.append(texto)


def passo(nome):
    print(f"== {nome}", flush=True)


def copia_inventada():
    """Uma cópia de segurança feita no computador, com jogos inventados: tem de abrir no Android."""
    programa = ("import struct,sys,zlib; sys.path[:0]=[sys.argv[1],sys.argv[1]+'/vendor',sys.argv[1]+'/testes']\n"
                "import amostras,servico\n"
                "def png(cor,l,a):\n"
                "    def b(t,d): return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))\n"
                "    return b'\\x89PNG\\r\\n\\x1a\\n'+b(b'IHDR',struct.pack('>IIBBBBB',l,a,8,2,0,0,0))+b(b'IDAT',zlib.compress((b'\\0'+bytes([cor,40,90])*l)*a))+b(b'IEND',b'')\n"
                "s=servico.Servico(sys.argv[2]+'/pc')\n"
                "for n,(nome,sit) in enumerate([('Aventura Inventada','playing'),('Corrida Inventada','playing'),('Castelo Inventado','played'),('Fila Inventada','backlog')]):\n"
                "    d={'name':nome,'status':sit,'console':'PS5','genre':'RPG'}\n"
                "    if sit=='played': d.update(finished_on='05/01/2026',playtime='12h',score='9')\n"
                "    capa=png(n*60,300,450) if n>1 else (amostras.JPG,amostras.WEBP)[n]\n"
                "    s.add_game(d,cover_file=s.save_cover_bytes(capa),confirm_dup=True)\n"
                "s.make_backup(sys.argv[2]+'/copia-do-computador.zip')\n")
    subprocess.run([sys.executable, "-c", programa, str(RAIZ), str(TRABALHO)], check=True)
    return TRABALHO / "copia-do-computador.zip"


adb("root")
time.sleep(3)
adb("wait-for-device")
for ajuste in ("global window_animation_scale", "global transition_animation_scale", "global animator_duration_scale"):
    shell(f"settings put {ajuste} 0")
LARGURA, ALTURA = map(int, re.findall(r"\d+", shell("wm size").splitlines()[-1]))
API = int(shell("getprop ro.build.version.sdk"))
print(f"Android de API {API}, tela {LARGURA} x {ALTURA}, {shell('getprop ro.product.cpu.abilist')}")
shell("rm -rf /sdcard/Download/*")

try:
    passo("Instalar e abrir")
    adb("install", "--no-incremental", "-r", APK)         # inteiro, como quem toca no arquivo
    pedidas = re.findall(r"android\.permission\.\w+", shell(f"dumpsys package {ID}"))
    conferir("android.permission.INTERNET" not in pedidas, f"não pede internet (permissões: {sorted(set(pedidas)) or 'nenhuma'})")
    if "arm64" in shell(f"dumpsys package {ID} | grep primaryCpuAbi"):
        print("   é o pacote dos celulares, traduzido para este computador")
    time.sleep(15)                 # depois de instalar, o Android ainda refaz a tela dos aplicativos
    adb("logcat", "-c")
    abrir()
    foto("01-vazio")
    print("   na tela:", [i[0][:40] for i in itens()][:40])

    passo("Restaurar uma cópia feita no computador")
    adb("push", copia_inventada(), "/sdcard/Download/copia-do-computador.zip")
    shell("am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file:///sdcard/Download/copia-do-computador.zip")
    tocar("Restaurar cópia de segurança")
    tocar("Restaurar uma cópia")
    foto("02-janela-do-android")
    escolher_arquivo("copia-do-computador.zip")
    tocar("Restaurar", inteiro=True)
    achar("Cópia restaurada", "Aventura Inventada", tempo=40)
    foto("03-restaurado")
    conferir(len(banco("SELECT 1 FROM games")) == 4, "os 4 jogos chegaram")
    conferir(shell(f"ls {DADOS}/capas | wc -l") == "4", "as 4 capas chegaram")

    passo("Cronômetro com o aplicativo fechado pelo Android")
    tocar("Início", inteiro=True)
    tocar("Iniciar", inteiro=True)
    time.sleep(3)
    foto("04-contando")
    shell("input keyevent KEYCODE_HOME")
    time.sleep(3)
    guardado = banco("SELECT value FROM settings WHERE key = 'stopwatch'")
    conferir(bool(guardado) and "clock" in guardado[0][0], f"gravou ao sair da frente: {guardado}")
    shell(f"am kill {ID}")
    time.sleep(1)
    if shell(f"pidof {ID}"):
        shell(f"kill -9 $(pidof {ID})")
    conferir(not shell(f"pidof {ID}"), "o aplicativo foi mesmo fechado")
    time.sleep(12)
    abrir()
    foto("05-voltou")
    conferir(any(i[0].startswith("Pausar") for i in itens()), "voltou contando")
    tocar("Concluir", inteiro=True)
    foto("06-concluir")
    contado = json.loads(banco("SELECT value FROM settings WHERE key = 'stopwatch'")[0][0])["seconds"]
    conferir(16 <= contado < 180, f"o tempo com o aplicativo fechado entrou na conta: {contado} segundos")
    tocar("Guardar no histórico", inteiro=True)
    conferir(len(banco("SELECT 1 FROM sessions")) == 1, "a jogatina foi para o histórico")

    passo("Escrever com o teclado")
    tocar("Adicionar jogo")
    tocar("Nome do jogo", inteiro=True, ultimo=True)
    time.sleep(2)
    digitar("jogodocelular")
    time.sleep(1)
    foto("07-teclado")
    shell("input keyevent KEYCODE_ENTER")
    for _ in range(8):          # traduzido para outro processador, leva alguns segundos
        time.sleep(2)
        if gravado := banco("SELECT name FROM games WHERE lower(name) = 'jogodocelular'"):
            break
    conferir(gravado != [], "o jogo digitado foi gravado")
    foto("08-adicionado")

    passo("Fazer uma cópia de segurança no lugar escolhido")
    tocar("Ajustes", inteiro=True)
    tocar("Fazer cópia de segurança")
    foto("09-salvar")
    tocar("Save", "Salvar", inteiro=True)
    achar("Cópia salva com", tempo=40)
    foto("10-salva")
    nome = next(iter(re.findall(r"masterizando-games-copia\S+\.zip", shell("ls /sdcard/Download"))), "")
    conferir(bool(nome), f"a cópia está na pasta: {nome}")
    if nome:
        adb("pull", f"/sdcard/Download/{nome}", TRABALHO / "do-celular.zip")
        with zipfile.ZipFile(TRABALHO / "do-celular.zip") as copia:
            conferir(copia.testzip() is None, "a cópia está inteira")
        volta = subprocess.run([sys.executable, "-c", "import sys; sys.path[:0]=[sys.argv[1],sys.argv[1]+'/vendor']\nimport servico\n"
                                "s=servico.Servico(sys.argv[2]+'/volta'); print(s.restore(sys.argv[2]+'/do-celular.zip')['games'])",
                                str(RAIZ), str(TRABALHO)], capture_output=True, text=True)
        conferir(volta.stdout.strip() == "5", f"a cópia do celular abre no computador com 5 jogos: {volta.stdout} {volta.stderr[-300:]}")

    passo("Voltar, girar e trocar a cara")
    tocar("Biblioteca", inteiro=True)
    foto("11-biblioteca")
    sys.path.insert(0, str(RAIZ / "testes"))
    import amostras
    for formato, cor in (("JPG", amostras.COR_JPG), ("WebP", amostras.COR_WEBP)):
        vistos = pontos(cor)
        conferir(vistos > 40_000, f"a capa em {formato} aparece ({vistos} pontos da cor dela)")
    tocar("Procurar jogo", inteiro=True)
    palavras = ("caste", "inventado", "corrida", "castelo", "fila", "aventura", "zelda", "mario")
    certas = []
    for palavra in palavras:
        digitar(palavra)
        time.sleep(2)
        visto = [i[0] for i in itens() if i[0].startswith("Tirar o filtro Busca")]
        certas.append([v.lower() for v in visto] == [f"tirar o filtro busca: “{palavra}”"])      # exata: nem sobra da anterior
        print("  ", palavra, visto)
        tocar("Tirar o filtro Busca")
        tocar("Procurar jogo", inteiro=True)
    conferir(all(certas), f"{sum(certas)} de {len(palavras)} palavras tocadas no teclado da tela chegaram certas à busca")
    digitar("caste")          # a palavra ainda fica presa no teclado: a busca não pode esperar o fim dela
    time.sleep(3)
    achados = [i[0] for i in itens()]
    foto("12-busca")
    conferir(any("Castelo" in i for i in achados) and not any("Corrida" in i for i in achados), "a busca acompanha o que se escreve")
    shell("input keyevent KEYCODE_BACK")       # fecha o teclado
    time.sleep(1)
    tocar("Castelo Inventado")
    foto("12-jogo")
    def voltar():
        shell("input keyevent KEYCODE_BACK")
        time.sleep(2)
        return [i[0] for i in itens()]
    rolar_ate("Anotar tempo")
    tocar("Anotar tempo")
    achar("Guardar", inteiro=True)
    na_tela = voltar()
    conferir("Guardar" not in na_tela and any(i.startswith("Anotar tempo") for i in na_tela), "voltar fecha a janela aberta e fica no jogo")
    conferir("Filtros" in voltar(), "voltar leva à Biblioteca")
    tocar("Mudar para a cara futurista", "cara futurista")
    foto("13-futurista")
    shell("settings put system accelerometer_rotation 0; settings put system user_rotation 1")
    time.sleep(4)
    foto("14-deitado")
    shell("settings put system user_rotation 0")
    time.sleep(4)
    foto("15-em-pe")

    passo("Atualizar por cima")
    antes = banco("SELECT name, status FROM games ORDER BY id")
    adb("install", "--no-incremental", "-r", APK)
    abrir()
    conferir(banco("SELECT name, status FROM games ORDER BY id") == antes, "os jogos continuam depois de atualizar")
    foto("16-atualizado")
except Exception as erro:  # noqa: BLE001 - o registro e as fotos explicam
    problemas.append(f"parou: {erro}")
    foto("parou")

texto = registro()
(FOTOS / "backlog.txt").write_text(texto, "utf-8")
(FOTOS / "registro.txt").write_text(adb("logcat", "-d", ok=False), "utf-8")
ruins = [linha for linha in texto.splitlines() if " WARNING " in linha or " ERROR " in linha]
conferir(not ruins, "nenhum aviso no registro do aplicativo" + ("" if not ruins else ":\n" + "\n".join(ruins[:20])))
quedas = [linha for linha in (FOTOS / "registro.txt").read_text("utf-8").splitlines() if "FATAL EXCEPTION" in linha or f">>> {ID} <<<" in linha]
conferir(not quedas, "nenhuma queda" + ("" if not quedas else f": {quedas[:4]}"))
print("\nTudo certo" if not problemas else "\nProblemas:\n- " + "\n- ".join(problemas))
sys.exit(bool(problemas))
