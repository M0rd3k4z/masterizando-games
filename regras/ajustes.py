"""Personalização, listas e renomear em todos os jogos."""
from collections import Counter
from datetime import date, datetime
from pathlib import Path

import catalog
import desktop
import store

from regras.comum import (AUTO_BACKUP_DAYS, AUTO_BACKUP_KEEP, HOME_SECTIONS, HOME_START, RENAME_KINDS, UI_KEYS, UI_OPTIONS,
                          VERSION, WIPE_WORD, _date_field, _days_since, _text)


class Ajustes:
    # ------------------------------------------------------------------
    # Personalização
    # ------------------------------------------------------------------
    def ui(self, db=None) -> dict:
        if db is None:
            with self.db() as conn:
                return self.ui(conn)
        out = {}
        for name, options in UI_OPTIONS.items():
            value = store.get_setting(db, UI_KEYS[name])
            out[name] = value if value in options else options[0]
        hidden = store.get_setting(db, UI_KEYS["hidden"])
        if hidden is None:                    # a pessoa nunca escolheu
            out["hidden"] = [s for s in HOME_SECTIONS if s not in HOME_START]
        else:
            out["hidden"] = [s for s in hidden.split(",") if s in HOME_SECTIONS]
        return out

    def set_ui(self, name, value) -> dict:
        if name == "hidden":
            items = value if isinstance(value, (list, tuple)) else str(value or "").split(",")
            # "-" é "nenhuma escondida": um ajuste vazio não fica guardado e voltaria ao Início curto
            value = ",".join(s for s in HOME_SECTIONS if s in items) or "-"
        elif name not in UI_OPTIONS or str(value) not in UI_OPTIONS[name]:
            raise ValueError("Opção inválida.")
        self.set_setting(UI_KEYS[name], value)
        return self.ui()

    def software_render(self) -> bool:
        return (self.data_dir / "desenho-por-software").exists()

    def set_software_render(self, on) -> None:
        flag = self.data_dir / "desenho-por-software"
        if on:
            flag.write_text("1", encoding="utf-8")
        else:
            flag.unlink(missing_ok=True)

    # ------------------------------------------------------------------
    # Ajustes
    # ------------------------------------------------------------------
    def settings_info(self) -> dict:
        with self.db() as db:
            taxonomy = store.load_taxonomy(db)
            no_cover = db.execute("SELECT COUNT(*) FROM games WHERE cover IS NULL OR cover = ''").fetchone()[0]
            total = db.execute("SELECT COUNT(*) FROM games").fetchone()[0]
            journey = store.get_setting(db, "journey_start", "")
            last_zip = store.get_setting(db, "last_zip_backup", "")
            auto_dir = store.get_setting(db, "auto_backup_dir", "")
            auto_on = store.get_setting(db, "auto_backup_on") == "1"
            auto_last = store.get_setting(db, "auto_backup_last", "")
            goal = self.goal(db=db)
            can_wipe = self.has_library(db)
        backups = sorted((p for p in self.backups_dir.iterdir() if p.is_file()),
                         key=lambda p: p.stat().st_mtime, reverse=True)
        zip_days = _days_since(last_zip) if last_zip else None
        auto_days = _days_since(auto_last) if auto_last else None
        return {
            "consoles": "\n".join(taxonomy["consoles"]),
            "genres": "\n".join(taxonomy["genres"]),
            "types": [{"genre": g, "values": "\n".join(taxonomy["types"].get(g, []))} for g in taxonomy["genres"]],
            "noCover": no_cover, "total": total, "journeyStart": catalog.fmt_date(journey),
            "dataDir": str(self.data_dir), "backupsDir": str(self.backups_dir),
            "lastBackups": [{"name": p.name, "when": f"{datetime.fromtimestamp(p.stat().st_mtime):%d/%m/%Y %H:%M}"}
                            for p in backups[:4]],
            "totalBackups": len(backups),
            "lastZip": ("Última cópia .zip feita " + catalog.fmt_ago(zip_days) + ".") if zip_days is not None
                       else "Você ainda não fez nenhuma cópia .zip por aqui.",
            "zipOld": total > 0 and (zip_days is None or zip_days > 30),
            "autoDir": auto_dir, "autoOn": auto_on,
            "autoDirOk": bool(auto_dir) and Path(auto_dir).is_dir(),
            "autoLast": ("Última cópia automática " + catalog.fmt_ago(auto_days) + ".") if auto_days is not None else "",
            "autoEvery": AUTO_BACKUP_DAYS, "autoKeep": AUTO_BACKUP_KEEP,
            "canIntegrate": desktop.can_integrate(), "menuReady": bool(desktop.WINDOWS or desktop.FLATPAK), "menuInstalled": desktop.menu_entry_installed(),
            "version": VERSION, "trashDays": store.TRASH_DAYS,
            "canWipe": can_wipe, "wipedCopy": self.wiped_copy(), "wipeWord": WIPE_WORD,
            "goal": goal, "year": date.today().year,
            "softwareRender": self.software_render(),
            "homeSections": [{"key": k, "label": v} for k, v in HOME_SECTIONS.items()],
        }

    def set_journey(self, text):
        self.set_setting("journey_start", _date_field(text))

    @staticmethod
    def _lines(text):
        return catalog.merge_unique([], (line.strip() for line in str(text or "").splitlines()))

    def save_lists(self, consoles: str, genres: str, types: list):
        """types: [{"genre": ..., "values": "linha\\nlinha"}]."""
        genre_list = self._lines(genres)
        mapped = {}
        for item in types or []:
            canonical = catalog.canonical(item.get("genre", ""), genre_list)
            if canonical in genre_list:
                mapped[canonical] = self._lines(item.get("values", ""))
        with self.db() as db:
            store.save_taxonomy(db, {"consoles": self._lines(consoles), "genres": genre_list,
                                     "types": {g: mapped.get(g, []) for g in genre_list}})
            db.commit()

    def reset_genres(self):
        with self.db() as db:
            taxonomy = store.load_taxonomy(db)
            store.save_taxonomy(db, catalog.default_taxonomy(taxonomy["consoles"]))
            db.commit()

    def value_counts(self, kind) -> list:
        """Valores em uso num campo (console, genre ou subgenre), com quantos jogos usam cada um."""
        if kind not in RENAME_KINDS:
            raise ValueError("Campo inválido.")
        with self.db() as db:
            rows = db.execute("SELECT console, genre, subgenre FROM games").fetchall()
        counts = Counter()
        for r in rows:
            if kind == "subgenre":
                if r["subgenre"]:
                    counts[(r["subgenre"], r["genre"] or "")] += 1
            elif r[kind]:
                counts[(r[kind], "")] += 1
        return [{"value": value, "genre": genre, "count": count,
                 "label": f"{value} ({genre})" if genre else value}
                for (value, genre), count in sorted(counts.items(), key=lambda item: (catalog.key(item[0][0]),
                                                                                      catalog.key(item[0][1])))]

    def rename_value(self, kind, old, new, genre="") -> dict:
        """Troca um console, gênero ou subgênero em todos os jogos e nas listas de sugestões.

        Se o nome novo já existe, os dois se juntam. Antes, guarda uma cópia do banco. Devolve
        {"changed": quantos jogos mudaram, "undo": ficha para undo_rename}.
        """
        if kind not in RENAME_KINDS:
            raise ValueError("Campo inválido.")
        old, new = _text(old, 60), _text(new, 60)
        if not old:
            raise ValueError("Escolha o que renomear.")
        if not new:
            raise ValueError("Escreva o nome novo.")
        wanted, scope = catalog.key(old), catalog.key(genre)
        store.backup_to(self.db_path, self.backups_dir / f"backlog-antes-de-renomear-{datetime.now():%Y-%m-%d_%H%M%S}.db")
        store.prune_safety_copies(self.backups_dir)
        games = {}
        with self.db() as db:
            lists_before = store.get_setting(db, "taxonomy")
            for r in db.execute("SELECT id, console, genre, subgenre FROM games").fetchall():
                if catalog.key(r[kind]) != wanted or (kind == "subgenre" and scope and catalog.key(r["genre"]) != scope):
                    continue
                if r[kind] != new:
                    db.execute(f"UPDATE games SET {kind} = ? WHERE id = ?", (new, r["id"]))  # kind vem de RENAME_KINDS
                    games[r["id"]] = r[kind]
            taxonomy = store.load_taxonomy(db)
            swap = lambda values: catalog.merge_unique([], [new if catalog.key(v) == wanted else v for v in values])  # noqa: E731
            if kind == "console":
                taxonomy["consoles"] = swap(taxonomy["consoles"])
            elif kind == "genre":
                taxonomy["genres"] = swap(taxonomy["genres"])
                types = {}
                for g, values in taxonomy["types"].items():
                    target = new if catalog.key(g) == wanted else g
                    types[target] = catalog.merge_unique(types.get(target, []), values)
                taxonomy["types"] = types
            else:
                taxonomy["types"] = {g: (swap(values) if not scope or catalog.key(g) == scope else values)
                                     for g, values in taxonomy["types"].items()}
            store.save_taxonomy(db, taxonomy)
            lists_after = store.get_setting(db, "taxonomy")
            db.commit()
        return {"changed": len(games), "undo": {"kind": kind, "old": old, "new": new, "games": games,
                                                "lists": (lists_before, lists_after)}}

    def undo_rename(self, undo) -> int:
        """Desfaz rename_value. Um jogo editado depois disso fica como a pessoa deixou."""
        kind, back = undo["kind"], 0
        with self.db() as db:
            for game_id, value in undo["games"].items():
                back += db.execute(f"UPDATE games SET {kind} = ? WHERE id = ? AND {kind} = ?",   # kind vem de RENAME_KINDS
                                   (value, game_id, undo["new"])).rowcount
            before, after = undo["lists"]
            if store.get_setting(db, "taxonomy") == after:
                store.set_setting(db, "taxonomy", before)
            # se as listas foram mexidas depois, ficam: o nome antigo reaparece nelas por estar em uso
            db.commit()
        return back
