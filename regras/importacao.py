"""Capas em lote e planilha (importar e exportar)."""
import secrets
import sqlite3
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

import catalog
import erros
import spreadsheet
import store

from regras.comum import MAX_COVER_BYTES, MAX_SHEET_BYTES, TOKEN_RE, log


class Importacao:
    def bulk_covers(self, paths, replace=False) -> list:
        """Aplica capas pelo nome do arquivo. Se não existe jogo com esse nome, cadastra um novo na fila.

        Se o disco falhar no meio, para ali e o resumo diz o que já entrou e o que faltou.
        """
        by_key = defaultdict(list)
        matched, skipped, created, invalid, too_big = [], [], [], [], []
        stopped = None
        done = set()         # imagens já resolvidas (aplicadas, ignoradas ou recusadas)
        new_paths, repeated = [], []
        paths = [Path(raw) for raw in paths]

        def save(path):
            """Guarda a imagem e devolve o nome dela, ou None se não serve (e anota por quê)."""
            if path.is_file() and path.stat().st_size > MAX_COVER_BYTES:
                too_big.append(path.name)
                return None
            try:
                return self.save_cover_file(path)
            except ValueError:
                invalid.append(path.name)
                return None

        try:
            with self.db() as db:
                for row in db.execute("SELECT id, name, cover FROM games"):
                    by_key[catalog.name_key(row["name"])].append(row)
                for path in paths:
                    targets = by_key.get(catalog.name_key(path.stem), [])
                    if not targets:
                        new_paths.append(path)
                        continue
                    targets = [t for t in targets if replace or not t["cover"]]
                    if not targets:
                        skipped.append(path.name)
                    else:
                        filename = save(path)
                        if filename:
                            try:
                                for target in targets:
                                    store.update_game(db, target["id"], {"cover": filename}, touch=False)
                                db.commit()
                            except sqlite3.Error:
                                db.rollback()
                                self._remove_cover_files(db, [filename])
                                raise
                            matched.extend(t["name"] for t in targets)
                            self._remove_cover_files(db, [t["cover"] for t in targets])
                    done.add(path)
            # Jogos novos: o nome do arquivo vira o nome do jogo e ele entra em "Na fila".
            for path in new_paths:
                name = " ".join(path.stem.split())
                key = catalog.name_key(name)
                if not key:
                    invalid.append(path.name)
                elif any(catalog.name_key(c) == key for c in created):
                    repeated.append(path.name)
                else:
                    filename = save(path)
                    if filename:
                        try:
                            self.add_game({"name": name, "status": "backlog"}, cover_file=filename, confirm_dup=True)
                        except BaseException as exc:
                            self.discard_cover(filename)
                            if not isinstance(exc, ValueError):
                                raise
                            invalid.append(path.name)
                        else:
                            created.append(name)
                done.add(path)
        except (OSError, sqlite3.Error) as exc:
            log.exception("As capas em lote pararam no meio")
            stopped = erros.explicar(exc) or "algo deu errado ao gravar"
        out = []
        if matched:
            out.append(("ok", f"{len(matched)} capa(s) aplicada(s): {', '.join(matched)}."))
        if created:
            out.append(("ok", f"{len(created)} jogo(s) novo(s) na fila, com a capa: {', '.join(created)}."))
        if skipped:
            out.append(("info", f"{len(skipped)} imagem(ns) ignorada(s) porque o jogo já tinha capa "
                                "(marque “substituir” para trocar)."))
        if repeated:
            out.append(("info", f"{len(repeated)} imagem(ns) repetida(s) no mesmo lote foram ignoradas: "
                                + ", ".join(repeated) + "."))
        if too_big:
            out.append(("error", "Passam do limite de 20 MB: " + ", ".join(too_big) + "."))
        if invalid:
            out.append(("error", "Não são imagens válidas: " + ", ".join(invalid) + "."))
        if stopped:
            left = [p.name for p in paths if p not in done]
            out.append(("error", f"Parei no meio: {stopped}. Faltaram {len(left)} imagem(ns): {', '.join(left)}."))
        if not out:
            out.append(("error", "Escolha uma ou mais imagens."))
        return [{"kind": k, "text": t} for k, t in out]

    # Planilha ----------------------------------------------------------
    def import_preview(self, path, overwrite=False) -> dict:
        path = Path(path)
        data = path.read_bytes() if path.is_file() and path.stat().st_size <= MAX_SHEET_BYTES else b""
        if not data.startswith(b"PK"):
            raise ValueError("Esse arquivo não parece uma planilha .xlsx.")
        try:
            parsed = spreadsheet.read_workbook(data)
        except Exception:  # arquivo corrompido ou formato que o openpyxl não entende
            raise ValueError("Não consegui ler essa planilha. Salve como .xlsx e tente de novo.") from None
        token = secrets.token_hex(16)
        (self.import_dir / f"{token}.xlsx").write_bytes(data)
        with self.db() as db:
            report = spreadsheet.run_import(db, parsed, overwrite=overwrite, dry_run=True)
        kinds = {"zerados": "zerados e em andamento", "dropped": "abandonados", "status": "com coluna de situação"}
        extras = []
        if report["taxonomy"]:
            extras.append(f"Listas: {', '.join(report['taxonomy'])} novos nas sugestões")
        if report["top10"]:
            extras.append(f"Favoritos: {', '.join(report['top10'])}")
        if report["achievements"]:
            extras.append(f"Conquistas: {', '.join(report['achievements'])}")
        if report["replays"]:
            extras.append(catalog.plural(report["replays"], "rejogada nova", "rejogadas novas"))
        if report["queue"]:
            extras.append("Próximos: " + ", ".join(report["queue"]))
        if report["settings"]:
            extras.append(f"Também: {', '.join(report['settings'])}")
        return {
            "token": token, "file": path.name, "overwrite": overwrite,
            "new": report["new"], "updated": [f"{n} ({', '.join(f)})" for n, f in report["updated"]],
            "unchanged": len(report["unchanged"]),
            "sheets": [f"Aba “{n}”: {c} jogo(s) ({kinds.get(k, k)})" for n, k, c in report["sheets"]],
            "extras": extras, "warnings": report["warnings"],
            "hasChanges": bool(report["new"] or report["updated"] or report["top10"] or report["achievements"]
                               or report["settings"] or report["taxonomy"] or report["replays"] or report["queue"]),
        }

    def import_confirm(self, token, overwrite=False) -> str:
        path = self.import_dir / f"{token}.xlsx"
        if not TOKEN_RE.match(token or "") or not path.exists():
            raise ValueError("A prévia expirou. Escolha a planilha de novo.")
        store.backup_to(self.db_path, self.backups_dir /
                        f"backlog-antes-da-importacao-{datetime.now():%Y-%m-%d_%H%M%S}.db")
        with self.db() as db:
            report = spreadsheet.run_import(db, spreadsheet.read_workbook(path), overwrite=overwrite)
        path.unlink(missing_ok=True)
        store.prune_safety_copies(self.backups_dir)
        return (f"Importação concluída: {len(report['new'])} novo(s), {len(report['updated'])} atualizado(s), "
                f"{len(report['unchanged'])} sem mudanças. Uma cópia do banco foi guardada antes.")

    def export_sheet(self, dest) -> str:
        with self.db() as db:
            data = spreadsheet.export_workbook(db)
        Path(dest).write_bytes(data)
        return str(dest)

    def export_name(self):
        return f"masterizando-games-{date.today().isoformat()}.xlsx"
