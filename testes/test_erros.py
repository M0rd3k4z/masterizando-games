"""Mensagens de erro: sempre em português, com o motivo quando ele é conhecido."""
import errno
import sqlite3

import pytest

import backup
import erros
import ponte
from apoio import jogo


@pytest.mark.parametrize("erro, motivo", [
    (OSError(errno.ENOSPC, "No space left on device"), "acabou o espaço no disco"),
    (PermissionError(errno.EACCES, "Permission denied"), "sem permissão"),
    (OSError(errno.EROFS, "Read-only file system"), "só permite leitura"),
    (FileNotFoundError(errno.ENOENT, "No such file or directory"), "não foi encontrado"),
    (sqlite3.OperationalError("database or disk is full"), "acabou o espaço no disco"),
    (sqlite3.OperationalError("attempt to write a readonly database"), "sem permissão"),
    (sqlite3.OperationalError("database is locked"), "em uso por outro programa"),
    (sqlite3.DatabaseError("database disk image is malformed"), "danificado")])
def test_motivos_conhecidos(erro, motivo):
    def falhar():
        raise erro
    assert motivo in erros.explicar(erro)
    texto = ponte._safe(falhar)()["error"]
    assert motivo in texto and str(erro) not in texto


@pytest.mark.parametrize("erro", [KeyError("score"), TypeError("unsupported operand"), OSError(errno.EPIPE, "Broken pipe"),
                                  UnicodeDecodeError("utf-8", b"x", 0, 1, "invalid start byte")])
def test_motivo_desconhecido_vai_para_o_registro(erro, caplog):
    def falhar():
        raise erro
    assert ponte._safe(falhar)()["error"].startswith("Algo deu errado. Tente de novo")
    assert type(erro).__name__ in caplog.text


@pytest.mark.parametrize("erro", [ValueError("A data está errada."), backup.BackupError("A cópia tem senha.")])
def test_mensagens_do_app_aparecem_como_foram_escritas(erro):
    def falhar():
        raise erro
    assert ponte._safe(falhar)() == {"error": str(erro)}


def marcar(caminho, trechos):
    """Muda bytes do cabeçalho de cada arquivo do .zip, para simular senha ou compactação desconhecida."""
    dados = bytearray(caminho.read_bytes())
    for assinatura, posicao, valor in trechos:
        inicio = dados.find(assinatura)
        while inicio >= 0:
            dados[inicio + posicao] = valor
            inicio = dados.find(assinatura, inicio + 4)
    caminho.write_bytes(dados)


@pytest.mark.parametrize("trechos, mensagem", [
    ([(b"PK\x03\x04", 6, 1), (b"PK\x01\x02", 8, 1)], "tem senha"),
    ([(b"PK\x03\x04", 8, 99), (b"PK\x01\x02", 10, 99)], "de um jeito que o aplicativo não abre")])
def test_zip_com_senha_ou_compactacao_estranha(novo, tmp_path, trechos, mensagem):
    origem, minha = novo("origem"), novo("minha")
    jogo(origem, "Aurora")
    origem.make_backup(tmp_path / "copia.zip")
    marcar(tmp_path / "copia.zip", trechos)
    with pytest.raises(ValueError, match=mensagem):
        minha.restore(tmp_path / "copia.zip")
