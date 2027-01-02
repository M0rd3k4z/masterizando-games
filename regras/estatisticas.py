"""Estatísticas e Retrospectiva."""
from collections import Counter, defaultdict
from datetime import date

import catalog
import library
import resumos
import store

from regras import historia, linhas
from regras.comum import _days_since


class Estatisticas:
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

    @staticmethod
    def retrospective_season() -> bool:
        """A Retrospectiva é um resumo do ano que termina: só é oferecida em dezembro, do dia 1º ao 31."""
        return store.today_iso()[5:7] == "12"

    def retrospective(self, year=None) -> dict:
        """Retrospectiva de um ano: o que você zerou, jogou, nota, meses, memórias e comparação com o ano anterior."""
        today = date.today()
        year = str(year or today.year)
        prev = str(int(year) - 1)
        with self.db() as db:
            rows, replays, _activity, _queue = self._everything(db)
            goal = self.goal(int(year), db)
            horas = self.horas_do_ano(db, year, rows, replays)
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
            "story": historia.retrospectiva(year, summary | {"seconds": sum(horas.values())}, goal, done_prev),
            "dropped": len(summary["dropped"]),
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

    def stats(self, ano=None) -> dict:
        """Os números de um ano (`ano`), com as horas jogadas nele, ou de todos juntos (sem `ano`).

        Um jogo zerado ou abandonado é do ano em que terminou. O que está em andamento e a fila são do ano de agora.
        """
        today = date.today()
        este = str(today.year)
        ano = este if ano == "este" else str(ano) if ano and str(ano).isdigit() else ""
        with self.db() as db:
            rows, replays, activity, queue = self._everything(db)
            journey_start = store.get_setting(db, "journey_start")
            goal = self.goal(int(ano or today.year), db)
            todas_as_jogatinas, sessions = store.list_sessions(db), self._jogatinas(db, rows)
            infinitos = self.infinitos(db, ano, today)
            passagens = {limite.year: foto for limite, foto in linhas.viradas(db)}
            horas = self.horas_do_ano(db, ano, rows, replays) if ano else {}
        todos, todas_rejogadas = rows, replays
        anos = sorted({d[:4] for r in todos for d in (r["finished_on"], r["started_on"]) if d and d[:4] <= este}
                      | {(v["day"] or "")[:4] for v in todas_as_jogatinas if v["day"]} | ({este} if todos or infinitos else set()), reverse=True)
        if ano:
            do_ano = lambda dia: (dia or "")[:4] == ano      # noqa: E731
            rows = [r for r in todos if (do_ano(r["finished_on"]) if r["status"] in ("played", "dropped") else ano == este)]
            replays = [r for r in todas_rejogadas if do_ano(r["finished_on"] or r["started_on"])]
        # o tempo de cada jogo dentro do ano; sem ano, o tempo inteiro dele
        com_horas = [dict(r) | {"playtime_seconds": horas.get(r["id"], 0)} for r in rows] if ano else rows
        jogados = [dict(r) | {"playtime_seconds": horas[r["id"]]} for r in todos if horas.get(r["id"])] if ano else rows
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
            # o dia mais antigo que o app conhece: quem cadastrou hoje um jogo zerado em 2019 joga desde 2019
            journey_start = min((day for r in todos for day in (catalog.local_day(r["created_at"]), r["started_on"],
                                                               r["finished_on"]) if day), default=None)
        journey_days = _days_since(journey_start, today) if journey_start else None

        zerados = [r for r in com_horas if r["status"] == "played"]      # com as horas do ano
        genres = self._groups(zerados, lambda r: r["genre"])
        subs = self._groups(played, lambda r: f"{r['subgenre']} ({r['genre']})" if r["genre"] and r["subgenre"] else None)
        subs_by_genre = []
        for genre_entry in self._by_volume(genres):
            members = [r for r in played if catalog.key(r["genre"]) == catalog.key(genre_entry["label"])]
            sub = self._with_pct(self._by_volume(self._groups(members, lambda r: r["subgenre"] or "Sem subgênero")))
            subs_by_genre.append({"genre": genre_entry["label"], "games": genre_entry["games"], "types": self._bar(sub)})

        hundred = [r for r in (todos if ano else rows) if r["hundred"] and (not ano or do_ano(r["hundred_on"]))]
        year = ano or este
        longest = max(timed, key=lambda r: r["playtime_seconds"], default=None)
        shortest = min(timed, key=lambda r: r["playtime_seconds"], default=None)
        replay_seconds = seconds(replays)
        numbers = resumos.queue_numbers(todos, today)      # a fila é sempre a de agora
        balance = resumos.queue_balance(todos, activity, today)
        peak_band = max(numbers["bands"].values(), default=0) or 1
        peak_console = numbers["consoles"][0][1] if numbers["consoles"] else 1

        def fav(entries):
            return [{"label": e["label"], "games": e["games"], "avg": catalog.fmt_number(e["avg"])} for e in entries]

        depois = Counter()      # o pós-zeramento do período
        for v in sessions:
            if v["post"] and (not ano or do_ano(v["day"])):
                depois[v["game_id"]] += v["seconds"]
        total_seconds = sum(horas.values()) if ano else seconds(rows) + replay_seconds + sum(depois.values())
        by_volume, by_console = self._by_volume(genres), self._by_volume(self._groups(zerados, lambda r: r["console"]))
        story = {
            "abertura": historia.abertura_do_ano(rows, total_seconds, ano, goal, today) if ano and todos else historia.abertura(rows, total_seconds, year, goal),
            "passagem": historia.passagem(todos, passagens.get(today.year, {}), ano, self.card) if ano == este else {},
            "perpetuas": historia.perpetuas(todos, todas_rejogadas, sessions, journey_start, self.card),
            "meses": historia.meses(rows, today, self.card, ano),
            "tempo": historia.tempo(jogados, [] if ano else [*replays, *({"game_id": g, "playtime_seconds": s} for g, s in depois.items())], self.card),
            "posZeramento": historia.pos_zeramento(todos, depois, ano, self.card),
            "notas": historia.notas(rows, self.card),
            "adiante": historia.adiante(rows, numbers, ano) if ano in ("", este) else {},
            "generos": historia.generos(by_volume),
            "consoles": historia.consoles(by_console),
            "anos": historia.anos(self._groups([r for r in todos if r["status"] == "played"], lambda r: (r["finished_on"] or "")[:4])),
            "dificuldade": historia.dificuldade(rows),
            "fila": historia.fila(todos, numbers, balance),
            "comecoAoFim": historia.do_comeco_ao_fim(rows),
            "duracaoNota": historia.duracao_e_nota(rows),
            "diaSemana": historia.dia_da_semana(rows),
            "abandono": historia.abandono(rows, self.card),
            "infinitos": infinitos,
        }

        def highlight(row, extra):
            return {"id": row["id"], "name": row["name"], "extra": extra} if row is not None else None

        return {
            "hasData": bool(todos),
            "anos": anos, "ano": ano, "este": este,
            "story": story,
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
