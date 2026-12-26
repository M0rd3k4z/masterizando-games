"""Proteção e ferramentas comuns dos testes.

Tudo acontece numa casa falsa, criada antes de o código do app ser carregado. Além disso, qualquer
tentativa de abrir as pastas reais da pessoa ou de usar a internet pelo Python vira erro.
"""
import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

sys.dont_write_bytecode = True

WINDOWS = sys.platform == "win32"
if WINDOWS:
    PASTAS_REAIS = [str(Path(os.environ["LOCALAPPDATA"]) / "BacklogLocal")]
    collect_ignore = ["test_montagem.py", "test_ferramentas.py"]       # a montagem do AppImage só existe no Linux
else:
    import pwd
    _CASA_REAL = Path(pwd.getpwuid(os.getuid()).pw_dir)
    PASTAS_REAIS = [str(base / nome) for nome in ("backlog-local", "estante-local")
                    for base in {_CASA_REAL / ".local" / "share",
                                 Path(os.environ.get("XDG_DATA_HOME") or _CASA_REAL / ".local" / "share")}]

CASA = Path(tempfile.mkdtemp(prefix="bl-"))   # nome curto: o Qt cria um soquete aqui dentro
atexit.register(shutil.rmtree, CASA, ignore_errors=True)
for _nome, _pasta in {"HOME": "casa", "XDG_DATA_HOME": "dados", "XDG_CACHE_HOME": "cache",
                      "XDG_CONFIG_HOME": "config", "TMPDIR": "tmp", "BACKLOG_DATA_DIR": "app"}.items():
    (CASA / _pasta).mkdir()
    os.environ[_nome] = str(CASA / _pasta)
if WINDOWS:
    for _nome, _pasta in {"USERPROFILE": "casa", "LOCALAPPDATA": "dados", "APPDATA": "config", "TEMP": "tmp", "TMP": "tmp"}.items():
        os.environ[_nome] = str(CASA / _pasta)
    os.environ["QT_QPA_FONTDIR"] = str(Path(os.environ["SystemRoot"]) / "Fonts")     # sem janela, o Qt não acha as letras sozinho
if sys.platform != "android":
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
for _nome in ("BACKLOG_ESCALA", "BACKLOG_IR", "BACKLOG_SCREENSHOT", "QT_SCALE_FACTOR"):
    os.environ.pop(_nome, None)
tempfile.tempdir = None


def _porteiro(evento, args):
    if evento in ("open", "sqlite3.connect", "os.listdir", "os.scandir", "os.mkdir", "os.remove", "os.rename",
                  "shutil.rmtree"):
        for arg in args[:2]:
            texto = os.fsdecode(arg) if isinstance(arg, (str, bytes)) else ""
            if any(pasta in texto for pasta in PASTAS_REAIS):
                raise RuntimeError(f"Teste tentou mexer nos dados reais: {texto}")
    elif evento == "socket.getaddrinfo" or (evento == "socket.connect" and isinstance(args[1], tuple)):
        raise RuntimeError("Teste tentou usar a internet")


sys.addaudithook(_porteiro)


@pytest.fixture
def novo(tmp_path):
    """Fábrica de bibliotecas vazias, cada uma na sua pasta."""
    import servico

    def criar(nome="biblioteca"):
        return servico.Servico(tmp_path / nome)
    return criar


@pytest.fixture
def s(novo):
    return novo()


@pytest.fixture
def janela(tmp_path):
    from janela import Janela
    j = Janela(tmp_path / "dados", True)
    yield j
    j.fechar()


@pytest.fixture
def sem_avisos():
    """Confere o que entrou no registro durante o teste."""
    vigiadas = []

    def vigiar(j):
        vigiadas.append((j, j.registro.stat().st_size))
        return j
    yield vigiar
    for j, inicio in vigiadas:
        novas = j.registro.read_bytes()[inicio:].decode()
        assert " WARNING " not in novas and " ERROR " not in novas, novas


def pytest_collection_modifyitems(items):
    """BACKLOG_PARTE=1/3 roda um terço dos testes: serve para dividir a bateria entre computadores."""
    if parte := os.environ.get("BACKLOG_PARTE"):
        qual, total = map(int, parte.split("/"))
        items[:] = items[qual - 1::total]
