"""Cópia de segurança completa (.zip com o banco e as imagens) e a restauração.

Restaura cópias feitas por qualquer versão do Masterizando Games: o banco da cópia é
conferido e atualizado para a versão atual antes de entrar no lugar do banco em uso.
"""
import errno
import os
import re
import shutil
import sqlite3
import stat
import tempfile
import zipfile
import zlib
from pathlib import Path

import erros
import store

DB_NAME = "backlog.db"
COVERS_IN_ZIP = "capas"
SAFE_COVER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,120}\.(?:jpe?g|png|webp|gif)$", re.IGNORECASE)
MAX_DB_BYTES = 2 * 1024 ** 3
MAX_COVER_BYTES = 20 * 1024 * 1024
MAX_MEMBERS = 50_000
SPACE_MARGIN = 10 * 1024 * 1024      # folga ao conferir o espaço livre
COMPUTER_SETTINGS = ("auto_backup_on", "auto_backup_dir", "auto_backup_last", "last_zip_backup", "ui_window")
README = """Cópia de segurança do Masterizando Games
===================================

backlog.db  -> seus jogos, notas, favoritos, próximos, rejogadas, jogatinas, conquistas, selos de 100% e ajustes
capas/      -> as imagens das capas e do seu perfil

Para voltar esta cópia: abra o Masterizando Games, vá em Ajustes > Seus dados e escolha
"Restaurar uma cópia" com este arquivo .zip (não precisa descompactar).
"""


class BackupError(ValueError):
    """Mensagem pronta para mostrar na tela."""


def is_image(head: bytes) -> bool:
    return (head.startswith(b"\xff\xd8\xff") or head.startswith(b"\x89PNG\r\n\x1a\n")
            or (head[:4] == b"RIFF" and head[8:12] == b"WEBP") or head[:6] in (b"GIF87a", b"GIF89a"))


# --------------------------------------------------------------------------
# Criar
# --------------------------------------------------------------------------
def make_zip(db_path, covers_dir, dest: Path) -> dict:
    """Escreve a cópia em `dest`. Usa a API de backup do SQLite (cópia consistente)."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    covers = missing = 0
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        snapshot = store.backup_to(db_path, Path(tmp) / DB_NAME)
        db = sqlite3.connect(snapshot)
        try:
            used = store.covers_in_use(db)  # capas dos jogos, dos removidos recentemente e imagens do perfil
            games = db.execute("SELECT COUNT(*) FROM games").fetchone()[0]
        finally:
            db.close()
        with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.write(snapshot, DB_NAME)
            zf.writestr("LEIA-ME.txt", README)
            for name in sorted(used):
                path = Path(covers_dir) / name
                if SAFE_COVER.match(name) and path.is_file():
                    # imagens já são comprimidas: guardar sem recomprimir é mais rápido
                    zf.write(path, f"{COVERS_IN_ZIP}/{name}", compress_type=zipfile.ZIP_STORED)
                    covers += 1
                else:
                    missing += 1        # o jogo aponta para uma imagem que não está mais na pasta
    return {"games": games, "covers": covers, "missing": missing}


def verify_zip(path) -> None:
    """Garante que a cópia chegou inteira ao disco e pode ser lida de volta."""
    with open(path, "rb+") as fh:
        os.fsync(fh.fileno())
    try:
        with zipfile.ZipFile(path) as zf:
            if zf.testzip() is None and DB_NAME in zf.namelist():
                return
    except (zipfile.BadZipFile, zlib.error, EOFError):
        pass
    raise BackupError("A cópia não foi gravada direito nesse lugar. Tente de novo ou escolha outra pasta.")


# --------------------------------------------------------------------------
# Ler (.zip ou .db)
# --------------------------------------------------------------------------
def check_db(path) -> int:
    """Confere se o arquivo é um banco do Masterizando Games em bom estado. Devolve quantos jogos tem."""
    path = Path(path)
    with open(path, "rb") as fh:
        if fh.read(16) != b"SQLite format 3\x00":
            raise BackupError("Esse arquivo não é um banco do Masterizando Games.")
    try:
        db = store.connect_readonly(path)
        try:
            if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise BackupError("O banco dessa cópia está corrompido.")
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='games'").fetchone():
                raise BackupError("Esse banco não tem jogos do Masterizando Games.")
            return db.execute("SELECT COUNT(*) FROM games").fetchone()[0]
        finally:
            db.close()
    except sqlite3.DatabaseError:
        raise BackupError("Não consegui abrir esse banco de dados.") from None


def _member_kind(name: str):
    """'db', 'cover' ou None para cada arquivo dentro do zip."""
    parts = [p for p in name.replace("\\", "/").split("/") if p not in ("", ".")]
    if not parts or ".." in parts:
        return None, None
    base = parts[-1]
    if base == DB_NAME and len(parts) <= 3:
        return "db", base
    if len(parts) >= 2 and parts[-2] in (COVERS_IN_ZIP, "covers") and SAFE_COVER.match(base):
        return "cover", base
    return None, None


def _check_space(folder, needed) -> None:
    """Para antes de começar quando se vê que não vai caber."""
    short = needed + SPACE_MARGIN - shutil.disk_usage(folder).free
    if short > 0:
        raise BackupError(f"Não há espaço no disco para restaurar: faltam cerca de {max(1, round(short / 1024 ** 2))} MB. "
                          "A cópia não está danificada, e a sua biblioteca continua como estava.")


def unpack_zip(source, work_dir: Path, extra_space=0) -> dict:
    """Extrai banco e capas de uma cópia .zip para `work_dir` (só o que for reconhecido).

    extra_space: quantos bytes quem chama ainda vai gravar no mesmo disco.
    """
    try:
        zf = zipfile.ZipFile(source)
    except zipfile.BadZipFile:
        raise BackupError("Esse arquivo .zip está danificado.") from None
    with zf:
        members = zf.infolist()
        if len(members) > MAX_MEMBERS:
            raise BackupError("Esse .zip tem arquivos demais para ser uma cópia do aplicativo.")
        db_member, covers = None, []
        for info in members:
            if info.is_dir() or stat.S_ISLNK(info.external_attr >> 16):
                continue
            kind, base = _member_kind(info.filename)
            if kind == "db" and (db_member is None or info.filename.count("/") < db_member.filename.count("/")):
                db_member = info
            elif kind == "cover" and info.file_size <= MAX_COVER_BYTES:
                covers.append((info, base))
        if any(info.flag_bits & 0x1 for info in members):
            raise BackupError("Esse .zip tem senha, e o aplicativo não abre cópias com senha. "
                              "Descompacte com a senha e restaure o arquivo backlog.db ou um .zip sem senha.")
        if db_member is None:
            raise BackupError("Não encontrei o arquivo backlog.db dentro desse .zip.")
        if db_member.file_size > MAX_DB_BYTES:
            raise BackupError("O banco dessa cópia é grande demais.")
        # o banco é gravado duas vezes: extraído e, depois, preparado para a troca
        _check_space(work_dir, db_member.file_size * 2 + sum(i.file_size for i, _ in covers) + extra_space)
        db_path = work_dir / DB_NAME
        try:
            with zf.open(db_member) as src, open(db_path, "wb") as dst:
                shutil.copyfileobj(src, dst)
            cover_dir = work_dir / COVERS_IN_ZIP
            cover_dir.mkdir()
            for info, base in covers:
                with zf.open(info) as src:
                    data = src.read(MAX_COVER_BYTES + 1)
                if len(data) <= MAX_COVER_BYTES and is_image(data[:16]):
                    (cover_dir / base).write_bytes(data)
        except NotImplementedError:
            raise BackupError("Esse .zip foi compactado de um jeito que o aplicativo não abre. "
                              "Use o arquivo original, feito pelo Masterizando Games.") from None
        except (zipfile.BadZipFile, zlib.error, OSError, EOFError) as exc:
            reason = erros.explicar(exc)
            if reason:        # o problema é do disco, e não da cópia
                raise BackupError(f"Não consegui abrir a cópia: {reason}. Isso não quer dizer que ela esteja "
                                  "danificada, e a sua biblioteca continua como estava.") from None
            raise BackupError("Esse arquivo .zip está danificado ou incompleto.") from None
    return {"db": db_path, "covers": cover_dir}


def _put_cover(source: Path, dest: Path) -> None:
    """Coloca uma imagem no lugar de uma vez só: nunca fica uma imagem cortada."""
    try:
        os.replace(source, dest)
    except OSError as exc:
        if exc.errno != errno.EXDEV:
            raise
        tmp = dest.with_name(f".restaurando-{dest.name}")     # veio de outro disco
        try:
            shutil.copyfile(source, tmp)
            os.replace(tmp, dest)
        finally:
            tmp.unlink(missing_ok=True)


def _keep_computer_settings(current: Path, new: Path) -> None:
    """Leva para o banco novo os ajustes que são deste computador, e não da biblioteca.

    São a cópia automática, o tamanho e o lugar da janela e as últimas pastas usadas. Quando este
    computador ainda não tem um deles (aplicativo recém-instalado), fica o que veio na cópia.
    """
    if not current.exists():
        return
    old = store.connect_readonly(current)
    try:
        mine = {k: v for k, v in old.execute("SELECT key, value FROM settings")
                if k in COMPUTER_SETTINGS or k.startswith("dir_")}
    finally:
        old.close()
    db = store.connect(new)
    try:
        if "auto_backup_dir" in mine:        # os três andam juntos: ligada ou não, em que pasta e quando foi a última
            db.execute("DELETE FROM settings WHERE key LIKE 'auto_backup_%'")
        for name, value in mine.items():
            store.set_setting(db, name, value)
        db.commit()
    finally:
        db.close()


def restore(source_db: Path, source_covers, db_path: Path, covers_dir: Path) -> dict:
    """Substitui a biblioteca atual pelo banco `source_db` e traz as imagens de `source_covers` (que é esvaziada).

    Ou entra tudo, ou nada muda: o banco novo é preparado num arquivo temporário (conferido e
    atualizado para a versão atual), as imagens entram primeiro e a troca do banco, de uma vez só,
    é o último passo. Se algo falhar antes dela, a biblioteca em uso continua como estava.
    """
    games = check_db(source_db)
    db_path, covers_dir = Path(db_path), Path(covers_dir)
    fd, tmp_name = tempfile.mkstemp(prefix=".restaurando-", suffix=".db", dir=db_path.parent)
    os.close(fd)
    tmp = Path(tmp_name)
    copied, added = 0, []
    try:
        src = store.connect_readonly(source_db)
        out = sqlite3.connect(tmp)
        try:
            with out:
                src.backup(out)
        finally:
            src.close()
            out.close()
        store.init_db(tmp)
        _keep_computer_settings(db_path, tmp)
        covers_dir.mkdir(parents=True, exist_ok=True)
        if source_covers and Path(source_covers).is_dir():
            for path in sorted(Path(source_covers).iterdir()):
                if not (path.is_file() and SAFE_COVER.match(path.name)) or path.stat().st_size > MAX_COVER_BYTES:
                    continue
                with open(path, "rb") as fh:
                    if not is_image(fh.read(16)):
                        continue
                dest = covers_dir / path.name
                if not dest.exists():
                    added.append(dest)
                _put_cover(path, dest)
                copied += 1
        db = store.connect_readonly(tmp)
        try:
            used = [r[0] for r in db.execute("SELECT cover FROM games WHERE cover IS NOT NULL AND cover != ''")]
        finally:
            db.close()
        missing = sum(1 for name in used if not (covers_dir / name).is_file())
        os.replace(tmp, db_path)
    except BaseException:
        for path in added:          # imagens que só a cópia usava
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
        raise
    finally:
        tmp.unlink(missing_ok=True)
    return {"games": games, "covers": copied, "missing_covers": missing}
