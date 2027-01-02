"""Tempo jogado: cada vez que a pessoa jogou (horas, minutos e segundos exatos) e o cronômetro.

O cronômetro fica na memória e é gravado de tempos em tempos no ajuste "stopwatch". Se o app fechar ou
cair no meio, na próxima abertura ele volta pausado e marcado como `recovered`, para a tela perguntar o
que fazer. O relógio usado (desktop.awake_clock) não anda com o computador suspenso nem muda com a hora do sistema.
"""
import json
from datetime import date

import catalog
import desktop
import store

from regras.comum import _date_field

WATCH = "stopwatch"


def _clock_fields(raw: dict) -> int:
    """Os três campos (horas, minutos, segundos) -> segundos. Campo vazio vale zero."""
    values = {}
    for name in ("h", "m", "s"):
        text = str(raw.get(name) if raw.get(name) is not None else "").strip()
        if text and not (text.isascii() and text.isdigit()):
            raise ValueError("Escreva só números nas horas, nos minutos e nos segundos.")
        values[name] = int(text[:9] or 0)
    if values["m"] > 59:
        raise ValueError("Os minutos vão de 0 a 59.")
    if values["s"] > 59:
        raise ValueError("Os segundos vão de 0 a 59.")
    seconds = values["h"] * 3600 + values["m"] * 60 + values["s"]
    if not seconds:
        raise ValueError("O tempo está zerado. Preencha as horas, os minutos ou os segundos.")
    if seconds > catalog.MAX_SECONDS:
        raise ValueError("Esse tempo é grande demais.")
    return seconds


def _day_field(raw: dict) -> str:
    day = _date_field(raw.get("day") or "", "Data") or store.today_iso()
    if day > store.today_iso():
        raise ValueError("O dia em que você jogou não pode ser depois de hoje.")
    return day


def clock_parts(seconds) -> dict:
    hours, rest = divmod(int(seconds or 0), 3600)
    return {"h": str(hours), "m": f"{rest // 60:02d}", "s": f"{rest % 60:02d}"}


class Cronometro:
    _clock = staticmethod(desktop.awake_clock)      # os testes trocam por um relógio de mentira
    _watch = None                              # {"game_id", "seconds", "since" (None = pausado), "day", "recovered", "post"}

    # ------------------------------------------------------------------
    # Cada vez que jogou
    # ------------------------------------------------------------------
    @staticmethod
    def _session(row) -> dict:
        return {"id": row["id"], "day": catalog.fmt_date(row["day"]), "time": catalog.fmt_hms(row["seconds"]), "post": bool(row["post"])} \
            | clock_parts(row["seconds"])

    @staticmethod
    def _shift_total(db, row, change) -> None:
        """Soma `change` segundos (pode ser negativo) ao tempo do jogo, que nunca fica abaixo de zero."""
        total = max(0, (row["playtime_seconds"] or 0) + change)
        if total > catalog.MAX_SECONDS:
            raise ValueError("Com esse tempo, o total do jogo passa do máximo.")
        store.update_game(db, row["id"], {"playtime_seconds": total or None})

    @staticmethod
    def _only_finished(row) -> None:
        if row["status"] != "played":
            raise ValueError("O pós-zeramento é para os jogos que você já zerou.")

    def add_time(self, game_id, raw: dict) -> dict:
        """Anota um tempo digitado: soma ao total (e entra no diário) ou, com `total`, corrige o total.

        Com `post`, é pós-zeramento: entra no diário e nas horas do ano, sem mexer no tempo que levou para zerar."""
        seconds = _clock_fields(raw)
        with self.db() as db:
            row = self._row(db, game_id)
            if raw.get("post"):
                self._only_finished(row)
                store.add_session(db, game_id, _day_field(raw), seconds, post=True)
            elif raw.get("total"):
                store.update_game(db, game_id, {"playtime_seconds": seconds})
            else:
                day = _day_field(raw)
                self._shift_total(db, row, seconds)
                store.add_session(db, game_id, day, seconds)
            db.commit()
        return self.game(game_id)

    def _session_row(self, db, session_id):
        row = db.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if row is None:
            raise ValueError("Essa jogatina não existe mais.")
        return row

    def update_session(self, session_id, raw: dict) -> dict:
        seconds, day = _clock_fields(raw), _day_field(raw)
        with self.db() as db:
            session = self._session_row(db, session_id)
            row = self._row(db, session["game_id"])
            post = bool(raw["post"]) if raw.get("post") is not None else bool(session["post"])
            if post and not session["post"]:
                self._only_finished(row)
            # no tempo do jogo só está o que veio antes de zerar
            change = (0 if post else seconds) - (0 if session["post"] else session["seconds"])
            if change:
                self._shift_total(db, row, change)
            db.execute("UPDATE sessions SET day = ?, seconds = ?, post = ? WHERE id = ?", (day, seconds, int(post), session_id))
            db.commit()
        return self.game(session["game_id"])

    def delete_session(self, session_id) -> dict:
        with self.db() as db:
            session = self._session_row(db, session_id)
            if not session["post"]:
                self._shift_total(db, self._row(db, session["game_id"]), -session["seconds"])
            db.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
            db.commit()
        return self.game(session["game_id"])

    # ------------------------------------------------------------------
    # Cronômetro (um de cada vez)
    # ------------------------------------------------------------------
    def stopwatch_seconds(self) -> int:
        w = self._watch
        if w is None:
            return 0
        running = max(0, self._clock() - w["since"]) if w["since"] is not None else 0
        return min(int(w["seconds"] + running), catalog.MAX_SECONDS)

    def stopwatch(self) -> dict:
        """O cronômetro de agora, para as telas."""
        if self._watch is not None:
            with self.db() as db:
                row = db.execute("SELECT name FROM games WHERE id = ?", (self._watch["game_id"],)).fetchone()
            if row is not None:
                return {"active": True, "gameId": self._watch["game_id"], "name": row["name"], "post": bool(self._watch.get("post")),
                        "running": self._watch["since"] is not None, "recovered": self._watch["recovered"],
                        "day": catalog.fmt_date(self._watch["day"])}
        return {"active": False, "gameId": 0, "name": "", "running": False, "recovered": False, "day": "", "post": False}

    def _load_stopwatch(self) -> None:
        """Ao abrir (ou depois de restaurar uma cópia): o tempo que ficou contado volta pausado."""
        self._watch = None
        with self.db() as db:
            raw = store.get_setting(db, WATCH)
            try:
                saved = json.loads(raw or "null")
                game_id, seconds = int(saved["game_id"]), int(saved["seconds"])
                day = date.fromisoformat(saved["day"]).isoformat()
            except (ValueError, TypeError, KeyError):
                return
            if seconds > 0 and db.execute("SELECT 1 FROM games WHERE id = ?", (game_id,)).fetchone():
                self._watch = {"game_id": game_id, "seconds": seconds, "since": None, "day": day, "recovered": True,
                               "post": bool(saved.get("post"))}

    def save_stopwatch(self) -> None:
        """Grava o tempo contado até agora, sem parar de contar."""
        if self._watch is None:
            return
        saved = {"game_id": self._watch["game_id"], "day": self._watch["day"], "seconds": self.stopwatch_seconds()}
        if self._watch.get("post"):
            saved["post"] = 1
        with self.db() as db:
            store.set_setting(db, WATCH, json.dumps(saved))
            db.commit()

    def start_stopwatch(self, game_id) -> None:
        """Começa a contar ou, se já é o cronômetro deste jogo, continua de onde parou."""
        with self.db() as db:
            row = self._row(db, game_id)
        if self._watch is not None and self._watch["game_id"] != game_id:
            raise ValueError(f"O cronômetro está em “{self.stopwatch()['name']}”. "
                             "Conclua essa jogatina antes de começar outra.")
        if self._watch is None:
            if row["status"] not in ("playing", "played", catalog.ENDLESS):
                raise ValueError("O cronômetro é para os jogos que você está jogando, já zerou ou são infinitos.")
            if row["status"] == catalog.ENDLESS and row["finished_on"]:
                raise ValueError("Este jogo foi finalizado. Toque em “Voltar a jogar” na página dele para usar o cronômetro.")
            self._watch = {"game_id": game_id, "seconds": 0, "since": None, "day": store.today_iso(), "recovered": False,
                           "post": row["status"] == "played"}
        if self._watch["since"] is None:
            self._watch["since"] = self._clock()
        self._watch["recovered"] = False
        self.save_stopwatch()

    def pause_stopwatch(self) -> None:
        w = self._watch
        if w is None:
            return
        if w["since"] is not None:
            w["seconds"] += max(0, self._clock() - w["since"])
            w["since"] = None
        w["recovered"] = False
        self.save_stopwatch()

    def finish_stopwatch(self, raw: dict) -> dict:
        """Guarda o tempo conferido na tela e zera o cronômetro, os dois juntos ou nenhum."""
        if self._watch is None:
            raise ValueError("O cronômetro já foi parado.")
        seconds, day = _clock_fields(raw), _day_field(raw)
        game_id = self._watch["game_id"]
        with self.db() as db:
            row = self._row(db, game_id)
            post = bool(self._watch.get("post")) and row["status"] == "played"
            if not post:
                self._shift_total(db, row, seconds)
            store.add_session(db, game_id, day, seconds, post=post)
            store.set_setting(db, WATCH, None)
            db.commit()
        self._watch = None
        return self.game(game_id)

    def discard_stopwatch(self) -> None:
        self.set_setting(WATCH, None)
        self._watch = None

    def _keep_stopwatch_of(self, db, game_id) -> bool:
        """O jogo vai sair da biblioteca: o tempo contado vai junto com ele para a lixeira."""
        if self._watch is None or self._watch["game_id"] != game_id:
            return False
        row, seconds = self._row(db, game_id), self.stopwatch_seconds()
        post = bool(self._watch.get("post")) and row["status"] == "played"
        if not post:
            seconds = min(seconds, catalog.MAX_SECONDS - (row["playtime_seconds"] or 0))
        if seconds > 0:
            if not post:
                self._shift_total(db, row, seconds)
            store.add_session(db, game_id, self._watch["day"], seconds, post=post)
        store.set_setting(db, WATCH, None)
        return True
