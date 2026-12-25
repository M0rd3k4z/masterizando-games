"""Monta a pasta do Masterizando Games para Windows (64 bits): Python + Qt (PySide6) embutidos, sem navegador.

Uso, num Windows com o gcc (MinGW-w64):
    pip install -r empacotar/windows/requirements.txt
    python empacotar/windows/montar.py PASTA_DE_SAIDA [PASTA_DAS_FERRAMENTAS]
Sai PASTA_DE_SAIDA/MasterizandoGames, que o instalador.iss transforma em instalador, e PASTA_DE_SAIDA/com-testes: a mesma
coisa mais o que os testes precisam (python.exe, QtTest e a pasta testes). Essa segunda não vai para ninguém.
"""
import re
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

import pefile

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(AQUI.parent))
import baixar_ferramentas as bf  # noqa: E402

PYTHON = "cpython-3.13.18+20261215-x86_64-pc-windows-msvc-install_only_stripped.tar.gz"
QT = "PySide6_Essentials-6.8.2.1-cp39-abi3-win_amd64.whl"
SHIBOKEN = "shiboken6-6.8.2.1-cp39-abi3-win_amd64.whl"
# As mesmas versões do AppImage (empacotar/baixar_ferramentas.py), nos arquivos para Windows.
PECAS = (
    bf.Ferramenta(PYTHON, "Python 3.13.18, que vai dentro do aplicativo",
                  f"{bf.GITHUB}/astral-sh/python-build-standalone/releases/download/20261215/{PYTHON.replace('+', '%2B')}",
                  22419587, "8eeb270d51cc9cd544cb6c314719f170b251859b61016ec7915494d016ef5932"),
    bf.Ferramenta(QT, "Qt 6.8.2.1, que desenha as telas",
                  f"{bf.PYPI}/5b/54/28a8b03f327e2c1d27d4a1ccf1a44997afc73c00ad07125d889640367194/{QT}",
                  72502927, "18de224f09108998d194e60f2fb8a1e86367dd525dd8a6192598e80e6ada649e"),
    bf.Ferramenta(SHIBOKEN, "ligação entre o Python e o Qt",
                  f"{bf.PYPI}/ae/88/b56bdb38a11066e4eecd1da6be4205bb406398b733b392b11c5aaf9547f7/{SHIBOKEN}",
                  1150270, "1b751d47b759762b7ca31bad278d52eca4105d3028880d93979261ebbfba810c"),
)
LIGACOES = {"QtCore", "QtGui", "QtWidgets", "QtQml", "QtQuick", "QtSvg", "QtNetwork", "QtOpenGL"}
PLUGINS = {"platforms": {"qwindows.dll", "qoffscreen.dll"}, "styles": None, "iconengines": None,
           "imageformats": {"qgif.dll", "qjpeg.dll", "qwebp.dll", "qsvg.dll", "qico.dll"}}
QML = ("QtQml", "QtQuick/Controls/Basic", "QtQuick/Controls/impl", "QtQuick/Templates", "QtQuick/Layouts", "QtQuick/Window")
QML_FORA = ("QtQml/StateMachine", "QtQml/XmlListModel")          # peças do QtQml que nenhuma tela usa
# Não vêm com todo Windows: têm de estar dentro do pacote, mesmo que o computador que monta as tenha.
DE_FORA = re.compile(r"^(vcruntime|msvcp|concrt|vccorlib|vcomp|mfc|qt6|python3|shiboken|pyside|lib)", re.I)


def apagar(caminho):
    if caminho.is_dir():
        shutil.rmtree(caminho)
    else:
        caminho.unlink(missing_ok=True)


def pedidas(arquivo):
    """As DLLs que o arquivo pede para abrir."""
    pe = pefile.PE(str(arquivo), fast_load=True)
    try:
        pe.parse_data_directories([pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                                   pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"]])
        entradas = [*getattr(pe, "DIRECTORY_ENTRY_IMPORT", []), *getattr(pe, "DIRECTORY_ENTRY_DELAY_IMPORT", [])]
        return {e.dll.decode().lower() for e in entradas}
    finally:
        pe.close()


def python_embutido(pecas, programa):
    with tarfile.open(pecas / PYTHON) as pacote:
        pacote.extractall(programa.parent / "python-aberto", filter="data")
    shutil.move(programa.parent / "python-aberto" / "python", programa)
    apagar(programa.parent / "python-aberto")
    lib = programa / "Lib"
    for nome in ("include", "libs", "tcl", "Scripts", "share"):
        apagar(programa / nome)
    for nome in ("test", "idlelib", "tkinter", "turtledemo", "turtle.py", "ensurepip", "pydoc_data", "site-packages"):
        apagar(lib / nome)
    for padrao in ("DLLs/_tkinter*", "DLLs/tcl*", "DLLs/tk*", "DLLs/_test*", "DLLs/_ctypes_test*", "DLLs/xxlimited*",
                   "**/*.pdb", "**/__pycache__"):
        for achado in list(programa.glob(padrao)):
            apagar(achado)
    (lib / "site-packages").mkdir()


def enxugar_qt(qt):
    for item in list(qt.iterdir()):
        if item.is_dir() and item.name not in ("plugins", "qml", "translations", "support"):
            apagar(item)
        elif item.suffix in (".pyi", ".exe", ".lib") or item.suffix == ".pyd" and item.stem not in LIGACOES:
            apagar(item)
    for pasta in list((qt / "plugins").iterdir()):
        ficam = PLUGINS.get(pasta.name, set())
        for item in list(pasta.iterdir()):
            if ficam is not None and item.name not in ficam:
                apagar(item)
        if not any(pasta.iterdir()):
            apagar(pasta)
    qml = qt / "qml"
    for item in sorted(qml.rglob("*"), key=lambda p: -len(p.parts)):
        onde = (item if item.is_dir() else item.parent).relative_to(qml).as_posix()
        dentro = any(onde == m or onde.startswith(m + "/") for m in QML) and not onde.startswith(QML_FORA)
        caminho = any(m.startswith(onde + "/") for m in QML)         # pastas que levam até os módulos usados
        if item.exists() and not (dentro or caminho and onde != "."):
            apagar(item)
    for item in list((qt / "translations").rglob("*")):
        if item.is_file() and item.name not in ("qt_pt_BR.qm", "qtbase_pt_BR.qm"):
            apagar(item)
    # DLLs do Qt: só as que o que ficou precisa
    dlls = {d.name.lower(): d for d in qt.glob("*.dll")}
    usadas, fila = set(), [p for p in (*qt.glob("*.pyd"), *(qt / "plugins").rglob("*.dll"), *qml.rglob("*.dll"))]
    fila += (qt.parent / "shiboken6").glob("*.pyd")
    while fila:
        for nome in pedidas(fila.pop()) & dlls.keys() - usadas:
            usadas.add(nome)
            fila.append(dlls[nome])
    for nome, dll in dlls.items():
        if nome not in usadas:
            apagar(dll)
    print("DLLs do Qt mantidas:", len(usadas))


def conferir_dlls(programa):
    """Tudo que o pacote pede tem de estar nele ou fazer parte de qualquer Windows."""
    sistema = Path(r"C:\Windows\System32")
    tem = {p.name.lower() for p in programa.rglob("*") if p.suffix.lower() in (".dll", ".pyd")}
    faltam = {}
    for arquivo in programa.rglob("*"):
        if arquivo.suffix.lower() in (".dll", ".pyd", ".exe"):
            for nome in pedidas(arquivo) - tem:
                do_windows = nome.startswith(("api-ms-win-", "ext-ms-")) or (sistema / nome).exists() and not DE_FORA.match(nome)
                if not do_windows:
                    faltam.setdefault(nome, arquivo.relative_to(programa).as_posix())
    if faltam:
        raise SystemExit(f"ERRO: faltam DLLs no pacote: {faltam}")


def lancador(programa, versao):
    obra = programa.parent / "lancador"
    obra.mkdir()
    numeros = ",".join((versao.split(".") + ["0"] * 4)[:4])
    for nome in ("icone.ico", "aplicativo.manifest", "lancador.c"):
        shutil.copy(AQUI / nome, obra)
    (obra / "aplicativo.rc").write_text(f"""1 ICON "icone.ico"
1 24 "aplicativo.manifest"
1 VERSIONINFO
FILEVERSION {numeros}
PRODUCTVERSION {numeros}
BEGIN
  BLOCK "StringFileInfo" BEGIN BLOCK "041604B0" BEGIN
    VALUE "FileDescription", "Masterizando Games"
    VALUE "ProductName", "Masterizando Games"
    VALUE "OriginalFilename", "MasterizandoGames.exe"
    VALUE "FileVersion", "{versao}"
    VALUE "ProductVersion", "{versao}"
  END END
  BLOCK "VarFileInfo" BEGIN VALUE "Translation", 0x416, 1200 END
END
""", encoding="ascii")
    shutil.copy(programa / "python313.dll", obra)
    subprocess.run(["windres", "aplicativo.rc", "-O", "coff", "-o", "aplicativo.o"], cwd=obra, check=True)
    subprocess.run(["gcc", "-O2", "-Wall", "-municode", "-mwindows", "-static-libgcc", "-s", "lancador.c", "aplicativo.o",
                    "python313.dll", "-lshell32", "-o", "MasterizandoGames.exe"], cwd=obra, check=True)
    shutil.copy(obra / "MasterizandoGames.exe", programa)


def com_testes(pecas, programa, destino):
    shutil.copytree(programa, destino)
    with zipfile.ZipFile(pecas / QT) as roda:
        for nome in ("PySide6/QtTest.pyd", "PySide6/Qt6Test.dll"):
            roda.extract(nome, destino / "Lib" / "site-packages")
    for nome in ("testes", "pytest.ini"):
        (shutil.copytree if (RAIZ / nome).is_dir() else shutil.copy)(RAIZ / nome, destino / "app" / nome)


def main(argumentos):
    if not 1 <= len(argumentos) <= 2:
        print(__doc__)
        return 2
    saida = Path(argumentos[0]).resolve()
    pecas = Path(argumentos[1]).resolve() if len(argumentos) > 1 else bf.PADRAO / "windows"
    programa = saida / "MasterizandoGames"
    if saida.exists() and any(saida.iterdir()):
        print(f"ERRO: a pasta {saida} já tem coisas dentro", file=sys.stderr)
        return 1
    saida.mkdir(parents=True, exist_ok=True)
    print("1/6 Peças", flush=True)
    for peca in PECAS:
        if not bf.confere(pecas / peca.caminho, peca):
            bf.baixar(peca, pecas)
        print("conferido", peca.nome, flush=True)
    print("2/6 Python e Qt", flush=True)
    python_embutido(pecas, programa)
    pacotes = programa / "Lib" / "site-packages"
    for roda in (SHIBOKEN, QT):
        with zipfile.ZipFile(pecas / roda) as arquivo:
            arquivo.extractall(pacotes)
    enxugar_qt(pacotes / "PySide6")
    print("3/6 Arquivos do app", flush=True)
    app = programa / "app"
    app.mkdir()
    for arquivo in RAIZ.glob("*.py"):
        shutil.copy(arquivo, app)
    for pasta in ("regras", "qml", "fontes", "recursos", "vendor"):
        shutil.copytree(RAIZ / pasta, app / pasta, ignore=shutil.ignore_patterns("__pycache__"))
    print("4/6 Pré-compilando", flush=True)
    subprocess.run([str(programa / "python.exe"), "-I", "-m", "compileall", "-q", "-j0", "--invalidation-mode", "unchecked-hash",
                    str(app), str(programa / "Lib")], check=True)
    print("5/6 Lançador", flush=True)
    versao = re.search(r'^VERSION = "([\d.]+)"', (RAIZ / "regras" / "comum.py").read_text("utf-8"), re.M).group(1)
    lancador(programa, versao)
    print("6/6 Conferindo", flush=True)
    com_testes(pecas, programa, saida / "com-testes")
    for nome in ("python.exe", "pythonw.exe"):
        apagar(programa / nome)
    conferir_dlls(programa)
    print(f"pronto: Masterizando Games {versao}, {sum(p.stat().st_size for p in programa.rglob('*') if p.is_file()) / 1e6:.0f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
