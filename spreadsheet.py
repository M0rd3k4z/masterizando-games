"""Importação e exportação da planilha (.xlsx) no formato da planilha "Jogos Zerados".

A leitura procura as colunas pelo nome do cabeçalho, então funciona com a planilha
original e com a planilha exportada pelo próprio app (ida e volta sem perda).
"""
import datetime
import io
import re
import warnings
from collections import Counter
from dataclasses import dataclass, field

import openpyxl
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.utils.datetime import from_excel, to_excel

import catalog
import store

warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")

HEADER_ALIASES = {
    "name": ("jogo", "nome"),
    "console": ("console", "plataforma"),
    "genre": ("genero",),
    "subgenre": ("tipo", "subgenero"),
    "started_on": ("iniciado", "inicio", "comecei"),
    "finished_on": ("finalizado", "abandonado em", "data do drop", "terminei", "data de termino"),
    "playtime": ("tempo",),
    "score": ("nota",),
    "difficulty": ("dif",),
    "completion": ("condicao",),
    "drop_reason": ("motivo", "por que abandonou"),
    "review": ("review", "resenha", "opiniao", "anotacoes", "anotacao"),
    "status": ("status", "situacao"),
    "hundred": ("100%", "100", "platina", "platinado", "fiz 100"),
    "estimate": ("duracao estimada", "estimativa"),
    "interest": ("vontade de jogar", "interesse", "vontade"),
    "queue": ("proximos", "ordem na fila"),
}
STATUS_WORDS = {
    "zerado": "played", "jogado": "played", "played": "played",
    "jogando": "playing", "em andamento": "playing", "playing": "playing",
    "dropado": "dropped", "dropped": "dropped", "abandonado": "dropped",
    "backlog": "backlog", "na fila": "backlog", "fila": "backlog", "wishlist": "wishlist", "desejado": "wishlist", "desejo": "wishlist", "lista de desejos": "wishlist",
    "infinito": "endless", "sem fim": "endless", "endless": "endless",
}
TOP_ITEM_RE = re.compile(r"^\s*(\d{1,2})\s*[.)ºª°-]*\s*(.*?)\s*$")
# Campos que a importação compara com o que já existe no app.
MERGE_FIELDS = ("console", "genre", "subgenre", "started_on", "finished_on", "playtime_seconds",
                "score", "difficulty", "completion", "drop_reason", "review", "hundred", "hundred_on",
                "estimate_seconds", "interest")
INTEREST_WORDS = {"quero muito": "high", "muito": "high", "alta": "high", "talvez um dia": "someday",
                  "talvez": "someday", "um dia": "someday", "baixa": "someday"}
REPLAY_HEADER = "rejogada de"
GOAL_RE = re.compile(r"^meta de (\d{4})$")
FIELD_LABELS = {
    "status": "situação", "console": "console", "genre": "gênero", "subgenre": "subgênero",
    "started_on": "início", "finished_on": "término", "playtime_seconds": "tempo",
    "score": "nota", "difficulty": "dificuldade", "completion": "condição",
    "drop_reason": "motivo do abandono", "review": "opinião", "hundred": "100%", "hundred_on": "data do 100%",
    "estimate_seconds": "duração estimada", "interest": "vontade de jogar",
}


@dataclass
class Parsed:
    entries: list = field(default_factory=list)
    consoles: list = field(default_factory=list)
    genres: list = field(default_factory=list)
    types: dict = field(default_factory=dict)
    journey_start: str = None
    note: str = None
    top10: list = field(default_factory=list)
    achievements: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    sheets: list = field(default_factory=list)
    replays: list = field(default_factory=list)      # rejogadas (nome do jogo + dados)
    queue: list = field(default_factory=list)        # (posição em Próximos, nome do jogo)
    goals: dict = field(default_factory=dict)        # {ano: meta de jogos zerados}


# --------------------------------------------------------------------------
# Conversão de células
# --------------------------------------------------------------------------
def as_text(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    text = " ".join(str(value).split())
    return text if text and text != "-" else None


def as_long_text(value):
    """Opinião, motivo e anotação: mantém os parágrafos como a pessoa escreveu."""
    if not isinstance(value, str):
        return as_text(value)
    text = value.replace("\r\n", "\n").replace("\r", "\n").strip()
    return text if text and text != "-" else None


def as_date(value):
    if isinstance(value, datetime.datetime):
        return value.date().isoformat()
    if isinstance(value, datetime.date):
        return value.isoformat()
    if isinstance(value, (int, float)) and not isinstance(value, bool) and 20000 < value < 80000:
        return from_excel(value).date().isoformat()  # data guardada como número de série
    if isinstance(value, str):
        for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d/%m/%y"):
            try:
                return datetime.datetime.strptime(value.strip(), fmt).date().isoformat()
            except ValueError:
                pass
    return None


def as_seconds(value):
    if isinstance(value, datetime.timedelta):  # tempos acima de 24h
        seconds = round(value.total_seconds())
    elif isinstance(value, datetime.datetime):  # tempo de mais de 24h lido como data de 1900
        if value.year > 1900:
            return None
        seconds = round(to_excel(value) * 86400)
    elif isinstance(value, datetime.time):
        seconds = value.hour * 3600 + value.minute * 60 + value.second
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        # 12, 12,5 ou 1,25 escritos à mão são horas, como no app; uma fração quebrada é tempo do Excel
        # (parte do dia) que perdeu o formato da célula
        typed = value >= 1 and float(value * 4).is_integer()
        seconds = round(value * (3600 if typed else 86400))
    elif isinstance(value, str) and as_text(value):
        try:
            seconds = catalog.parse_duration(value)
        except ValueError:
            return None
    else:
        return None
    return seconds if seconds and 0 < seconds <= catalog.MAX_SECONDS else None


def as_hours(value):
    """Duração estimada: texto ("12h", "1h 30min"), célula de tempo ou um número de horas."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        seconds = round(value * 3600)
        return seconds if 0 < seconds <= catalog.MAX_SECONDS else None
    return as_seconds(value)


def as_interest(value):
    return INTEREST_WORDS.get(catalog.key(value))


def as_score(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value.strip())
    if isinstance(value, (int, float)) and 1 <= round(value) <= 11:
        return int(round(value))
    return None


def as_status(value):
    return STATUS_WORDS.get(catalog.key(value))


YES_WORDS = {"sim", "s", "x", "yes", "y", "1", "100", "100%", "ok", "feito", "platinado", "platina", "ouro", "true"}


def as_hundred(value):
    """Coluna "100%": uma data (quando fez 100%) ou Sim/X/✓. Devolve (flag, data)."""
    when = as_date(value)
    if when:
        return 1, when
    if isinstance(value, bool):
        return (1, None) if value else (0, None)
    text = catalog.key(value).strip(" .!")
    if text in YES_WORDS or text in ("✓", "✔", "☑"):
        return 1, None
    return 0, None


HUNDRED_RE = re.compile(r"\b100\s*%|\bplatin(a|ei|ou|ado|ada)\b")
NOT_HUNDRED_RE = re.compile(r"\b(nao|nem|nunca|sem|falt\w*|quase|perto|longe|menos|exceto|ainda|desisti\w*|quero|vou|"
                            r"queria|tentar|tentei|tentando|rumo|pretendo|talvez|proxim\w*)\b|\?")


def says_hundred(text) -> bool:
    """A condição de zeramento afirma que fez 100%? Cada trecho entre vírgulas é lido sozinho, e um
    trecho com negação ou intenção ("faltou pouco para 100%", "não platinei") não conta."""
    parts = re.split(r"[,;.()/+\n]|\bmas\b|\be\b", catalog.key(text))
    return any(HUNDRED_RE.search(p) and not NOT_HUNDRED_RE.search(p) for p in parts)


# --------------------------------------------------------------------------
# Leitura
# --------------------------------------------------------------------------
def _header_block(ws):
    """Cabeçalho contínuo a partir da coluna A (os painéis ao lado ficam de fora)."""
    first = next(ws.iter_rows(min_row=1, max_row=1, values_only=True), ())
    start = next((i for i, v in enumerate(first[:3]) if as_text(v)), None)
    if start is None:
        return None, []
    cells = []
    for value in first[start:]:
        if not as_text(value):
            break
        cells.append(catalog.key(value))
    return start, cells


def _map_columns(start, cells):
    mapped = {}
    for fname, aliases in HEADER_ALIASES.items():
        for exact in (True, False):
            for index, header in enumerate(cells):
                if any(header == a if exact else header.startswith(a) for a in aliases):
                    mapped.setdefault(fname, start + index)
                    break
            if fname in mapped:
                break
    mapped.setdefault("name", start)
    return mapped


def _read_games(ws, parsed, seen):
    start, cells = _header_block(ws)
    if not cells:
        return
    cols = _map_columns(start, cells)
    if "console" not in cols and "genre" not in cols:
        return
    if not any(k in cols for k in ("started_on", "finished_on", "status", "playtime", "score")):
        return
    joined = " | ".join(cells)
    kind = ("dropped" if "data do drop" in joined or "abandonado em" in joined or "motivo" in joined
            else "status" if "status" in cols else "zerados")
    count = 0

    for row in ws.iter_rows(min_row=2, values_only=True):
        def get(fname):
            index = cols.get(fname)
            return row[index] if index is not None and index < len(row) else None

        name = as_text(get("name"))
        if not name:
            continue
        finished = as_date(get("finished_on"))
        if kind == "dropped":
            status = "dropped"
        elif kind == "status":
            status = as_status(get("status")) or ("played" if finished else "playing" if as_date(get("started_on"))
                                                  else "backlog")
        else:
            status = "played" if finished else "playing"
        entry = {
            "name": name,
            "status": status,
            "console": as_text(get("console")),
            "genre": as_text(get("genre")),
            "subgenre": as_text(get("subgenre")),
            "started_on": as_date(get("started_on")),
            "finished_on": finished,
            "playtime_seconds": as_seconds(get("playtime")),
            "score": as_score(get("score")),
            "difficulty": (as_text(get("difficulty")) or "").upper() or None,
            "completion": as_text(get("completion")),
            "drop_reason": as_long_text(get("drop_reason")),
            "review": as_long_text(get("review")) if "review" in cols else None,
            "estimate_seconds": as_hours(get("estimate")),
            "interest": as_interest(get("interest")) if status in catalog.QUEUE_STATUSES else None,
        }
        place = get("queue")
        if isinstance(place, (int, float)) and not isinstance(place, bool) and 1 <= place <= 99 \
                and status in catalog.QUEUE_STATUSES:
            parsed.queue.append((int(place), name, entry["console"]))
        entry["hundred"], entry["hundred_on"] = as_hundred(get("hundred")) if "hundred" in cols else (0, None)
        if not entry["hundred"] and says_hundred(entry["completion"]):
            entry["hundred"] = 1  # "100% das conquistas", "Platina"...
        if entry["hundred"] and not entry["hundred_on"]:
            entry["hundred_on"] = finished
        if entry["difficulty"] not in catalog.DIFFICULTIES:
            entry["difficulty"] = None
        raw_time = get("playtime")
        if raw_time not in (None, "", "-") and entry["playtime_seconds"] is None:
            parsed.warnings.append(f"“{name}”: não entendi o tempo “{raw_time}”, deixei em branco.")
        # O mesmo nome pode aparecer uma vez entre os jogados e uma vez na fila (quem zerou e quer
        # jogar de novo guarda os dois) e uma vez por console. Fora isso, repetido é engano: vale o primeiro.
        consoles = seen.setdefault((catalog.name_key(name), status in catalog.QUEUE_STATUSES), set())
        console = catalog.key(entry["console"])
        if console in consoles:
            parsed.warnings.append(f"“{name}” aparece mais de uma vez na planilha; usei a primeira.")
            continue
        if consoles and "" in consoles | {console}:
            parsed.warnings.append(f"“{name}” aparece com console e sem console; confira se são dois jogos mesmo.")
        consoles.add(console)
        parsed.entries.append(entry)
        count += 1
    parsed.sheets.append((ws.title, kind, count))


def _read_replays(ws, parsed) -> bool:
    """Aba "Rejogadas": Rejogada de, Onde joguei, Começo, Fim, Duração, Anotação, Console do jogo."""
    header = next(ws.iter_rows(min_row=1, max_row=1, values_only=True), ())
    if not header or catalog.key(header[0]) != REPLAY_HEADER:
        return False
    for row in ws.iter_rows(min_row=2, values_only=True):
        cells = list(row) + [None] * 7
        name = as_text(cells[0])
        if not name:
            continue
        parsed.replays.append({
            "name": name, "console": as_text(cells[1]), "started_on": as_date(cells[2]),
            "finished_on": as_date(cells[3]), "playtime_seconds": as_seconds(cells[4]), "note": as_long_text(cells[5]),
            "game_console": as_text(cells[6]),
        })
    return True


def _read_lists(ws, parsed):
    """Aba "Listas": consoles (A), gêneros (B) e uma coluna de tipos por gênero."""
    header = next(ws.iter_rows(min_row=1, max_row=1, values_only=True), ())
    if len(header) < 2 or catalog.key(header[0]) != "console" or catalog.key(header[1]) != "genero":
        return False
    columns = list(zip(*ws.iter_rows(min_row=2, values_only=True))) if ws.max_row > 1 else []
    if not columns:
        return True
    parsed.consoles = catalog.merge_unique(parsed.consoles, [as_text(v) for v in columns[0]])
    parsed.genres = catalog.merge_unique(parsed.genres, [as_text(v) for v in columns[1]])
    for index, genre in enumerate(header[2:], start=2):
        genre = as_text(genre)
        if genre and index < len(columns):
            parsed.types[genre] = catalog.merge_unique(parsed.types.get(genre, []),
                                                      [as_text(v) for v in columns[index]])
    return True


def _read_panels(wb, parsed):
    """Painéis ao lado dos dados: Criada em, Recadinho, Top 10 favoritos e Conquistas."""
    found = {}
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                label = catalog.key(cell.value).rstrip(":").strip() if isinstance(cell.value, str) else ""
                if label in ("10 jogos favoritos", "jogos favoritos"):
                    label = "top 10 jogos favoritos"
                if label in ("criada em", "recadinho", "top 10 jogos favoritos", "conquistas"):
                    found.setdefault(label, (ws, cell.row, cell.column))
                goal = GOAL_RE.match(label)
                if goal:
                    value = ws.cell(cell.row, cell.column + 1).value
                    if isinstance(value, (int, float)) and not isinstance(value, bool) and 1 <= value <= 999:
                        parsed.goals.setdefault(goal.group(1), int(value))

    if "criada em" in found:
        ws, r, c = found["criada em"]
        for col in range(c + 1, c + 6):
            date = as_date(ws.cell(r, col).value)
            if date:
                parsed.journey_start = date
                break

    if "recadinho" in found:
        ws, r, c = found["recadinho"]
        value = ws.cell(r + 1, c).value
        if isinstance(value, str) and value.strip():
            parsed.note = value.strip()

    if "top 10 jogos favoritos" in found:
        ws, r, c = found["top 10 jogos favoritos"]
        for offset in range(1, 11):
            text = ws.cell(r + offset, c).value
            match = TOP_ITEM_RE.match(str(text)) if text is not None else None
            if not match:
                break
            position, name = int(match.group(1)), match.group(2)
            if 1 <= position <= 10 and name:
                parsed.top10.append((position, name, as_text(ws.cell(r + offset, c + 1).value)))

    if "conquistas" in found:
        ws, r, c = found["conquistas"]
        title_col = date_col = None
        header_row = None
        for row in range(r + 1, r + 4):
            labels = {catalog.key(ws.cell(row, col).value): col for col in range(c, c + 6)
                      if isinstance(ws.cell(row, col).value, str)}
            if "conquista" in labels:
                title_col, date_col, header_row = labels["conquista"], labels.get("data"), row
                break
        if header_row:
            for row in range(header_row + 1, header_row + 200):
                title = as_text(ws.cell(row, title_col).value)
                if not title:
                    break
                date = as_date(ws.cell(row, date_col).value) if date_col else None
                parsed.achievements.append((title, date))


def read_workbook(source) -> Parsed:
    """`source`: caminho do arquivo ou bytes do .xlsx."""
    if isinstance(source, (bytes, bytearray)):
        source = io.BytesIO(source)
    wb = openpyxl.load_workbook(source, data_only=True)
    parsed = Parsed()
    seen = {}
    for ws in wb.worksheets:
        if not _read_lists(ws, parsed) and not _read_replays(ws, parsed):
            _read_games(ws, parsed, seen)
    _read_panels(wb, parsed)
    if not parsed.entries:
        parsed.warnings.append("Não encontrei nenhuma aba com jogos (cabeçalho com Console/Gênero).")
    return parsed


# --------------------------------------------------------------------------
# Importação (prévia = mesma rotina dentro de uma transação desfeita no final)
# --------------------------------------------------------------------------
def _empty(value):
    return value in (None, "", 0) if not isinstance(value, bool) else not value


def _match_rows(entries, by_name) -> dict:
    """{número da linha da planilha: jogo do app que ela atualiza}. Linha de fora = jogo novo.

    Dois jogos podem ter o mesmo nome (o app avisa, mas deixa): cada linha vai para o jogo de mesmo
    console e mesma situação, e duas linhas nunca vão para o mesmo jogo. Quem combina exatamente
    escolhe primeiro, para a ordem das linhas não mudar o resultado.
    """
    keys = [catalog.name_key(e["name"]) for e in entries]
    repeated = Counter(keys)

    def queue_group(item):
        return item["status"] in catalog.QUEUE_STATUSES

    def same_console(entry, row):
        return catalog.key(entry["console"]) == catalog.key(row["console"])

    rules = (
        lambda e, r, k: same_console(e, r) and queue_group(e) == queue_group(r),
        lambda e, r, k: same_console(e, r),
        # o nome só aparece uma vez na planilha, ou falta o console de um dos lados
        lambda e, r, k: repeated[k] == 1 or not e["console"] or not r["console"],
    )
    targets, used = {}, set()
    for rule in rules:
        for index, (entry, k) in enumerate(zip(entries, keys)):
            if index in targets:
                continue
            rows = [r for r in by_name.get(k, ()) if r["id"] not in used and rule(entry, r, k)]
            if rows:
                best = max(rows, key=lambda r: (r["status"] == entry["status"], queue_group(r) == queue_group(entry),
                                                r["status"] == "played", -r["id"]))
                targets[index] = best
                used.add(best["id"])
    return targets


def run_import(db, parsed: Parsed, overwrite=False, dry_run=False) -> dict:
    """Aplica a planilha ao banco. Com dry_run=True nada é gravado (serve de prévia).

    Regra padrão: jogos novos entram; nos que já existem, só os campos vazios são
    preenchidos e o status só avança (Jogando -> Zerado, nunca o contrário).
    Com overwrite=True os valores da planilha substituem os do app (células vazias
    da planilha nunca apagam nada). Capa e review nunca são apagadas.
    Gêneros e tipos da planilha antiga são convertidos para a lista padrão.
    """
    report = {"new": [], "updated": [], "unchanged": [], "top10": [], "achievements": [],
              "settings": [], "taxonomy": [], "warnings": list(parsed.warnings),
              "sheets": parsed.sheets, "replays": 0, "queue": []}
    taxonomy = store.load_taxonomy(db)
    before = {k: len(v) for k, v in (("consoles", taxonomy["consoles"]), ("genres", taxonomy["genres"]))}
    types_before = sum(len(v) for v in taxonomy["types"].values())
    # Listas da planilha: só o que não tem equivalente na lista padrão vira item novo.
    listed = [catalog.convert_genre(g, t, taxonomy["types"]) for g, ts in parsed.types.items() for t in ts]
    listed += [catalog.convert_genre(g, None, taxonomy["types"]) for g in parsed.genres]
    taxonomy = store.merge_into_taxonomy(taxonomy, parsed.consoles, [g for g, _ in listed], listed)
    for entry in parsed.entries:
        entry["console"] = catalog.canonical(entry["console"], taxonomy["consoles"])
        entry["genre"], entry["subgenre"] = catalog.convert_genre(entry["genre"], entry["subgenre"],
                                                                  taxonomy["types"])
        if entry["genre"]:
            entry["genre"] = catalog.canonical(entry["genre"], taxonomy["genres"])
        if entry["genre"] and entry["subgenre"]:
            entry["subgenre"] = catalog.canonical(entry["subgenre"], taxonomy["types"].get(entry["genre"], []))
    taxonomy = store.merge_into_taxonomy(
        taxonomy, [e["console"] for e in parsed.entries], [e["genre"] for e in parsed.entries],
        [(e["genre"], e["subgenre"]) for e in parsed.entries])
    added = []
    if len(taxonomy["consoles"]) > before["consoles"]:
        added.append(f"{len(taxonomy['consoles']) - before['consoles']} console(s)")
    if len(taxonomy["genres"]) > before["genres"]:
        added.append(f"{len(taxonomy['genres']) - before['genres']} gênero(s)")
    types_after = sum(len(v) for v in taxonomy["types"].values())
    if types_after > types_before:
        added.append(f"{types_after - types_before} tipo(s)")
    report["taxonomy"] = added
    store.save_taxonomy(db, taxonomy)

    by_name = {}
    for r in db.execute("SELECT * FROM games ORDER BY id"):
        by_name.setdefault(catalog.name_key(r["name"]), []).append(r)

    # Para favoritos e rejogadas vale o jogo jogado; para os Próximos, o que está na fila. O console
    # desempata quando há mais de um jogo com o mesmo nome.
    played_ids, queue_ids = {}, {}

    def remember(k, console, game_id, queued):
        ids = queue_ids if queued else played_ids
        ids[(k, catalog.key(console))] = game_id
        ids.setdefault(k, game_id)

    def find_id(name, console, queued=False):
        k = catalog.name_key(name)
        order = (queue_ids, played_ids) if queued else (played_ids, queue_ids)
        exact = (k, catalog.key(console))
        return next((ids[key] for key in (exact, k) for ids in order if key in ids), None)

    targets = _match_rows(parsed.entries, by_name)

    for index, entry in enumerate(parsed.entries):
        k = catalog.name_key(entry["name"])
        queued = entry["status"] in catalog.QUEUE_STATUSES
        row = targets.get(index)
        if row is None and by_name.get(k):
            taken = {catalog.key(r["console"]) for r in by_name[k]}
            if not entry["console"] or catalog.key(entry["console"]) in taken:
                # O nome já existe e já recebeu outra linha desta planilha (jogado e na fila ao mesmo tempo):
                # não cria um segundo jogo por conta própria.
                report["warnings"].append(f"“{entry['name']}” aparece em mais de uma aba; fiquei com a primeira.")
                continue
        if row is not None:
            remember(k, entry["console"], row["id"], queued)
        if row is None:
            data = {f: v for f, v in entry.items() if v is not None}
            when = entry["finished_on"] or entry["started_on"]
            stamp = f"{when}T12:00:00+00:00" if when else None
            game_id = store.insert_game(db, data, updated_at=stamp)
            store.sync_hundred_achievement(db, game_id)
            remember(k, entry["console"], game_id, queued)
            report["new"].append(entry["name"])
            continue

        changes = {}
        for fname in MERGE_FIELDS:
            new = entry.get(fname)
            if _empty(new):
                continue
            old = row[fname]
            if (overwrite and new != old) or _empty(old):
                if new != old:
                    changes[fname] = new
        if entry["status"] != row["status"]:
            moves_forward = catalog.STATUS_RANK[entry["status"]] > catalog.STATUS_RANK.get(row["status"], 0)
            if overwrite or moves_forward:
                changes["status"] = entry["status"]
        if changes:
            store.update_game(db, row["id"], changes)
            store.sync_hundred_achievement(db, row["id"])
            report["updated"].append((entry["name"], [FIELD_LABELS.get(f, f) for f in changes]))
        else:
            report["unchanged"].append(entry["name"])

    # Jogos que já estavam no app e não vieram na planilha também podem ser citados por ela.
    for k, rows in by_name.items():
        for r in sorted(rows, key=lambda r: (r["status"] != "played", r["id"])):
            queued = r["status"] in catalog.QUEUE_STATUSES
            if (k, catalog.key(r["console"])) not in (queue_ids if queued else played_ids):
                remember(k, r["console"], r["id"], queued)

    current_top = {r["position"]: r["id"] for r in store.get_top10(db)}
    top = dict(current_top)
    for position, name, console in parsed.top10:
        game_id = find_id(name, console)
        if game_id is None:
            report["warnings"].append(f"Favoritos: não achei “{name}” na biblioteca.")
            continue
        if top.get(position) == game_id:
            continue
        if game_id in top.values():
            if not overwrite:
                continue
            top = {p: g for p, g in top.items() if g != game_id}
        if position not in top or overwrite:
            top[position] = game_id
            report["top10"].append(f"{position}º {name}")
    if top != current_top:
        store.set_top10(db, top)

    known = {(catalog.key(r["title"]), r["achieved_on"]) for r in store.list_achievements(db)}
    for title, date in parsed.achievements:
        if (catalog.key(title), date) not in known:
            store.add_achievement(db, title, date)
            known.add((catalog.key(title), date))
            report["achievements"].append(title)

    goals = [(f"goal_{year}", str(count), f"meta de {year}") for year, count in sorted(parsed.goals.items())]
    for setting, value, label in [("journey_start", parsed.journey_start, "data de início da jornada"),
                                  ("note", parsed.note, "recadinho")] + goals:
        if value and (overwrite or not store.get_setting(db, setting)) and \
                store.get_setting(db, setting) != value:
            store.set_setting(db, setting, value)
            report["settings"].append(label)

    # Rejogadas: entram as que ainda não existem (mesmo jogo, mesmas datas e mesmo tempo).
    known_replays = {(r["game_id"], r["started_on"], r["finished_on"], r["playtime_seconds"])
                     for r in store.list_replays(db)}
    for replay in parsed.replays:
        game_id = find_id(replay["name"], replay.pop("game_console"))
        if game_id is None:
            report["warnings"].append(f"Rejogadas: não achei “{replay['name']}” na biblioteca.")
            continue
        mark = (game_id, replay["started_on"], replay["finished_on"], replay["playtime_seconds"])
        if mark in known_replays or not any(mark[1:]):
            continue
        replay["console"] = catalog.canonical(replay["console"], taxonomy["consoles"])
        store.add_replay(db, game_id, replay)
        known_replays.add(mark)
        report["replays"] += 1

    # Quem deixou de estar na fila sai de Próximos, como na edição normal (set_queue só aceita jogos da fila).
    store.set_queue(db, store.queue_ids(db))

    # Próximos: a ordem da planilha vale quando o app ainda não tem fila (ou quando a planilha manda).
    current_queue = store.queue_ids(db)
    if parsed.queue and (overwrite or not current_queue):
        wanted = [(find_id(name, console, queued=True), name)
                  for _place, name, console in sorted(parsed.queue, key=lambda item: item[:2])]
        ids = [game_id for game_id, _name in wanted if game_id]
        if ids and store.set_queue(db, ids + [g for g in current_queue if g not in ids]) != current_queue:
            queue = store.queue_ids(db)
            report["queue"] = [name for game_id, name in wanted if game_id in queue]

    if dry_run:
        db.rollback()
    else:
        db.commit()
    return report


# --------------------------------------------------------------------------
# Exportação
# --------------------------------------------------------------------------
HEADER_FILL = PatternFill("solid", fgColor="1F2430")
HEADER_FONT = Font(bold=True, color="FFFFFF")


def _fill(cell, hex_color):
    color = hex_color.lstrip("#").upper()
    cell.fill = PatternFill("solid", fgColor=color)
    cell.font = Font(bold=True, color=catalog.text_on(hex_color).lstrip("#"))


def _append(ws, values) -> None:
    """Acrescenta uma linha. Texto é sempre texto: "=1+1" não vira fórmula, e o que o .xlsx não aceita sai."""
    ws.append([ILLEGAL_CHARACTERS_RE.sub("", v) if isinstance(v, str) else v for v in values])
    for cell in ws[ws.max_row]:
        if cell.data_type == "f":
            cell.data_type = "s"
            cell.quotePrefix = True      # o Excel também continua tratando como texto se a célula for editada


def _sheet(wb, title, headers, rows, widths):
    ws = wb.create_sheet(title)
    ws.append(headers)
    for cell in ws[1]:
        cell.fill, cell.font = HEADER_FILL, HEADER_FONT
        cell.alignment = Alignment(vertical="center")
    for row in rows:
        _append(ws, row)
    for index, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(index)].width = width
    ws.freeze_panes = "B2"
    if ws.max_row > 1:
        ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{ws.max_row}"
    return ws


def _style_rows(ws, headers, games):
    cols = {h: i + 1 for i, h in enumerate(headers)}
    for offset, game in enumerate(games, start=2):
        for header in ("Iniciado", "Finalizado", "Abandonado em", "100%", "Começo", "Fim"):
            if header in cols:
                ws.cell(offset, cols[header]).number_format = "DD/MM/YYYY"
        if "100%" in cols and "hundred" in game.keys() and game["hundred"]:
            _fill(ws.cell(offset, cols["100%"]), "#F2C14E")
        for header in ("Tempo", "Duração", "Pós-zeramento"):
            if header in cols:
                ws.cell(offset, cols[header]).number_format = "[h]:mm:ss"
        for header in ("Console", "Onde joguei"):
            if header in cols and game["console"]:
                _fill(ws.cell(offset, cols[header]), catalog.console_color(game["console"]))
        if "Nota" in cols and game["score"]:
            _fill(ws.cell(offset, cols["Nota"]), catalog.score_color(game["score"]))
        if "Dif." in cols and game["difficulty"]:
            _fill(ws.cell(offset, cols["Dif."]), catalog.difficulty_color(game["difficulty"]))


def _date(iso):
    return datetime.date.fromisoformat(iso) if iso else None


def _time(seconds):
    return datetime.timedelta(seconds=seconds) if seconds else None


def _hundred(game):
    if not game["hundred"]:
        return None
    return _date(game["hundred_on"]) or "Sim"


def export_workbook(db) -> bytes:
    games = db.execute(
        "SELECT * FROM games ORDER BY COALESCE(started_on, finished_on, created_at), name COLLATE NOCASE"
    ).fetchall()
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    zerados = [g for g in games if g["status"] in ("played", "playing")]
    headers = ["Jogo", "Console", "Gênero", "Subgênero", "Iniciado", "Finalizado", "Tempo", "Nota", "Dif.",
               "Condição de zeramento", "100%", "Opinião", "Duração estimada", "Situação", "Pós-zeramento"]
    depois = store.post_totals(db)
    ws = _sheet(wb, "Jogos Zerados", headers, [
        [g["name"], g["console"], g["genre"], g["subgenre"], _date(g["started_on"]),
         _date(g["finished_on"]) if g["status"] == "played" else "-", _time(g["playtime_seconds"]),
         g["score"], g["difficulty"], g["completion"], _hundred(g), g["review"],
         catalog.fmt_duration(g["estimate_seconds"]) or None, catalog.STATUSES[g["status"]], _time(depois.get(g["id"]))]
        for g in zerados], [44, 14, 16, 20, 12, 12, 11, 7, 7, 34, 12, 50, 18, 12, 15])
    _style_rows(ws, headers, zerados)

    dropped = [g for g in games if g["status"] == "dropped"]
    headers = ["Jogo", "Console", "Gênero", "Subgênero", "Iniciado", "Abandonado em", "Tempo",
               "Motivo do abandono", "Nota", "Dif.", "Condição de zeramento", "Opinião"]
    ws = _sheet(wb, "Abandonados", headers, [
        [g["name"], g["console"], g["genre"], g["subgenre"], _date(g["started_on"]),
         _date(g["finished_on"]) or "-", _time(g["playtime_seconds"]), g["drop_reason"], g["score"],
         g["difficulty"], g["completion"], g["review"]]
        for g in dropped], [44, 14, 16, 20, 12, 13, 11, 50, 7, 7, 30, 50])
    _style_rows(ws, headers, dropped)

    waiting = [g for g in games if g["status"] in ("backlog", "wishlist")]
    place = store.queue_map(db)
    waiting.sort(key=lambda g: (place.get(g["id"], 99), catalog.INTEREST_RANK.get(g["interest"], 1)))
    headers = ["Jogo", "Situação", "Console", "Gênero", "Subgênero", "Duração estimada", "Vontade de jogar",
               "Próximos", "Iniciado", "Tempo", "Nota", "Dif.", "Anotações"]
    ws = _sheet(wb, "Na fila e desejos", headers, [
        [g["name"], catalog.STATUSES[g["status"]], g["console"], g["genre"], g["subgenre"],
         catalog.fmt_duration(g["estimate_seconds"]) or None,
         catalog.INTERESTS.get(g["interest"] or "") if g["interest"] else None, place.get(g["id"]),
         _date(g["started_on"]), _time(g["playtime_seconds"]), g["score"], g["difficulty"], g["review"]]
        for g in waiting], [44, 16, 14, 16, 20, 18, 17, 10, 12, 11, 7, 7, 50])
    _style_rows(ws, headers, waiting)

    endless = [g for g in games if g["status"] == catalog.ENDLESS]
    if endless:
        headers = ["Jogo", "Situação", "Console", "Gênero", "Subgênero", "Iniciado", "Finalizado", "Tempo", "Nota", "Dif.", "Opinião"]
        ws = _sheet(wb, "Infinitos", headers, [
            [g["name"], catalog.STATUSES[g["status"]], g["console"], g["genre"], g["subgenre"], _date(g["started_on"]),
             _date(g["finished_on"]), _time(g["playtime_seconds"]), g["score"], g["difficulty"], g["review"]] for g in endless],
            [44, 12, 14, 16, 20, 12, 12, 11, 7, 7, 50])
        _style_rows(ws, headers, endless)

    names = {g["id"]: (g["name"], g["console"]) for g in games}
    replays = [r for r in store.list_replays(db) if r["game_id"] in names]
    headers = ["Rejogada de", "Onde joguei", "Começo", "Fim", "Duração", "Anotação", "Console do jogo"]
    ws = _sheet(wb, "Rejogadas", headers, [
        [names[r["game_id"]][0], r["console"], _date(r["started_on"]), _date(r["finished_on"]),
         _time(r["playtime_seconds"]), r["note"], names[r["game_id"]][1]] for r in replays],
        [44, 14, 12, 12, 11, 60, 16])
    _style_rows(ws, headers, [{"console": r["console"], "score": None, "difficulty": None} for r in replays])

    panel = wb.create_sheet("Painel")
    panel.column_dimensions["A"].width = 52
    panel.column_dimensions["B"].width = 14
    bold = Font(bold=True)
    start = store.get_setting(db, "journey_start")
    panel.append(["MINHA LISTA DE JOGOS"])
    panel.append(["Criada em:", _date(start)])
    panel["B2"].number_format = "DD/MM/YYYY"
    for row in db.execute("SELECT key, value FROM settings WHERE key LIKE 'goal_%' ORDER BY key").fetchall():
        if str(row[1]).isdigit():
            panel.append([f"Meta de {row[0][5:]}:", int(row[1])])
    panel.append([])
    panel.append(["RECADINHO"])
    _append(panel, [store.get_setting(db, "note") or None])
    panel.append([])
    panel.append(["10 JOGOS FAVORITOS"])
    top = {r["position"]: (r["name"], r["console"]) for r in store.get_top10(db)}
    for position in range(1, 11):
        name, console = top.get(position, ("", None))
        _append(panel, [f"{position}. {name}".rstrip(), console])
    panel.append([])
    panel.append(["CONQUISTAS"])
    panel.append(["Conquista", "Data"])
    for a in store.list_achievements(db, kind="manual"):
        _append(panel, [a["title"], _date(a["achieved_on"])])
        panel.cell(panel.max_row, 2).number_format = "DD/MM/YYYY"
    for row in panel.iter_rows():
        for cell in row:
            if isinstance(cell.value, str) and cell.value.isupper():
                cell.font = bold

    # Listas salvas + tudo que os jogos usam (para as listas suspensas terem todos os valores).
    taxonomy = store.merge_into_taxonomy(
        store.load_taxonomy(db), [g["console"] for g in games], [g["genre"] for g in games],
        [(g["genre"], g["subgenre"]) for g in games])
    lists = wb.create_sheet("Listas")
    genres = taxonomy["genres"]
    _append(lists, ["Console", "Gênero", *genres])
    height = max([len(taxonomy["consoles"]), len(genres)] +
                 [len(taxonomy["types"].get(g, [])) for g in genres] or [0])
    for i in range(height):
        row = [taxonomy["consoles"][i] if i < len(taxonomy["consoles"]) else None,
               genres[i] if i < len(genres) else None]
        row += [taxonomy["types"].get(g, [])[i] if i < len(taxonomy["types"].get(g, [])) else None
                for g in genres]
        _append(lists, row)
    for cell in lists[1]:
        cell.font = bold

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
