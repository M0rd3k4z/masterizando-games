"""Conferências do roteiro que monta o AppImage (sem montar um de verdade)."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

import nativo

ROTEIRO = Path(nativo.__file__).parent / "empacotar" / "montar-appimage.sh"


@pytest.fixture
def rodar(tmp_path):
    """Roda o roteiro só com os programas básicos no PATH, mais um objdump de mentira (se pedido)."""
    programas = tmp_path / "bin"
    programas.mkdir()
    for nome in ("sh", "readlink", "dirname", "basename", "mktemp", "rm", "mkdir", "tar", "gzip", "python3", "grep", "sort",
                 "tail", "cp", "cat", "find", "chmod"):
        (programas / nome).symlink_to(shutil.which(nome))

    def executar(*argumentos, objdump=None):
        if objdump is not None:
            (programas / "objdump").write_text("#!/bin/sh\n" + objdump)
            (programas / "objdump").chmod(0o755)
        return subprocess.run(["sh", str(ROTEIRO), *map(str, argumentos)], env=os.environ | {"PATH": str(programas)},
                              capture_output=True, text=True, timeout=30)
    return executar


def test_sem_objdump_para_na_hora(rodar):
    fim = rodar("a", "b", "c", "d", "e")
    assert fim.returncode == 1 and "falta o programa objdump" in fim.stderr


def test_faltando_arquivos_para_na_hora(rodar, tmp_path):
    assert "faltam argumentos" in rodar(objdump="exit 0").stderr
    fim = rodar(*[tmp_path / "nada"] * 5, objdump="exit 0")
    assert fim.returncode == 1 and "não encontrei" in fim.stderr


@pytest.mark.parametrize("objdump, erro", [
    ("exit 1", "não conseguiu ler"), ("exit 0", "não descobri de que glibc"),
    ("echo ' GLIBC_2.4 x'; echo ' GLIBC_2.38 y'", "exige GLIBC_2.38 (nova demais)"),
    ("echo ' GLIBC_2.4 x'; echo ' GLIBC_2.14 y'", None)])
def test_confere_a_biblioteca_embutida(rodar, tmp_path, objdump, erro):
    """Só o trecho da conferência, tirado do próprio roteiro."""
    lib = tmp_path / "PySide6" / "Qt" / "lib"
    lib.mkdir(parents=True)
    (lib / "libxcb-cursor.so.0").write_bytes(b"x")
    texto = ROTEIRO.read_text(encoding="utf-8")
    trecho = texto[texto.index('for lib in "$SITE"/PySide6/Qt/lib/libxcb-*.so.*'):]
    funcao = next(linha for linha in texto.splitlines() if linha.startswith("parar()"))
    (tmp_path / "trecho.sh").write_text(f"set -eu\n{funcao}\nSITE='{tmp_path}'\n" + trecho[:trecho.index("done") + 4])
    rodar(objdump=objdump)
    fim = subprocess.run(["sh", str(tmp_path / "trecho.sh")], env=os.environ | {"PATH": str(tmp_path / "bin")},
                         capture_output=True, text=True)
    assert (fim.returncode, erro or "") == (1 if erro else 0, erro or "") and (erro or "") in fim.stderr


def test_toda_pasta_de_codigo_do_app_entra_no_appimage():
    raiz = ROTEIRO.parent.parent
    copia = next(linha for linha in ROTEIRO.read_text(encoding="utf-8").splitlines() if linha.startswith("cp -r "))
    pastas = {p.parent.name for p in raiz.glob("*/__init__.py")} | {p.parent.name for p in raiz.glob("*/Main.qml")}
    assert {"regras", "qml"} <= pastas
    assert all(f'"$SRC/{pasta}"' in copia for pasta in pastas)
