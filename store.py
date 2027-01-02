"""Banco de dados local (SQLite): esquema, migração das versões antigas e cópias do banco."""
import json
import os
import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path

import catalog

SCHEMA_VERSION = 7
QUEUE_MAX = 5          # quantos jogos cabem em "Próximos"

# Todas as colunas da tabela de jogos. Bancos das versões antigas ganham as que faltarem.
GAME_COLUMNS = {
    "name": "TEXT NOT NULL DEFAULT ''",
    "cover": "TEXT",
    "status": "TEXT NOT NULL DEFAULT 'backlog'",
    "console": "TEXT",
    "genre": "TEXT",
    "subgenre": "TEXT",
    "started_on": "TEXT",
    "finished_on": "TEXT",
    "playtime_seconds": "INTEGER",
    "score": "INTEGER",
    "difficulty": "TEXT",
    "completion": "TEXT",
    "drop_reason": "TEXT",
    "review": "TEXT",
    "hundred": "INTEGER NOT NULL DEFAULT 0",   # fez 100% do jogo (selo dourado)
    "hundred_on": "TEXT",                      # quando fez 100%
    "estimate_seconds": "INTEGER",             # duração estimada (quanto tempo o jogo deve levar)
    "interest": "TEXT",                        # vontade de jogar: 'high', vazio (normal) ou 'someday'
    "summary": "TEXT",
    # Campos que saíram da interface (medalha, curtido, ano de lançamento) e campos da
    # época da IGDB: ficam no banco só para não perder dados antigos.
    "completion_tier": "TEXT",
    "liked": "INTEGER NOT NULL DEFAULT 0",
    "release_year": "INTEGER",
    "igdb_id": "INTEGER",
    "platforms": "TEXT",
    "genres": "TEXT",
    "rating": "REAL",
    "created_at": "TEXT NOT NULL DEFAULT ''",
    "updated_at": "TEXT NOT NULL DEFAULT ''",
}

# Campos que a interface e a importação podem gravar.
EDITABLE_FIELDS = (
    "name", "cover", "status", "console", "genre", "subgenre", "started_on", "finished_on",
    "playtime_seconds", "score", "difficulty", "completion", "drop_reason", "review",
    "hundred", "hundred_on", "estimate_seconds", "interest",
)
# Colunas que outras tabelas ganharam depois da primeira versão.
EXTRA_COLUMNS = {
    "achievements": {"kind": "TEXT NOT NULL DEFAULT 'manual'"},  # 'manual' ou 'hundred' (automática)
    # 1: pós-zeramento, jogado depois de zerar. É a única jogatina que não está somada em games.playtime_seconds.
    "sessions": {"post": "INTEGER NOT NULL DEFAULT 0"},
}
HUNDRED_TITLE = "100% concluído"
TRASH_DAYS = 30
REPLAY_FIELDS = ("started_on", "finished_on", "playtime_seconds", "console", "note")

SCHEMA = """
CREATE TABLE IF NOT EXISTS games (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    {columns}
);
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS top10 (
    position INTEGER PRIMARY KEY CHECK (position BETWEEN 1 AND 10),
    game_id  INTEGER NOT NULL UNIQUE REFERENCES games(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS achievements (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    achieved_on TEXT,
    game_id     INTEGER REFERENCES games(id) ON DELETE SET NULL,
    created_at  TEXT NOT NULL,
    kind        TEXT NOT NULL DEFAULT 'manual'
);
-- Gênero e tipo de antes da conversão para a lista padrão (mostrados na revisão).
CREATE TABLE IF NOT EXISTS genre_review (
    game_id      INTEGER PRIMARY KEY REFERENCES games(id) ON DELETE CASCADE,
    old_genre    TEXT,
    old_subgenre TEXT
);
-- Jogos removidos recentemente (para desfazer). Guarda o jogo inteiro em JSON.
CREATE TABLE IF NOT EXISTS trash (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id    INTEGER NOT NULL,
    name       TEXT NOT NULL,
    cover      TEXT,
    data       TEXT NOT NULL,
    deleted_at TEXT NOT NULL
);
-- "Próximos": a fila curta, em ordem, do que jogar em seguida.
CREATE TABLE IF NOT EXISTS up_next (
    position INTEGER PRIMARY KEY,
    game_id  INTEGER NOT NULL UNIQUE REFERENCES games(id) ON DELETE CASCADE
);
-- Rejogadas: cada vez que a pessoa jogou de novo um jogo que já tinha terminado.
CREATE TABLE IF NOT EXISTS replays (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id          INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    started_on       TEXT,
    finished_on      TEXT,
    playtime_seconds INTEGER,
    console          TEXT,
    note             TEXT,
    created_at       TEXT NOT NULL
);
-- Cada vez que a pessoa jogou, com o tempo exato. O tempo daqui já está somado em games.playtime_seconds (menos o de
-- pós-zeramento: veja EXTRA_COLUMNS).
CREATE TABLE IF NOT EXISTS sessions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id    INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    day        TEXT NOT NULL,
    seconds    INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
-- Registro do que aconteceu (entrou, mudou de situação, 100%, rejogada, saiu).
-- Alimenta o histórico do jogo, o mapa de atividade e o saldo da fila.
CREATE TABLE IF NOT EXISTS activity (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id     INTEGER REFERENCES games(id) ON DELETE SET NULL,
    game_name   TEXT NOT NULL,
    kind        TEXT NOT NULL,
    from_status TEXT,
    to_status   TEXT,
    day         TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
""".format(columns=",\n    ".join(f"{name} {kind}" for name, kind in GAME_COLUMNS.items()))

INDEXES = """
CREATE INDEX IF NOT EXISTS idx_games_status ON games(status);
CREATE INDEX IF NOT EXISTS idx_games_finished ON games(finished_on);
CREATE INDEX IF NOT EXISTS idx_replays_game ON replays(game_id);
CREATE INDEX IF NOT EXISTS idx_sessions_game ON sessions(game_id);
CREATE INDEX IF NOT EXISTS idx_activity_day ON activity(day);
CREATE INDEX IF NOT EXISTS idx_activity_game ON activity(game_id);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def today_iso() -> str:
    return date.today().isoformat()


def connect(path) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def schema_version(path) -> int:
    """Versão do banco sem alterar nada (0 se o arquivo não existe)."""
    if not Path(path).exists():
        return 0
    db = connect_readonly(path)
    try:
        return db.execute("PRAGMA user_version").fetchone()[0]
    finally:
        db.close()


def connect_readonly(path) -> sqlite3.Connection:
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def read_setting(path, name, default=None):
    """Lê um ajuste sem abrir o app inteiro (usado antes de a janela existir)."""
    if not Path(path).exists():
        return default
    try:
        db = connect_readonly(path)
        try:
            row = db.execute("SELECT value FROM settings WHERE key = ?", (name,)).fetchone()
        finally:
            db.close()
    except sqlite3.Error:
        return default
    return row[0] if row and row[0] is not None else default


def write_setting(path, name, value) -> bool:
    """Grava um ajuste sem abrir o app inteiro (usado antes de a janela existir). Diz se conseguiu."""
    if not Path(path).exists():
        return False
    try:
        db = sqlite3.connect(str(path), timeout=5)
        try:
            set_setting(db, name, value)
            db.commit()
        finally:
            db.close()
    except sqlite3.Error:
        return False
    return True


def _ensure_columns(db, table, columns) -> None:
    existing = {row[1] for row in db.execute(f"PRAGMA table_info({table})")}
    for column, kind in columns.items():
        if column not in existing:
            # SQLite não aceita NOT NULL sem DEFAULT em ALTER TABLE; todas aqui têm DEFAULT.
            db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {kind}")


def init_db(path) -> None:
    """Cria o banco ou atualiza um banco antigo. Pode rodar quantas vezes for: não repete nada."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = connect(path)
    try:
        db.executescript(SCHEMA)
        _ensure_columns(db, "games", GAME_COLUMNS)
        for table, columns in EXTRA_COLUMNS.items():
            _ensure_columns(db, table, columns)
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version < 3:
            migrate_legacy(db)
        if version < 4:
            migrate_genres(db)
        if version < 5:
            migrate_hundred(db)
        if version < 6:
            migrate_names(db)
        if version < SCHEMA_VERSION:
            db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        db.executescript(INDEXES)
        db.commit()
    finally:
        db.close()


def migrate_legacy(db) -> None:
    """Converte os dados das versões anteriores (nota em estrelas, gêneros juntos, IGDB)."""
    taxonomy = load_taxonomy(db)
    rows = db.execute(
        "SELECT id, rating, score, genres, genre, subgenre, platforms, console FROM games").fetchall()
    for row in rows:
        changes = {}
        if row["score"] is None and row["rating"] is not None:
            score = int(round(row["rating"] * 2))  # 0,5 a 5 estrelas -> 1 a 10
            if 1 <= score <= 10:
                changes["score"] = score
        if not row["genre"] and row["genres"]:
            parts = [p.strip() for p in row["genres"].split(",") if p.strip()]
            if parts:
                changes["genre"] = parts[0]
                if len(parts) > 1 and not row["subgenre"]:
                    changes["subgenre"] = parts[1]
        if not row["console"] and row["platforms"] and "," not in row["platforms"]:
            changes["console"] = catalog.canonical(row["platforms"], taxonomy["consoles"])
        if changes:
            sets = ", ".join(f"{col} = ?" for col in changes)
            db.execute(f"UPDATE games SET {sets} WHERE id = ?", [*changes.values(), row["id"]])


def migrate_genres(db) -> int:
    """Versão 4: gêneros e tipos da planilha viram a lista padrão de gênero + subgênero.

    Guarda o valor antigo de cada jogo (para a tela de revisão) e troca as listas de
    gêneros pela lista padrão; os consoles continuam os mesmos.
    """
    converted = 0
    for row in db.execute("SELECT id, genre, subgenre FROM games").fetchall():
        if not row["genre"] and not row["subgenre"]:
            continue
        genre, subgenre = catalog.convert_genre(row["genre"], row["subgenre"])
        db.execute("INSERT OR REPLACE INTO genre_review (game_id, old_genre, old_subgenre) VALUES (?, ?, ?)",
                   (row["id"], row["genre"], row["subgenre"]))
        if (genre, subgenre) != (row["genre"], row["subgenre"]):
            db.execute("UPDATE games SET genre = ?, subgenre = ? WHERE id = ?", (genre, subgenre, row["id"]))
        converted += 1
    consoles = load_taxonomy(db)["consoles"]
    save_taxonomy(db, catalog.default_taxonomy(consoles))
    if converted:
        set_setting(db, "genre_review", "pending")
    return converted


def migrate_hundred(db) -> int:
    """Versão 5: a antiga conclusão "Ouro (100%)" ou "Platina" vira a flag de 100%."""
    marked = 0
    for row in db.execute("SELECT id, completion_tier, finished_on FROM games "
                          "WHERE completion_tier IS NOT NULL AND completion_tier != ''").fetchall():
        if catalog.key(row["completion_tier"]) in ("ouro", "platina", "gold", "platinum", "100", "100%"):
            db.execute("UPDATE games SET hundred = 1, hundred_on = COALESCE(hundred_on, ?) WHERE id = ?",
                       (row["finished_on"], row["id"]))
            sync_hundred_achievement(db, row["id"])
            marked += 1
    return marked


def renamed_genre(genre, subgenre):
    """(gênero, subgênero) com os nomes em português da versão 7."""
    genres = {catalog.key(old): new for old, new in catalog.GENRE_RENAMES.items()}
    subs = {catalog.key(old): new for old, new in catalog.SUBGENRE_RENAMES.items()}
    return genres.get(catalog.key(genre), genre), subs.get(catalog.key(subgenre), subgenre)


def migrate_names(db) -> int:
    """Versão 6: gêneros e subgêneros que tinham nome em inglês passam para português.

    Troca nos jogos e nas listas salvas. Só mexe nos nomes da lista padrão antiga
    (Puzzle, Visual novel, Beat 'em up...); o que a pessoa criou fica como está.
    """
    changed = 0
    for row in db.execute("SELECT id, genre, subgenre FROM games").fetchall():
        genre, sub = renamed_genre(row["genre"], row["subgenre"])
        if (genre, sub) != (row["genre"], row["subgenre"]):
            db.execute("UPDATE games SET genre = ?, subgenre = ? WHERE id = ?", (genre, sub, row["id"]))
            changed += 1
    if get_setting(db, "taxonomy"):
        taxonomy = load_taxonomy(db)
        types = {}
        for genre, values in taxonomy["types"].items():
            target = renamed_genre(genre, None)[0]
            types[target] = catalog.merge_unique(types.get(target, []), [renamed_genre(None, v)[1] for v in values])
        genres = catalog.merge_unique([], [renamed_genre(g, None)[0] for g in taxonomy["genres"]])
        save_taxonomy(db, {"consoles": taxonomy["consoles"], "genres": genres, "types": types})
    return changed


# --------------------------------------------------------------------------
# Ajustes (chave/valor) e listas de categorias
# --------------------------------------------------------------------------
def get_setting(db, name, default=None):
    row = db.execute("SELECT value FROM settings WHERE key = ?", (name,)).fetchone()
    return row[0] if row and row[0] is not None else default


def set_setting(db, name, value) -> None:
    if value in (None, ""):
        db.execute("DELETE FROM settings WHERE key = ?", (name,))
    else:
        db.execute("INSERT INTO settings (key, value) VALUES (?, ?) "
                   "ON CONFLICT(key) DO UPDATE SET value = excluded.value", (name, str(value)))


def load_taxonomy(db) -> dict:
    raw = get_setting(db, "taxonomy")
    try:
        data = json.loads(raw) if raw else None
    except ValueError:
        data = None
    if not isinstance(data, dict):
        return catalog.default_taxonomy()
    return {
        "consoles": [str(x) for x in data.get("consoles", [])],
        "genres": [str(x) for x in data.get("genres", [])],
        "types": {str(k): [str(x) for x in v] for k, v in data.get("types", {}).items()},
    }


def save_taxonomy(db, taxonomy) -> None:
    set_setting(db, "taxonomy", json.dumps(taxonomy, ensure_ascii=False))


def merge_into_taxonomy(taxonomy, consoles=(), genres=(), pairs=()) -> dict:
    """Acrescenta consoles, gêneros e pares (gênero, tipo) que ainda não existem."""
    taxonomy = {
        "consoles": catalog.merge_unique(taxonomy["consoles"], consoles),
        "genres": catalog.merge_unique(taxonomy["genres"], genres),
        "types": {k: list(v) for k, v in taxonomy["types"].items()},
    }
    for genre, subgenre in pairs:
        if not genre or not subgenre:
            continue
        genre = catalog.canonical(genre, taxonomy["genres"])
        taxonomy["genres"] = catalog.merge_unique(taxonomy["genres"], [genre])
        taxonomy["types"][genre] = catalog.merge_unique(taxonomy["types"].get(genre, []), [subgenre])
    return taxonomy


# --------------------------------------------------------------------------
# Jogos, favoritos e conquistas
# --------------------------------------------------------------------------
def insert_game(db, data: dict, created_at=None, updated_at=None) -> int:
    fields = {k: v for k, v in data.items() if k in EDITABLE_FIELDS}
    fields.setdefault("status", "backlog")
    fields["created_at"] = created_at or now_iso()
    fields["updated_at"] = updated_at or fields["created_at"]
    cols = ", ".join(fields)
    marks = ", ".join("?" for _ in fields)
    cur = db.execute(f"INSERT INTO games ({cols}) VALUES ({marks})", list(fields.values()))
    return cur.lastrowid


def update_game(db, game_id: int, data: dict, touch=True) -> None:
    fields = {k: v for k, v in data.items() if k in EDITABLE_FIELDS}
    if touch:
        fields["updated_at"] = now_iso()
    if not fields:
        return
    sets = ", ".join(f"{col} = ?" for col in fields)  # nomes vêm só de EDITABLE_FIELDS
    db.execute(f"UPDATE games SET {sets} WHERE id = ?", [*fields.values(), game_id])


def get_top10(db):
    return db.execute(
        "SELECT t.position, g.* FROM top10 t JOIN games g ON g.id = t.game_id ORDER BY t.position"
    ).fetchall()


def set_top10(db, positions: dict) -> None:
    """positions: {posição (1 a 10): id do jogo}."""
    db.execute("DELETE FROM top10")
    for position, game_id in sorted(positions.items()):
        db.execute("INSERT INTO top10 (position, game_id) VALUES (?, ?)", (position, game_id))


def list_achievements(db, kind=None):
    where = "WHERE a.kind = ?" if kind else ""
    return db.execute(
        f"""SELECT a.*, g.name AS game_name, g.cover AS game_cover FROM achievements a
            LEFT JOIN games g ON g.id = a.game_id {where}
            ORDER BY a.achieved_on IS NULL, a.achieved_on DESC, a.id DESC""", (kind,) if kind else ()
    ).fetchall()


def add_achievement(db, title, achieved_on=None, game_id=None, kind="manual") -> int:
    cur = db.execute(
        "INSERT INTO achievements (title, achieved_on, game_id, created_at, kind) VALUES (?, ?, ?, ?, ?)",
        (title, achieved_on, game_id, now_iso(), kind))
    return cur.lastrowid


def sync_hundred_achievement(db, game_id) -> None:
    """Mantém a conquista automática "100% concluído" igual à flag de 100% do jogo."""
    row = db.execute("SELECT hundred, hundred_on FROM games WHERE id = ?", (game_id,)).fetchone()
    current = db.execute("SELECT id FROM achievements WHERE game_id = ? AND kind = 'hundred'",
                         (game_id,)).fetchone()
    if row is not None and row["hundred"]:
        if current:
            db.execute("UPDATE achievements SET achieved_on = ? WHERE id = ?", (row["hundred_on"], current["id"]))
        else:
            add_achievement(db, HUNDRED_TITLE, row["hundred_on"], game_id, kind="hundred")
    elif current:
        db.execute("DELETE FROM achievements WHERE id = ?", (current["id"],))


# --------------------------------------------------------------------------
# Próximos (fila curta e ordenada)
# --------------------------------------------------------------------------
def queue_ids(db) -> list:
    """Ids dos jogos em "Próximos", na ordem."""
    return [r[0] for r in db.execute("SELECT game_id FROM up_next ORDER BY position")]


def queue_map(db) -> dict:
    """{id do jogo: posição (1, 2, 3...)}."""
    return {game_id: index for index, game_id in enumerate(queue_ids(db), start=1)}


def set_queue(db, ids) -> list:
    """Regrava a fila com `ids` (sem repetir, só jogos que existem e ainda não foram começados)."""
    clean = []
    for game_id in ids:
        game_id = int(game_id or 0)
        if not game_id or game_id in clean:
            continue
        row = db.execute("SELECT status FROM games WHERE id = ?", (game_id,)).fetchone()
        if row is not None and row["status"] in catalog.QUEUE_STATUSES:
            clean.append(game_id)
    clean = clean[:QUEUE_MAX]
    db.execute("DELETE FROM up_next")
    for position, game_id in enumerate(clean, start=1):
        db.execute("INSERT INTO up_next (position, game_id) VALUES (?, ?)", (position, game_id))
    return clean


# --------------------------------------------------------------------------
# Rejogadas
# --------------------------------------------------------------------------
def list_replays(db, game_id=None):
    if game_id is None:
        return db.execute("SELECT * FROM replays ORDER BY COALESCE(finished_on, started_on, created_at), id").fetchall()
    return db.execute("SELECT * FROM replays WHERE game_id = ? "
                      "ORDER BY COALESCE(finished_on, started_on, created_at), id", (game_id,)).fetchall()


def add_replay(db, game_id, data: dict, created_at=None) -> int:
    fields = {k: data.get(k) for k in REPLAY_FIELDS}
    cur = db.execute(
        "INSERT INTO replays (game_id, started_on, finished_on, playtime_seconds, console, note, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (game_id, fields["started_on"], fields["finished_on"], fields["playtime_seconds"], fields["console"],
         fields["note"], created_at or now_iso()))
    return cur.lastrowid


def update_replay(db, replay_id, data: dict) -> None:
    fields = {k: v for k, v in data.items() if k in REPLAY_FIELDS}
    if fields:
        sets = ", ".join(f"{col} = ?" for col in fields)
        db.execute(f"UPDATE replays SET {sets} WHERE id = ?", [*fields.values(), replay_id])


# --------------------------------------------------------------------------
# Vezes que jogou
# --------------------------------------------------------------------------
def list_sessions(db, game_id=None):
    """Da mais nova para a mais velha."""
    if game_id is None:
        return db.execute("SELECT * FROM sessions ORDER BY day DESC, id DESC").fetchall()
    return db.execute("SELECT * FROM sessions WHERE game_id = ? ORDER BY day DESC, id DESC", (game_id,)).fetchall()


def add_session(db, game_id, day, seconds, created_at=None, post=False) -> int:
    cur = db.execute("INSERT INTO sessions (game_id, day, seconds, created_at, post) VALUES (?, ?, ?, ?, ?)",
                     (game_id, day, int(seconds), created_at or now_iso(), int(bool(post))))
    return cur.lastrowid


def post_totals(db) -> dict:
    """{id do jogo: segundos jogados depois de zerar}."""
    return {r[0]: r[1] for r in db.execute("SELECT game_id, SUM(seconds) FROM sessions WHERE post GROUP BY game_id")}


# --------------------------------------------------------------------------
# Registro de atividade
# --------------------------------------------------------------------------
def log_activity(db, game_id, game_name, kind, from_status=None, to_status=None, day=None) -> int:
    cur = db.execute(
        "INSERT INTO activity (game_id, game_name, kind, from_status, to_status, day, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (game_id, game_name or "", kind, from_status, to_status, day or today_iso(), now_iso()))
    return cur.lastrowid


def list_activity(db, game_id=None, since=None):
    if game_id is not None:
        return db.execute("SELECT * FROM activity WHERE game_id = ? ORDER BY id", (game_id,)).fetchall()
    if since:
        return db.execute("SELECT * FROM activity WHERE day >= ? ORDER BY id", (since,)).fetchall()
    return db.execute("SELECT * FROM activity ORDER BY id").fetchall()


# --------------------------------------------------------------------------
# Lixeira: remover um jogo guarda tudo dele por TRASH_DAYS dias, para desfazer
# --------------------------------------------------------------------------
def trash_game(db, game_id):
    """Tira o jogo da biblioteca e guarda uma cópia completa. Devolve o id na lixeira."""
    row = db.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()
    if row is None:
        return None
    top = db.execute("SELECT position FROM top10 WHERE game_id = ?", (game_id,)).fetchone()
    review = db.execute("SELECT * FROM genre_review WHERE game_id = ?", (game_id,)).fetchone()
    queue = queue_ids(db)
    removed = None
    if row["status"] in catalog.QUEUE_STATUSES:
        # saiu da fila sem ter sido jogado: conta no saldo da fila
        removed = log_activity(db, None, row["name"], "removed", from_status=row["status"])
    data = {
        "game": dict(row),
        "top10": top["position"] if top else None,
        "achievements": [dict(a) for a in db.execute("SELECT * FROM achievements WHERE game_id = ?", (game_id,))],
        "genre_review": dict(review) if review else None,
        "queue": queue.index(game_id) + 1 if game_id in queue else None,
        "replays": [dict(r) for r in db.execute("SELECT * FROM replays WHERE game_id = ?", (game_id,))],
        "sessions": [dict(r) for r in db.execute("SELECT * FROM sessions WHERE game_id = ? ORDER BY id", (game_id,))],
        "activity": [r[0] for r in db.execute("SELECT id FROM activity WHERE game_id = ?", (game_id,))],
        "removed_activity": removed,
    }
    cur = db.execute("INSERT INTO trash (game_id, name, cover, data, deleted_at) VALUES (?, ?, ?, ?, ?)",
                     (game_id, row["name"], row["cover"], json.dumps(data, ensure_ascii=False), now_iso()))
    db.execute("DELETE FROM achievements WHERE game_id = ? AND kind = 'hundred'", (game_id,))
    db.execute("DELETE FROM games WHERE id = ?", (game_id,))   # leva junto rejogadas, vezes que jogou e a vaga em Próximos
    set_queue(db, [g for g in queue if g != game_id])          # fecha o buraco na ordem
    return cur.lastrowid


def restore_from_trash(db, trash_id):
    """Devolve o jogo à biblioteca (com favoritos, conquistas, rejogadas e histórico). Devolve o id do jogo."""
    item = db.execute("SELECT * FROM trash WHERE id = ?", (trash_id,)).fetchone()
    if item is None:
        return None
    data = json.loads(item["data"])
    game = dict(data["game"])
    columns = {row[1] for row in db.execute("PRAGMA table_info(games)")}
    game = {k: v for k, v in game.items() if k in columns}
    game["genre"], game["subgenre"] = renamed_genre(game.get("genre"), game.get("subgenre"))
    if db.execute("SELECT 1 FROM games WHERE id = ?", (game.get("id"),)).fetchone():
        game.pop("id", None)  # o número já foi usado (não deveria acontecer): ganha outro
    cols = ", ".join(game)
    cur = db.execute(f"INSERT INTO games ({cols}) VALUES ({', '.join('?' for _ in game)})", list(game.values()))
    game_id = game.get("id") or cur.lastrowid
    position = data.get("top10")
    if position and not db.execute("SELECT 1 FROM top10 WHERE position = ?", (position,)).fetchone():
        db.execute("INSERT INTO top10 (position, game_id) VALUES (?, ?)", (position, game_id))
    for a in data.get("achievements") or []:
        if a.get("kind") == "hundred":
            continue  # recriada abaixo a partir da flag
        db.execute("UPDATE achievements SET game_id = ? WHERE id = ? AND game_id IS NULL", (game_id, a.get("id")))
    sync_hundred_achievement(db, game_id)
    review = data.get("genre_review")
    if review:
        db.execute("INSERT OR REPLACE INTO genre_review (game_id, old_genre, old_subgenre) VALUES (?, ?, ?)",
                   (game_id, review.get("old_genre"), review.get("old_subgenre")))
    for replay in data.get("replays") or []:
        add_replay(db, game_id, replay, created_at=replay.get("created_at"))
    for session in data.get("sessions") or []:
        add_session(db, game_id, session["day"], session["seconds"], created_at=session.get("created_at"), post=session.get("post"))
    for activity_id in data.get("activity") or []:
        db.execute("UPDATE activity SET game_id = ? WHERE id = ? AND game_id IS NULL", (game_id, activity_id))
    if data.get("removed_activity"):
        db.execute("DELETE FROM activity WHERE id = ? AND kind = 'removed'", (data["removed_activity"],))
    place = data.get("queue")
    if place and game.get("status") in catalog.QUEUE_STATUSES:
        queue = queue_ids(db)
        if len(queue) < QUEUE_MAX:
            queue.insert(min(place - 1, len(queue)), game_id)
            set_queue(db, queue)
    db.execute("DELETE FROM trash WHERE id = ?", (trash_id,))
    return game_id


def list_trash(db):
    return db.execute("SELECT id, game_id, name, cover, deleted_at FROM trash ORDER BY id DESC").fetchall()


def purge_trash(db, days=TRASH_DAYS):
    """Apaga de vez o que está na lixeira há mais de `days` dias. Devolve as capas que eles usavam."""
    limit = datetime.now(timezone.utc).timestamp() - days * 86400
    covers = []
    for item in db.execute("SELECT id, cover, deleted_at FROM trash").fetchall():
        try:
            when = datetime.fromisoformat(item["deleted_at"]).timestamp()
        except ValueError:
            when = 0
        if when < limit:
            db.execute("DELETE FROM trash WHERE id = ?", (item["id"],))
            if item["cover"]:
                covers.append(item["cover"])
    return covers


PROFILE_IMAGES = ("profile_avatar", "profile_banner")


def covers_in_use(db) -> set:
    """Imagens em uso: capas dos jogos, dos jogos na lixeira e as imagens do perfil."""
    used = {r[0] for r in db.execute("SELECT cover FROM games WHERE cover IS NOT NULL AND cover != ''")}
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    if "trash" in tables:
        used |= {r[0] for r in db.execute("SELECT cover FROM trash WHERE cover IS NOT NULL AND cover != ''")}
    if "settings" in tables:
        marks = ", ".join("?" for _ in PROFILE_IMAGES)
        used |= {r[0] for r in db.execute(f"SELECT value FROM settings WHERE key IN ({marks})", PROFILE_IMAGES)
                 if r[0]}
    return used


# --------------------------------------------------------------------------
# Cópias do banco
# --------------------------------------------------------------------------
def backup_to(db_path, dest: Path) -> Path:
    """Copia o banco. Grava com nome provisório: `dest` só aparece quando a cópia está completa."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(f".{dest.name}.parte")
    try:
        part.unlink(missing_ok=True)
        src = sqlite3.connect(db_path)
        out = sqlite3.connect(part)
        try:
            with out:
                src.backup(out)
        finally:
            src.close()
            out.close()
        os.replace(part, dest)
    finally:
        part.unlink(missing_ok=True)
    return dest


def readable(path) -> bool:
    """O arquivo é um banco com a tabela de jogos? (Uma cópia que falhou pode ter ficado vazia.)"""
    try:
        db = connect_readonly(path)
        try:
            db.execute("SELECT 1 FROM games LIMIT 1").fetchone()
            return True
        finally:
            db.close()
    except sqlite3.Error:
        return False


def daily_backup(db_path, backups_dir: Path, keep=14):
    """Uma cópia por dia ao abrir o app; guarda as últimas `keep` que prestam."""
    if not Path(db_path).exists():
        return None
    dest = backups_dir / f"backlog-diario-{datetime.now():%Y-%m-%d}.db"
    if not readable(dest):
        backup_to(db_path, dest)
    copies = sorted(backups_dir.glob("backlog-diario-*.db"))
    if len(copies) > keep:
        for old in [p for p in copies if readable(p)][:-keep]:
            old.unlink(missing_ok=True)
    return dest


# Cópias feitas antes de operações grandes: prefixo -> quantas guardar (as mais novas).
SAFETY_COPIES = {"backlog-antes-da-versao-": 6, "backlog-antes-da-importacao-": 5, "backlog-antes-de-restaurar-": 3,
                 "backlog-antes-de-renomear-": 3, "backlog-antes-de-limpar-": 5}


def prune_safety_copies(backups_dir: Path) -> int:
    """Apaga as cópias "antes de..." mais velhas, para a pasta não crescer para sempre."""
    removed = 0
    for prefix, keep in SAFETY_COPIES.items():
        files = sorted(Path(backups_dir).glob(prefix + "*"), key=lambda p: (p.stat().st_mtime, p.name))
        for old in files[:-keep]:
            try:
                old.unlink()
                removed += 1
            except OSError:
                pass
    return removed
