"""Regras do Backlog Local, sem interface: o que cada tela pede e o que cada botão faz.

As telas (QML) só falam com este módulo pela ponte (ponte.py). Tudo aqui devolve
dicionários e listas simples, prontos para a tela, e levanta ValueError com a
mensagem que a pessoa deve ler quando algo não pode ser feito.
"""
import logging
import os
import random
import re
import secrets
import shutil
import sqlite3
import tempfile
import time
import uuid
import zipfile
from collections import Counter, defaultdict
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

import backup
import catalog
import desktop
import erros
import library
import resumos
import spreadsheet
import store

log = logging.getLogger("backlog")
VERSION = "7.0"
MAX_COVER_BYTES = 20 * 1024 * 1024
MAX_SHEET_BYTES = 25 * 1024 * 1024
TEXT_LIMITS = {"console": 60, "genre": 60, "subgenre": 60, "completion": 200,
               "drop_reason": 2000, "review": 10000}
DATE_LABELS = {"started_on": "Data de início", "finished_on": "Data de término", "hundred_on": "Data do 100%"}
TOKEN_RE = re.compile(r"^[0-9a-f]{32}$")
QUEUE = catalog.QUEUE_STATUSES

# Personalização: o que cada ajuste aceita (o primeiro valor é o padrão).
UI_OPTIONS = {
    "theme": ("dark", "light", "auto"),
    "accent": ("azul", "turquesa", "verde", "dourado", "laranja", "vermelho", "rosa", "roxo"),
    "fundo": ("noite", "grafite", "preto"),
    "coverSize": ("m", "p", "g"),
    "start": ("home", "library"),
    "scale": ("1", "1.1", "1.25", "1.5"),
    "view": ("grid", "table"),
}
UI_KEYS = {"theme": "theme", "accent": "ui_accent", "fundo": "ui_fundo", "coverSize": "ui_cover_size",
           "start": "ui_start", "scale": "ui_scale", "view": "ui_view", "hidden": "ui_home_hidden"}
# Seções da página Início que a pessoa pode esconder.
HOME_SECTIONS = {
    "playing": "Jogando agora", "queue": "Próximos", "stalled": "Parados", "favorites": "Favoritos",
    "recent": "Últimos zerados", "hundred": "Vitrine do 100%", "reviews": "Últimas opiniões",
    "year": "O ano e a meta", "scores": "Suas notas", "genres": "Gêneros que você mais zera",
    "medals": "Medalhas", "activity": "Atividade",
}
BANNER_MODES = ("auto", "game", "image", "none")
AUTO_BACKUP_DAYS = 7
AUTO_BACKUP_KEEP = 5
AUTO_BACKUP_PREFIX = "backlog-copia-automatica-"
PART_SUFFIX = ".parte"      # cópia .zip ainda sendo gravada
RENAME_KINDS = {"console": "console", "genre": "gênero", "subgenre": "subgênero"}


def _flag(value) -> int:
    return 1 if str(value).strip().lower() in ("1", "true", "on", "sim", "yes") else 0


def _text(value, limit):
    text = " ".join(str(value or "").split()) if limit <= 200 else str(value or "").strip()
    return text[:limit] or None


def _date_field(value, label="Data"):
    try:
        return catalog.parse_date(value)
    except ValueError:
        raise ValueError(f"{label} inválida. Use dd/mm/aaaa (por exemplo, 07/11/2026).") from None


def _duration_field(value, what="Tempo"):
    try:
        return catalog.parse_duration(value)
    except ValueError:
        raise ValueError(f"{what} inválido. Use 12:34:56, 12:34, 12h34, 45min ou só as horas (12).") from None


def _days_since(iso_day, today=None):
    try:
        return ((today or date.today()) - date.fromisoformat(str(iso_day)[:10])).days
    except ValueError:
        return None


def image_extension(head: bytes):
    if head.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return ".webp"
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    return None


def _clean_old_files(folder, pattern, max_age=86400, folders=False):
    """Apaga arquivos antigos com esse nome (e pastas, quando `folders`). Atalhos nunca são seguidos."""
    limit = time.time() - max_age
    for old in Path(folder).glob(pattern):
        try:
            if old.lstat().st_mtime >= limit:
                continue
            if old.is_symlink() or old.is_file():
                old.unlink()
            elif folders and old.is_dir():
                shutil.rmtree(old, ignore_errors=True)
        except OSError:
            pass


class Servico:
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
            db.commit()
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
        """(jogos, rejogadas, atividade, {id: posição em Próximos})."""
        return (db.execute("SELECT * FROM games").fetchall(), store.list_replays(db),
                store.list_activity(db), store.queue_map(db))

    # ------------------------------------------------------------------
    # Listas (consoles, gêneros) e formatação de um jogo para a tela
    # ------------------------------------------------------------------
    def taxonomy(self, db=None) -> dict:
        """Listas das telas: as listas salvas + valores personalizados que já estão em uso."""
        if db is None:
            with self.db() as conn:
                return self.taxonomy(conn)
        taxonomy = store.load_taxonomy(db)
        rows = db.execute("SELECT console, genre, subgenre FROM games").fetchall()
        return store.merge_into_taxonomy(taxonomy, [r["console"] for r in rows], [r["genre"] for r in rows],
                                         [(r["genre"], r["subgenre"]) for r in rows])

    def completions(self):
        with self.db() as db:
            return [r[0] for r in db.execute(
                "SELECT completion FROM games WHERE completion IS NOT NULL AND completion != '' "
                "GROUP BY completion ORDER BY COUNT(*) DESC, completion")]

    def card(self, row, queue=None) -> dict:
        """O mínimo para mostrar um jogo (capa, nome, situação, nota...)."""
        score = row["score"]
        color = catalog.score_color(score) if score else ""
        return {
            "id": row["id"], "name": row["name"], "cover": self.cover_url(row["cover"]),
            "status": row["status"], "statusLabel": catalog.STATUSES.get(row["status"], ""),
            "console": row["console"] or "",
            "consoleColor": catalog.console_color(row["console"]) if row["console"] else "",
            "genre": row["genre"] or "", "subgenre": row["subgenre"] or "",
            "score": score or 0, "scoreLabel": catalog.score_label(score) if score else "",
            "scoreColor": color, "scoreInk": catalog.text_on(color) if score else "",
            "difficulty": row["difficulty"] or "",
            "playtime": catalog.fmt_duration(row["playtime_seconds"]),
            "finished": catalog.fmt_date(row["finished_on"]), "started": catalog.fmt_date(row["started_on"]),
            "hundred": bool(row["hundred"]),
            "estimate": catalog.fmt_estimate(row["estimate_seconds"]),
            "interest": row["interest"] or "",
            "queuePos": (queue or {}).get(row["id"], 0),
        }

    @staticmethod
    def _progress(row) -> dict:
        """Quanto do jogo já foi, quando há duração estimada e tempo jogado."""
        estimate, played = row["estimate_seconds"], row["playtime_seconds"]
        if not estimate:
            return {"progress": -1, "remaining": ""}
        if not played:
            return {"progress": -1, "remaining": catalog.fmt_estimate(estimate) + " no total"}
        if played >= estimate:
            return {"progress": 100, "remaining": "passou da estimativa"}
        return {"progress": round(played / estimate * 100),
                "remaining": "faltam " + catalog.fmt_estimate(estimate - played)}

    @staticmethod
    def _replay(row) -> dict:
        return {"id": row["id"], "startedOn": catalog.fmt_date(row["started_on"]),
                "finishedOn": catalog.fmt_date(row["finished_on"]),
                "playtime": catalog.fmt_duration(row["playtime_seconds"]),
                "playtimeEdit": catalog.fmt_hms(row["playtime_seconds"]),
                "console": row["console"] or "", "note": row["note"] or ""}

    @staticmethod
    def _history(row, replays, log) -> list:
        """Linha do tempo do jogo, da data mais antiga para a mais nova."""
        items = []
        created = catalog.local_day(row["created_at"])
        added = next((a for a in log if a["kind"] == "added"), None)
        if created:
            where = catalog.STATUSES.get(added["to_status"]) if added else None
            items.append((created, "plus", f"Adicionado à biblioteca ({where})" if where else "Adicionado à biblioteca"))
        if row["started_on"]:
            items.append((row["started_on"], "circle-play", "Começou a jogar"))
        if row["finished_on"] and row["status"] in ("played", "dropped"):
            items.append((row["finished_on"], "circle-check" if row["status"] == "played" else "circle-x",
                          "Zerou" if row["status"] == "played" else "Abandonou"))
        if row["hundred"] and row["hundred_on"]:
            items.append((row["hundred_on"], "trophy", "Fez 100%"))
        for replay in replays:
            when = replay["finished_on"] or replay["started_on"]
            if when:
                extra = catalog.fmt_duration(replay["playtime_seconds"])
                items.append((when, "repeat", "Rejogou" + (f" ({extra})" if extra else "")))
        dated = {"playing": row["started_on"], "played": row["finished_on"], "dropped": row["finished_on"]}
        for a in log:
            if a["kind"] != "status" or a["to_status"] not in catalog.STATUSES:
                continue
            if dated.get(a["to_status"]) == a["day"]:
                continue   # já aparece acima, com a data do próprio jogo
            items.append((a["day"], "history", "Passou para " + catalog.STATUSES[a["to_status"]]))
        items.sort(key=lambda item: item[0])
        return [{"date": catalog.fmt_date(day), "icon": icon, "text": text} for day, icon, text in items]

    def game(self, game_id) -> dict:
        """Tudo de um jogo para a página dele."""
        with self.db() as db:
            row = self._row(db, game_id)
            top = db.execute("SELECT position FROM top10 WHERE game_id = ?", (game_id,)).fetchone()
            top_full = db.execute("SELECT COUNT(*) FROM top10").fetchone()[0] >= 10
            queue = store.queue_map(db)
            replays = store.list_replays(db, game_id)
            log = store.list_activity(db, game_id)
        out = self.card(row, queue)
        diff = row["difficulty"]
        idle = next((days for r, days in resumos.stalled([row])), 0)
        out.update(self._progress(row))
        out.update({
            "startedOn": catalog.fmt_date(row["started_on"]), "finishedOn": catalog.fmt_date(row["finished_on"]),
            "playtimeEdit": catalog.fmt_hms(row["playtime_seconds"]),
            "estimateEdit": catalog.fmt_duration(row["estimate_seconds"]),
            "difficultyLabel": f"{diff} · {catalog.DIFFICULTIES[diff][0]}" if diff in catalog.DIFFICULTIES else "",
            "difficultyColor": catalog.difficulty_color(diff) if diff else "",
            "completion": row["completion"] or "", "dropReason": row["drop_reason"] or "",
            "review": row["review"] or "", "hundredOn": catalog.fmt_date(row["hundred_on"]),
            "topPosition": top["position"] if top else 0, "topFull": top_full,
            "queueFull": len(queue) >= store.QUEUE_MAX,
            "replays": [self._replay(r) for r in replays],
            "replayTime": catalog.fmt_duration(sum(r["playtime_seconds"] or 0 for r in replays)),
            "history": self._history(row, replays, log),
            "idle": f"parado {catalog.fmt_ago(idle)}" if idle else "",
        })
        return out

    # ------------------------------------------------------------------
    # Biblioteca
    # ------------------------------------------------------------------
    def _library(self, db, args):
        args = {k: str(v) for k, v in (args or {}).items() if v not in (None, "")}
        taxonomy = store.load_taxonomy(db)
        queue = store.queue_map(db)
        lib = library.run(db.execute("SELECT * FROM games").fetchall(), args, catalog.STATUSES,
                          genre_order=taxonomy["genres"], subgenre_order=taxonomy["types"], queue=queue)
        return lib, queue

    def library(self, args: dict) -> dict:
        with self.db() as db:
            lib, queue = self._library(db, args)
        options = {name: [{"value": o.value, "label": o.label, "count": o.count, "selected": o.selected}
                          for o in opts] for name, opts in lib.options.items()}
        return {
            "games": [self.card(g, queue) for g in lib.games],
            "filters": lib.filters, "sort": lib.sort, "desc": lib.desc,
            "counts": {s: lib.counts.get(s, 0) for s in catalog.STATUSES},
            "allCount": sum(lib.counts.values()),
            "total": lib.total, "tabTotal": lib.tab_total, "filtered": lib.filtered,
            "panelCount": lib.panel_count, "options": options,
            "chips": [{"name": c["name"], "label": c["label"], "remove": list(c["remove"])} for c in lib.chips()],
        }

    def neighbors(self, args: dict, game_id: int) -> dict:
        with self.db() as db:
            lib, _queue = self._library(db, args)
        nav = library.neighbors(lib.games, game_id)
        if not nav:
            return {"prev": 0, "next": 0, "prevName": "", "nextName": "", "position": 0, "total": 0}
        return {"prev": nav["prev"]["id"] if nav["prev"] else 0, "next": nav["next"]["id"] if nav["next"] else 0,
                "prevName": nav["prev"]["name"] if nav["prev"] else "",
                "nextName": nav["next"]["name"] if nav["next"] else "",
                "position": nav["position"], "total": nav["total"]}

    def find_games(self, name, limit=6):
        """Jogos com nome parecido. O primeiro é o de nome igual, se houver."""
        wanted = catalog.search_key(name)
        if len(wanted) < 2:
            return []
        found = []
        with self.db() as db:
            for row in db.execute("SELECT id, name, status, console, cover FROM games"):
                k = catalog.search_key(row["name"])
                if wanted == k:
                    rank = 0
                elif k.startswith(wanted) or wanted.startswith(k) and len(k) >= 4:
                    rank = 1
                elif wanted in k:
                    rank = 2
                else:
                    continue
                found.append((rank, catalog.key(row["name"]), row))
        found.sort(key=lambda item: item[:2])
        return [{"id": r["id"], "name": r["name"], "status": catalog.STATUSES.get(r["status"], ""),
                 "console": r["console"] or "", "exact": rank == 0, "cover": self.cover_url(r["cover"])}
                for rank, _k, r in found[:limit]]

    def pick_games(self, query="", scope="all", limit=60) -> list:
        """Jogos para as janelas de escolher (favoritos, próximos, conquistas...), com busca pelo nome.

        scope: "all", "queue" (fila e desejos que ainda não estão em Próximos) ou "favorites"
        (os que ainda não estão nos favoritos).
        """
        wanted = catalog.search_key(query)
        with self.db() as db:
            rows = db.execute("SELECT * FROM games").fetchall()
            queue = store.queue_map(db)
            taken = {r[0] for r in db.execute("SELECT game_id FROM top10")}
        picked = []
        for row in rows:
            if scope == "queue" and (row["status"] not in QUEUE or row["id"] in queue):
                continue
            if scope == "favorites" and row["id"] in taken:
                continue
            k = catalog.search_key(row["name"])
            if wanted and wanted not in k:
                continue
            rank = 0 if wanted and k.startswith(wanted) else 1
            if scope == "queue":
                order = (rank, catalog.INTEREST_RANK.get(row["interest"], 1), catalog.key(row["name"]))
            elif scope == "favorites":
                order = (rank, -(row["score"] or 0), catalog.key(row["name"]))
            else:
                order = (rank, catalog.key(row["name"]))
            picked.append((order, row))
        picked.sort(key=lambda item: item[0])
        return [self.card(row, queue) for _order, row in picked[:limit]]

    # ------------------------------------------------------------------
    # Validação dos campos (adicionar e editar)
    # ------------------------------------------------------------------
    def clean_fields(self, raw: dict, taxonomy: dict, current=None) -> dict:
        out = {}
        if "name" in raw:
            out["name"] = _text(raw["name"], 200)
            if not out["name"]:
                raise ValueError("Informe o nome do jogo.")
        if "status" in raw:
            if raw["status"] not in catalog.STATUSES:
                raise ValueError("Situação inválida.")
            out["status"] = raw["status"]
        if "score" in raw:
            value = raw["score"]
            if value in (None, "", 0, "0"):
                out["score"] = None
            else:
                try:
                    value = int(float(value))
                except (TypeError, ValueError):
                    raise ValueError("Nota inválida.") from None
                if not 1 <= value <= 11:
                    raise ValueError("A nota vai de 1 a 11.")
                out["score"] = value
        for fname, limit in TEXT_LIMITS.items():
            if fname in raw:
                out[fname] = _text(raw[fname], limit)
        if out.get("console"):
            out["console"] = catalog.canonical(out["console"], taxonomy["consoles"])
        if out.get("genre"):
            out["genre"] = catalog.canonical(out["genre"], taxonomy["genres"])
        genre = out["genre"] if "genre" in out else (current["genre"] if current else None)
        if out.get("subgenre"):
            if not genre:
                raise ValueError("Escolha o gênero antes do subgênero.")
            out["subgenre"] = catalog.canonical(out["subgenre"], taxonomy["types"].get(genre, []))
        elif "genre" in out and "subgenre" not in out and current is not None and current["subgenre"]:
            if not genre or not catalog.subgenre_in(genre, current["subgenre"], taxonomy["types"]):
                out["subgenre"] = None
        if "genre" in out and not out["genre"]:
            out["subgenre"] = None
        for fname in ("started_on", "finished_on", "hundred_on"):
            if fname in raw:
                out[fname] = _date_field(raw[fname], DATE_LABELS[fname])
        start = out.get("started_on", current["started_on"] if current else None)
        end = out.get("finished_on", current["finished_on"] if current else None)
        if start and end and end < start:
            raise ValueError("A data de término não pode ser antes do início.")
        if "playtime" in raw:
            out["playtime_seconds"] = _duration_field(raw["playtime"], "Tempo")
        if "estimate" in raw:
            out["estimate_seconds"] = _duration_field(raw["estimate"], "Duração estimada")
        if "interest" in raw:
            value = str(raw["interest"] or "").strip().lower()
            if value in ("normal", "none"):
                value = ""
            if value not in catalog.INTERESTS:
                raise ValueError("Vontade de jogar inválida.")
            out["interest"] = value or None
        if "difficulty" in raw:
            value = str(raw["difficulty"] or "").strip().upper()
            if value and value not in catalog.DIFFICULTIES:
                raise ValueError("Dificuldade inválida.")
            out["difficulty"] = value or None
        if "hundred" in raw:
            out["hundred"] = _flag(raw["hundred"])
        return out

    @staticmethod
    def automatic_fields(current, data: dict) -> list:
        """Mudar a situação preenche a data vazia com hoje; marcar 100% guarda a data de hoje."""
        filled = []
        today = date.today().isoformat()
        status = data.get("status")
        if status and status != current["status"]:
            field = catalog.STATUS_AUTO_DATE.get(status)
            if field and field not in data and not current[field]:
                start = data.get("started_on", current["started_on"])
                if field != "finished_on" or not start or start <= today:
                    data[field] = today
                    filled.append(field)
        if "hundred" in data:
            if data["hundred"] and not current["hundred"] and "hundred_on" not in data and not current["hundred_on"]:
                data["hundred_on"] = today
                filled.append("hundred_on")
            elif not data["hundred"] and current["hundred"]:
                data["hundred_on"] = None
        return filled

    @staticmethod
    def _new_values(changed, genre, taxonomy) -> list:
        """Console, gênero ou subgênero que ainda não existia nas listas (para avisar que foi criado)."""
        options = {"console": taxonomy["consoles"], "genre": taxonomy["genres"],
                   "subgenre": taxonomy["types"].get(genre or "", [])}
        labels = {"console": "console", "genre": "gênero", "subgenre": "subgênero"}
        created = []
        for field in ("console", "genre", "subgenre"):
            value = changed.get(field)
            if value and catalog.key(value) not in {catalog.key(o) for o in options[field]}:
                created.append({"field": field, "label": labels[field], "value": value})
        return created

    # ------------------------------------------------------------------
    # Capas e imagens do perfil
    # ------------------------------------------------------------------
    def save_cover_bytes(self, data: bytes) -> str:
        if len(data) > MAX_COVER_BYTES:
            raise ValueError("Imagem muito grande (máximo de 20 MB).")
        ext = image_extension(data[:16])
        if not ext:
            raise ValueError("Formato de imagem não suportado (use JPG, PNG, WEBP ou GIF).")
        filename = f"capa_{uuid.uuid4().hex}{ext}"
        path = self.covers_dir / filename
        try:
            path.write_bytes(data)
        except OSError:
            path.unlink(missing_ok=True)      # não deixa uma imagem cortada
            raise
        return filename

    def save_cover_file(self, path) -> str:
        path = Path(path)
        if not path.is_file():
            raise ValueError("Não encontrei essa imagem.")
        if path.stat().st_size > MAX_COVER_BYTES:
            raise ValueError("Imagem muito grande (máximo de 20 MB).")
        return self.save_cover_bytes(path.read_bytes())

    def set_cover(self, game_id, filename) -> str:
        with self.db() as db:
            row = self._row(db, game_id)
            store.update_game(db, game_id, {"cover": filename})
            db.commit()
            self._remove_cover_files(db, [row["cover"]])
        return self.cover_url(filename)

    def remove_cover(self, game_id):
        with self.db() as db:
            row = self._row(db, game_id)
            store.update_game(db, game_id, {"cover": None})
            db.commit()
            self._remove_cover_files(db, [row["cover"]])

    def discard_cover(self, filename):
        """Apaga uma imagem salva que acabou não sendo usada (cadastro cancelado)."""
        if filename:
            with self.db() as db:
                self._remove_cover_files(db, [filename])

    # ------------------------------------------------------------------
    # Adicionar, editar, remover
    # ------------------------------------------------------------------
    def add_game(self, raw: dict, cover_file="", confirm_dup=False) -> dict:
        """Cadastra um jogo. Devolve {"id"} ou {"duplicate": jogo} quando o nome já existe."""
        fields = ("name", "status", "console", "genre", "subgenre", "started_on", "finished_on", "playtime",
                  "score", "difficulty", "completion", "drop_reason", "review", "hundred", "estimate", "interest")
        raw = {f: raw.get(f, "") for f in fields}
        with self.db() as db:
            taxonomy = self.taxonomy(db)
            data = self.clean_fields(raw, taxonomy)
            if not data.get("name"):
                raise ValueError("Informe o nome do jogo.")
            same = [g for g in self.find_games(data["name"]) if g["exact"]]
            if same and not confirm_dup:
                return {"duplicate": same[0]}
            if cover_file:
                data["cover"] = cover_file
            if data.get("hundred"):
                data["hundred_on"] = data.get("finished_on") or date.today().isoformat()
            if data["status"] not in QUEUE:
                data.pop("interest", None)
            created = self._new_values(data, data.get("genre"), taxonomy)
            game_id = store.insert_game(db, data)
            store.sync_hundred_achievement(db, game_id)
            store.log_activity(db, game_id, data["name"], "added", to_status=data["status"])
            store.set_setting(db, "last_status", data["status"])
            db.commit()
        return {"id": game_id, "name": data["name"], "statusLabel": catalog.STATUSES[data["status"]],
                "status": data["status"], "console": data.get("console") or "", "created": created}

    def update_game(self, game_id, raw: dict) -> dict:
        """Salva um ou mais campos e devolve o jogo atualizado + quais datas foram preenchidas sozinhas."""
        if not raw:
            raise ValueError("Nada para atualizar.")
        with self.db() as db:
            row = self._row(db, game_id)
            taxonomy = self.taxonomy(db)
            data = self.clean_fields(raw, taxonomy, current=row)
            if not data:
                raise ValueError("Nada para atualizar.")
            filled = self.automatic_fields(row, data)
            changed = {k: data[k] for k in ("console", "genre", "subgenre") if data.get(k) and data[k] != row[k]}
            created = self._new_values(changed, data.get("genre", row["genre"]), taxonomy)
            store.update_game(db, game_id, data)
            if "hundred" in data or "hundred_on" in data:
                store.sync_hundred_achievement(db, game_id)
            name = data.get("name", row["name"])
            status = data.get("status", row["status"])
            if status != row["status"]:
                store.log_activity(db, game_id, name, "status", from_status=row["status"], to_status=status)
                if status not in QUEUE:
                    queue = store.queue_ids(db)
                    if game_id in queue:
                        store.set_queue(db, [g for g in queue if g != game_id])
            if data.get("hundred") and not row["hundred"]:
                store.log_activity(db, game_id, name, "hundred")
            db.commit()
        # A data do 100% aparece do lado do botão; o aviso fica só para as datas de início e término.
        labels = {"started_on": "início", "finished_on": "término"}
        return {"game": self.game(game_id), "auto": [labels[f] for f in filled if f in labels],
                "created": created, "statusChanged": status != row["status"]}

    def touch_game(self, game_id) -> None:
        """"Ainda estou jogando": só marca que o jogo foi mexido hoje."""
        with self.db() as db:
            self._row(db, game_id)
            db.execute("UPDATE games SET updated_at = ? WHERE id = ?", (store.now_iso(), game_id))
            db.commit()

    def quick_status(self, game_id, status) -> tuple:
        """Muda a situação com um clique. Devolve (resultado, ficha para desfazer só o que esta ação mudou)."""
        before = self._undo_state(game_id)
        result = self.update_game(game_id, {"status": status})
        after = self._undo_state(game_id)
        return result, {
            "id": game_id,
            "fields": {k: (old, after["fields"][k]) for k, old in before["fields"].items() if old != after["fields"][k]},
            "updated_at": (before["updated_at"], after["updated_at"]),
            "queue_index": before["queue"].index(game_id) if game_id in before["queue"]
                           and game_id not in after["queue"] else None,
            "activity": [a for a in after["activity"] if a not in before["activity"]]}

    def _undo_state(self, game_id) -> dict:
        with self.db() as db:
            row = self._row(db, game_id)
            return {"fields": {k: row[k] for k in store.EDITABLE_FIELDS}, "updated_at": row["updated_at"],
                    "queue": store.queue_ids(db), "activity": [a["id"] for a in store.list_activity(db, game_id)]}

    def undo_quick_status(self, undo: dict) -> dict:
        """Desfaz a mudança de situação. O que a pessoa escreveu ou trocou depois dela continua como está."""
        game_id = undo["id"]
        with self.db() as db:
            row = self._row(db, game_id)
            if "status" in undo["fields"] and row["status"] != undo["fields"]["status"][1]:
                raise ValueError("A situação desse jogo já mudou de novo depois disso.")
            store.update_game(db, game_id, {k: old for k, (old, new) in undo["fields"].items() if row[k] == new},
                              touch=False)
            if row["updated_at"] == undo["updated_at"][1]:
                db.execute("UPDATE games SET updated_at = ? WHERE id = ?", (undo["updated_at"][0], game_id))
            store.sync_hundred_achievement(db, game_id)
            for activity_id in undo["activity"]:
                db.execute("DELETE FROM activity WHERE id = ?", (activity_id,))
            queue = store.queue_ids(db)
            if undo["queue_index"] is not None and game_id not in queue and len(queue) < store.QUEUE_MAX:
                queue.insert(undo["queue_index"], game_id)
                store.set_queue(db, queue)
            db.commit()
        return self.game(game_id)

    def delete_game(self, game_id) -> dict:
        with self.db() as db:
            row = self._row(db, game_id)
            trash_id = store.trash_game(db, game_id)
            db.commit()
        return {"trashId": trash_id, "name": row["name"]}

    def undo_delete(self, trash_id) -> dict:
        with self.db() as db:
            game_id = store.restore_from_trash(db, trash_id)
            db.commit()
            if not game_id:
                raise ValueError("Esse jogo não está mais na lixeira.")
            name = self._row(db, game_id)["name"]
        return {"id": game_id, "name": name}

    def trash(self) -> list:
        with self.db() as db:
            rows = store.list_trash(db)
        out = []
        for r in rows:
            try:
                when = datetime.fromisoformat(r["deleted_at"]).astimezone()
                label = f"{when:%d/%m/%Y às %H:%M}"
            except ValueError:
                label = ""
            out.append({"id": r["id"], "name": r["name"], "cover": self.cover_url(r["cover"]), "when": label})
        return out

    # ------------------------------------------------------------------
    # Próximos (a fila curta do que jogar em seguida)
    # ------------------------------------------------------------------
    def queue(self) -> list:
        with self.db() as db:
            ids = store.queue_ids(db)
            rows = {r["id"]: r for r in db.execute("SELECT * FROM games")}
        order = {game_id: i for i, game_id in enumerate(ids, start=1)}
        return [self.card(rows[g], order) for g in ids if g in rows]

    def queue_add(self, game_id) -> str:
        with self.db() as db:
            row = self._row(db, game_id)
            ids = store.queue_ids(db)
            if game_id in ids:
                return f"“{row['name']}” já está em {ids.index(game_id) + 1}º nos próximos."
            if row["status"] not in QUEUE:
                raise ValueError("Só entram em Próximos os jogos da fila ou da lista de desejos.")
            if len(ids) >= store.QUEUE_MAX:
                raise ValueError(f"Os {store.QUEUE_MAX} lugares de Próximos estão ocupados. "
                                 "Tire um jogo de lá antes de colocar outro.")
            ids = store.set_queue(db, ids + [game_id])
            db.commit()
        return f"“{row['name']}” entrou em {len(ids)}º nos próximos."

    def queue_remove(self, game_id) -> None:
        with self.db() as db:
            store.set_queue(db, [g for g in store.queue_ids(db) if g != game_id])
            db.commit()

    def queue_move(self, game_id, step) -> None:
        with self.db() as db:
            ids = store.queue_ids(db)
            if game_id not in ids:
                return
            i = ids.index(game_id)
            j = max(0, min(len(ids) - 1, i + int(step)))
            ids.insert(j, ids.pop(i))
            store.set_queue(db, ids)
            db.commit()

    # ------------------------------------------------------------------
    # Rejogadas
    # ------------------------------------------------------------------
    def _clean_replay(self, raw: dict, taxonomy) -> dict:
        data = {
            "started_on": _date_field(raw.get("started_on", ""), "Data de início"),
            "finished_on": _date_field(raw.get("finished_on", ""), "Data de término"),
            "playtime_seconds": _duration_field(raw.get("playtime", ""), "Tempo"),
            "console": _text(raw.get("console", ""), 60),
            "note": _text(raw.get("note", ""), 2000),
        }
        if data["console"]:
            data["console"] = catalog.canonical(data["console"], taxonomy["consoles"])
        if data["started_on"] and data["finished_on"] and data["finished_on"] < data["started_on"]:
            raise ValueError("A data de término não pode ser antes do início.")
        if not any(data.values()):
            raise ValueError("Preencha pelo menos a data ou o tempo da rejogada.")
        return data

    def add_replay(self, game_id, raw: dict) -> dict:
        with self.db() as db:
            row = self._row(db, game_id)
            data = self._clean_replay(raw, self.taxonomy(db))
            store.add_replay(db, game_id, data)
            store.log_activity(db, game_id, row["name"], "replay")
            db.execute("UPDATE games SET updated_at = ? WHERE id = ?", (store.now_iso(), game_id))
            db.commit()
        return self.game(game_id)

    def update_replay(self, replay_id, raw: dict) -> dict:
        with self.db() as db:
            row = db.execute("SELECT game_id FROM replays WHERE id = ?", (replay_id,)).fetchone()
            if row is None:
                raise ValueError("Essa rejogada não existe mais.")
            store.update_replay(db, replay_id, self._clean_replay(raw, self.taxonomy(db)))
            db.commit()
        return self.game(row["game_id"])

    def delete_replay(self, replay_id) -> dict:
        with self.db() as db:
            row = db.execute("SELECT game_id FROM replays WHERE id = ?", (replay_id,)).fetchone()
            if row is None:
                raise ValueError("Essa rejogada não existe mais.")
            db.execute("DELETE FROM replays WHERE id = ?", (replay_id,))
            db.commit()
        return self.game(row["game_id"])

    # ------------------------------------------------------------------
    # Início
    # ------------------------------------------------------------------
    def profile(self, db=None, rows=None) -> dict:
        if db is None:
            with self.db() as conn:
                return self.profile(conn)
        get = lambda name, default="": store.get_setting(db, name, default) or default  # noqa: E731
        stored = get("banner_mode", "auto")
        stored = stored if stored in BANNER_MODES else "auto"
        mode = stored
        banner, blur, game_id = "", True, 0
        if mode == "image":
            banner, blur = get("profile_banner"), False
            if not self.cover_url(banner):
                mode = "auto"
        if mode == "game":
            try:
                game_id = int(get("banner_game", "0"))
            except ValueError:
                game_id = 0
            row = db.execute("SELECT cover FROM games WHERE id = ?", (game_id,)).fetchone()
            banner = row["cover"] if row and row["cover"] else ""
            if not banner:
                mode = "auto"
        if mode == "auto":
            row = db.execute("SELECT g.cover FROM top10 t JOIN games g ON g.id = t.game_id "
                             "WHERE g.cover IS NOT NULL AND g.cover != '' ORDER BY t.position LIMIT 1").fetchone()
            if row is None:
                row = db.execute("SELECT cover FROM games WHERE cover IS NOT NULL AND cover != '' "
                                 "ORDER BY status = 'playing' DESC, updated_at DESC LIMIT 1").fetchone()
            banner, blur, game_id = (row["cover"] if row else ""), True, 0
        avatar = get("profile_avatar")
        return {
            "name": get("profile_name"), "note": get("note"),
            "avatar": self.cover_url(avatar), "banner": self.cover_url(banner) if mode != "none" else "",
            "bannerBlur": blur, "bannerMode": stored,
            "bannerGame": game_id, "hasBannerImage": bool(self.cover_url(get("profile_banner"))),
        }

    def save_profile(self, name, note) -> None:
        with self.db() as db:
            store.set_setting(db, "profile_name", _text(name, 40))
            store.set_setting(db, "note", str(note or "").strip()[:5000])
            db.commit()

    def set_profile_image(self, kind, filename) -> None:
        """kind: "avatar" ou "banner". `filename` vazio tira a imagem."""
        key = {"avatar": "profile_avatar", "banner": "profile_banner"}[kind]
        with self.db() as db:
            old = store.get_setting(db, key)
            store.set_setting(db, key, filename or None)
            if kind == "banner":
                store.set_setting(db, "banner_mode", "image" if filename else "auto")
            db.commit()
            self._remove_cover_files(db, [old])

    def set_banner(self, mode, game_id=0) -> None:
        if mode not in BANNER_MODES:
            raise ValueError("Opção de faixa inválida.")
        with self.db() as db:
            if mode == "game":
                self._row(db, game_id)
                store.set_setting(db, "banner_game", int(game_id))
            store.set_setting(db, "banner_mode", mode)
            db.commit()

    def goal(self, year=None, db=None) -> int:
        year = year or date.today().year
        value = store.get_setting(db, f"goal_{year}") if db is not None else self.setting(f"goal_{year}")
        try:
            return max(0, int(value or 0))
        except ValueError:
            return 0

    def set_goal(self, count, year=None) -> int:
        try:
            count = int(str(count or "0").strip() or 0)
        except ValueError:
            raise ValueError("A meta é um número de jogos (por exemplo, 12).") from None
        if not 0 <= count <= 999:
            raise ValueError("A meta vai de 1 a 999 jogos. Deixe vazio para ficar sem meta.")
        self.set_setting(f"goal_{year or date.today().year}", count or None)
        return count

    def _score_bars(self, rows) -> list:
        counts = Counter(r["score"] for r in rows if r["score"])
        return self._with_pct([{"value": v, "label": lbl, "color": color, "ink": catalog.text_on(color),
                                "games": counts.get(v, 0)} for v, (lbl, color) in sorted(catalog.SCORES.items())])

    @staticmethod
    def _radar(played, limit=6) -> list:
        counts = Counter(r["genre"] for r in played if r["genre"]).most_common(limit)
        top = counts[0][1] if counts else 1
        return [{"label": label, "games": games, "pct": round(games / top * 100)} for label, games in counts]

    def _year_block(self, rows, replays, db, today) -> dict:
        year = str(today.year)
        summary = resumos.year_summary(rows, replays, year)
        goal = self.goal(today.year, db)
        done = len(summary["finished"])
        return {
            "year": year, "finished": done, "goal": goal,
            "goalPct": round(min(done / goal, 1) * 100) if goal else 0,
            "goalLeft": max(goal - done, 0) if goal else 0,
            "hundred": len(summary["hundred"]), "dropped": len(summary["dropped"]),
            "started": len(summary["started"]), "replays": len(summary["replays"]),
            "time": catalog.fmt_hours(summary["seconds"]),
        }

    def home(self) -> dict:
        today = date.today()
        with self.db() as db:
            rows, replays, activity, queue = self._everything(db)
            top10 = store.get_top10(db)
            journey = store.get_setting(db, "journey_start")
            profile = self.profile(db)
            year = self._year_block(rows, replays, db, today)
        by_id = {r["id"]: r for r in rows}
        by_status = defaultdict(list)
        for row in rows:
            by_status[row["status"]].append(row)
        played = by_status["played"]
        stalled = resumos.stalled(rows, today)
        stalled_ids = {r["id"] for r, _days in stalled}

        def playing_card(row):
            card = self.card(row, queue) | self._progress(row)
            since = _days_since(row["started_on"], today) if row["started_on"] else None
            card["since"] = "desde " + catalog.fmt_date(row["started_on"]) if row["started_on"] else ""
            card["sinceAgo"] = ("começou " + catalog.fmt_ago(since)) if since is not None and since >= 0 else ""
            return card

        playing = sorted((r for r in by_status["playing"] if r["id"] not in stalled_ids),
                         key=lambda r: (r["updated_at"] or "", r["id"]), reverse=True)
        next_up = [by_id[g] for g, _pos in sorted(queue.items(), key=lambda item: item[1]) if g in by_id]
        queue_seconds = sum(r["estimate_seconds"] or 0 for r in next_up)
        recent = sorted((r for r in played if r["finished_on"]), key=lambda r: (r["finished_on"], r["updated_at"] or ""),
                        reverse=True)
        hundred = sorted((r for r in rows if r["hundred"]), key=lambda r: (r["hundred_on"] or "", r["name"]), reverse=True)
        reviewed = sorted((r for r in rows if r["review"] and r["status"] in ("played", "dropped", "playing")),
                          key=lambda r: (r["finished_on"] or r["started_on"] or "", r["updated_at"] or ""), reverse=True)
        medals = resumos.medals(rows, replays, activity, journey, today)
        numbers = resumos.queue_numbers(rows, today)
        return {
            "hasData": bool(rows), "total": len(rows),
            "profile": profile,
            "counts": {s: len(by_status[s]) for s in catalog.STATUSES},
            "time": catalog.fmt_hours(resumos.total_seconds(rows, replays)),
            "hundredCount": len(hundred),
            "year": year,
            "playing": [playing_card(r) for r in playing],
            "queue": [self.card(r, queue) for r in next_up],
            "queueMax": store.QUEUE_MAX,
            "queueTime": catalog.fmt_estimate(queue_seconds),
            "queueCandidates": numbers["backlog"] + numbers["wishlist"] - len(next_up),
            "stalled": [playing_card(r) | {"idle": "parado " + catalog.fmt_ago(days)} for r, days in stalled],
            "favorites": [self.card(r, queue) | {"position": r["position"]} for r in top10],
            "recent": [self.card(r, queue) for r in recent[:8]],
            "hundred": [self.card(r, queue) for r in hundred[:8]],
            "reviews": [self.card(r, queue) | {"text": " ".join(r["review"].split())[:320]} for r in reviewed[:3]],
            "scores": self._score_bars(rows),
            "scored": sum(1 for r in rows if r["score"]),
            "radar": self._radar(played),
            "medals": medals, "medalsEarned": sum(1 for m in medals if m["tier"]),
            "heat": resumos.heatmap(rows, replays, activity, today),
            "backlog": {"count": numbers["backlog"], "wishlist": numbers["wishlist"],
                        "time": catalog.fmt_estimate(numbers["seconds"])},
        }

    # ------------------------------------------------------------------
    # O que jogar agora
    # ------------------------------------------------------------------
    def suggest_options(self) -> dict:
        """O que dá para escolher na janela: quantos jogos em cada fonte e os gêneros que existem lá."""
        with self.db() as db:
            rows = db.execute("SELECT * FROM games").fetchall()
        counts = Counter(r["status"] for r in rows if r["status"] in ("backlog", "playing", "wishlist")
                         and not (r["status"] in QUEUE and r["interest"] == "someday"))
        genres = Counter(r["genre"] for r in rows if r["genre"] and r["status"] in ("backlog", "playing", "wishlist"))
        return {"counts": {s: counts.get(s, 0) for s in ("backlog", "playing", "wishlist")},
                "genres": sorted(genres, key=catalog.key)}

    def suggest(self, filters=None, rng=None) -> dict:
        filters = filters or {}
        sources = tuple(s for s in (filters.get("sources") or ("backlog", "playing"))
                        if s in ("backlog", "playing", "wishlist")) or ("backlog", "playing")
        band = filters.get("band") if filters.get("band") in ("curto", "medio", "longo") else ""
        exclude = {int(i) for i in (filters.get("exclude") or []) if str(i).isdigit() or isinstance(i, (int, float))}
        with self.db() as db:
            rows = db.execute("SELECT * FROM games").fetchall()
            queue = store.queue_map(db)
        found = resumos.suggest(rows, queue, sources, band, filters.get("genre") or "", exclude, rng or random)
        if found is None and exclude:      # todo mundo já saiu no sorteio: começa de novo
            found = resumos.suggest(rows, queue, sources, band, filters.get("genre") or "", (), rng or random)
            if found:
                found["restarted"] = True
        if found is None:
            return {"empty": True}
        row = found["game"]
        return {"game": self.card(row, queue) | self._progress(row), "why": found["why"], "pool": found["pool"],
                "restarted": bool(found.get("restarted"))}

    # ------------------------------------------------------------------
    # Diário, resumo do ano e conquistas
    # ------------------------------------------------------------------
    def diary(self, args=None) -> dict:
        args = args or {}
        with self.db() as db:
            rows, replays, _activity, queue = self._everything(db)
        data = resumos.diary(rows, replays, args.get("year"), args.get("kind") or "")
        entries = []
        for e in data["entries"]:
            row = e["game"]
            when = date.fromisoformat(e["date"])
            month = data["months"][e["date"][:7]]
            seconds = e["replay"]["playtime_seconds"] if e["kind"] == "replay" else row["playtime_seconds"]
            entries.append(self.card(row, queue) | {
                "kind": e["kind"], "what": resumos.KIND_LABELS[e["kind"]],
                "day": f"{when.day:02d}", "weekday": catalog.WEEKDAYS_SHORT[when.weekday()],
                "month": f"{catalog.MONTHS[when.month - 1].capitalize()} de {when.year}",
                "monthSummary": resumos.month_summary(month["counts"], month["seconds"]),
                "time": catalog.fmt_duration(seconds) if e["kind"] in ("finished", "dropped", "replay") else "",
                "showScore": e["kind"] in ("finished", "dropped"),
            })
        return {
            "years": data["years"], "year": data["year"], "kind": data["kind"], "entries": entries,
            "kinds": [{"key": k, "label": label, "count": sum(data["counts"].values()) if not k else data["counts"].get(k, 0)}
                      for k, label in resumos.KIND_FILTERS.items()],
            "hasAny": bool(data["years"]),
        }

    def year_summary(self, year=None) -> dict:
        with self.db() as db:
            rows, replays, _activity, queue = self._everything(db)
            profile = self.profile(db)
            goal_of = lambda y: self.goal(int(y), db) if str(y).isdigit() else 0  # noqa: E731
            years = resumos.summary_years(rows, replays)
            chosen = str(year) if year and str(year) in years else (years[0] if years else str(date.today().year))
            goal = goal_of(chosen)
        s = resumos.year_summary(rows, replays, chosen)
        top = max(s["months"]) or 1

        def small(row, extra=""):
            return (self.card(row, queue) | {"extra": extra}) if row is not None else None

        def ranked(pairs):
            peak = pairs[0][1] if pairs else 1
            return [{"label": label, "games": games, "pct": round(games / peak * 100)} for label, games in pairs]

        done = len(s["finished"])
        return {
            "years": years, "year": chosen, "name": profile["name"],
            "finished": done, "hundred": len(s["hundred"]), "dropped": len(s["dropped"]),
            "started": len(s["started"]), "replays": len(s["replays"]),
            "time": catalog.fmt_hours(s["seconds"]), "hasTime": bool(s["seconds"]),
            "avg": catalog.fmt_number(s["avg"]) if s["avg"] else "",
            "avgLabel": catalog.score_label(round(s["avg"])) if s["avg"] else "",
            "goal": goal, "goalMet": bool(goal) and done >= goal,
            "months": [{"label": catalog.MONTHS_SHORT[i], "games": n, "pct": round(n / top * 100)}
                       for i, n in enumerate(s["months"])],
            "busiest": catalog.MONTHS[s["busiest"]] if s["busiest"] is not None and done else "",
            "busiestGames": s["months"][s["busiest"]] if s["busiest"] is not None else 0,
            "genres": ranked(s["genres"]), "consoles": ranked(s["consoles"]),
            "best": [small(r) for r in s["best"]],
            "covers": [small(r) for r in reversed(s["finished"])][:18],
            "longest": small(s["longest"], catalog.fmt_duration(s["longest"]["playtime_seconds"]) if s["longest"] else ""),
            "shortest": small(s["shortest"], catalog.fmt_duration(s["shortest"]["playtime_seconds"]) if s["shortest"] else ""),
            "first": small(s["first"], catalog.fmt_date(s["first"]["finished_on"]) if s["first"] else ""),
            "last": small(s["last"], catalog.fmt_date(s["last"]["finished_on"]) if s["last"] else ""),
            "empty": not (done or s["dropped"] or s["started"] or s["hundred"] or s["replays"]),
        }

    def achievements(self) -> list:
        with self.db() as db:
            found = store.list_achievements(db)
        return [{"id": a["id"], "title": a["title"], "date": catalog.fmt_date(a["achieved_on"]),
                 "game": a["game_name"] or "", "gameId": a["game_id"] or 0, "kind": a["kind"],
                 "cover": self.cover_url(a["game_cover"])} for a in found]

    def add_achievement(self, title, achieved_on, game_id=0):
        title = _text(title, 200)
        if not title:
            raise ValueError("Escreva a conquista.")
        when = _date_field(achieved_on)
        with self.db() as db:
            if game_id and not db.execute("SELECT 1 FROM games WHERE id = ?", (game_id,)).fetchone():
                game_id = None
            store.add_achievement(db, title, when, game_id or None)
            db.commit()

    def delete_achievement(self, achievement_id):
        with self.db() as db:
            row = db.execute("SELECT kind, game_id FROM achievements WHERE id = ?", (achievement_id,)).fetchone()
            if row and row["kind"] == "hundred" and row["game_id"]:
                store.update_game(db, row["game_id"], {"hundred": 0, "hundred_on": None})
            db.execute("DELETE FROM achievements WHERE id = ?", (achievement_id,))
            db.commit()

    # ------------------------------------------------------------------
    # Estatísticas
    # ------------------------------------------------------------------
    @staticmethod
    def _groups(rows, key_fn):
        groups = {}
        for row in rows:
            label = key_fn(row)
            if not label:
                continue
            entry = groups.setdefault(catalog.key(label), {"label": label, "games": 0, "seconds": 0, "scores": []})
            entry["games"] += 1
            entry["seconds"] += row["playtime_seconds"] or 0
            if row["score"]:
                entry["scores"].append(row["score"])
        result = list(groups.values())
        for entry in result:
            entry["avg"] = sum(entry["scores"]) / len(entry["scores"]) if entry["scores"] else None
        return result

    @staticmethod
    def _with_pct(entries, field="games"):
        top = max((e[field] for e in entries), default=0) or 1
        for entry in entries:
            entry["pct"] = round(entry[field] / top * 100, 1)
        return entries

    @staticmethod
    def _by_volume(entries):
        return sorted(entries, key=lambda e: (-e["games"], -e["seconds"], catalog.key(e["label"])))

    @staticmethod
    def _favorites(entries, limit):
        ranked = [e for e in entries if len(e["scores"]) >= 2]
        return sorted(ranked, key=lambda e: (-e["avg"], -e["games"], catalog.key(e["label"])))[:limit]

    @staticmethod
    def _bar(entries):
        """Linhas de gráfico de barras prontas para a tela."""
        return [{"label": e["label"], "games": e["games"], "pct": e["pct"],
                 "time": catalog.fmt_duration(e["seconds"]),
                 "avg": catalog.fmt_number(e["avg"]) if e.get("avg") else ""} for e in entries]

    def retrospective(self, year=None) -> dict:
        """Retrospectiva de um ano: o que você zerou, jogou, nota, meses, memórias e comparação com o ano anterior."""
        today = date.today()
        year = str(year or today.year)
        prev = str(int(year) - 1)
        with self.db() as db:
            rows, replays, _activity, _queue = self._everything(db)
        played = [r for r in rows if r["status"] == "played"]
        done = [r for r in played if (r["finished_on"] or "")[:4] == year]
        done_prev = sum(1 for r in played if (r["finished_on"] or "")[:4] == prev)
        summary = resumos.year_summary(rows, replays, year)      # a mesma conta do Início e do Resumo do ano
        started = [r for r in rows if (r["started_on"] or "")[:4] == year]
        year_replays = [r for r in replays if ((r["finished_on"] or r["started_on"] or ""))[:4] == year]
        hundred = [r for r in rows if r["hundred"] and (r["hundred_on"] or "")[:4] == year]

        def seconds(items):
            return sum((r["playtime_seconds"] or 0) for r in items)

        scored = [r["score"] for r in done if r["score"]]
        avg = sum(scored) / len(scored) if scored else None
        months = [0] * 12
        month_seconds = [0] * 12
        for r in done:
            m = int(r["finished_on"][5:7]) - 1
            months[m] += 1
            month_seconds[m] += r["playtime_seconds"] or 0
        for rep in year_replays:
            day = rep["finished_on"] or rep["started_on"] or ""
            if len(day) >= 7:
                month_seconds[int(day[5:7]) - 1] += rep["playtime_seconds"] or 0
        for r in summary["dropped"]:
            month_seconds[int(r["finished_on"][5:7]) - 1] += r["playtime_seconds"] or 0
        busiest = [i for i in range(12) if months[i] == max(months)] if any(months) else []     # pode haver empate
        weekdays = Counter(date.fromisoformat(r["finished_on"]).weekday() for r in done if len(r["finished_on"] or "") == 10)
        consoles = Counter(r["console"] for r in done if r["console"]).most_common(1)
        genres = Counter(r["genre"] for r in done if r["genre"]).most_common(1)
        scored_sorted = sorted([r for r in done if r["score"]], key=lambda r: (r["score"], r["playtime_seconds"] or 0), reverse=True)
        longest = max(done, key=lambda r: r["playtime_seconds"] or 0, default=None)
        first = min(done, key=lambda r: r["finished_on"], default=None)
        last = max(done, key=lambda r: r["finished_on"], default=None)
        reviews = sorted([r for r in done if (r["review"] or "").strip()], key=lambda r: len(r["review"]), reverse=True)
        weekday_names = ["numa segunda-feira", "numa terça-feira", "numa quarta-feira", "numa quinta-feira",
                         "numa sexta-feira", "num sábado", "num domingo"]

        def pick(r, extra=""):
            if r is None:
                return None
            return self.card(r) | {"time": catalog.fmt_duration(r["playtime_seconds"]) if r["playtime_seconds"] else "",
                                    "date": catalog.fmt_date(r["finished_on"]) if r["finished_on"] else "", "extra": extra}

        best = scored_sorted[0] if scored_sorted else None
        return {
            "year": year,
            "prevYear": prev,
            "hasData": bool(done or started or year_replays or summary["dropped"] or hundred),
            "firstYear": bool(done) and not any(y < year for y in resumos.summary_years(rows, replays)),
            "finished": len(done),
            "finishedPrev": done_prev,
            "finishedDelta": len(done) - done_prev,
            "started": len(started),
            "timeYear": catalog.fmt_hours(summary["seconds"]),
            "timeGames": catalog.fmt_duration(seconds(done)) or "0h",
            "replays": len(year_replays),
            "avg": catalog.fmt_number(avg) if avg else "",
            "avgLabel": catalog.score_label(round(avg)) if avg else "",
            "scored": len(scored),
            "hundred": len(hundred),
            "months": [{"label": catalog.MONTHS_SHORT[i], "games": months[i], "time": catalog.fmt_duration(month_seconds[i]) or "",
                        "pct": round(months[i] / max(months) * 100) if max(months) else 0,
                        "top": i in busiest} for i in range(12)],
            "busiestMonth": catalog.join_words([catalog.MONTHS[i] for i in busiest]),
            "busiestMonthCount": len(busiest),
            "busiestMonthGames": months[busiest[0]] if busiest else 0,
            "weekday": weekday_names[weekdays.most_common(1)[0][0]] if weekdays else "",
            "weekdayGames": weekdays.most_common(1)[0][1] if weekdays else 0,
            "favConsole": consoles[0][0] if consoles else "",
            "favGenre": genres[0][0] if genres else "",
            "best": pick(best, catalog.score_label(best["score"]) if best else ""),
            "top": [pick(r) for r in scored_sorted[:5]],
            "longest": pick(longest),
            "first": pick(first),
            "last": pick(last),
            "memories": [{"id": r["id"], "name": r["name"], "score": r["score"] or 0,
                          "text": " ".join(r["review"].split())[:320]} for r in reviews[:4]],
            "gamesWithReview": len(reviews),
        }

    def stats(self) -> dict:
        today = date.today()
        with self.db() as db:
            rows, replays, activity, queue = self._everything(db)
            journey_start = store.get_setting(db, "journey_start")
        by_status = defaultdict(list)
        for row in rows:
            by_status[row["status"]].append(row)
        played = by_status["played"]

        def seconds(items):
            return sum(r["playtime_seconds"] or 0 for r in items)

        scored = [r["score"] for r in rows if r["score"]]
        avg = sum(scored) / len(scored) if scored else None
        timed = [r for r in played if r["playtime_seconds"]]
        diff_counts = Counter(r["difficulty"] for r in rows if r["difficulty"])
        finished = [r for r in played if r["finished_on"]]
        last_finished = max(finished, key=lambda r: r["finished_on"], default=None)
        journey_real = journey_start
        if not journey_start:
            journey_start = min((catalog.local_day(r["created_at"]) or "9999" for r in rows), default=None)
        journey_days = _days_since(journey_start, today) if journey_start else None

        genres = self._groups(played, lambda r: r["genre"])
        subs = self._groups(played, lambda r: f"{r['subgenre']} ({r['genre']})" if r["genre"] and r["subgenre"] else None)
        subs_by_genre = []
        for genre_entry in self._by_volume(genres):
            members = [r for r in played if catalog.key(r["genre"]) == catalog.key(genre_entry["label"])]
            sub = self._with_pct(self._by_volume(self._groups(members, lambda r: r["subgenre"] or "Sem subgênero")))
            subs_by_genre.append({"genre": genre_entry["label"], "games": genre_entry["games"], "types": self._bar(sub)})

        hundred = [r for r in rows if r["hundred"]]
        year = str(today.year)
        longest = max(timed, key=lambda r: r["playtime_seconds"], default=None)
        shortest = min(timed, key=lambda r: r["playtime_seconds"], default=None)
        replay_seconds = seconds(replays)
        numbers = resumos.queue_numbers(rows, today)
        balance = resumos.queue_balance(rows, activity, today)
        peak_band = max(numbers["bands"].values(), default=0) or 1
        peak_console = numbers["consoles"][0][1] if numbers["consoles"] else 1

        def fav(entries):
            return [{"label": e["label"], "games": e["games"], "avg": catalog.fmt_number(e["avg"])} for e in entries]

        def highlight(row, extra):
            return {"id": row["id"], "name": row["name"], "extra": extra} if row is not None else None

        return {
            "hasData": bool(rows),
            "counts": {s: len(by_status[s]) for s in catalog.STATUSES},
            "total": len(rows),
            "avg": catalog.fmt_number(avg) if avg else "",
            "avgLabel": catalog.score_label(round(avg)) if avg else "",
            "scored": len(scored),
            "timeAll": catalog.fmt_duration(seconds(rows) + replay_seconds) or "0h",
            "timeSheet": catalog.fmt_duration(seconds(played) + seconds(by_status["playing"])) or "0h",
            "timeDropped": catalog.fmt_duration(seconds(by_status["dropped"])) or "0h",
            "timeReplays": catalog.fmt_duration(replay_seconds), "replays": len(replays),
            "longest": highlight(longest, catalog.fmt_duration(longest["playtime_seconds"]) if longest else ""),
            "shortest": highlight(shortest, catalog.fmt_duration(shortest["playtime_seconds"]) if shortest else ""),
            "lastFinished": highlight(last_finished, catalog.fmt_date(last_finished["finished_on"]) if last_finished else ""),
            "scores": self._score_bars(rows),
            "difficulties": self._with_pct(
                [{"value": code, "label": lbl, "color": color, "ink": catalog.text_on(color),
                  "games": diff_counts.get(code, 0)} for code, (lbl, color) in catalog.DIFFICULTIES.items()]),
            "systems": self._bar(self._with_pct(self._by_volume(self._groups(played, lambda r: r["console"])))),
            "genres": self._bar(self._with_pct(self._by_volume(genres))),
            "years": self._bar(self._with_pct(sorted(self._groups(played, lambda r: (r["finished_on"] or "")[:4]),
                                                     key=lambda e: e["label"], reverse=True))),
            "subsByGenre": subs_by_genre,
            "favGenres": fav(self._favorites(genres, 5)),
            "favSubs": fav(self._favorites(subs, 10)),
            "radar": self._radar(played),
            "hundredCount": len(hundred),
            "hundredYear": sum(1 for r in hundred if (r["hundred_on"] or "")[:4] == year),
            "year": year,
            "finishedYear": sum(1 for r in played if (r["finished_on"] or "")[:4] == year),
            "journeyStart": catalog.fmt_date(journey_start), "journeySet": bool(journey_real),
            "journeyDays": journey_days if journey_days is not None and journey_days >= 0 else -1,
            "medals": resumos.medals(rows, replays, activity, journey_real, today),
            "queue": {
                "backlog": numbers["backlog"], "wishlist": numbers["wishlist"], "someday": numbers["someday"],
                "high": numbers["high"], "time": catalog.fmt_estimate(numbers["seconds"]),
                "estimated": numbers["estimated"], "missing": numbers["backlog"] - numbers["estimated"],
                "bands": [{"key": k, "label": library.ESTIMATE_FILTERS[k][0], "games": numbers["bands"][k],
                           "pct": round(numbers["bands"][k] / peak_band * 100)} for k in library.ESTIMATE_FILTERS],
                "consoles": [{"label": label, "games": games, "pct": round(games / peak_console * 100)}
                             for label, games in numbers["consoles"]],
                "pace": numbers["pace"], "paceMonths": numbers["paceMonths"],
                "oldest": [self.card(r, queue) | {
                    "waiting": catalog.fmt_ago(_days_since(catalog.local_day(r["created_at"]), today))}
                    for r in numbers["oldest"]],
                "next": len(queue), "queueMax": store.QUEUE_MAX,
                "balance": balance["months"], "balanceIn": balance["in"], "balanceOut": balance["out"],
                "balancePeak": balance["peak"],
            },
        }

    # ------------------------------------------------------------------
    # Favoritos (10 jogos)
    # ------------------------------------------------------------------
    def favorites(self) -> dict:
        with self.db() as db:
            current = {r["position"]: r for r in store.get_top10(db)}
            taken = {r["id"] for r in current.values()}
            suggestions = [r for r in db.execute(
                "SELECT * FROM games WHERE score IS NOT NULL ORDER BY score DESC, hundred DESC, finished_on DESC, "
                "name COLLATE NOCASE").fetchall() if r["id"] not in taken][:8]
            total = db.execute("SELECT COUNT(*) FROM games").fetchone()[0]
        return {
            "slots": [self.card(current[p]) | {"position": p} if p in current else {"position": p, "id": 0}
                      for p in range(1, 11)],
            "suggestions": [self.card(r) for r in suggestions],
            "count": len(current), "total": total,
        }

    def save_favorites(self, ids: list):
        """ids: lista de 10 posições com o id do jogo ou 0."""
        chosen, seen = {}, set()
        with self.db() as db:
            for position, game_id in enumerate(ids[:10], start=1):
                game_id = int(game_id or 0)
                if not game_id:
                    continue
                if game_id in seen:
                    raise ValueError("Um jogo não pode aparecer duas vezes nos favoritos.")
                if db.execute("SELECT 1 FROM games WHERE id = ?", (game_id,)).fetchone():
                    seen.add(game_id)
                    chosen[position] = game_id
            store.set_top10(db, chosen)
            db.commit()

    def add_favorite(self, game_id) -> str:
        with self.db() as db:
            row = self._row(db, game_id)
            if db.execute("SELECT 1 FROM top10 WHERE game_id = ?", (game_id,)).fetchone():
                return f"“{row['name']}” já está nos favoritos."
            used = {r[0] for r in db.execute("SELECT position FROM top10")}
            free = next((p for p in range(1, 11) if p not in used), None)
            if free is None:
                raise ValueError("Os 10 favoritos já estão completos. Tire um jogo antes de colocar outro.")
            db.execute("INSERT INTO top10 (position, game_id) VALUES (?, ?)", (free, game_id))
            db.commit()
        return f"“{row['name']}” entrou nos favoritos em {free}º."

    def remove_favorite(self, game_id) -> None:
        with self.db() as db:
            db.execute("DELETE FROM top10 WHERE game_id = ?", (game_id,))
            db.commit()

    # ------------------------------------------------------------------
    # Personalização
    # ------------------------------------------------------------------
    def ui(self, db=None) -> dict:
        if db is None:
            with self.db() as conn:
                return self.ui(conn)
        out = {}
        for name, options in UI_OPTIONS.items():
            value = store.get_setting(db, UI_KEYS[name])
            out[name] = value if value in options else options[0]
        hidden = store.get_setting(db, UI_KEYS["hidden"], "") or ""
        out["hidden"] = [s for s in hidden.split(",") if s in HOME_SECTIONS]
        return out

    def set_ui(self, name, value) -> dict:
        if name == "hidden":
            items = value if isinstance(value, (list, tuple)) else str(value or "").split(",")
            value = ",".join(s for s in HOME_SECTIONS if s in items)
        elif name not in UI_OPTIONS or str(value) not in UI_OPTIONS[name]:
            raise ValueError("Opção inválida.")
        self.set_setting(UI_KEYS[name], value)
        return self.ui()

    def software_render(self) -> bool:
        return (self.data_dir / "desenho-por-software").exists()

    def set_software_render(self, on) -> None:
        flag = self.data_dir / "desenho-por-software"
        if on:
            flag.write_text("1", encoding="utf-8")
        else:
            flag.unlink(missing_ok=True)

    # ------------------------------------------------------------------
    # Ajustes
    # ------------------------------------------------------------------
    def settings_info(self) -> dict:
        with self.db() as db:
            taxonomy = store.load_taxonomy(db)
            no_cover = db.execute("SELECT COUNT(*) FROM games WHERE cover IS NULL OR cover = ''").fetchone()[0]
            total = db.execute("SELECT COUNT(*) FROM games").fetchone()[0]
            journey = store.get_setting(db, "journey_start", "")
            last_zip = store.get_setting(db, "last_zip_backup", "")
            auto_dir = store.get_setting(db, "auto_backup_dir", "")
            auto_on = store.get_setting(db, "auto_backup_on") == "1"
            auto_last = store.get_setting(db, "auto_backup_last", "")
            goal = self.goal(db=db)
        backups = sorted((p for p in self.backups_dir.iterdir() if p.is_file()),
                         key=lambda p: p.stat().st_mtime, reverse=True)
        zip_days = _days_since(last_zip) if last_zip else None
        auto_days = _days_since(auto_last) if auto_last else None
        return {
            "consoles": "\n".join(taxonomy["consoles"]),
            "genres": "\n".join(taxonomy["genres"]),
            "types": [{"genre": g, "values": "\n".join(taxonomy["types"].get(g, []))} for g in taxonomy["genres"]],
            "noCover": no_cover, "total": total, "journeyStart": catalog.fmt_date(journey),
            "dataDir": str(self.data_dir), "backupsDir": str(self.backups_dir),
            "lastBackups": [{"name": p.name, "when": f"{datetime.fromtimestamp(p.stat().st_mtime):%d/%m/%Y %H:%M}"}
                            for p in backups[:4]],
            "totalBackups": len(backups),
            "lastZip": ("Última cópia .zip feita " + catalog.fmt_ago(zip_days) + ".") if zip_days is not None
                       else "Você ainda não fez nenhuma cópia .zip por aqui.",
            "zipOld": total > 0 and (zip_days is None or zip_days > 30),
            "autoDir": auto_dir, "autoOn": auto_on,
            "autoDirOk": bool(auto_dir) and Path(auto_dir).is_dir(),
            "autoLast": ("Última cópia automática " + catalog.fmt_ago(auto_days) + ".") if auto_days is not None else "",
            "autoEvery": AUTO_BACKUP_DAYS, "autoKeep": AUTO_BACKUP_KEEP,
            "canIntegrate": desktop.can_integrate(), "menuInstalled": desktop.menu_entry_installed(),
            "version": VERSION, "trashDays": store.TRASH_DAYS,
            "goal": goal, "year": date.today().year,
            "softwareRender": self.software_render(),
            "homeSections": [{"key": k, "label": v} for k, v in HOME_SECTIONS.items()],
        }

    def set_journey(self, text):
        self.set_setting("journey_start", _date_field(text))

    @staticmethod
    def _lines(text):
        return catalog.merge_unique([], (line.strip() for line in str(text or "").splitlines()))

    def save_lists(self, consoles: str, genres: str, types: list):
        """types: [{"genre": ..., "values": "linha\\nlinha"}]."""
        genre_list = self._lines(genres)
        mapped = {}
        for item in types or []:
            canonical = catalog.canonical(item.get("genre", ""), genre_list)
            if canonical in genre_list:
                mapped[canonical] = self._lines(item.get("values", ""))
        with self.db() as db:
            store.save_taxonomy(db, {"consoles": self._lines(consoles), "genres": genre_list,
                                     "types": {g: mapped.get(g, []) for g in genre_list}})
            db.commit()

    def reset_genres(self):
        with self.db() as db:
            taxonomy = store.load_taxonomy(db)
            store.save_taxonomy(db, catalog.default_taxonomy(taxonomy["consoles"]))
            db.commit()

    def value_counts(self, kind) -> list:
        """Valores em uso num campo (console, genre ou subgenre), com quantos jogos usam cada um."""
        if kind not in RENAME_KINDS:
            raise ValueError("Campo inválido.")
        with self.db() as db:
            rows = db.execute("SELECT console, genre, subgenre FROM games").fetchall()
        counts = Counter()
        for r in rows:
            if kind == "subgenre":
                if r["subgenre"]:
                    counts[(r["subgenre"], r["genre"] or "")] += 1
            elif r[kind]:
                counts[(r[kind], "")] += 1
        return [{"value": value, "genre": genre, "count": count,
                 "label": f"{value} ({genre})" if genre else value}
                for (value, genre), count in sorted(counts.items(), key=lambda item: (catalog.key(item[0][0]),
                                                                                      catalog.key(item[0][1])))]

    def rename_value(self, kind, old, new, genre="") -> dict:
        """Troca um console, gênero ou subgênero em todos os jogos e nas listas de sugestões.

        Se o nome novo já existe, os dois se juntam. Antes, guarda uma cópia do banco. Devolve
        {"changed": quantos jogos mudaram, "undo": ficha para undo_rename}.
        """
        if kind not in RENAME_KINDS:
            raise ValueError("Campo inválido.")
        old, new = _text(old, 60), _text(new, 60)
        if not old:
            raise ValueError("Escolha o que renomear.")
        if not new:
            raise ValueError("Escreva o nome novo.")
        wanted, scope = catalog.key(old), catalog.key(genre)
        store.backup_to(self.db_path, self.backups_dir / f"backlog-antes-de-renomear-{datetime.now():%Y-%m-%d_%H%M%S}.db")
        store.prune_safety_copies(self.backups_dir)
        games = {}
        with self.db() as db:
            lists_before = store.get_setting(db, "taxonomy")
            for r in db.execute("SELECT id, console, genre, subgenre FROM games").fetchall():
                if catalog.key(r[kind]) != wanted or (kind == "subgenre" and scope and catalog.key(r["genre"]) != scope):
                    continue
                if r[kind] != new:
                    db.execute(f"UPDATE games SET {kind} = ? WHERE id = ?", (new, r["id"]))  # kind vem de RENAME_KINDS
                    games[r["id"]] = r[kind]
            taxonomy = store.load_taxonomy(db)
            swap = lambda values: catalog.merge_unique([], [new if catalog.key(v) == wanted else v for v in values])  # noqa: E731
            if kind == "console":
                taxonomy["consoles"] = swap(taxonomy["consoles"])
            elif kind == "genre":
                taxonomy["genres"] = swap(taxonomy["genres"])
                types = {}
                for g, values in taxonomy["types"].items():
                    target = new if catalog.key(g) == wanted else g
                    types[target] = catalog.merge_unique(types.get(target, []), values)
                taxonomy["types"] = types
            else:
                taxonomy["types"] = {g: (swap(values) if not scope or catalog.key(g) == scope else values)
                                     for g, values in taxonomy["types"].items()}
            store.save_taxonomy(db, taxonomy)
            lists_after = store.get_setting(db, "taxonomy")
            db.commit()
        return {"changed": len(games), "undo": {"kind": kind, "old": old, "new": new, "games": games,
                                                "lists": (lists_before, lists_after)}}

    def undo_rename(self, undo) -> int:
        """Desfaz rename_value. Um jogo editado depois disso fica como a pessoa deixou."""
        kind, back = undo["kind"], 0
        with self.db() as db:
            for game_id, value in undo["games"].items():
                back += db.execute(f"UPDATE games SET {kind} = ? WHERE id = ? AND {kind} = ?",   # kind vem de RENAME_KINDS
                                   (value, game_id, undo["new"])).rowcount
            before, after = undo["lists"]
            if store.get_setting(db, "taxonomy") == after:
                store.set_setting(db, "taxonomy", before)
            # se as listas foram mexidas depois, ficam: o nome antigo reaparece nelas por estar em uso
            db.commit()
        return back

    def bulk_covers(self, paths, replace=False) -> list:
        """Aplica capas pelo nome do arquivo. Se não existe jogo com esse nome, cadastra um novo na fila.

        Se o disco falhar no meio, para ali e o resumo diz o que já entrou e o que faltou.
        """
        by_key = defaultdict(list)
        matched, skipped, created, invalid, too_big = [], [], [], [], []
        stopped = None
        done = set()         # imagens já resolvidas (aplicadas, ignoradas ou recusadas)
        new_paths, repeated = [], []
        paths = [Path(raw) for raw in paths]

        def save(path):
            """Guarda a imagem e devolve o nome dela, ou None se não serve (e anota por quê)."""
            if path.is_file() and path.stat().st_size > MAX_COVER_BYTES:
                too_big.append(path.name)
                return None
            try:
                return self.save_cover_file(path)
            except ValueError:
                invalid.append(path.name)
                return None

        try:
            with self.db() as db:
                for row in db.execute("SELECT id, name, cover FROM games"):
                    by_key[catalog.name_key(row["name"])].append(row)
                for path in paths:
                    targets = by_key.get(catalog.name_key(path.stem), [])
                    if not targets:
                        new_paths.append(path)
                        continue
                    targets = [t for t in targets if replace or not t["cover"]]
                    if not targets:
                        skipped.append(path.name)
                    else:
                        filename = save(path)
                        if filename:
                            try:
                                for target in targets:
                                    store.update_game(db, target["id"], {"cover": filename}, touch=False)
                                db.commit()
                            except sqlite3.Error:
                                db.rollback()
                                self._remove_cover_files(db, [filename])
                                raise
                            matched.extend(t["name"] for t in targets)
                            self._remove_cover_files(db, [t["cover"] for t in targets])
                    done.add(path)
            # Jogos novos: o nome do arquivo vira o nome do jogo e ele entra em "Na fila".
            for path in new_paths:
                name = " ".join(path.stem.split())
                key = catalog.name_key(name)
                if not key:
                    invalid.append(path.name)
                elif any(catalog.name_key(c) == key for c in created):
                    repeated.append(path.name)
                else:
                    filename = save(path)
                    if filename:
                        try:
                            self.add_game({"name": name, "status": "backlog"}, cover_file=filename, confirm_dup=True)
                        except BaseException as exc:
                            self.discard_cover(filename)
                            if not isinstance(exc, ValueError):
                                raise
                            invalid.append(path.name)
                        else:
                            created.append(name)
                done.add(path)
        except (OSError, sqlite3.Error) as exc:
            log.exception("As capas em lote pararam no meio")
            stopped = erros.explicar(exc) or "algo deu errado ao gravar"
        out = []
        if matched:
            out.append(("ok", f"{len(matched)} capa(s) aplicada(s): {', '.join(matched)}."))
        if created:
            out.append(("ok", f"{len(created)} jogo(s) novo(s) na fila, com a capa: {', '.join(created)}."))
        if skipped:
            out.append(("info", f"{len(skipped)} imagem(ns) ignorada(s) porque o jogo já tinha capa "
                                "(marque “substituir” para trocar)."))
        if repeated:
            out.append(("info", f"{len(repeated)} imagem(ns) repetida(s) no mesmo lote foram ignoradas: "
                                + ", ".join(repeated) + "."))
        if too_big:
            out.append(("error", "Passam do limite de 20 MB: " + ", ".join(too_big) + "."))
        if invalid:
            out.append(("error", "Não são imagens válidas: " + ", ".join(invalid) + "."))
        if stopped:
            left = [p.name for p in paths if p not in done]
            out.append(("error", f"Parei no meio: {stopped}. Faltaram {len(left)} imagem(ns): {', '.join(left)}."))
        if not out:
            out.append(("error", "Escolha uma ou mais imagens."))
        return [{"kind": k, "text": t} for k, t in out]

    # Planilha ----------------------------------------------------------
    def import_preview(self, path, overwrite=False) -> dict:
        path = Path(path)
        data = path.read_bytes() if path.is_file() and path.stat().st_size <= MAX_SHEET_BYTES else b""
        if not data.startswith(b"PK"):
            raise ValueError("Esse arquivo não parece uma planilha .xlsx.")
        try:
            parsed = spreadsheet.read_workbook(data)
        except Exception:  # arquivo corrompido ou formato que o openpyxl não entende
            raise ValueError("Não consegui ler essa planilha. Salve como .xlsx e tente de novo.") from None
        token = secrets.token_hex(16)
        (self.import_dir / f"{token}.xlsx").write_bytes(data)
        with self.db() as db:
            report = spreadsheet.run_import(db, parsed, overwrite=overwrite, dry_run=True)
        kinds = {"zerados": "zerados e em andamento", "dropped": "abandonados", "status": "com coluna de situação"}
        extras = []
        if report["taxonomy"]:
            extras.append(f"Listas: {', '.join(report['taxonomy'])} novos nas sugestões")
        if report["top10"]:
            extras.append(f"Favoritos: {', '.join(report['top10'])}")
        if report["achievements"]:
            extras.append(f"Conquistas: {', '.join(report['achievements'])}")
        if report["replays"]:
            extras.append(catalog.plural(report["replays"], "rejogada nova", "rejogadas novas"))
        if report["queue"]:
            extras.append("Próximos: " + ", ".join(report["queue"]))
        if report["settings"]:
            extras.append(f"Também: {', '.join(report['settings'])}")
        return {
            "token": token, "file": path.name, "overwrite": overwrite,
            "new": report["new"], "updated": [f"{n} ({', '.join(f)})" for n, f in report["updated"]],
            "unchanged": len(report["unchanged"]),
            "sheets": [f"Aba “{n}”: {c} jogo(s) ({kinds.get(k, k)})" for n, k, c in report["sheets"]],
            "extras": extras, "warnings": report["warnings"],
            "hasChanges": bool(report["new"] or report["updated"] or report["top10"] or report["achievements"]
                               or report["settings"] or report["taxonomy"] or report["replays"] or report["queue"]),
        }

    def import_confirm(self, token, overwrite=False) -> str:
        path = self.import_dir / f"{token}.xlsx"
        if not TOKEN_RE.match(token or "") or not path.exists():
            raise ValueError("A prévia expirou. Escolha a planilha de novo.")
        store.backup_to(self.db_path, self.backups_dir /
                        f"backlog-antes-da-importacao-{datetime.now():%Y-%m-%d_%H%M%S}.db")
        with self.db() as db:
            report = spreadsheet.run_import(db, spreadsheet.read_workbook(path), overwrite=overwrite)
        path.unlink(missing_ok=True)
        store.prune_safety_copies(self.backups_dir)
        return (f"Importação concluída: {len(report['new'])} novo(s), {len(report['updated'])} atualizado(s), "
                f"{len(report['unchanged'])} sem mudanças. Uma cópia do banco foi guardada antes.")

    def export_sheet(self, dest) -> str:
        with self.db() as db:
            data = spreadsheet.export_workbook(db)
        Path(dest).write_bytes(data)
        return str(dest)

    def export_name(self):
        return f"backlog-{date.today().isoformat()}.xlsx"

    # Cópia de segurança -------------------------------------------------
    def backup_name(self):
        return f"backlog-copia-{datetime.now():%Y-%m-%d_%H%M%S}.zip"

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
            self.set_setting("last_zip_backup", datetime.now().isoformat(timespec="seconds"))
        return {"path": str(dest), "games": info.get("games", 0), "covers": info.get("covers", 0),
                "missing": info.get("missing", 0)}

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

    def restore(self, source) -> dict:
        """Troca a biblioteca pela da cópia. Antes, guarda a atual inteira (com capas) para desfazer."""
        source = Path(source)
        if not source.is_file():
            raise ValueError("Não encontrei esse arquivo.")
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
                    raise ValueError("Escolha uma cópia .zip do Backlog Local (ou um arquivo .db).")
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
        store.prune_safety_copies(self.backups_dir)
        message = f"Cópia restaurada: {result['games']} jogo(s) e {result['covers']} capa(s)."
        if result["missing_covers"]:
            message += f" {result['missing_covers']} capa(s) não vieram junto."
        return {"message": message, "undo": previous.name if previous else "", "games": result["games"]}

    def undo_restore(self, name) -> dict:
        path = (self.backups_dir / str(name)).resolve()
        if path.parent != self.backups_dir.resolve() or not path.is_file() or \
                not path.name.startswith("backlog-antes-de-restaurar-"):
            raise ValueError("A biblioteca de antes não está mais guardada.")
        return self.restore(path)
