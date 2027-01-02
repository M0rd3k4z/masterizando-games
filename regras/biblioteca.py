"""A biblioteca: listas, cartões, página do jogo, filtros e busca."""
from datetime import date

import catalog
import library
import resumos
import store

from regras import historia
from regras.comum import QUEUE


class Biblioteca:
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
            "status": row["status"], "statusLabel": catalog.STATUSES.get(row["status"], "") + (" (finalizado)" if row["status"] == catalog.ENDLESS and row["finished_on"] else ""),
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
        if not estimate or row["status"] == catalog.ENDLESS:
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
        if row["finished_on"] and row["status"] == catalog.ENDLESS:
            items.append((row["finished_on"], "circle-check", "Finalizou"))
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
            sessions = store.list_sessions(db, game_id)
            rows = db.execute("SELECT * FROM games").fetchall()
            depois = store.post_totals(db)
        mais = depois.get(game_id, 0)
        ate_o_cem = sum(v["seconds"] for v in sessions if v["post"] and row["hundred_on"] and (v["day"] or "") <= row["hundred_on"])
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
            "sessions": [self._session(r) for r in sessions],
            "sessionsTime": catalog.fmt_hms(sum(r["seconds"] for r in sessions)),
            # depois de zerar: à parte do tempo que levou para zerar
            "postTime": catalog.fmt_hms(mais) if mais else "", "totalTime": catalog.fmt_hms((row["playtime_seconds"] or 0) + mais) if mais else "",
            "lastPlayed": catalog.fmt_date(max((r["day"] or "" for r in sessions), default="")),
            "history": self._history(row, replays, log),
            "story": self.historia_do_infinito(row) if row["status"] == catalog.ENDLESS else
                     historia.do_jogo(row, [r for r in rows if r["status"] != catalog.ENDLESS], date.today(), depois, ate_o_cem),
            "idle": f"parado {catalog.fmt_ago(idle)}" if idle else "",
        })
        return out

    # ------------------------------------------------------------------
    # Biblioteca
    # ------------------------------------------------------------------
    @staticmethod
    def _do_ano(rows, args):
        """`ano` nos pedidos: "2026" mostra o que terminou naquele ano. No ano de agora entram também os que você está jogando,
        a fila e os desejos. Procurar um nome, ou filtrar pelo ano de término, vale para a biblioteca inteira."""
        ano = args.pop("ano", "")
        ano = str(date.today().year) if ano == "este" else ano
        if not (ano.isdigit() and len(ano) == 4) or args.get("q") or args.get("year"):
            return rows
        este = ano == str(date.today().year)

        def cabe(r):
            if r["status"] == catalog.ENDLESS:
                return r["finished_on"][:4] == ano if r["finished_on"] else este
            if r["status"] in ("played", "dropped"):
                # sem a data do fim, vale a do começo ou o dia em que entrou no app
                return (r["finished_on"] or r["started_on"] or catalog.local_day(r["created_at"]) or "")[:4] == ano
            return este
        return [r for r in rows if cabe(r)]

    def _library(self, db, args):
        args = {k: str(v) for k, v in (args or {}).items() if v not in (None, "")}
        taxonomy = store.load_taxonomy(db)
        queue = store.queue_map(db)
        todos = db.execute("SELECT * FROM games").fetchall()
        lib = library.run(self._do_ano(todos, args), args, catalog.STATUSES,
                          genre_order=taxonomy["genres"], subgenre_order=taxonomy["types"], queue=queue)
        return lib, queue

    def library(self, args: dict) -> dict:
        with self.db() as db:
            lib, queue = self._library(db, args)
            rows = db.execute("SELECT * FROM games").fetchall()
            anos = sorted({(r["finished_on"] or r["started_on"] or catalog.local_day(r["created_at"]) or str(date.today().year))[:4]
                           for r in rows if r["status"] in ("played", "dropped") or (r["status"] == catalog.ENDLESS and r["finished_on"])}
                          | ({str(date.today().year)} if rows else set()), reverse=True)
            ano = str((args or {}).get("ano") or "")
            ano = str(date.today().year) if ano == "este" else ano
            rows = self._do_ano(rows, {k: str(v) for k, v in (args or {}).items() if v})
        options = {name: [{"value": o.value, "label": o.label, "count": o.count, "selected": o.selected}
                          for o in opts] for name, opts in lib.options.items()}
        today = date.today()
        return {
            "story": "" if lib.filtered else historia.biblioteca(rows, lib.filters.get("status") or "", resumos.queue_numbers(rows, today), today),
            "anos": anos, "ano": ano,
            "games": [self.card(g, queue) for g in lib.games],
            "filters": lib.filters, "sort": lib.sort, "desc": lib.desc,
            "counts": {s: lib.counts.get(s, 0) for s in catalog.STATUSES},
            "allCount": sum(n for s, n in lib.counts.items() if s != catalog.ENDLESS or lib.filters.get("q")),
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
