"""Regras do Masterizando Games, sem interface: o que cada tela pede e o que cada botão faz.

As telas (QML) só falam com este módulo pela ponte (ponte.py). Tudo aqui devolve
dicionários e listas simples, prontos para a tela, e levanta ValueError com a
mensagem que a pessoa deve ler quando algo não pode ser feito.

O código de cada assunto fica na pasta regras/. Aqui ficam só a abertura dos dados e o acesso ao banco.
"""
import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

import catalog
import desktop
import erros
import store

from regras.ajustes import Ajustes
from regras.biblioteca import Biblioteca
from regras.comum import AUTO_BACKUP_KEEP, AUTO_BACKUP_PREFIX, PART_SUFFIX, VERSION, _clean_old_files, log  # noqa: F401
from regras.copias import Copias
from regras.cronometro import Cronometro
from regras.diario import Diario
from regras.estatisticas import Estatisticas
from regras.importacao import Importacao
from regras.infinitos import Infinitos
from regras.inicio import Inicio
from regras.jogos import Jogos
from regras.linhas import Linhas, abrir_o_ano


class Servico(Biblioteca, Jogos, Cronometro, Inicio, Diario, Estatisticas, Ajustes, Importacao, Copias, Linhas, Infinitos):
    def __init__(self, data_dir=None):
        # sempre o caminho inteiro: o endereço das capas (file://...) não existe para caminho relativo
        self.data_dir = Path(data_dir or os.environ.get("BACKLOG_DATA_DIR") or desktop.default_data_dir()).expanduser().absolute()
        self.db_path = self.data_dir / "backlog.db"
        self.covers_dir = self.data_dir / "capas"
        self.backups_dir = self.data_dir / "backups"
        self.import_dir = self.data_dir / "importacoes"
        self.tmp_dir = self.data_dir / "tmp"
        for folder in (self.data_dir, self.backups_dir, self.import_dir, self.covers_dir, self.tmp_dir):
            folder.mkdir(parents=True, exist_ok=True)
        old = store.schema_version(self.db_path)
        self.upgraded_from = old if 0 < old < store.SCHEMA_VERSION else 0
        self.newer_data = old > store.SCHEMA_VERSION      # dados já usados numa versão mais nova do app
        if self.upgraded_from:
            store.backup_to(self.db_path, self.backups_dir /
                            f"backlog-antes-da-versao-{VERSION}-{datetime.now():%Y-%m-%d_%H%M%S}.db")
        store.init_db(self.db_path)
        self.daily_problem = ""
        try:
            store.daily_backup(self.db_path, self.backups_dir)
        except (OSError, sqlite3.Error) as exc:      # sem a cópia do dia, mas a pessoa consegue usar o app
            log.exception("A cópia diária falhou")
            self.daily_problem = erros.explicar(exc) or "algo deu errado ao gravar"
        store.prune_safety_copies(self.backups_dir)
        with self.db() as db:
            self._remove_cover_files(db, store.purge_trash(db))
            abrir_o_ano(db, date.today())
            db.commit()
        self._load_stopwatch()
        # Sobras de uma cópia ou restauração interrompida (queda de energia, app fechado à força)
        _clean_old_files(self.tmp_dir, "*", max_age=3600, folders=True)
        for folder in (self.data_dir, self.covers_dir):
            _clean_old_files(folder, ".restaurando-*", max_age=3600)
        _clean_old_files(self.backups_dir, f".backlog-*{PART_SUFFIX}*", max_age=3600)
        _clean_old_files(self.import_dir, "*.xlsx")

    # ------------------------------------------------------------------
    # Banco
    # ------------------------------------------------------------------
    @contextmanager
    def db(self):
        conn = store.connect(self.db_path)
        try:
            yield conn
        finally:
            conn.close()

    def _row(self, db, game_id):
        row = db.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()
        if row is None:
            raise ValueError("Esse jogo não existe mais.")
        return row

    def _remove_cover_files(self, db, names) -> None:
        used = store.covers_in_use(db)
        for name in names:
            if name and name not in used:
                path = (self.covers_dir / name).resolve()
                if path.parent == self.covers_dir.resolve():
                    path.unlink(missing_ok=True)

    def cover_url(self, name):
        if not name:
            return ""
        path = self.covers_dir / name
        return path.as_uri() if path.is_file() else ""

    def setting(self, name, default=None):
        with self.db() as db:
            return store.get_setting(db, name, default)

    def set_setting(self, name, value):
        with self.db() as db:
            store.set_setting(db, name, value)
            db.commit()

    def _everything(self, db):
        """(jogos, rejogadas, atividade, {id: posição em Próximos}), sem os jogos infinitos, que têm a conta deles."""
        rows = db.execute("SELECT * FROM games").fetchall()
        fora = {r["id"] for r in rows if r["status"] == catalog.ENDLESS}
        return ([r for r in rows if r["id"] not in fora], [r for r in store.list_replays(db) if r["game_id"] not in fora],
                [a for a in store.list_activity(db) if a["game_id"] not in fora], store.queue_map(db))

    @staticmethod
    def _jogatinas(db, rows) -> list:
        """As jogatinas só destes jogos."""
        ids = {r["id"] for r in rows}
        return [v for v in store.list_sessions(db) if v["game_id"] in ids]
