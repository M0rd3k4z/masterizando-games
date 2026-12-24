"""Resumos e números do Backlog Local: diário, resumo do ano, medalhas, mapa de
atividade, saldo da fila, jogos parados e a sugestão de "O que jogar agora".

Funções puras: recebem as linhas do banco (jogos, rejogadas, atividade) e devolvem
dicionários e listas simples. Quem monta os cartões com capa é o servico.py.
"""
import random
from collections import Counter
from datetime import date, timedelta

import catalog
import library

STALLED_DAYS = 60      # "jogando" sem mexer há tanto tempo vira "parado"
QUEUE = catalog.QUEUE_STATUSES

KIND_LABELS = {"finished": "Zerou", "started": "Começou", "dropped": "Abandonou",
               "hundred": "Fez 100%", "replay": "Rejogou", "session": "Jogou"}
KIND_FILTERS = {"": "Tudo", "finished": "Zerados", "started": "Começados", "dropped": "Abandonados",
                "hundred": "100%", "replay": "Rejogadas", "session": "Vezes que joguei"}
_KIND_ORDER = {"finished": 0, "hundred": 1, "replay": 2, "dropped": 3, "session": 4, "started": 5}


def _year(value) -> str:
    return (value or "")[:4]


def total_seconds(rows, replays=()) -> int:
    """Tempo jogado somando os jogos e as rejogadas."""
    return sum(r["playtime_seconds"] or 0 for r in rows) + sum(r["playtime_seconds"] or 0 for r in replays)


# --------------------------------------------------------------------------
# Diário
# --------------------------------------------------------------------------
def events(rows, replays=(), sessions=()) -> list:
    """Tudo o que tem data: começou, zerou, abandonou, fez 100%, rejogou e jogou (uma vez por jogo e dia)."""
    by_id = {r["id"]: r for r in rows}
    out = []
    for r in rows:
        if r["started_on"] and r["started_on"] != r["finished_on"]:
            out.append({"date": r["started_on"], "kind": "started", "game": r})
        if r["finished_on"] and r["status"] in ("played", "dropped"):
            out.append({"date": r["finished_on"], "kind": "finished" if r["status"] == "played" else "dropped",
                        "game": r})
        if r["hundred"] and r["hundred_on"]:
            out.append({"date": r["hundred_on"], "kind": "hundred", "game": r})
    for replay in replays:
        game = by_id.get(replay["game_id"])
        when = replay["finished_on"] or replay["started_on"]
        if game is not None and when:
            out.append({"date": when, "kind": "replay", "game": game, "replay": replay})
    days = Counter()
    for session in sessions:
        days[session["day"], session["game_id"]] += session["seconds"]
    for (day, game_id), seconds in days.items():
        if game_id in by_id:
            out.append({"date": day, "kind": "session", "game": by_id[game_id], "seconds": seconds})
    return out


def diary(rows, replays=(), year=None, kind="", today=None, sessions=()) -> dict:
    """Entradas do diário de um ano, da mais nova para a mais velha, com o resumo de cada mês."""
    today = today or date.today()
    everything = events(rows, replays, sessions)
    years = sorted({_year(e["date"]) for e in everything}, reverse=True)
    chosen = str(year) if year and str(year) in years else (years[0] if years else str(today.year))
    in_year = [e for e in everything if _year(e["date"]) == chosen]
    kind = kind if kind in KIND_LABELS else ""
    selected = [e for e in in_year if not kind or e["kind"] == kind]
    selected.sort(key=lambda e: catalog.key(e["game"]["name"]))
    selected.sort(key=lambda e: _KIND_ORDER[e["kind"]])
    selected.sort(key=lambda e: e["date"], reverse=True)
    months = {}
    for e in in_year:
        entry = months.setdefault(e["date"][:7], {"counts": Counter(), "seconds": 0, "played": 0})
        entry["counts"][e["kind"]] += 1
        if e["kind"] in ("finished", "dropped"):
            entry["seconds"] += e["game"]["playtime_seconds"] or 0
        elif e["kind"] == "replay":
            entry["seconds"] += e["replay"]["playtime_seconds"] or 0
        elif e["kind"] == "session":        # à parte: esse tempo já está no total do jogo
            entry["played"] += e["seconds"]
    return {"years": years, "year": chosen, "kind": kind, "entries": selected, "months": months,
            "counts": Counter(e["kind"] for e in in_year)}


def month_summary(counts, seconds, played=0) -> str:
    """"3 zerados, 1 abandonado, 42h" para o cabeçalho de um mês do diário."""
    parts = []
    if counts.get("finished"):
        parts.append(catalog.plural(counts["finished"], "zerado", "zerados"))
    if counts.get("hundred"):
        parts.append(f"{counts['hundred']} com 100%")
    if counts.get("replay"):
        parts.append(catalog.plural(counts["replay"], "rejogada", "rejogadas"))
    if counts.get("dropped"):
        parts.append(catalog.plural(counts["dropped"], "abandonado", "abandonados"))
    if counts.get("started"):
        parts.append(catalog.plural(counts["started"], "começado", "começados"))
    if seconds:
        parts.append(catalog.fmt_hours(seconds))
    if played:
        parts.append(f"{catalog.fmt_hms(played)} jogando")
    return ", ".join(parts)


# --------------------------------------------------------------------------
# Resumo do ano
# --------------------------------------------------------------------------
def summary_years(rows, replays=()) -> list:
    return sorted({_year(e["date"]) for e in events(rows, replays)}, reverse=True)


def year_summary(rows, replays, year) -> dict:
    y = str(year)
    finished = sorted((r for r in rows if r["status"] == "played" and _year(r["finished_on"]) == y),
                      key=lambda r: (r["finished_on"], catalog.key(r["name"])))
    dropped = [r for r in rows if r["status"] == "dropped" and _year(r["finished_on"]) == y]
    started = [r for r in rows if _year(r["started_on"]) == y]
    hundred = [r for r in rows if r["hundred"] and _year(r["hundred_on"]) == y]
    again = [r for r in replays if _year(r["finished_on"] or r["started_on"]) == y]
    seconds = total_seconds(finished, again) + total_seconds(dropped)
    scores = [r["score"] for r in finished if r["score"]]
    months = [0] * 12
    for r in finished:
        months[int(r["finished_on"][5:7]) - 1] += 1
    timed = [r for r in finished if r["playtime_seconds"]]
    best = sorted((r for r in finished if r["score"]), key=lambda r: r["finished_on"], reverse=True)
    best.sort(key=lambda r: r["score"], reverse=True)
    busiest = max(range(12), key=lambda m: months[m]) if finished else None
    return {
        "year": y, "finished": finished, "dropped": dropped, "started": started, "hundred": hundred,
        "replays": again, "seconds": seconds,
        "avg": sum(scores) / len(scores) if scores else None,
        "months": months, "busiest": busiest,
        "genres": Counter(r["genre"] for r in finished if r["genre"]).most_common(5),
        "consoles": Counter(r["console"] for r in finished if r["console"]).most_common(5),
        "best": best[:5],
        "longest": max(timed, key=lambda r: r["playtime_seconds"], default=None),
        "shortest": min(timed, key=lambda r: r["playtime_seconds"], default=None),
        "first": finished[0] if finished else None,
        "last": finished[-1] if finished else None,
    }


# --------------------------------------------------------------------------
# Medalhas
# --------------------------------------------------------------------------
TIERS = ("", "Bronze", "Prata", "Ouro")
# chave, nome, ícone, o que conta, metas de bronze/prata/ouro
MEDALS = (
    ("zerador", "Zerador", "trophy", "Jogos zerados", (10, 50, 100)),
    ("perfeccionista", "Perfeccionista", "gem", "Jogos em que você fez 100%", (1, 10, 25)),
    ("maratonista", "Maratonista", "timer", "Horas jogadas no total", (100, 500, 1000)),
    ("critico", "Crítico", "star", "Jogos que receberam nota", (10, 50, 100)),
    ("explorador", "Explorador", "compass", "Gêneros diferentes entre os zerados", (5, 10, 15)),
    ("multiplataforma", "Multiplataforma", "gamepad-2", "Consoles diferentes entre os zerados", (3, 6, 10)),
    ("persistente", "Persistente", "mountain", "Horas no seu jogo mais longo", (30, 60, 100)),
    ("velocista", "Velocista", "zap", "Jogos zerados num mesmo mês", (3, 5, 8)),
    ("veterano", "Veterano", "calendar-check", "Anos registrando os seus jogos", (1, 3, 5)),
    ("fila", "Fila em dia", "list-checks", "Jogos que saíram da fila e foram começados", (5, 20, 50)),
    ("desapegado", "Desapegado", "feather", "Jogos abandonados (largar também é decidir)", (1, 5, 15)),
    ("de-novo", "De novo!", "repeat", "Rejogadas registradas", (1, 5, 15)),
)


def medal_values(rows, replays=(), activity=(), journey_start=None, today=None) -> dict:
    today = today or date.today()
    played = [r for r in rows if r["status"] == "played"]
    per_month = Counter(r["finished_on"][:7] for r in played if r["finished_on"])
    longest = max((r["playtime_seconds"] or 0 for r in rows), default=0)
    start = journey_start or min((catalog.local_day(r["created_at"]) or "9999" for r in rows), default=None)
    try:
        years = (today - date.fromisoformat(start)).days // 365 if start else 0
    except ValueError:
        years = 0
    left_queue = {a["game_id"] or a["game_name"] for a in activity
                  if a["kind"] == "status" and a["from_status"] in QUEUE and a["to_status"] in ("playing", "played")}
    return {
        "zerador": len(played),
        "perfeccionista": sum(1 for r in rows if r["hundred"]),
        "maratonista": total_seconds(rows, replays) // 3600,
        "critico": sum(1 for r in rows if r["score"]),
        "explorador": len({catalog.key(r["genre"]) for r in played if r["genre"]}),
        "multiplataforma": len({catalog.key(r["console"]) for r in played if r["console"]}),
        "persistente": longest // 3600,
        "velocista": max(per_month.values(), default=0),
        "veterano": max(0, years),
        "fila": len(left_queue),
        "desapegado": sum(1 for r in rows if r["status"] == "dropped"),
        "de-novo": len(replays),
    }


def medals(rows, replays=(), activity=(), journey_start=None, today=None) -> list:
    values = medal_values(rows, replays, activity, journey_start, today)
    out = []
    for key, name, icon, what, goals in MEDALS:
        value = values[key]
        tier = sum(1 for goal in goals if value >= goal)
        target = goals[tier] if tier < len(goals) else None
        out.append({
            "key": key, "name": name, "icon": icon, "what": what, "value": value,
            "tier": tier, "tierName": TIERS[tier], "goals": list(goals), "next": target or 0,
            "pct": 100 if target is None else round(min(value / target, 1) * 100),
            "progress": f"{value} de {target}" if target else f"{value} (completa)",
        })
    return out


# --------------------------------------------------------------------------
# Mapa de atividade (últimas semanas)
# --------------------------------------------------------------------------
def activity_days(rows, replays=(), activity=(), sessions=()) -> Counter:
    """Quantos jogos diferentes tiveram alguma coisa em cada dia."""
    pairs = set()
    for r in rows:
        for field in ("started_on", "finished_on", "hundred_on"):
            if r[field]:
                pairs.add((r[field], r["id"]))
    for r in replays:
        for field in ("started_on", "finished_on"):
            if r[field]:
                pairs.add((r[field], r["game_id"]))
    for a in activity:
        if a["kind"] != "removed":
            pairs.add((a["day"], a["game_id"] or a["game_name"]))
    pairs |= {(s["day"], s["game_id"]) for s in sessions}
    return Counter(day for day, _game in pairs)


def heatmap(rows, replays=(), activity=(), today=None, weeks=26, sessions=()) -> dict:
    today = today or date.today()
    counts = activity_days(rows, replays, activity, sessions)
    sunday = today - timedelta(days=(today.weekday() + 1) % 7)      # a semana começa no domingo
    first = sunday - timedelta(weeks=weeks - 1)
    grid, labels, active, last_month = [], [], 0, None
    for w in range(weeks):
        column = []
        for d in range(7):
            day = first + timedelta(days=w * 7 + d)
            count = counts.get(day.isoformat(), 0) if day <= today else 0
            level = 0 if not count else 1 if count == 1 else 2 if count == 2 else 3 if count <= 4 else 4
            active += 1 if count else 0
            column.append({"d": catalog.fmt_date(day.isoformat()), "c": count, "level": level, "future": day > today})
        month = (first + timedelta(days=w * 7 + 6)).month           # o mês em que a semana termina
        if month != last_month:
            labels.append({"week": w, "text": catalog.MONTHS_SHORT[month - 1]})
            last_month = month
        grid.append(column)
    return {"weeks": grid, "labels": labels, "activeDays": active}


# --------------------------------------------------------------------------
# Fila: saldo (entradas e saídas), parados e números
# --------------------------------------------------------------------------
def _months_back(today, count) -> list:
    keys, year, month = [], today.year, today.month
    for _ in range(count):
        keys.append(f"{year:04d}-{month:02d}")
        month -= 1
        if month == 0:
            year, month = year - 1, 12
    return list(reversed(keys))


def queue_balance(rows, activity=(), today=None, months=6) -> dict:
    """Quantos jogos entraram na fila e quantos saíram dela em cada um dos últimos meses."""
    today = today or date.today()
    entries, exits = Counter(), Counter()
    logged = set()
    for a in activity:
        month = a["day"][:7]
        was, now = a["from_status"] in QUEUE, a["to_status"] in QUEUE
        if a["kind"] == "added" and now:
            entries[month] += 1
            logged.add(a["game_id"])
        elif a["kind"] == "status" and now and not was:
            entries[month] += 1
            logged.add(a["game_id"])
        elif a["kind"] == "status" and was and not now:
            exits[month] += 1
        elif a["kind"] == "removed" and was:
            exits[month] += 1
    for r in rows:   # jogos de antes do registro que ainda estão na fila: entraram quando foram adicionados
        if r["status"] in QUEUE and r["id"] not in logged:
            day = catalog.local_day(r["created_at"])
            if day:
                entries[day[:7]] += 1
    keys = _months_back(today, months)
    series = [{"key": k, "label": catalog.MONTHS_SHORT[int(k[5:7]) - 1], "in": entries[k], "out": exits[k]}
              for k in keys]
    return {"months": series, "in": sum(m["in"] for m in series), "out": sum(m["out"] for m in series),
            "peak": max([1] + [max(m["in"], m["out"]) for m in series])}


def stalled(rows, today=None, days=STALLED_DAYS) -> list:
    """Jogos "jogando" que não são mexidos há `days` dias: [(jogo, dias parado)], do mais parado ao menos."""
    today = today or date.today()
    out = []
    for r in rows:
        if r["status"] != "playing":
            continue
        last = max(filter(None, [catalog.local_day(r["updated_at"]), r["started_on"]]), default=None)
        try:
            idle = (today - date.fromisoformat(last)).days if last else 0
        except ValueError:
            idle = 0
        if idle >= days:
            out.append((r, idle))
    out.sort(key=lambda item: -item[1])
    return out


def queue_numbers(rows, today=None) -> dict:
    """Números da fila. Quem está em "talvez um dia" fica fora dos totais."""
    today = today or date.today()
    waiting = [r for r in rows if r["status"] in QUEUE]
    active = [r for r in waiting if r["interest"] != "someday"]
    backlog = [r for r in active if r["status"] == "backlog"]
    bands = Counter(library.estimate_band(r["estimate_seconds"]) for r in active)
    year_ago = (today - timedelta(days=365)).isoformat()
    pace = sum(1 for r in rows if r["status"] == "played" and (r["finished_on"] or "") >= year_ago)
    oldest = sorted(active, key=lambda r: r["created_at"] or "")[:5]
    return {
        "backlog": len(backlog), "wishlist": len(active) - len(backlog), "someday": len(waiting) - len(active),
        "high": sum(1 for r in active if r["interest"] == "high"),
        "seconds": sum(r["estimate_seconds"] or 0 for r in backlog),
        "estimated": sum(1 for r in backlog if r["estimate_seconds"]),
        "bands": {k: bands.get(k, 0) for k in library.ESTIMATE_FILTERS},
        "consoles": Counter(r["console"] for r in active if r["console"]).most_common(8),
        "pace": pace,
        "paceMonths": round(len(backlog) / pace * 12) if pace and backlog else 0,
        "oldest": oldest,
    }


# --------------------------------------------------------------------------
# O que jogar agora
# --------------------------------------------------------------------------
def _remaining(row):
    """Para quem já começou, o que falta da duração estimada; para a fila, a estimativa inteira."""
    estimate = row["estimate_seconds"]
    if estimate and row["status"] == "playing" and row["playtime_seconds"]:
        return max(estimate - row["playtime_seconds"], 15 * 60)
    return estimate


def suggestion_pool(rows, sources=("backlog", "playing"), band="", genre="", exclude=()) -> list:
    wanted = catalog.key(genre)
    pool = []
    for r in rows:
        if r["status"] not in sources or r["id"] in exclude:
            continue
        if r["status"] in QUEUE and r["interest"] == "someday":
            continue
        if band and library.estimate_band(_remaining(r)) != band:
            continue
        if wanted and catalog.key(r["genre"]) != wanted:
            continue
        pool.append(r)
    return pool


def suggest(rows, queue=None, sources=("backlog", "playing"), band="", genre="", exclude=(), rng=None, today=None):
    """Sorteia um jogo, com mais peso para os "Próximos", para o que você quer muito e para o já começado.

    Devolve {"game": linha, "why": por que esse, "pool": quantos concorriam} ou None se ninguém serve.
    """
    rng = rng or random
    today = today or date.today()
    queue = queue or {}
    pool = suggestion_pool(rows, sources, band, genre, exclude)
    if not pool:
        return None
    weights = []
    for r in pool:
        weight = 1.0
        position = queue.get(r["id"])
        if position:
            weight += 7 - min(position, 5)
        if r["status"] == "playing":
            weight += 2
        if r["interest"] == "high":
            weight *= 2
        if r["status"] == "wishlist":
            weight *= 0.5
        weights.append(weight)
    chosen = rng.choices(pool, weights=weights, k=1)[0]
    position = queue.get(chosen["id"])
    if position:
        why = f"Está em {position}º nos seus próximos."
    elif chosen["status"] == "playing":
        why = "Você já começou este. Que tal continuar?"
    elif chosen["interest"] == "high":
        why = "Você marcou que quer muito jogar."
    elif band and band != "none":
        why = "Cabe no tempo que você tem."
    else:
        day = catalog.local_day(chosen["created_at"])
        try:
            waiting = (today - date.fromisoformat(day)).days if day else 0
        except ValueError:
            waiting = 0
        where = "na lista de desejos" if chosen["status"] == "wishlist" else "na fila"
        why = f"Está {where} {catalog.fmt_ago(waiting)}." if waiting > 30 else "Saiu no sorteio."
    return {"game": chosen, "why": why, "pool": len(pool)}
