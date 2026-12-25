"""O Masterizando Games não coleta dados: nada no código do app sabe usar a internet."""
import re
from pathlib import Path

import nativo

RAIZ = Path(nativo.__file__).parent
CODIGO = [*RAIZ.glob("*.py"), *RAIZ.glob("regras/*.py"), *RAIZ.glob("qml/*.qml")]
# Pedaços do Python e do Qt que falam com outros computadores.
REDE = re.compile(r"\b(import|from)\s+(socket|ssl|http|urllib|requests|httpx|aiohttp|asyncio|ftplib|smtplib|poplib|imaplib|telnetlib|"
                  r"xmlrpc|webbrowser)\b|QNetwork\w+|QTcp\w+|QUdp\w+|QSsl\w+|QWebSocket\w*|QtWebEngine\w*|XMLHttpRequest|WebSocket|"
                  r"openUrl\w*|QtWebSockets")
# A única parte do QtNetwork em uso liga duas janelas do aplicativo no mesmo computador ("já está aberto").
LOCAIS = {"QLocalSocket", "QLocalServer"}


def test_o_codigo_nao_usa_a_internet():
    assert len(CODIGO) > 60
    achados = [f"{p.name}: {m.group(0)}" for p in CODIGO for m in REDE.finditer(p.read_text("utf-8"))]
    assert achados == []


def test_do_qtnetwork_so_a_conversa_dentro_do_computador():
    usados = {nome.strip() for p in CODIGO for linha in re.findall(r"from PySide6\.QtNetwork import (.+)", p.read_text("utf-8"))
              for nome in linha.split(",")}
    assert usados == LOCAIS


def test_enderecos_so_os_do_proprio_projeto():
    enderecos = {e for p in CODIGO for e in re.findall(r"https?://[^\s\"'<>)]+", p.read_text("utf-8"))}
    assert enderecos == {"http://www.w3.org/2000/svg", "https://github.com/M0rd3k4z/masterizando-games/issues"}      # o 1º é o nome do formato SVG
