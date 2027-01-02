"""A tela Início: meta, favoritos e o sorteio do que jogar agora."""
import random
from collections import Counter, defaultdict
from datetime import date

import catalog
import resumos
import store

from regras import historia
from regras.comum import QUEUE, _days_since


class Inicio:
    # ------------------------------------------------------------------
    # Início
    # ------------------------------------------------------------------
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
        self.passar_o_ano()
        today = date.today()
        with self.db() as db:
            rows, replays, activity, queue = self._everything(db)
            sessions = self._jogatinas(db, rows)
            infinitos = self.infinitos_do_inicio(db, today, queue)
            top10 = store.get_top10(db)
            year = self._year_block(rows, replays, db, today)
            horas = self.horas_do_ano(db, today.year, rows, replays)
        year["time"] = catalog.fmt_hours(sum(horas.values()))
        # o que terminou em outro ano fica no ano dele: aqui só entra o de agora
        deste = lambda dia: (dia or "")[:4] == str(today.year)      # noqa: E731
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
        recent = sorted((r for r in played if deste(r["finished_on"])), key=lambda r: (r["finished_on"], r["updated_at"] or ""),
                        reverse=True)
        hundred = sorted((r for r in rows if r["hundred"] and (deste(r["hundred_on"]) or not r["hundred_on"])), key=lambda r: (r["hundred_on"] or "", r["name"]), reverse=True)
        reviewed = sorted((r for r in rows if r["review"] and (r["status"] == "playing" or (r["status"] in ("played", "dropped") and deste(r["finished_on"])))),
                          key=lambda r: (r["finished_on"] or r["started_on"] or "", r["updated_at"] or ""), reverse=True)
        numbers = resumos.queue_numbers(rows, today)
        return {
            "hasData": bool(rows or infinitos), "total": len(rows),
            "infinitos": infinitos,
            "counts": {s: len(by_status[s]) for s in catalog.STATUSES},
            "time": catalog.fmt_hours(resumos.total_seconds(rows, replays)),
            "hundredCount": len(hundred),
            "year": year | {"frase": historia.meta_do_ano(year["finished"], year["goal"], today)},
            "ultimo": historia.ultimo_zerado([r for r in rows if deste(r["finished_on"])], today),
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
            "heat": resumos.heatmap(rows, replays, activity, today, sessions=sessions),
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
    # Favoritos (10 jogos)
    # ------------------------------------------------------------------
    def favorites(self) -> dict:
        with self.db() as db:
            current = {r["position"]: r for r in store.get_top10(db)}
            taken = {r["id"] for r in current.values()}
            suggestions = [r for r in db.execute(
                "SELECT * FROM games WHERE score IS NOT NULL ORDER BY score DESC, hundred DESC, finished_on DESC, "
                "name COLLATE NOCASE").fetchall() if r["id"] not in taken][:8]
            rows = db.execute("SELECT * FROM games").fetchall()
            total = len(rows)
        return {
            "story": historia.favoritos(list(current.values()), rows),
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
