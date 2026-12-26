"""Arquivos no Android: quem escolhe o lugar é a pessoa, numa janela do sistema, e o aplicativo só recebe um endereço
("content://…") para aquele arquivo. Não há permissão para ver as outras pastas do aparelho.

As regras do aplicativo trabalham com arquivos comuns. Por isso o que a pessoa abre é copiado para a pasta provisória, e o
que ela salva é feito lá e só então levado, inteiro e conferido, para o lugar escolhido.
"""
import hashlib
from pathlib import Path

from PySide6.QtCore import QByteArray, QFile, QFileInfo, QIODevice, QUrl

BLOCK = 1 << 20


def _name(address) -> str:
    """O nome que a pessoa vê (é ele que diz de qual jogo é a capa, nas capas em lote)."""
    name = QFileInfo(address).fileName() or address
    return QUrl.fromPercentEncoding(QByteArray(name.encode())).replace("\\", "/").rpartition("/")[2].rpartition(":")[2].strip() or "arquivo"


def _chunks(address):
    source = QFile(address)
    if not source.open(QIODevice.OpenModeFlag.ReadOnly):
        raise ValueError("Não consegui ler esse arquivo. Escolha de novo.")
    try:
        while data := bytes(source.read(BLOCK)):
            yield data
        if source.error() != QFile.FileError.NoError:
            raise ValueError("Não consegui ler esse arquivo até o fim. Escolha de novo.")
    finally:
        source.close()


def bring(address, folder) -> Path:
    """Copia para `folder` o arquivo escolhido e devolve o caminho da cópia, com o mesmo nome."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / _name(address)
    with open(dest, "wb") as out:
        for data in _chunks(address):
            out.write(data)
    return dest


def take(path, address) -> str:
    """Leva o arquivo pronto para o lugar escolhido e lê de volta para conferir. Devolve o nome que ele ganhou lá."""
    dest, digest = QFile(address), hashlib.sha256()
    if not dest.open(QIODevice.OpenModeFlag.WriteOnly | QIODevice.OpenModeFlag.Truncate):
        raise ValueError("Não consegui gravar nesse lugar. Escolha outro.")
    try:
        with open(path, "rb") as source:
            while data := source.read(BLOCK):
                digest.update(data)
                if dest.write(data) != len(data):
                    raise ValueError("Não consegui gravar o arquivo inteiro nesse lugar. Ele pode estar sem espaço.")
        if not dest.flush():
            raise ValueError("Não consegui gravar o arquivo inteiro nesse lugar. Ele pode estar sem espaço.")
    finally:
        dest.close()
    check = hashlib.sha256()
    for data in _chunks(address):
        check.update(data)
    if check.digest() != digest.digest():
        raise ValueError("O arquivo não ficou igual ao original nesse lugar. Escolha outro.")
    return _name(address)
