"""Cada jogo: conferir os campos, capas, adicionar, editar, remover, Próximos e rejogadas."""
import uuid
from datetime import date, datetime
from pathlib import Path

import catalog
import store

from regras.comum import (DATE_LABELS, MAX_COVER_BYTES, QUEUE, TEXT_LIMITS, _date_field, _duration_field, _flag,
                          _text, image_extension)

MANY_FIELDS = ("status", "console", "genre", "subgenre")      # o que dá para mudar em vários jogos de uma vez


class Jogos:
    # ------------------------------------------------------------------
    # Validação dos campos (adicionar e editar)
    # ------------------------------------------------------------------
    def clean_fields(self, raw: dict, taxonomy: dict, current=None) -> dict:
        out = {}
        if "name" in raw:
            out["name"] = _text(raw["name"], 200)
            if not out["name"]:
                raise ValueError("Informe o nome do jogo.")
        if "status" in raw:
            if raw["status"] not in catalog.STATUSES:
                raise ValueError("Situação inválida.")
            out["status"] = raw["status"]
        if "score" in raw:
            value = raw["score"]
            if value in (None, "", 0, "0"):
                out["score"] = None
            else:
                try:
                    value = int(float(value))
                except (TypeError, ValueError):
                    raise ValueError("Nota inválida.") from None
                if not 1 <= value <= 11:
                    raise ValueError("A nota vai de 1 a 11.")
                out["score"] = value
        for fname, limit in TEXT_LIMITS.items():
            if fname in raw:
                out[fname] = _text(raw[fname], limit)
        if out.get("console"):
            out["console"] = catalog.canonical(out["console"], taxonomy["consoles"])
        if out.get("genre"):
            out["genre"] = catalog.canonical(out["genre"], taxonomy["genres"])
        genre = out["genre"] if "genre" in out else (current["genre"] if current else None)
        if out.get("subgenre"):
            if not genre:
                raise ValueError("Escolha o gênero antes do subgênero.")
            out["subgenre"] = catalog.canonical(out["subgenre"], taxonomy["types"].get(genre, []))
        elif "genre" in out and "subgenre" not in out and current is not None and current["subgenre"]:
            if not genre or not catalog.subgenre_in(genre, current["subgenre"], taxonomy["types"]):
                out["subgenre"] = None
        if "genre" in out and not out["genre"]:
            out["subgenre"] = None
        for fname in ("started_on", "finished_on", "hundred_on"):
            if fname in raw:
                out[fname] = _date_field(raw[fname], DATE_LABELS[fname])
        start = out.get("started_on", current["started_on"] if current else None)
        end = out.get("finished_on", current["finished_on"] if current else None)
        if start and end and end < start:
            raise ValueError("A data de término não pode ser antes do início.")
        if "playtime" in raw:
            out["playtime_seconds"] = _duration_field(raw["playtime"], "Tempo")
        if "estimate" in raw:
            out["estimate_seconds"] = _duration_field(raw["estimate"], "Duração estimada")
        if "interest" in raw:
            value = str(raw["interest"] or "").strip().lower()
            if value in ("normal", "none"):
                value = ""
            if value not in catalog.INTERESTS:
                raise ValueError("Vontade de jogar inválida.")
            out["interest"] = value or None
        if "difficulty" in raw:
            value = str(raw["difficulty"] or "").strip().upper()
            if value and value not in catalog.DIFFICULTIES:
                raise ValueError("Dificuldade inválida.")
            out["difficulty"] = value or None
        if "hundred" in raw:
            out["hundred"] = _flag(raw["hundred"])
        return out

    @staticmethod
    def automatic_fields(current, data: dict) -> list:
        """Mudar a situação preenche a data vazia com hoje; marcar 100% guarda a data de hoje."""
        filled = []
        today = date.today().isoformat()
        status = data.get("status")
        if status and status != current["status"]:
            field = catalog.STATUS_AUTO_DATE.get(status)
            if field and field not in data and not current[field]:
                start = data.get("started_on", current["started_on"])
                if field != "finished_on" or not start or start <= today:
                    data[field] = today
                    filled.append(field)
        if "hundred" in data:
            if data["hundred"] and not current["hundred"] and "hundred_on" not in data and not current["hundred_on"]:
                data["hundred_on"] = today
                filled.append("hundred_on")
            elif not data["hundred"] and current["hundred"]:
                data["hundred_on"] = None
        return filled

    @staticmethod
    def _new_values(changed, genre, taxonomy) -> list:
        """Console, gênero ou subgênero que ainda não existia nas listas (para avisar que foi criado)."""
        options = {"console": taxonomy["consoles"], "genre": taxonomy["genres"],
                   "subgenre": taxonomy["types"].get(genre or "", [])}
        labels = {"console": "console", "genre": "gênero", "subgenre": "subgênero"}
        created = []
        for field in ("console", "genre", "subgenre"):
            value = changed.get(field)
            if value and catalog.key(value) not in {catalog.key(o) for o in options[field]}:
                created.append({"field": field, "label": labels[field], "value": value})
        return created

    # ------------------------------------------------------------------
    # Capas e imagens do perfil
    # ------------------------------------------------------------------
    def save_cover_bytes(self, data: bytes) -> str:
        if len(data) > MAX_COVER_BYTES:
            raise ValueError("Imagem muito grande (máximo de 20 MB).")
        ext = image_extension(data[:16])
        if not ext:
            raise ValueError("Formato de imagem não suportado (use JPG, PNG, WEBP ou GIF).")
        filename = f"capa_{uuid.uuid4().hex}{ext}"
        path = self.covers_dir / filename
        try:
            path.write_bytes(data)
        except OSError:
            path.unlink(missing_ok=True)      # não deixa uma imagem cortada
            raise
        return filename

    def save_cover_file(self, path) -> str:
        path = Path(path)
        if not path.is_file():
            raise ValueError("Não encontrei essa imagem.")
        if path.stat().st_size > MAX_COVER_BYTES:
            raise ValueError("Imagem muito grande (máximo de 20 MB).")
        return self.save_cover_bytes(path.read_bytes())

    def set_cover(self, game_id, filename) -> str:
        with self.db() as db:
            row = self._row(db, game_id)
            store.update_game(db, game_id, {"cover": filename})
            db.commit()
            self._remove_cover_files(db, [row["cover"]])
        return self.cover_url(filename)

    def remove_cover(self, game_id):
        with self.db() as db:
            row = self._row(db, game_id)
            store.update_game(db, game_id, {"cover": None})
            db.commit()
            self._remove_cover_files(db, [row["cover"]])

    def discard_cover(self, filename):
        """Apaga uma imagem salva que acabou não sendo usada (cadastro cancelado)."""
        if filename:
            with self.db() as db:
                self._remove_cover_files(db, [filename])

    # ------------------------------------------------------------------
    # Adicionar, editar, remover
    # ------------------------------------------------------------------
    def add_game(self, raw: dict, cover_file="", confirm_dup=False) -> dict:
        """Cadastra um jogo. Devolve {"id"} ou {"duplicate": jogo} quando o nome já existe."""
        fields = ("name", "status", "console", "genre", "subgenre", "started_on", "finished_on", "playtime",
                  "score", "difficulty", "completion", "drop_reason", "review", "hundred", "estimate", "interest")
        raw = {f: raw.get(f, "") for f in fields}
        with self.db() as db:
            taxonomy = self.taxonomy(db)
            data = self.clean_fields(raw, taxonomy)
            if not data.get("name"):
                raise ValueError("Informe o nome do jogo.")
            same = [g for g in self.find_games(data["name"]) if g["exact"]]
            if same and not confirm_dup:
                return {"duplicate": same[0]}
            if cover_file:
                data["cover"] = cover_file
            if data.get("hundred"):
                data["hundred_on"] = data.get("finished_on") or date.today().isoformat()
            if data["status"] not in QUEUE:
                data.pop("interest", None)
            created = self._new_values(data, data.get("genre"), taxonomy)
            game_id = store.insert_game(db, data)
            store.sync_hundred_achievement(db, game_id)
            store.log_activity(db, game_id, data["name"], "added", to_status=data["status"])
            store.set_setting(db, "last_status", data["status"])
            db.commit()
        return {"id": game_id, "name": data["name"], "statusLabel": catalog.STATUSES[data["status"]],
                "status": data["status"], "console": data.get("console") or "", "created": created}

    def update_game(self, game_id, raw: dict) -> dict:
        """Salva um ou mais campos e devolve o jogo atualizado + quais datas foram preenchidas sozinhas."""
        if not raw:
            raise ValueError("Nada para atualizar.")
        with self.db() as db:
            row = self._row(db, game_id)
            taxonomy = self.taxonomy(db)
            data = self.clean_fields(raw, taxonomy, current=row)
            if not data:
                raise ValueError("Nada para atualizar.")
            filled = self.automatic_fields(row, data)
            changed = {k: data[k] for k in ("console", "genre", "subgenre") if data.get(k) and data[k] != row[k]}
            created = self._new_values(changed, data.get("genre", row["genre"]), taxonomy)
            self._write(db, row, data)
            status = data.get("status", row["status"])
            db.commit()
        # A data do 100% aparece do lado do botão; o aviso fica só para as datas de início e término.
        labels = {"started_on": "início", "finished_on": "término"}
        return {"game": self.game(game_id), "auto": [labels[f] for f in filled if f in labels],
                "created": created, "statusChanged": status != row["status"]}

    @staticmethod
    def _write(db, row, data) -> None:
        """Grava campos já conferidos e o que vem junto: conquista do 100%, histórico e lugar nos próximos."""
        game_id = row["id"]
        store.update_game(db, game_id, data)
        if "hundred" in data or "hundred_on" in data:
            store.sync_hundred_achievement(db, game_id)
        name = data.get("name", row["name"])
        status = data.get("status", row["status"])
        if status != row["status"]:
            store.log_activity(db, game_id, name, "status", from_status=row["status"], to_status=status)
            if status not in QUEUE:
                queue = store.queue_ids(db)
                if game_id in queue:
                    store.set_queue(db, [g for g in queue if g != game_id])
        if data.get("hundred") and not row["hundred"]:
            store.log_activity(db, game_id, name, "hundred")

    def update_many(self, game_ids, raw: dict, dates=False) -> dict:
        """Muda situação, console, gênero ou subgênero de vários jogos: ou todos mudam, ou nenhum.

        O que vier vazio continua como está em cada jogo. `dates` anota hoje nas datas vazias, como na mudança de
        um jogo só; fica desligado porque quem arruma muitos jogos de uma vez quase nunca os jogou hoje.
        Devolve {"changed": quantos mudaram, "created": valores novos, "undo": ficha para undo_many}.
        """
        raw = {k: raw[k] for k in MANY_FIELDS if str(raw.get(k) or "").strip()}
        ids = list(dict.fromkeys(int(g) for g in game_ids))
        if not ids:
            raise ValueError("Escolha pelo menos um jogo.")
        if not raw:
            raise ValueError("Escolha o que mudar: situação, console ou gênero.")
        if "subgenre" in raw and "genre" not in raw:
            raise ValueError("Escolha o gênero antes do subgênero.")
        undo, new_values = [], {}
        with self.db() as db:
            taxonomy = self.taxonomy(db)
            for game_id in ids:
                row = self._row(db, game_id)
                data = self.clean_fields(raw, taxonomy, current=row)
                if dates:
                    self.automatic_fields(row, data)
                data = {k: v for k, v in data.items() if v != row[k]}
                if not data:
                    continue
                before = self._undo_state(game_id, db)
                self._write(db, row, data)
                undo.append(self._undo_note(game_id, before, self._undo_state(game_id, db)))
                new_values.update((k, data[k]) for k in ("console", "genre", "subgenre") if data.get(k))
            created = self._new_values(new_values, catalog.canonical(raw.get("genre", ""), taxonomy["genres"]), taxonomy)
            db.commit()
        return {"changed": len(undo), "created": created, "undo": undo}

    def undo_many(self, undo: list) -> int:
        """Desfaz update_many. Jogo apagado ou que mudou de situação de novo fica como a pessoa deixou."""
        back = 0
        with self.db() as db:
            # os lugares nos próximos voltam na ordem em que cada jogo saiu de lá
            for note in reversed(undo):
                row = db.execute("SELECT status FROM games WHERE id = ?", (note["id"],)).fetchone()
                if row is None or ("status" in note["fields"] and row["status"] != note["fields"]["status"][1]):
                    continue
                self._undo_in(db, note)
                back += 1
            db.commit()
        return back

    def touch_game(self, game_id) -> None:
        """"Ainda estou jogando": só marca que o jogo foi mexido hoje."""
        with self.db() as db:
            self._row(db, game_id)
            db.execute("UPDATE games SET updated_at = ? WHERE id = ?", (store.now_iso(), game_id))
            db.commit()

    def quick_status(self, game_id, status, fields=None) -> tuple:
        """Muda a situação, e o que mais vier em `fields`, de uma vez.

        Devolve (resultado, ficha para desfazer só o que esta ação mudou).
        """
        before = self._undo_state(game_id)
        result = self.update_game(game_id, {**(fields or {}), "status": status})
        return result, self._undo_note(game_id, before, self._undo_state(game_id))

    @staticmethod
    def _undo_note(game_id, before, after) -> dict:
        """A ficha para desfazer: só o que mudou entre os dois momentos."""
        return {
            "id": game_id,
            "fields": {k: (old, after["fields"][k]) for k, old in before["fields"].items() if old != after["fields"][k]},
            "updated_at": (before["updated_at"], after["updated_at"]),
            "queue_index": before["queue"].index(game_id) if game_id in before["queue"]
                           and game_id not in after["queue"] else None,
            "activity": [a for a in after["activity"] if a not in before["activity"]]}

    def _undo_state(self, game_id, db=None) -> dict:
        if db is None:
            with self.db() as conn:
                return self._undo_state(game_id, conn)
        row = self._row(db, game_id)
        return {"fields": {k: row[k] for k in store.EDITABLE_FIELDS}, "updated_at": row["updated_at"],
                "queue": store.queue_ids(db), "activity": [a["id"] for a in store.list_activity(db, game_id)]}

    def undo_quick_status(self, undo: dict) -> dict:
        """Desfaz a mudança de situação. O que a pessoa escreveu ou trocou depois dela continua como está."""
        with self.db() as db:
            row = self._row(db, undo["id"])
            if "status" in undo["fields"] and row["status"] != undo["fields"]["status"][1]:
                raise ValueError("A situação desse jogo já mudou de novo depois disso.")
            self._undo_in(db, undo)
            db.commit()
        return self.game(undo["id"])

    def _undo_in(self, db, undo) -> None:
        game_id = undo["id"]
        row = self._row(db, game_id)
        store.update_game(db, game_id, {k: old for k, (old, new) in undo["fields"].items() if row[k] == new},
                          touch=False)
        if row["updated_at"] == undo["updated_at"][1]:
            db.execute("UPDATE games SET updated_at = ? WHERE id = ?", (undo["updated_at"][0], game_id))
        store.sync_hundred_achievement(db, game_id)
        for activity_id in undo["activity"]:
            db.execute("DELETE FROM activity WHERE id = ?", (activity_id,))
        queue = store.queue_ids(db)
        if undo["queue_index"] is not None and game_id not in queue and len(queue) < store.QUEUE_MAX:
            queue.insert(undo["queue_index"], game_id)
            store.set_queue(db, queue)

    def delete_game(self, game_id) -> dict:
        with self.db() as db:
            row = self._row(db, game_id)
            kept = self._keep_stopwatch_of(db, game_id)
            trash_id = store.trash_game(db, game_id)
            db.commit()
        if kept:
            self._watch = None
        return {"trashId": trash_id, "name": row["name"]}

    def undo_delete(self, trash_id) -> dict:
        with self.db() as db:
            game_id = store.restore_from_trash(db, trash_id)
            db.commit()
            if not game_id:
                raise ValueError("Esse jogo não está mais na lixeira.")
            name = self._row(db, game_id)["name"]
        return {"id": game_id, "name": name}

    def trash(self) -> list:
        with self.db() as db:
            rows = store.list_trash(db)
        out = []
        for r in rows:
            try:
                when = datetime.fromisoformat(r["deleted_at"]).astimezone()
                label = f"{when:%d/%m/%Y às %H:%M}"
            except ValueError:
                label = ""
            out.append({"id": r["id"], "name": r["name"], "cover": self.cover_url(r["cover"]), "when": label})
        return out

    # ------------------------------------------------------------------
    # Próximos (a fila curta do que jogar em seguida)
    # ------------------------------------------------------------------
    def queue(self) -> list:
        with self.db() as db:
            ids = store.queue_ids(db)
            rows = {r["id"]: r for r in db.execute("SELECT * FROM games")}
        order = {game_id: i for i, game_id in enumerate(ids, start=1)}
        return [self.card(rows[g], order) for g in ids if g in rows]

    def queue_add(self, game_id) -> str:
        with self.db() as db:
            row = self._row(db, game_id)
            ids = store.queue_ids(db)
            if game_id in ids:
                return f"“{row['name']}” já está em {ids.index(game_id) + 1}º nos próximos."
            if row["status"] not in QUEUE:
                raise ValueError("Só entram em Próximos os jogos da fila ou da lista de desejos.")
            if len(ids) >= store.QUEUE_MAX:
                raise ValueError(f"Os {store.QUEUE_MAX} lugares de Próximos estão ocupados. "
                                 "Tire um jogo de lá antes de colocar outro.")
            ids = store.set_queue(db, ids + [game_id])
            db.commit()
        return f"“{row['name']}” entrou em {len(ids)}º nos próximos."

    def queue_remove(self, game_id) -> None:
        with self.db() as db:
            store.set_queue(db, [g for g in store.queue_ids(db) if g != game_id])
            db.commit()

    def queue_move(self, game_id, step) -> None:
        with self.db() as db:
            ids = store.queue_ids(db)
            if game_id not in ids:
                return
            i = ids.index(game_id)
            j = max(0, min(len(ids) - 1, i + int(step)))
            ids.insert(j, ids.pop(i))
            store.set_queue(db, ids)
            db.commit()

    # ------------------------------------------------------------------
    # Rejogadas
    # ------------------------------------------------------------------
    def _clean_replay(self, raw: dict, taxonomy) -> dict:
        data = {
            "started_on": _date_field(raw.get("started_on", ""), "Data de início"),
            "finished_on": _date_field(raw.get("finished_on", ""), "Data de término"),
            "playtime_seconds": _duration_field(raw.get("playtime", ""), "Tempo"),
            "console": _text(raw.get("console", ""), 60),
            "note": _text(raw.get("note", ""), 2000),
        }
        if data["console"]:
            data["console"] = catalog.canonical(data["console"], taxonomy["consoles"])
        if data["started_on"] and data["finished_on"] and data["finished_on"] < data["started_on"]:
            raise ValueError("A data de término não pode ser antes do início.")
        if not any(data.values()):
            raise ValueError("Preencha pelo menos a data ou o tempo da rejogada.")
        return data

    def add_replay(self, game_id, raw: dict) -> dict:
        with self.db() as db:
            row = self._row(db, game_id)
            data = self._clean_replay(raw, self.taxonomy(db))
            store.add_replay(db, game_id, data)
            store.log_activity(db, game_id, row["name"], "replay")
            db.execute("UPDATE games SET updated_at = ? WHERE id = ?", (store.now_iso(), game_id))
            db.commit()
        return self.game(game_id)

    def update_replay(self, replay_id, raw: dict) -> dict:
        with self.db() as db:
            row = db.execute("SELECT game_id FROM replays WHERE id = ?", (replay_id,)).fetchone()
            if row is None:
                raise ValueError("Essa rejogada não existe mais.")
            store.update_replay(db, replay_id, self._clean_replay(raw, self.taxonomy(db)))
            db.commit()
        return self.game(row["game_id"])

    def delete_replay(self, replay_id) -> dict:
        with self.db() as db:
            row = db.execute("SELECT game_id FROM replays WHERE id = ?", (replay_id,)).fetchone()
            if row is None:
                raise ValueError("Essa rejogada não existe mais.")
            db.execute("DELETE FROM replays WHERE id = ?", (replay_id,))
            db.commit()
        return self.game(row["game_id"])
