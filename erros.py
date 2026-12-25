"""Motivo de um erro do sistema em português simples ("" quando não é um caso conhecido)."""
import errno
import sqlite3

_POR_CODIGO = {
    errno.ENOSPC: "acabou o espaço no disco", errno.EDQUOT: "acabou o espaço no disco",
    errno.EACCES: "sem permissão para usar esse lugar", errno.EPERM: "sem permissão para usar esse lugar",
    errno.EROFS: "esse lugar só permite leitura", errno.EIO: "o disco falhou ao ler ou gravar",
    errno.ENODEV: "o disco foi desligado", errno.ENXIO: "o disco foi desligado",
    errno.ENOENT: "o arquivo ou a pasta não foi encontrado", errno.ENOTDIR: "a pasta não foi encontrada",
}
_POR_TEXTO = (("full", "acabou o espaço no disco"), ("readonly", "sem permissão para gravar nesse lugar"),
              ("disk i/o", "o disco falhou ao ler ou gravar"), ("locked", "os dados estão em uso por outro programa"),
              ("malformed", "o arquivo de dados está danificado"),
              ("unable to open", "não foi possível abrir o arquivo de dados"))


def explicar(exc) -> str:
    if getattr(exc, "winerror", None) in (32, 33):       # no Windows, um arquivo aberto noutro programa fica preso
        return "o arquivo está aberto em outro programa"
    if isinstance(exc, OSError):
        return _POR_CODIGO.get(exc.errno, "")
    if isinstance(exc, sqlite3.Error):
        texto = str(exc).lower()
        return next((motivo for trecho, motivo in _POR_TEXTO if trecho in texto), "")
    return ""
