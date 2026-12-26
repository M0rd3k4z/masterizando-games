#!/usr/bin/env python3
"""Usa o teste em Kotlin num celular virtual já ligado, com 166 jogos inventados. Uso: testar.py ARQUIVO.apk PASTA_DAS_FOTOS"""
import os
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ID = "io.github.m0rd3k4z.masterizandogames.kotlin"
ADB = str(Path(os.environ["ANDROID_HOME"]) / "platform-tools" / "adb")
APK, FOTOS = Path(sys.argv[1]), Path(sys.argv[2])
FOTOS.mkdir(parents=True, exist_ok=True)
problemas = []


def shell(*comando):
    return subprocess.run([ADB, "shell", *comando], capture_output=True, timeout=120).stdout.decode("utf-8", "replace").strip()


def foto(nome):
    (FOTOS / f"{nome}.png").write_bytes(subprocess.run([ADB, "exec-out", "screencap -p"], capture_output=True, timeout=60).stdout)


def itens():
    texto = ""
    for _ in range(5):
        shell("uiautomator dump /sdcard/tela.xml")
        texto = shell("cat /sdcard/tela.xml")
        if "<hierarchy" in texto:
            break
        time.sleep(1)
    achados = []
    for no in ET.fromstring(texto[texto.index("<?xml"):]).iter("node"):
        a, b, c, d = map(int, re.findall(r"-?\d+", no.get("bounds")))
        achados += [(r, (a + c) // 2, (b + d) // 2) for r in {no.get("text"), no.get("content-desc")} - {"", None} if c > a and d > b]
    return achados


def achar(texto, tempo=30, inteiro=False):
    fim, vistos = time.monotonic() + tempo, []
    while time.monotonic() < fim:
        vistos = itens()
        for i in vistos:
            if i[0].lower() == texto.lower() if inteiro else texto.lower() in i[0].lower():
                return i
        time.sleep(1)
    foto("nao-achei")
    raise SystemExit(f"não achei “{texto}”. Havia: {[i[0][:40] for i in vistos][:40]}\n" + queda())


def queda():
    return "Quedas: " + (shell("logcat -b crash -d")[-3000:] or "nenhuma")


def escolher(nome):
    """Na janela de arquivos do Android, que às vezes perde o primeiro toque ou ainda não achou os arquivos novos."""
    tocar("Escolher a cópia")
    for tentativa in range(4):
        aqui = [i for i in itens() if i[0] == nome]
        if aqui:
            shell(f"input tap {aqui[0][1]} {aqui[0][2]}")
            time.sleep(3)
            if not any(i[0] == nome for i in itens()):
                return
        elif tentativa == 2:
            tocar("Show roots")
            tocar("Downloads", inteiro=True)
        else:
            time.sleep(3)
    achar(nome)


def tocar(texto, **o):
    i = achar(texto, **o)
    shell(f"input tap {i[1]} {i[2]}")
    time.sleep(1.5)


def conferir(certo, texto):
    print(("certo: " if certo else "ERRADO: ") + texto, flush=True)
    if not certo:
        problemas.append(texto)


CRIAR = """
import struct, sys, zlib
sys.path[:0] = [sys.argv[1], sys.argv[1] + '/vendor', sys.argv[1] + '/testes']
import amostras, servico
def png(n):
    def b(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    linhas = b''.join(b'\\0' + b''.join(bytes([(x * 3 + n * 40) % 256, (y + n * 17) % 256, 90]) for x in range(300)) for y in range(450))
    return b'\\x89PNG\\r\\n\\x1a\\n' + b(b'IHDR', struct.pack('>IIBBBBB', 300, 450, 8, 2, 0, 0, 0)) + b(b'IDAT', zlib.compress(linhas, 6)) + b(b'IEND', b'')
modelos = [png(n) for n in range(12)]
s = servico.Servico(sys.argv[2] + '/pc')
for n in range(166):
    sit = ('played', 'backlog', 'playing', 'dropped', 'wishlist')[n % 5]
    d = {'name': f'Jogo inventado {n}', 'status': sit, 'console': 'PS5', 'genre': 'RPG'}
    if sit == 'played': d.update(score=str(n % 11 + 1), playtime='12h', review='Opinião inventada.')
    if sit == 'backlog': d.update(estimate='20h')
    capa = amostras.JPG if n % 9 == 0 else amostras.WEBP if n % 9 == 1 else modelos[n % 12]
    s.add_game(d, cover_file=s.save_cover_bytes(capa) if n % 40 != 39 else None, confirm_dup=True)
s.queue_add(2)
s.make_backup(sys.argv[2] + '/copia-inventada.zip')
"""
pasta = tempfile.mkdtemp()
subprocess.run([sys.executable, "-c", CRIAR, str(RAIZ), pasta], check=True)
for a in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
    shell(f"settings put global {a} 0")
subprocess.run([ADB, "install", str(APK)], check=True)
subprocess.run([ADB, "push", pasta + "/copia-inventada.zip", "/sdcard/Download/"], check=True, capture_output=True)
(Path(pasta) / "outra-coisa.zip").write_bytes(b"PK\x05\x06" + b"\0" * 18)
subprocess.run([ADB, "push", pasta + "/outra-coisa.zip", "/sdcard/Download/"], check=True, capture_output=True)
for f in ("copia-inventada", "outra-coisa"):
    shell(f"am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file:///sdcard/Download/{f}.zip")
conferir("android.permission.INTERNET" not in shell(f"dumpsys package {ID}"), "não pede internet")
time.sleep(15)                 # depois de instalar, o Android ainda refaz a tela dos aplicativos
print(shell(f"am start -W -n {ID}/mg.Tela | grep -E 'TotalTime'"))
foto("1-boas-vindas")
escolher("outra-coisa.zip")
conferir(bool(achar("não é uma cópia de segurança")), "arquivo errado é recusado com explicação")
escolher("copia-inventada.zip")
conferir(bool(achar("166 jogos")), "os 166 jogos chegaram")
time.sleep(2)
foto("2-biblioteca")
L, A = map(int, re.findall(r"\d+", shell("wm size").splitlines()[-1]))
shell(f"dumpsys gfxinfo {ID} reset")
for _ in range(8):
    shell(f"input swipe {L // 2} {int(A * .8)} {L // 2} {int(A * .4)} 250")
time.sleep(1)
print("\n".join(l for l in shell(f"dumpsys gfxinfo {ID}").splitlines() if re.search(r"Total frames|Janky frames:|percentile", l) and "gpu" not in l.lower()))
foto("3-rolou")
for n in ("3", "4"):
    tocar(n, inteiro=True)
    time.sleep(1)
    foto(f"4-por-linha-{n}")
tocar("2", inteiro=True)
tocar("Zerado")
conferir(bool(achar("34 de 166 jogos")), "o filtro de situação funciona")
tocar("Todos")
tocar("Procurar jogo")
shell("input text 165")
conferir(bool(achar("1 de 166 jogos")), "a busca funciona")
shell("input keyevent BACK")
tocar("Jogo inventado 165")
conferir(bool(achar("Opinião inventada")), "a página do jogo abre")
foto("5-jogo")
shell("input keyevent BACK")
conferir(bool(achar("1 de 166 jogos")), "voltar leva à Biblioteca")
shell(f"am force-stop {ID}")
shell(f"am start -W -n {ID}/mg.Tela")
conferir(bool(achar("166 jogos")), "os jogos continuam ao reabrir")
conferir(ID not in queda(), "nenhuma queda")
print("Tudo certo" if not problemas else f"Problemas: {problemas}")
sys.exit(bool(problemas))
