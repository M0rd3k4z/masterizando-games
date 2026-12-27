"""Cópia de segurança .zip, cópia automática e restauração."""
import os
import shutil
import sqlite3
import tempfile
import uuid
import zipfile
from datetime import date, datetime
from pathlib import Path

import backup
import catalog
import erros
import store

from regras.comum import (AUTO_BACKUP_DAYS, AUTO_BACKUP_KEEP, AUTO_BACKUP_PREFIX, PART_SUFFIX, WIPE_PREFIX, WIPE_WORD,
                          _clean_old_files, _days_since, log)

# O que faz a biblioteca não estar vazia, além dos jogos: tabelas e ajustes que a pessoa preencheu.
LIBRARY_TABLES = ("games", "trash", "activity", "achievements")
LIBRARY_SETTINGS = ("journey_start", "note", "profile_name", "profile_avatar", "profile_banner")


class Copias:
    # Cópia de segurança -------------------------------------------------
    def backup_name(self):
        return f"masterizando-games-copia-{datetime.now():%Y-%m-%d_%H%M%S}.zip"

    def make_backup(self, dest, remember=True) -> dict:
        """Grava com nome provisório ao lado do destino, confere e só então troca o nome.

        Assim, uma falha no meio (disco cheio, pen drive retirado) nunca estraga a cópia que já estava lá.
        """
        dest = Path(dest)
        tmp = self.tmp_dir / f"{uuid.uuid4().hex}.zip"
        part = dest.with_name(f".{uuid.uuid4().hex}{PART_SUFFIX}")
        try:
            info = backup.make_zip(self.db_path, self.covers_dir, tmp)
            shutil.move(str(tmp), part)
            backup.verify_zip(part)
            os.replace(part, dest)
        finally:
            for leftover in (tmp, part):
                try:
                    leftover.unlink(missing_ok=True)
                except OSError:
                    pass
        if remember:
            self.remember_backup()
        return {"path": str(dest), "games": info.get("games", 0), "covers": info.get("covers", 0),
                "missing": info.get("missing", 0)}

    def remember_backup(self) -> None:
        self.set_setting("last_zip_backup", datetime.now().isoformat(timespec="seconds"))

    def set_auto_backup(self, folder=None, enabled=None) -> None:
        with self.db() as db:
            if folder is not None:
                folder = str(folder).strip()
                if folder and not Path(folder).is_dir():
                    raise ValueError("Não encontrei essa pasta.")
                store.set_setting(db, "auto_backup_dir", folder or None)
                if not folder:
                    store.set_setting(db, "auto_backup_on", None)
            if enabled is not None:
                if enabled and not store.get_setting(db, "auto_backup_dir"):
                    raise ValueError("Escolha antes a pasta onde as cópias vão ficar.")
                store.set_setting(db, "auto_backup_on", "1" if enabled else None)
            db.commit()

    def auto_backup_if_due(self, force=False):
        """Cópia .zip semanal na pasta escolhida. Devolve o caminho da cópia nova, ou None.

        Guarda as últimas AUTO_BACKUP_KEEP. Se a cópia já venceu e a pasta não está disponível (HD
        externo desligado, por exemplo), levanta ValueError; a próxima abertura tenta de novo.
        """
        if os.environ.get("BACKLOG_TESTE") == "1":      # o teste não faz (nem apaga) cópias na pasta da pessoa
            return None
        with self.db() as db:
            on = store.get_setting(db, "auto_backup_on") == "1"
            folder = store.get_setting(db, "auto_backup_dir", "")
            last = store.get_setting(db, "auto_backup_last", "")
            games = db.execute("SELECT COUNT(*) FROM games").fetchone()[0]
        if not on or not folder or not games:
            return None
        since = _days_since(last) if last else None
        if not force and since is not None and 0 <= since < AUTO_BACKUP_DAYS:
            return None
        if not Path(folder).is_dir():
            raise ValueError(f"não encontrei a pasta {folder} (o HD ou pen drive está desligado?)")
        dest = Path(folder) / f"{AUTO_BACKUP_PREFIX}{date.today().isoformat()}.zip"
        self.make_backup(dest, remember=False)
        self.set_setting("auto_backup_last", date.today().isoformat())
        _clean_old_files(folder, "." + "[0-9a-f]" * 32 + PART_SUFFIX)      # gravação interrompida em outro dia
        # Arquivos estragados não contam: senão empurrariam as cópias boas para fora.
        good = [p for p in sorted(Path(folder).glob(AUTO_BACKUP_PREFIX + "*.zip")) if zipfile.is_zipfile(p)]
        for old in good[:-AUTO_BACKUP_KEEP]:
            try:
                old.unlink()
            except OSError:
                pass
        return str(dest)

    def _library_size(self) -> int:
        """Espaço que a cópia guardada antes de restaurar pode ocupar (com a do banco, feita no caminho)."""
        with self.db() as db:
            covers = [self.covers_dir / name for name in store.covers_in_use(db)]
        return self.db_path.stat().st_size * 2 + sum(p.stat().st_size for p in covers if p.is_file())

    def restore(self, source, undoing=False) -> dict:
        """Troca a biblioteca pela da cópia. Antes, guarda a atual inteira (com capas) para desfazer."""
        source = Path(source)
        if not source.is_file():
            raise ValueError("Não encontrei esse arquivo.")
        if self._watch is not None and not undoing:
            raise ValueError(f"O cronômetro está em “{self.stopwatch()['name']}”. "
                             "Conclua essa jogatina antes de restaurar uma cópia.")
        self.save_stopwatch()
        with self.db() as db:
            had_games = db.execute("SELECT COUNT(*) FROM games").fetchone()[0]
        previous = None
        with tempfile.TemporaryDirectory(dir=self.tmp_dir) as tmp:
            work = Path(tmp)
            with open(source, "rb") as fh:
                head = fh.read(16)
            try:
                if head.startswith(b"PK"):
                    found = backup.unpack_zip(source, work, self._library_size() if had_games else 0)
                elif head == b"SQLite format 3\x00":
                    found = {"db": source, "covers": None}
                else:
                    raise ValueError("Escolha uma cópia .zip do Masterizando Games (ou um arquivo .db).")
                backup.check_db(found["db"])      # só troca alguma coisa depois de conferir a cópia
                if had_games:
                    previous = self.backups_dir / f"backlog-antes-de-restaurar-{datetime.now():%Y-%m-%d_%H%M%S}.zip"
                    self.make_backup(previous, remember=False)
                result = backup.restore(found["db"], found["covers"], self.db_path, self.covers_dir)
            except backup.BackupError as exc:
                raise ValueError(str(exc)) from None
            except (OSError, sqlite3.Error) as exc:
                log.exception("A restauração não terminou")
                reason = erros.explicar(exc)
                raise ValueError("Não consegui restaurar a cópia" + (f": {reason}" if reason else "")
                                 + ". A sua biblioteca continua como estava.") from exc
        self._load_stopwatch()
        self.passar_o_ano()
        store.prune_safety_copies(self.backups_dir)
        message = f"Cópia restaurada: {result['games']} jogo(s) e {result['covers']} capa(s)."
        if result["missing_covers"]:
            message += f" {result['missing_covers']} capa(s) não vieram junto."
        return {"message": message, "undo": previous.name if previous else "", "games": result["games"]}

    def undo_restore(self, name) -> dict:
        path = (self.backups_dir / str(name)).resolve()
        if path.parent != self.backups_dir.resolve() or not path.is_file() or \
                not path.name.startswith(("backlog-antes-de-restaurar-", WIPE_PREFIX)):
            raise ValueError("A biblioteca de antes não está mais guardada.")
        return self.restore(path, undoing=True)

    # Começar do zero ----------------------------------------------------
    def has_library(self, db) -> bool:
        """Existe alguma coisa para limpar?"""
        if any(db.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone() for table in LIBRARY_TABLES):
            return True
        if store.load_taxonomy(db) != catalog.default_taxonomy():
            return True
        return any(key in LIBRARY_SETTINGS or key.startswith("goal_") for key, in db.execute("SELECT key FROM settings"))

    def wiped_copy(self) -> dict:
        """A cópia guardada na última limpeza, para trazer tudo de volta. Vazio se não houver."""
        copies = sorted(self.backups_dir.glob(WIPE_PREFIX + "*.zip"))
        if not copies:
            return {}
        return {"name": copies[-1].name, "when": f"{datetime.fromtimestamp(copies[-1].stat().st_mtime):%d/%m/%Y às %H:%M}"}

    def wipe(self, word) -> dict:
        """Deixa o app vazio, como recém-instalado. Só apaga depois de guardar e conferir uma cópia de tudo.

        Ficam a aparência e os ajustes deste computador (cópia automática, janela, pastas). O banco vazio
        entra no lugar do atual de uma vez só; as capas saem depois, e só as que estão na cópia guardada.
        """
        if str(word or "").strip().upper() != WIPE_WORD:
            raise ValueError(f"Para limpar tudo, escreva {WIPE_WORD}.")
        with self.db() as db:
            if not self.has_library(db):
                raise ValueError("O Masterizando Games já está vazio.")
        self.save_stopwatch()
        copy = self.backups_dir / f"{WIPE_PREFIX}{datetime.now():%Y-%m-%d_%H%M%S}.zip"
        try:
            with tempfile.TemporaryDirectory(dir=self.tmp_dir) as tmp:
                games = self.make_backup(copy, remember=False)["games"]
                with zipfile.ZipFile(copy) as zf:
                    covers = [Path(name).name for name in zf.namelist() if name.startswith(backup.COVERS_IN_ZIP + "/")]
                empty = Path(tmp) / "vazio.db"
                store.init_db(empty)
                with self.db() as db:
                    looks = db.execute("SELECT key, value FROM settings WHERE key LIKE 'ui~_%' ESCAPE '~'").fetchall()
                new = store.connect(empty)
                try:
                    for key, value in looks:
                        store.set_setting(new, key, value)
                    new.commit()
                finally:
                    new.close()
                backup.restore(empty, None, self.db_path, self.covers_dir)
        except (backup.BackupError, OSError, sqlite3.Error) as exc:
            log.exception("A limpeza não terminou")
            copy.unlink(missing_ok=True)          # a biblioteca continua inteira: esta cópia não serve para nada
            reason = str(exc).rstrip(".") if isinstance(exc, backup.BackupError) else erros.explicar(exc)
            raise ValueError("Não consegui limpar" + (f": {reason}" if reason else "")
                             + ". Nada foi apagado.") from exc
        self._load_stopwatch()
        self.passar_o_ano()
        for name in covers:
            try:
                (self.covers_dir / name).unlink(missing_ok=True)
            except OSError:
                log.warning("Não consegui apagar a capa %s", name)
        store.prune_safety_copies(self.backups_dir)
        return {"games": games, "undo": copy.name}
