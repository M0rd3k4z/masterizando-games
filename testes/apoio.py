"""Dados inventados usados pelos testes."""
import struct
import sys
import zlib
from pathlib import Path

import pytest

import store

# O pacote de testes do Android roda numa tela de celular: lá não há mouse, janela grande nem cópia automática.
so_no_computador = pytest.mark.skipif(sys.platform == "android", reason="usa a tela, o mouse ou os ajustes do computador")
RAIZ_QML = Path(__file__).resolve().parent.parent / "qml"

def bug(numero):
    """Defeito conhecido (issue `numero`): hoje falha. Quando for corrigido, o teste passa e pede a retirada da marca.

    Só uma verificação que não bate (AssertionError) conta como o defeito; um teste quebrado continua sendo erro.
    """
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason=f"defeito conhecido, issue {numero}")


def png(cor=0, largura=60, altura=90) -> bytes:
    def bloco(tipo, dados):
        return struct.pack(">I", len(dados)) + tipo + dados + struct.pack(">I", zlib.crc32(tipo + dados))
    linhas = b"".join(b"\0" + bytes([cor % 256, 40, 90]) * largura for _ in range(altura))
    return (b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", largura, altura, 8, 2, 0, 0, 0))
            + bloco(b"IDAT", zlib.compress(linhas)) + bloco(b"IEND", b""))


def jogo(s, nome, situacao="backlog", capa=None, **campos) -> int:
    arquivo = s.save_cover_bytes(png(capa)) if capa is not None else ""
    return s.add_game({"name": nome, "status": situacao, **campos}, cover_file=arquivo, confirm_dup=True)["id"]


def consulta(s, sql, *args) -> list:
    with s.db() as db:
        return [tuple(linha) for linha in db.execute(sql, args)]


def nomes(s) -> list:
    return [n for n, in consulta(s, "SELECT name FROM games ORDER BY id")]


def capas_que_faltam(s) -> int:
    return sum(not s.cover_url(c) for c, in consulta(s, "SELECT cover FROM games WHERE cover IS NOT NULL"))


def dados_antigos(s, marco="Marco inventado", quando="2026-01-01", jogo_id=None, **ajustes):
    """Conquista e perfil, que saíram das telas mas continuam no banco de quem já usava."""
    with s.db() as db:
        store.add_achievement(db, marco, quando, jogo_id)
        for nome, valor in ajustes.items():
            store.set_setting(db, nome, valor)
        db.commit()
