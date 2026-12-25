"""Cria, com dados inventados, uma cópia .zip e um resumo dela, para conferir que o Windows abre a cópia do Linux.

Uso, na pasta do projeto: python empacotar/windows/copia_de_teste.py PASTA
"""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "vendor"), str(Path.cwd() / "testes")]
import conftest  # noqa: E402 - cria a casa falsa antes de o aplicativo ser carregado
import servico  # noqa: E402
from test_copia import biblioteca_completa  # noqa: E402

saida = Path(sys.argv[1]).resolve()
saida.mkdir(parents=True, exist_ok=True)
origem, volta = servico.Servico(conftest.CASA / "origem"), servico.Servico(conftest.CASA / "volta")
biblioteca_completa(origem)
origem.make_backup(saida / "copia-do-linux.zip")
volta.restore(saida / "copia-do-linux.zip")
banco = sqlite3.connect(volta.db_path)
tabelas = [n for n, in banco.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]
resumo = {"tabelas": {t: sorted(repr(r) for r in banco.execute(f'SELECT * FROM "{t}"')) for t in tabelas if t != "settings"},
          "capas": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in volta.covers_dir.iterdir()}}
(saida / "resumo.json").write_text(json.dumps(resumo), encoding="utf-8")
print("tabelas", len(resumo["tabelas"]), "capas", len(resumo["capas"]))
