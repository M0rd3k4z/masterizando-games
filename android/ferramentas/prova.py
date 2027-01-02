#!/usr/bin/env python3
"""Prova real: sorteia ações com jogos inventados, faz cada uma nas regras do computador e anota o resultado.

O teste em Kotlin (ProvaReal.kt) começa do mesmo banco, repete as ações e tem de chegar ao mesmo lugar.
Uso: python android/ferramentas/prova.py PASTA [SEMENTE]
"""
import json
import os
import random
import shutil
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / "vendor"), str(RAIZ / "testes")]
PASTA, SEMENTE = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 1
PASTA.mkdir(parents=True, exist_ok=True)
os.environ["BACKLOG_DATA_DIR"] = tempfile.mkdtemp()
import catalog as c  # noqa: E402
import library  # noqa: E402
import resumos  # noqa: E402
import servico  # noqa: E402
import store  # noqa: E402

R = random.Random(SEMENTE)
HOJE = date.today()
relogio = [datetime.now(timezone.utc).replace(hour=12, minute=0, second=0, microsecond=0)]
store.now_iso = lambda: relogio[0].isoformat(timespec="seconds")

PEDACOS = ["Céu", "Maré", "Dragão", "Guitar Hero", "ll", "III", "IV", "Ação!", "Ñandú", "Straße", "ΣΙΣΥΦΟΣ", "Йога", "ドラゴン", "ﬁm", "2", "vii", "—", "É", "  ", "Noite", "R-Type",
           "O Último", "x", "Ⅳ", "½", "Lua/Sol", "“Aspas”", "l'été", "ß", "İstanbul", "naïve"]
CONSOLES = ["PS5", "pc", "Snes / SFC", "Console Inventado", "SWITCH 1/2", "ps 5", "Mega Drive", "Órbita", ""]
GENEROS = [("RPG", "JRPG"), ("ação", "Furtivo"), ("Tiro", "fps"), ("Inventado", "Sub novo"), ("Plataforma", ""), ("", ""), ("Luta", "2D"), ("luta", "Terror"), ("Puzzle", "Blocos")]
TEMPOS = ["", "12:34:56", "1h17", "2,5", "45min", "30s", "1:77", "abc", "0", "10h", "31", "100000h", "3h 5min", "1h", "2h 3m 4s", "999999"]
DATAS = ["", "hoje", "05/01/2024", "7/11/25", "31/02/2024", "01012020", "2023-12-31", "1/1/49", "32/1/2020", "15.03.2025", "9-9-2022", "1949-01-01"]


def nome():
    return " ".join(R.choice(PEDACOS) for _ in range(R.randint(1, 3))) + R.choice(["", "", f" {R.randint(1, 40)}"])


def dia():
    return (HOJE - timedelta(days=R.randint(0, 900))).isoformat()


def campos():
    g, s = R.choice(GENEROS)
    d = {"name": nome(), "status": R.choice([*c.STATUSES, "played", "backlog"]), "console": R.choice(CONSOLES), "genre": g, "subgenre": s if g else "",
         "started_on": R.choice(["", "", dia(), R.choice(DATAS)]), "finished_on": R.choice(["", dia(), dia()]), "playtime": R.choice(TEMPOS[:1] * 3 + TEMPOS),
         "score": R.choice(["", "", *map(str, range(1, 12)), "12", "x"]) if R.random() < .7 else "", "difficulty": R.choice(["", "A", "aa", "AAA", "B", "Z"]) if R.random() < .5 else "",
         "hundred": R.choice(["", "", "", "1"]), "estimate": R.choice(["", "", "20h", "5h", "45h", "9:59:59"]), "interest": R.choice(["", "high", "someday", "normal", "xx"]) if R.random() < .4 else "",
         "review": R.choice(["", "", "Opinião  inventada\nem duas linhas ", "Muito bom"]), "completion": R.choice(["", "Fiz tudo"]), "drop_reason": R.choice(["", "Cansei"])}
    return d


def estado(s):
    """Tudo o que está gravado."""
    with s.db() as db:
        t = {n: [list(map(limpar, r)) for r in db.execute(f"SELECT {cols} FROM {n} ORDER BY {ordem}")] for n, cols, ordem in (
            ("games", "id, " + ", ".join(store.GAME_COLUMNS), "id"), ("up_next", "position, game_id", "position"), ("top10", "position, game_id", "position"),
            ("replays", "id, game_id, started_on, finished_on, playtime_seconds, console, note, created_at", "id"), ("sessions", "id, game_id, day, seconds, created_at, post", "id"),
            ("achievements", "id, title, achieved_on, game_id, kind", "id"), ("activity", "id, game_id, game_name, kind, from_status, to_status, day", "id"),
            ("trash", "id, game_id, name, cover, deleted_at", "id"), ("settings", "key, value", "key"))}
    t["settings"] = [[k, json.loads(v) if k == "taxonomy" else v] for k, v in t["settings"] if k not in ("stopwatch", "last_zip_backup")]
    return t


def limpar(v):
    return v


def leituras(s):
    """O que as telas mostram."""
    out = {"filtros": [], "diario": [], "anos": []}
    for _ in range(12):
        args = {}
        for nome_, valores in (("status", [*c.STATUSES]), ("q", ["ll", "2", "e", "straß", "!", "Ceu", "drag"]), ("console", CONSOLES[:-1]), ("genre", ["RPG", "Tiro", "ação", "Inventado"]),
                               ("sub", ["none", "FPS", "JRPG"]), ("score", [*library.SCORE_FILTERS, "zz"]), ("diff", ["A", "none"]), ("time", [*library.TIME_FILTERS]),
                               ("year", ["2024", "2025", "20"]), ("hundred", ["sim", "nao"]), ("est", [*library.ESTIMATE_FILTERS]), ("interest", [*library.INTEREST_FILTERS])):
            if R.random() < .16:
                args[nome_] = R.choice(valores)
        if R.random() < .7:
            args["sort"] = R.choice([*library.SORTS])
        if R.random() < .5:
            args["dir"] = R.choice(["asc", "desc"])
        lib = s.library(args)
        out["filtros"].append({"args": args, "ids": [g["id"] for g in lib["games"]], "sort": lib["sort"], "desc": lib["desc"], "counts": lib["counts"], "total": lib["total"], "tab": lib["tabTotal"],
                               "panel": lib["panelCount"], "options": {k: [[o["value"], o["label"], o["count"], o["selected"]] for o in v] for k, v in lib["options"].items()},
                               "chips": [[x["name"], x["label"], x["remove"]] for x in lib["chips"]]})
    for ano, tipo in ((None, ""), ("2025", "finished"), ("2024", ""), ("1900", "session")):
        d = s.diary({"year": ano, "kind": tipo})
        out["diario"].append({"year": ano, "kind": tipo, "years": d["years"], "chosen": d["year"], "entries": [[e["kind"], e["id"], e["monthSummary"]] for e in d["entries"]],
                              "counts": [[k["key"], k["count"]] for k in d["kinds"] if k["key"]]})
    with s.db() as db:
        rows, replays, activity, queue = s._everything(db)
        sessions, todos = s._jogatinas(db, rows), db.execute("SELECT * FROM games").fetchall()
    for ano in ("2024", "2025", str(HOJE.year)):
        y = resumos.year_summary(rows, replays, ano)
        out["anos"].append({"year": ano, "finished": [r["id"] for r in y["finished"]], "dropped": len(y["dropped"]), "started": len(y["started"]), "hundred": len(y["hundred"]), "replays": len(y["replays"]),
                            "seconds": y["seconds"], "avg": y["avg"], "months": y["months"], "busiest": y["busiest"], "genres": y["genres"], "consoles": y["consoles"],
                            "best": [r["id"] for r in y["best"]], "longest": y["longest"]["id"] if y["longest"] else None, "shortest": y["shortest"]["id"] if y["shortest"] else None})
    q, b, h = resumos.queue_numbers(rows), resumos.queue_balance(rows, activity), resumos.heatmap(rows, replays, activity, sessions=sessions)
    out["fila"] = {k: q[k] for k in ("backlog", "wishlist", "someday", "high", "seconds", "estimated", "bands", "consoles", "pace", "paceMonths")} | {"oldest": [r["id"] for r in q["oldest"]]}
    out["saldo"] = [[m["key"], m["label"], m["in"], m["out"]] for m in b["months"]]
    out["mapa"] = {"levels": [[d["level"] for d in w] for w in h["weeks"]], "labels": [[x["week"], x["text"]] for x in h["labels"]], "active": h["activeDays"]}
    out["parados"] = [[r["id"], d] for r, d in resumos.stalled(rows)]
    out["cartoes"] = [[k["id"], k["statusLabel"], k["consoleColor"], k["scoreColor"], k["scoreInk"], k["playtime"], k["estimate"], p["progress"], p["remaining"]]
                      for r in todos for k, p in [(s.card(r, queue), s._progress(r))]]
    out["achar"] = [[q_, [[f["id"], f["exact"]] for f in s.find_games(q_)]] for q_ in ("guitar hero 2", "ceu", "d", "Straße", "é", "vii")]
    out["escolher"] = [[q_, o, [g["id"] for g in s.pick_games(q_, o)]] for q_ in ("", "e", "ll") for o in ("all", "queue", "favorites")]
    return out


def num(x):
    """As cartas de jogo viram só o número dele."""
    return x["id"] if isinstance(x, dict) and "cover" in x else x


def sem_fim(x):
    if not x:
        return None
    return [x["titulo"], x["texto"], x["tempo"]["titulo"], x["tempo"]["texto"], [[l["jogo"]["id"], l["tempo"], l["total"], l["destaque"]] for l in x["tempo"]["linhas"]],
            [x["meses"]["titulo"], [[l["nome"], l["jogos"], l["destaque"]] for l in x["meses"]["linhas"]]] if x["meses"] else None,
            [x["jogatinas"]["titulo"], [[f["nome"], f["valor"], f["extra"]] for f in x["jogatinas"]["fatos"]]] if x["jogatinas"] else None]


def historias(s):
    """Cada frase das telas, e os números que a sustentam."""
    tt = lambda h: [h.get("titulo", ""), h.get("texto", "")] if h else None  # noqa: E731
    out = {"anos": [], "ritmo": [], "retro": [], "biblioteca": [], "jogos": []}
    for ano in ("2024", "2025", str(HOJE.year)):
        r = s.stats(ano)
        h = r["story"]
        barras = lambda n: [*tt(h[n]), [[x["nome"], str(x["jogos"]), x["destaque"]] for x in h[n]["linhas"]]] if h[n] else None  # noqa: E731
        tabela = lambda n: [*tt(h[n]), [[x["nome"], x["jogos"], x["tempo"], x["topJogos"], x["topTempo"], x["media"]] for x in h[n]["linhas"]]] if h[n] else None  # noqa: E731
        fila = h["fila"]
        out["anos"].append({
            "ano": ano, "anos": r["anos"], "abertura": tt(h["abertura"]),
            "passagem": [*tt(h["passagem"]), [[x["id"], x["antes"]] for x in h["passagem"]["jogos"]]] if h["passagem"] else None,
            "meses": [*tt(h["meses"]), h["meses"]["pico"], [[m["top"], [x["id"] for x in m["jogos"]]] for m in h["meses"]["meses"]]] if h["meses"] else None,
            "pos": [*tt(h["posZeramento"]), [[x["jogo"]["id"], x["tempo"], x["total"], x["destaque"]] for x in h["posZeramento"]["linhas"]]] if h["posZeramento"] else None,
            "tempo": [*tt(h["tempo"]), [[x["nome"], x["tempo"], x["destaque"]] for x in h["tempo"]["linhas"]]] if h["tempo"] else None,
            "notas": [*tt(h["notas"]), h["notas"]["comuns"], [num(x) for x in h["notas"]["melhores"]]] if h["notas"] else None,
            "adiante": [*tt(h["adiante"]), [[x["nome"], str(x["jogos"])] for x in h["adiante"]["partes"]]] if h["adiante"] else None,
            "generos": tabela("generos"), "consoles": tabela("consoles"), "dificuldade": barras("dificuldade"), "comecoAoFim": barras("comecoAoFim"), "duracaoNota": barras("duracaoNota"),
            "diaSemana": [*tt(h["diaSemana"]), [[x["value"], str(x["games"]), x["value"] in h["diaSemana"]["comuns"]] for x in h["diaSemana"]["barras"]]] if h["diaSemana"] else None,
            "abandono": [*tt(h["abandono"]), [[x["jogo"]["id"], x["tempo"], x["motivo"]] for x in h["abandono"]["linhas"]]] if h["abandono"] else None,
            "fila": tt(fila), "saldo": tt(fila["saldo"]), "duracao": [*tt(fila["duracao"]), [[x["nome"], str(x["jogos"]), x["destaque"]] for x in fila["duracao"]["linhas"]]] if fila["duracao"] else None})
        w = s.ritmo(ano)
        out["ritmo"].append({k: w[k] for k in ("titulo", "texto", "semanas", "faixas", "quem", "todas", "dias", "hoje", "estimado")})
        out["retro"].append(tt(s.retrospective(ano)["story"]))
        out["biblioteca"].append([ano, [[g["id"] for g in s.library({"ano": ano, "status": x})["games"]] for x in ("", "played", "dropped", "playing")], s.library({"ano": ano})["anos"]])
    p = h["perpetuas"]
    out["perpetuas"] = [*tt(p), [[g["nome"], [[m["nome"], m["valor"], m["texto"], [[x["nome"], [j["id"] for j in x["jogos"]]] for x in m["partes"]]] for m in g["recordes"]]] for g in p["grupos"]]] if p else None
    out["tabelaDosAnos"] = tabela("anos")
    out["infinitos"] = [sem_fim(s.stats(ano)["story"]["infinitos"]) for ano in ("2024", "2025", str(HOJE.year), "")]
    out["frases"] = [s.library({"status": x})["story"] for x in ("", *c.STATUSES)]
    c_ = s.home()
    out["infinitosDoInicio"] = [[x["id"], x["esteAno"], x["quando"]] for x in c_["infinitos"]]
    f = s.favorites()["story"]
    out["inicio"] = [c_["year"]["frase"], c_["ultimo"], [f.get("titulo", ""), f.get("fatos", [])] if f else None]
    for ano, tipo in (("", ""), ("2025", ""), ("2025", "finished")):
        d = s.diary({"year": ano, "kind": tipo, "esteAno": True})
        h = d["story"]
        out.setdefault("diario", []).append([ano, tipo, d["year"], d["years"], [*tt(h), [[m["nome"], m["completo"], m["indice"], m["marcas"]] for m in h["meses"]]] if h else None])
    with s.db() as db:
        out["jogos"] = [[r[0], s.game(r[0])["story"]] for r in db.execute("SELECT id FROM games")]
    return out


def textos():
    amostras = PEDACOS + [nome() for _ in range(150)] + ["Hack & Slash", "beat 'em up", "3º pessoa", "É 1ª\u00a0Vez", "a\u0301b", "Ⅶ ll", "!!!", "...", "Ǆ", "ǅ", "ꞵ", "ﬀ"]
    tempos, datas = [], []
    for t in TEMPOS + ["69:48:09", "1:17", " 1 h 17 ", "1h60", "2.5", "1:2:3:4", "h", "0:00:01", "1:00", "3 horas 2 minutos", "5 hrs", "10 seg", "1,5h", "00:59:59", "7m", "8 m 9 s"]:
        try:
            tempos.append([t, c.parse_duration(t)])
        except ValueError:
            tempos.append([t, "erro"])
    for t in DATAS + ["07/11/2026", "7/11/99", "1/1/30", "2100-12-31", "2101-01-01", "29/02/2024", "29/2/23", "HOJE", " 1 / 2 / 2020 ", "a/b/c"]:
        try:
            datas.append([t, c.parse_date(t)])
        except ValueError:
            datas.append([t, "erro"])
    pares = [(g, s) for g, ss in c.LEGACY_PAIRS.items() for s in [*ss, "", "Qualquer"]] + [(g, s) for g in ["", *c.GENRE_ALIASES] for s in ("", "fps", "Rally", "Nada")] + [("Tiro", s) for s in c.SUBGENRE_ALIASES]
    seg = [0, 1, 59, 60, 89, 90, 150, 3599, 3600, 5400, 9000, 35999, 36000, 37800, 41400, 86399, 360000, *[R.randint(1, 900000) for _ in range(120)]]
    return {"chaves": [[a, c.key(a), c.name_key(a), c.search_key(a), c.loose(a)] for a in amostras], "tempos": tempos, "datas": datas,
            "generos": [[g, s, *c.convert_genre(g, s)] for g, s in pares], "segundos": [[s, c.fmt_duration(s), c.fmt_hms(s), c.fmt_estimate(s), c.fmt_hours(s)] for s in seg],
            "ha": [[d, c.fmt_ago(d)] for d in (None, -1, 0, 1, 2, 13, 14, 59, 60, 364, 365, 729, 730, 4000)],
            "cores": [[x, c.console_color(x)] for x in [*c.CONSOLE_COLORS, *CONSOLES, *PEDACOS[:20]]], "letras": [[x, c.text_on(x)] for x in [*c.CONSOLE_COLORS.values(), *(v[1] for v in c.SCORES.values())]]}


s = servico.Servico()
for _ in range(90):
    relogio[0] -= timedelta(0)
    try:
        r = s.add_game(campos(), confirm_dup=True)
        with s.db() as db:
            velho = (relogio[0] - timedelta(days=R.randint(0, 500), seconds=R.randint(0, 80000))).isoformat(timespec="seconds")
            db.execute("UPDATE games SET created_at = ?, updated_at = ? WHERE id = ?", (velho, velho, r["id"]))
            db.commit()
    except ValueError:
        pass
with s.db() as db:      # duas passagens de ano, com o tempo que cada jogo tinha no dia 1º
    for ano in (HOJE.year - 1, HOJE.year):
        foto = {str(i): R.randint(0, t or 0) for i, t in db.execute("SELECT id, playtime_seconds FROM games").fetchall() if R.random() < .5}
        store.set_setting(db, f"virada_{ano}", json.dumps(foto))
    db.commit()
shutil.copy(s.db_path, PASTA / "inicio.db")
acoes, desfazer, lixos = [], [], []


def ids(n=1):
    with s.db() as db:
        todos = [r[0] for r in db.execute("SELECT id FROM games")]
    return R.sample(todos, min(n, len(todos)))


def fazer(nome_, *args):
    relogio[0] += timedelta(seconds=1)
    resultado, erro = None, ""
    try:
        if nome_ == "adicionar":
            r = s.add_game(args[0], confirm_dup=args[1])
            resultado = [r.get("id", 0), r["duplicate"]["id"] if "duplicate" in r else 0, [[x["field"], x["value"]] for x in r.get("created", [])]]
        elif nome_ == "salvar":
            r = s.update_game(*args)
            resultado = [r["auto"], [[x["field"], x["value"]] for x in r["created"]], r["statusChanged"]]
        elif nome_ == "situacao":
            r, ficha = s.quick_status(*args)
            desfazer.append(ficha)
            resultado = r["auto"]
        elif nome_ == "finalizar":
            r, ficha = s.finalizar(*args)
            desfazer.append(ficha)
            resultado = r["auto"]
        elif nome_ == "desfazer":
            s.undo_quick_status(desfazer[args[0]])
        elif nome_ == "varios":
            r = s.update_many(args[0], args[1], dates=args[2])
            resultado = [r["changed"], [[x["field"], x["value"]] for x in r["created"]]]
            if args[3]:
                resultado.append(s.undo_many(r["undo"]))
        elif nome_ == "remover":
            r = s.delete_game(args[0])
            lixos.append(r["trashId"])
            resultado = [r["trashId"], r["name"]]
        elif nome_ == "trazer":
            resultado = s.undo_delete(args[0])["id"]
        elif nome_ == "entrar":
            resultado = s.queue_add(args[0])
        elif nome_ == "sair":
            s.queue_remove(args[0])
        elif nome_ == "mover":
            s.queue_move(*args)
        elif nome_ == "rejogada":
            s.add_replay(*args)
        elif nome_ == "tirar_rejogada":
            s.delete_replay(args[0])
        elif nome_ == "anotar":
            s.add_time(*args)
        elif nome_ == "tirar_jogatina":
            s.delete_session(args[0])
        elif nome_ == "mudar_jogatina":
            s.update_session(*args)
        elif nome_ == "renomear":
            r = s.rename_value(*args[:4])
            resultado = [r["changed"], s.undo_rename(r["undo"]) if args[4] else -1]
        elif nome_ == "meta":
            resultado = s.set_goal(args[0])
        elif nome_ == "favoritos":
            with s.db() as db:
                store.set_top10(db, {int(k): v for k, v in args[0].items()})
                db.commit()
        elif nome_ == "em_uso":
            resultado = [[x["value"], x["genre"], x["count"]] for x in s.value_counts(args[0])]
    except ValueError as exc:
        erro = str(exc)
    acoes.append({"agora": store.now_iso(), "acao": nome_, "args": args, "resultado": resultado, "erro": erro})


def sortear():
    a = R.choices(["adicionar", "salvar", "situacao", "desfazer", "varios", "remover", "trazer", "entrar", "sair", "mover", "rejogada", "tirar_rejogada", "anotar", "tirar_jogatina", "mudar_jogatina",
                   "renomear", "meta", "favoritos", "em_uso", "finalizar"], [8, 22, 12, 5, 6, 5, 4, 9, 2, 4, 7, 2, 9, 2, 3, 3, 1, 1, 1, 4])[0]
    um = R.choice([*ids(), *ids(), 99999]) if R.random() < .1 else ids()[0]
    relogio_campos = {"h": R.choice(["", "1", "2", "0", "x"]), "m": R.choice(["", "30", "59", "60"]), "s": R.choice(["", "5", "0"]), "day": R.choice(["", "hoje", "05/01/2024", "01/01/2090", "x"])}
    if a == "adicionar":
        return a, campos(), R.random() < .7
    if a == "salvar":
        f = campos()
        f["hundred_on"] = R.choice(["", dia()])
        return a, um, {k: f[k] for k in R.sample([*f], R.choice([1, 1, 2, 3]))}
    if a == "situacao":
        if R.random() < .4:      # "Abandonei": a situação vem junto com data, tempo, nota e motivo
            f = campos()
            return a, um, "dropped", {k: f[k] for k in ("finished_on", "playtime", "score", "drop_reason")}
        return a, um, R.choice([*c.STATUSES])
    if a == "finalizar":
        with s.db() as db:
            deles = [r[0] for r in db.execute("SELECT id FROM games WHERE status = 'endless'")]
        f = campos()
        return a, R.choice(deles) if deles and R.random() < .9 else um, {k: f[k] for k in ("finished_on", "playtime", "score", "review")}
    if a == "desfazer":
        return (a, R.randrange(len(desfazer))) if desfazer else ("sair", um)
    if a == "varios":
        g, sub = R.choice(GENEROS)
        return a, ids(R.randint(0, 6)), {k: v for k, v in {"status": R.choice(["", *c.STATUSES]), "console": R.choice(CONSOLES), "genre": g, "subgenre": sub}.items() if R.random() < .6}, R.random() < .5, R.random() < .4
    if a == "trazer":
        return a, R.choice(lixos) if lixos else 5
    if a == "mover":
        return a, um, R.choice([-1, 1, 2, -9])
    if a == "rejogada":
        return a, um, {"started_on": R.choice(DATAS), "finished_on": R.choice(["", dia()]), "playtime": R.choice(TEMPOS), "console": R.choice(CONSOLES), "note": R.choice(["", " Foi  bom "])}
    if a in ("tirar_rejogada", "tirar_jogatina"):
        return a, R.randint(1, 30)
    if a == "anotar":
        if R.random() < .4:      # pós-zeramento: quase sempre num jogo já zerado
            with s.db() as db:
                zerados = [r[0] for r in db.execute("SELECT id FROM games WHERE status = 'played'")]
            return a, R.choice(zerados) if zerados and R.random() < .9 else um, relogio_campos | {"post": True}
        return a, um, relogio_campos | ({"total": True} if R.random() < .2 else {})
    if a == "mudar_jogatina":
        return a, R.randint(1, 20), relogio_campos | ({"post": R.random() < .5} if R.random() < .5 else {})
    if a == "renomear":
        k = R.choice(["console", "genre", "subgenre"])
        usados = s.value_counts(k)
        v = R.choice(usados) if usados else {"value": "", "genre": ""}
        return a, k, v["value"], R.choice([v["value"].upper(), "Nome novo", "", "PC", "RPG"]), R.choice([v["genre"], ""]), R.random() < .5
    if a == "meta":
        return a, R.choice(["12", "", "-1", "1000", "x", " 7 "])
    if a == "favoritos":
        return a, {str(i + 1): g for i, g in enumerate(ids(R.randint(0, 10)))}
    if a == "em_uso":
        return a, R.choice(["console", "genre", "subgenre"])
    return a, um


for n in range(700):
    fazer(*sortear())
    if n % 25 == 24:
        acoes[-1]["estado"] = estado(s)
    if n % 100 == 99:
        acoes[-1]["leituras"] = leituras(s)
        acoes[-1]["historias"] = historias(s)
# ---------- Planilhas ----------
def outra_biblioteca():
    """Uma planilha exportada pelo computador, com jogos que em parte são os mesmos."""
    o = servico.Servico(tempfile.mkdtemp())
    with s.db() as db:
        conhecidos = [dict(r) for r in db.execute("SELECT * FROM games")]
    for n in range(45):
        f = campos()
        if n % 2 and conhecidos:
            g = R.choice(conhecidos)
            f["name"], f["console"] = g["name"], R.choice([g["console"] or "", R.choice(CONSOLES)])
        try:
            r = o.add_game(f, confirm_dup=True)
            if R.random() < .3:
                o.add_replay(r["id"], {"started_on": R.choice(["", dia()]), "finished_on": dia(), "playtime": R.choice(["", "2h", "0:30:15"]), "console": R.choice(CONSOLES), "note": "=1+1"})
            if R.random() < .4:
                o.queue_add(r["id"])
        except ValueError:
            pass
    o.set_goal("9", 2025), o.set_goal("4", 2024), o.set_journey("05/01/2019"), o.set_setting("note", "=SOMA(1)\nrecado <b> & \"aspas\"")
    with o.db() as db:
        todos = [r[0] for r in db.execute("SELECT id FROM games")]
        store.set_top10(db, dict(zip(R.sample(range(1, 11), 6), R.sample(todos, 6))))
        store.add_achievement(db, "Conquista inventada", "2024-02-03"), store.add_achievement(db, "Outra, sem data")
        db.commit()
    o.export_sheet(PASTA / "outra.xlsx")


def planilha_antiga():
    """Escrita à mão, no formato antigo, com tudo o que costuma vir torto."""
    import openpyxl
    from datetime import time
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Jogos Zerados"
    ws.append(["Jogo", "Console", "Gênero", "Tipo", "Iniciado", "Finalizado", "Tempo", "Nota", "Dif.", "Condição de zeramento", None, "Criada em:", datetime(2018, 3, 4)])
    linhas = [
        ["Guitar Hero ll", "PS2", "Ritmo", "Musical", datetime(2020, 1, 2), datetime(2020, 2, 3), timedelta(hours=30, minutes=5), 10, "a", "100% das músicas"],
        ["Dragão 7", "pc", "Shooter", "Atirador", "01/02/2021", "05/03/21", "12:30:00", "8", "AA", "Faltou pouco para 100%"],
        ["Mare 3", "SNES / SFC", "Puzzle", "Lógico", 44000, 44100, 0.5, 7.6, "x", "Platina"],
        ["Ceu", None, "Visual Novel", "Filme", None, None, 12.25, None, None, "-"],
        ["Ceu", None, "Visual Novel", "Filme", None, None, 3, 11, "C", None],
        ["Ceu", "PS5", "Visual Novel", "Filme", None, datetime(2022, 5, 6), time(2, 30, 15), 12, "C", None],
        [2048, "Mobile/Java", "Puzzle", "Combinativo", None, datetime(2023, 1, 1), "não lembro", 5, "B", "Fim, mas sem 100%"],
        ["  Espaços   demais ", "Console   Torto", "Gênero Torto", "Tipo Torto", True, "2022-02-30", "1h 20min", 3.0, "A", "Zerei e fiz 100%"],
        [None, "PS5", "RPG"], ["-", "PS5"], ["Sem fim", "Wii", "Luta", "2D", datetime(2024, 1, 1, 13, 45), "-", 100000, 0, "AAA", "Fiz 100% sem querer"]]
    for linha in linhas:
        ws.append(linha)
    ws["G4"].number_format = "[h]:mm:ss"
    ws["N3"], ws["N4"] = "RECADINHO", "Oi  tudo\nbem"
    ws["P3"] = "TOP 10 JOGOS FAVORITOS"
    for i, x in enumerate(["1. Guitar Hero 2", "2º - Dragão 7", "3) Não existe", "x"]):
        ws.cell(4 + i, 16, x)
    ws["S3"], ws["S5"], ws["T5"], ws["S6"], ws["T6"], ws["S7"] = "CONQUISTAS", "Conquista", "Data", "Zerei dez", datetime(2020, 5, 5), "Sem data"
    ws["V1"], ws["W1"] = "Meta de 2023", 15
    d = wb.create_sheet("Dropados")
    d.append(["Nome", "Plataforma", "Genero", "Data do drop", "Por que abandonou", "Tempo", "Nota"])
    d.append(["Noite 9", "N64", "Card Game", datetime(2019, 9, 9), "Cansei\r\nmuito", 1.25, 4])
    f = wb.create_sheet("Backlog")
    f.append(["Jogo", "Status", "Console", "Estimativa", "Interesse", "Próximos", "Gênero", "Fiz 100%"])
    for linha in (["Fila Um", "backlog", "PS5", "10h", "Alta", 2, "Aventura", None], ["Fila Dois", "Wishlist", "PS5", 7.5, "baixa", 1, "Escolhas", "sim"], ["Fila Três", "", "PC", timedelta(hours=3), "", "x", "Mesa", None],
                  ["Guitar Hero ll", "na fila", "PS2", None, "muito", 3, "Ritmo", None], ["Jogado", "JOGANDO", "PC", None, None, None, "RPG", datetime(2020, 1, 1)]):
        f.append(linha)
    li = wb.create_sheet("Listas")
    for linha in (["Console", "Gênero", "Ação", "Mesa", "Novo gênero"], ["PS5", "Ação", "FPS", "Sinuca", "Tipo novo"], ["Console da lista", "Escolhas", "Top-View", None, "Tipo novo 2"], [None, "Novo gênero"]):
        li.append(linha)
    wb.save(PASTA / "antiga.xlsx")


def relatorio(r):
    return {"new": r["new"], "updated": [[n, f] for n, f in r["updated"]], "unchanged": r["unchanged"], "top10": r["top10"], "achievements": r["achievements"], "settings": r["settings"], "taxonomy": r["taxonomy"],
            "warnings": r["warnings"], "sheets": [list(x) for x in r["sheets"]], "replays": r["replays"], "queue": r["queue"]}


s.make_backup(PASTA / "copia.zip")
s.export_sheet(PASTA / "daqui.xlsx")
outra_biblioteca(), planilha_antiga()
planilhas = []
for arquivo, mandar in (("antiga.xlsx", False), ("outra.xlsx", False), ("antiga.xlsx", True), ("outra.xlsx", True), ("daqui.xlsx", False)):
    import spreadsheet
    relogio[0] += timedelta(seconds=1)
    with s.db() as db:
        previa = relatorio(spreadsheet.run_import(db, spreadsheet.read_workbook(PASTA / arquivo), overwrite=mandar, dry_run=True))
    with s.db() as db:
        feito = relatorio(spreadsheet.run_import(db, spreadsheet.read_workbook(PASTA / arquivo), overwrite=mandar))
    planilhas.append({"agora": store.now_iso(), "arquivo": arquivo, "substituir": mandar, "previa": previa, "feito": feito, "estado": estado(s)})
s.export_sheet(PASTA / "final.xlsx")
(PASTA / "prova.json").write_text(json.dumps({"textos": textos(), "acoes": acoes, "planilhas": planilhas}, ensure_ascii=False), "utf-8")
certas = sum(1 for a in acoes if not a["erro"])
print(f"semente {SEMENTE}: {len(acoes)} ações ({certas} aceitas, {len(acoes) - certas} recusadas)")
shutil.rmtree(os.environ["BACKLOG_DATA_DIR"], ignore_errors=True)
