"""Diário, resumo do ano, conquistas e medalhas."""
from datetime import date

import catalog
import resumos
import store

from regras.comum import _date_field, _text


class Diario:
    # ------------------------------------------------------------------
    # Diário, resumo do ano e conquistas
    # ------------------------------------------------------------------
    def diary(self, args=None) -> dict:
        args = args or {}
        with self.db() as db:
            rows, replays, _activity, queue = self._everything(db)
            sessions = store.list_sessions(db)
        data = resumos.diary(rows, replays, args.get("year"), args.get("kind") or "", sessions=sessions)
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
                "monthSummary": resumos.month_summary(month["counts"], month["seconds"], month["played"]),
                "time": catalog.fmt_hms(e["seconds"]) if e["kind"] == "session" else
                        catalog.fmt_duration(seconds) if e["kind"] in ("finished", "dropped", "replay") else "",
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
