#!/usr/bin/env python3
"""Abre no aplicativo do computador as cópias feitas pelo Kotlin e confere que chegou tudo. Uso: conferir_volta.py PASTA_DAS_PROVAS"""
import json
import os
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / "vendor")]
os.environ["BACKLOG_DATA_DIR"] = tempfile.mkdtemp()
import servico  # noqa: E402
import spreadsheet  # noqa: E402

pastas = sorted(p.parent for p in Path(sys.argv[1]).glob("*/copia-do-kotlin.zip"))
assert pastas, "nenhuma cópia feita pelo Kotlin"
for pasta in pastas:
    s = servico.Servico(tempfile.mkdtemp())
    s.restore(pasta / "copia-do-kotlin.zip")
    quero = json.loads((pasta / "estado-do-kotlin.json").read_text("utf-8"))
    with s.db() as db:
        jogos = [list(r) for r in db.execute("SELECT * FROM games ORDER BY id")]
        assert len(jogos) == len(quero["games"]), (len(jogos), len(quero["games"]))
        assert [[j[0], j[1]] for j in jogos] == [[j[0], j[1]] for j in quero["games"]]
        for tabela in ("replays", "sessions", "activity", "trash", "up_next", "top10"):
            n = db.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]
            assert n == len(quero[tabela]), (tabela, n, len(quero[tabela]))
        lixo = [r[0] for r in db.execute("SELECT id FROM trash")]
    for item in lixo:
        s.undo_delete(item)      # o que o Kotlin pôs na lixeira volta no computador
    s.home(), s.stats(), s.library({})
    print(f"{pasta.name}: {len(jogos)} jogos e {len(lixo)} da lixeira abriram no computador")
    for nome in ("daqui", "final"):
        nossa, deles = (spreadsheet.read_workbook(pasta / f"{nome}{fim}.xlsx") for fim in ("", "-do-kotlin"))
        for campo in vars(nossa):
            assert getattr(nossa, campo) == getattr(deles, campo), (pasta.name, nome, campo, getattr(nossa, campo), getattr(deles, campo))
    print(f"{pasta.name}: as planilhas do Kotlin dizem o mesmo que as do computador")
