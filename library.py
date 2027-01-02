"""Filtros, contagens e ordenação da Biblioteca.

Tudo é feito em Python sobre a lista de jogos (uma biblioteca pessoal tem centenas ou
poucos milhares de jogos), o que permite busca sem acento e contagens que respeitam os
outros filtros ativos: cada lista mostra só as opções que ainda têm jogos.
"""
from collections import Counter
from dataclasses import dataclass, field

import catalog

HOUR = 3600

# valor na URL -> (rótulo, teste sobre a nota)
SCORE_FILTERS = {
    "11": ("Jogo da vida (11)", lambda s: s == 11),
    "10+": ("10 ou mais", lambda s: bool(s) and s >= 10),
    "9+": ("9 ou mais", lambda s: bool(s) and s >= 9),
    "8+": ("8 ou mais", lambda s: bool(s) and s >= 8),
    "7+": ("7 ou mais", lambda s: bool(s) and s >= 7),
    "6-": ("6 ou menos", lambda s: bool(s) and s <= 6),
    "4-": ("4 ou menos", lambda s: bool(s) and s <= 4),
    "none": ("Sem nota", lambda s: not s),
}
TIME_FILTERS = {
    "0-2": ("Até 2h", lambda t: bool(t) and t <= 2 * HOUR),
    "2-10": ("De 2h a 10h", lambda t: bool(t) and 2 * HOUR < t <= 10 * HOUR),
    "10-30": ("De 10h a 30h", lambda t: bool(t) and 10 * HOUR < t <= 30 * HOUR),
    "30+": ("Mais de 30h", lambda t: bool(t) and t > 30 * HOUR),
    "none": ("Sem tempo", lambda t: not t),
}
HUNDRED_FILTERS = {
    "sim": ("Fiz 100%", lambda g: bool(g["hundred"])),
    "nao": ("Sem 100%", lambda g: not g["hundred"]),
}
# Duração estimada: as mesmas faixas usadas em "O que jogar agora".
ESTIMATE_FILTERS = {
    "curto": ("Curto (até 10h)", lambda t: bool(t) and t <= 10 * HOUR),
    "medio": ("Médio (de 10h a 30h)", lambda t: bool(t) and 10 * HOUR < t <= 30 * HOUR),
    "longo": ("Longo (mais de 30h)", lambda t: bool(t) and t > 30 * HOUR),
    "none": ("Sem estimativa", lambda t: not t),
}
INTEREST_FILTERS = {
    "high": ("Quero muito", lambda v: v == "high"),
    "normal": ("Quero jogar", lambda v: not v),
    "someday": ("Talvez um dia", lambda v: v == "someday"),
}


def estimate_band(seconds) -> str:
    """Faixa de uma duração estimada: curto, medio, longo ou none."""
    return next(k for k, (_label, test) in ESTIMATE_FILTERS.items() if test(seconds))


def _priority(game):
    """Ordem da fila: primeiro os "Próximos" (na ordem deles), depois pela vontade de jogar."""
    if game["status"] not in catalog.QUEUE_STATUSES:
        return None
    return (game.get("queue_pos") or 99, catalog.INTEREST_RANK.get(game["interest"], 1))
NONE = "none"
STATUS_ORDER = {"playing": 0, "played": 1, "dropped": 2, "backlog": 3, "wishlist": 4, "endless": 5}

# chave -> (rótulo, função que dá o valor para ordenar ou None, decrescente por padrão?)
SORTS = {
    "updated": ("Última alteração", lambda g: g["updated_at"] or None, True),
    "finished": ("Término", lambda g: g["finished_on"], True),
    "started": ("Início", lambda g: g["started_on"], True),
    "name": ("Nome", lambda g: catalog.key(g["name"]), False),
    "score": ("Nota", lambda g: g["score"], True),
    "playtime": ("Tempo jogado", lambda g: g["playtime_seconds"], True),
    "difficulty": ("Dificuldade", lambda g: catalog.DIFFICULTY_RANK.get(g["difficulty"]), True),
    "console": ("Console", lambda g: catalog.key(g["console"]) or None, False),
    "genre": ("Gênero", lambda g: (catalog.key(g["genre"]), catalog.key(g["subgenre"])) if g["genre"] else None,
              False),
    "status": ("Situação", lambda g: STATUS_ORDER.get(g["status"], 9), False),
    "created": ("Adicionado em", lambda g: g["created_at"] or None, True),
    "estimate": ("Duração estimada", lambda g: g["estimate_seconds"], False),
    "priority": ("Prioridade da fila", _priority, False),
}
DEFAULT_SORT = "updated"
QUEUE_SORT = "priority"      # ordem padrão das abas Na fila e Lista de desejos
FILTER_NAMES = ("q", "console", "genre", "sub", "score", "diff", "time", "year", "hundred", "est", "interest")
# Filtros do painel "Filtros" (a busca fica na caixa do topo).
PANEL_FILTERS = ("console", "genre", "sub", "score", "diff", "time", "year", "hundred", "est", "interest")
FILTER_TITLES = {"console": "Console", "genre": "Gênero", "sub": "Subgênero", "score": "Nota",
                 "diff": "Dificuldade", "time": "Tempo jogado", "year": "Ano de término", "hundred": "100%",
                 "est": "Duração estimada", "interest": "Vontade de jogar"}
# Filtros que só fazem sentido em algumas abas (nas outras, o painel não mostra).
FILTER_TABS = {"est": ("backlog", "wishlist", "playing"), "interest": ("backlog", "wishlist")}


@dataclass
class Option:
    value: str
    label: str
    count: int
    selected: bool = False


@dataclass
class Result:
    games: list
    filters: dict                      # filtros válidos e ativos (sem os vazios)
    sort: str
    desc: bool
    counts: dict                       # jogos por status, respeitando os outros filtros
    total: int                         # jogos na biblioteca
    tab_total: int                     # jogos na aba atual, sem os outros filtros
    options: dict = field(default_factory=dict)

    @property
    def filtered(self) -> bool:
        """Algum filtro além da aba de status."""
        return any(self.filters.get(name) for name in FILTER_NAMES)

    @property
    def panel_count(self) -> int:
        """Quantos filtros do painel estão ativos (o número no botão "Filtros")."""
        return sum(1 for name in PANEL_FILTERS if self.filters.get(name))

    def chips(self) -> list:
        """Etiquetas dos filtros ativos. `remove` são os parâmetros que somem ao tirar a etiqueta."""
        out = []
        for name in FILTER_NAMES:
            value = self.filters.get(name)
            if not value:
                continue
            label = next((o.label for o in self.options.get(name, []) if o.value == value), value)
            if name == "q":
                label = f"Busca: “{value}”"
            elif name == "year":
                label = f"Terminados em {value}"
            elif name == "score":
                label = f"Nota: {SCORE_FILTERS[value][0].lower()}" if value != "11" else "Jogo da vida"
            elif name == "time":
                label = f"Tempo: {TIME_FILTERS[value][0].lower()}"
            elif name == "diff" and value == NONE:
                label = "Sem dificuldade"
            elif name == "sub" and value == NONE:
                label = "Sem subgênero"
            elif name == "est":
                label = "Duração: " + ESTIMATE_FILTERS[value][0].lower() if value != NONE else "Sem estimativa"
            elif name == "interest":
                label = INTEREST_FILTERS[value][0]
            remove = ("genre", "sub") if name == "genre" else (name,)
            out.append({"name": name, "label": label, "remove": remove})
        return out


def read_filters(args, statuses) -> dict:
    """Valida os parâmetros da URL. Valores desconhecidos são ignorados."""
    get = lambda name: " ".join(str(args.get(name, "") or "").split())  # noqa: E731
    f = {
        "status": get("status") if get("status") in statuses else "",
        "q": get("q")[:100],
        "console": get("console")[:60],
        "genre": get("genre")[:60],
        "sub": get("sub")[:60],
        "score": get("score") if get("score") in SCORE_FILTERS else "",
        "diff": get("diff") if get("diff") in catalog.DIFFICULTIES or get("diff") == NONE else "",
        "time": get("time") if get("time") in TIME_FILTERS else "",
        "year": get("year") if get("year").isdigit() and len(get("year")) == 4 else "",
        "hundred": get("hundred") if get("hundred") in HUNDRED_FILTERS else "",
        "est": get("est") if get("est") in ESTIMATE_FILTERS else "",
        "interest": get("interest") if get("interest") in INTEREST_FILTERS else "",
    }
    if not f["genre"]:
        f["sub"] = ""  # subgênero só faz sentido dentro de um gênero
    return {k: v for k, v in f.items() if v}


def _tester(name, value):
    if name == "status":
        return lambda g: g["status"] == value
    if name == "q":
        wanted = catalog.search_key(value)
        if not wanted:  # só pontuação: procura o texto literal
            literal = value.casefold()
            return lambda g: literal in (g["name"] or "").casefold()
        return lambda g: wanted in catalog.search_key(g["name"])
    if name in ("console", "genre"):
        wanted = catalog.key(value)
        return lambda g: catalog.key(g[name]) == wanted
    if name == "sub":
        if value == NONE:
            return lambda g: not g["subgenre"]
        wanted = catalog.key(value)
        return lambda g: catalog.key(g["subgenre"]) == wanted
    if name == "score":
        test = SCORE_FILTERS[value][1]
        return lambda g: test(g["score"])
    if name == "diff":
        if value == NONE:
            return lambda g: not g["difficulty"]
        return lambda g: g["difficulty"] == value
    if name == "time":
        test = TIME_FILTERS[value][1]
        return lambda g: test(g["playtime_seconds"])
    if name == "year":
        return lambda g: (g["finished_on"] or "")[:4] == value
    if name == "hundred":
        return HUNDRED_FILTERS[value][1]
    if name == "est":
        test = ESTIMATE_FILTERS[value][1]
        return lambda g: g["status"] in FILTER_TABS["est"] and test(g["estimate_seconds"])
    if name == "interest":
        test = INTEREST_FILTERS[value][1]
        return lambda g: g["status"] in catalog.QUEUE_STATUSES and test(g["interest"])
    raise KeyError(name)


def _apply(games, testers, skip=()):
    skip = (skip,) if isinstance(skip, str) else skip
    active = [test for name, test in testers.items() if name not in skip]
    return [g for g in games if all(test(g) for test in active)]


def sort_games(games, sort, desc):
    _label, value_of, _default = SORTS[sort]
    by_name = sorted(games, key=lambda g: catalog.key(g["name"]))
    present = [g for g in by_name if value_of(g) is not None]
    missing = [g for g in by_name if value_of(g) is None]
    present.sort(key=value_of, reverse=desc)  # estável: empates continuam em ordem de nome
    return present + missing  # sem valor fica sempre no fim


def _ordered(counter, preferred=()):
    """Valores na ordem da lista padrão; os personalizados depois, em ordem alfabética."""
    rank = {catalog.key(v): i for i, v in enumerate(preferred)}
    return sorted(counter, key=lambda v: (rank.get(catalog.key(v), len(rank)), catalog.key(v)))


def run(rows, args, statuses, genre_order=(), subgenre_order=None, queue=None) -> Result:
    """`queue`: {id do jogo: posição em "Próximos"} (entra em cada jogo como queue_pos)."""
    games = [dict(r) for r in rows]
    for game in games:
        game["queue_pos"] = (queue or {}).get(game["id"], 0)
    filters = read_filters(args, statuses)
    default_sort = QUEUE_SORT if filters.get("status") in catalog.QUEUE_STATUSES else DEFAULT_SORT
    sort = args.get("sort") if args.get("sort") in SORTS else default_sort
    direction = args.get("dir")
    desc = SORTS[sort][2] if direction not in ("asc", "desc") else direction == "desc"
    testers = {name: _tester(name, value) for name, value in filters.items()}
    # os infinitos só aparecem na aba deles e quando se procura um nome: a lista "Todos" é a dos jogos que têm fim
    everyone = games
    if not filters.get("q") and filters.get("status") != catalog.ENDLESS:
        games = [g for g in games if g["status"] != catalog.ENDLESS]

    shown = sort_games(_apply(games, testers), sort, desc)
    in_scope = _apply(everyone, testers, skip="status")
    counts = Counter(g["status"] for g in in_scope)
    status = filters.get("status")
    tab_total = sum(1 for g in games if not status or g["status"] == status)
    result = Result(games=shown, filters=filters, sort=sort, desc=desc, counts=dict(counts),
                    total=len(games), tab_total=tab_total)

    def facet(name, pairs):
        chosen = filters.get(name, "")
        options = [Option(value, label, count, value == chosen) for value, label, count in pairs
                   if count or value == chosen]
        if chosen and not any(o.selected for o in options):
            options.append(Option(chosen, chosen, 0, True))
        result.options[name] = options

    pool = _apply(games, testers, skip="console")
    c = Counter(g["console"] for g in pool if g["console"])
    facet("console", [(v, v, c[v]) for v in sorted(c, key=catalog.key)])

    pool = _apply(games, testers, skip=("genre", "sub"))
    c = Counter(g["genre"] for g in pool if g["genre"])
    facet("genre", [(v, v, c[v]) for v in _ordered(c, genre_order)])

    if filters.get("genre"):
        pool = _apply(games, testers, skip="sub")
        c = Counter(g["subgenre"] for g in pool if g["subgenre"])
        order = (subgenre_order or {}).get(filters["genre"], [])
        pairs = [(v, v, c[v]) for v in _ordered(c, order)]
        pairs.append((NONE, "Sem subgênero", sum(1 for g in pool if not g["subgenre"])))
        facet("sub", pairs)
    else:
        result.options["sub"] = []

    pool = _apply(games, testers, skip="score")
    facet("score", [(k, label, sum(1 for g in pool if test(g["score"])))
                    for k, (label, test) in SCORE_FILTERS.items()])

    pool = _apply(games, testers, skip="diff")
    c = Counter(g["difficulty"] for g in pool)
    facet("diff", [(code, f"{code} · {meta[0]}", c.get(code, 0)) for code, meta in catalog.DIFFICULTIES.items()]
          + [(NONE, "Sem dificuldade", c.get(None, 0) + c.get("", 0))])

    pool = _apply(games, testers, skip="time")
    facet("time", [(k, label, sum(1 for g in pool if test(g["playtime_seconds"])))
                   for k, (label, test) in TIME_FILTERS.items()])

    pool = _apply(games, testers, skip="year")
    c = Counter((g["finished_on"] or "")[:4] for g in pool if g["finished_on"])
    facet("year", [(y, y, c[y]) for y in sorted(c, reverse=True)])

    pool = _apply(games, testers, skip="hundred")
    facet("hundred", [(k, label, sum(1 for g in pool if test(g))) for k, (label, test) in HUNDRED_FILTERS.items()])

    pool = [g for g in _apply(games, testers, skip="est") if g["status"] in FILTER_TABS["est"]]
    facet("est", [(k, label, sum(1 for g in pool if test(g["estimate_seconds"])))
                  for k, (label, test) in ESTIMATE_FILTERS.items()])

    pool = [g for g in _apply(games, testers, skip="interest") if g["status"] in catalog.QUEUE_STATUSES]
    facet("interest", [(k, label, sum(1 for g in pool if test(g["interest"])))
                       for k, (label, test) in INTEREST_FILTERS.items()])
    return result


def neighbors(games, game_id):
    """Jogo anterior e próximo de `game_id` numa lista já filtrada e ordenada."""
    ids = [g["id"] for g in games]
    if game_id not in ids:
        return None
    i = ids.index(game_id)
    return {"prev": games[i - 1] if i > 0 else None, "next": games[i + 1] if i + 1 < len(games) else None,
            "position": i + 1, "total": len(games)}
