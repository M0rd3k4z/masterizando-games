"""Bancos de versões antigas são atualizados sem perder nada."""
import sqlite3

import pytest

import servico
import store
from apoio import consulta, jogo, nomes

COLUNAS_ANTIGAS = ("id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, cover TEXT, status TEXT NOT NULL, "
                   "rating REAL, review TEXT, genres TEXT, platforms TEXT, playtime_seconds INTEGER, "
                   "finished_on TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL")


def banco_antigo(pasta, versao, colunas_a_mais="", **valores):
    pasta.mkdir()
    db = sqlite3.connect(pasta / "backlog.db")
    db.execute(f"CREATE TABLE games ({COLUNAS_ANTIGAS}{colunas_a_mais})")
    dados = {"name": "Relíquia", "status": "played", "review": "Opinião\ncom duas linhas", "playtime_seconds": 3600,
             "finished_on": "2023-05-06", "created_at": "2023-01-01", "updated_at": "2023-05-06"} | valores
    db.execute(f"INSERT INTO games ({', '.join(dados)}) VALUES ({', '.join('?' * len(dados))})", list(dados.values()))
    db.execute(f"PRAGMA user_version = {versao}")
    db.commit()
    db.close()
    return pasta


@pytest.mark.parametrize("versao", range(1, store.SCHEMA_VERSION))
def test_atualiza_e_guarda_uma_copia_de_antes(tmp_path, versao):
    s = servico.Servico(banco_antigo(tmp_path / "dados", versao))
    assert s.upgraded_from == versao
    assert store.schema_version(s.db_path) == store.SCHEMA_VERSION
    assert consulta(s, "SELECT name, status, review, playtime_seconds, finished_on FROM games") == [
        ("Relíquia", "played", "Opinião\ncom duas linhas", 3600, "2023-05-06")]
    copia, = s.backups_dir.glob("backlog-antes-da-versao-*.db")
    assert store.schema_version(copia) == versao                 # a cópia é do banco como estava
    s.game(1), s.home(), s.stats(), s.library({})                # as telas conseguem usar os dados


def test_estrelas_viram_nota_e_generos_se_separam(tmp_path):
    s = servico.Servico(banco_antigo(tmp_path / "dados", 2, rating=4.5, genres="RPG, JRPG", platforms="PS2"))
    assert consulta(s, "SELECT score, genre, subgenre, console FROM games") == [(9, "RPG", "JRPG", "PS2")]


def test_ouro_vira_selo_de_100(tmp_path):
    s = servico.Servico(banco_antigo(tmp_path / "dados", 4, ", completion_tier TEXT", completion_tier="Ouro"))
    assert consulta(s, "SELECT hundred, hundred_on FROM games") == [(1, "2023-05-06")]
    assert consulta(s, "SELECT kind, game_id FROM achievements") == [("hundred", 1)]


def test_generos_em_ingles_passam_para_portugues(tmp_path):
    s = servico.Servico(banco_antigo(tmp_path / "dados", 5, ", genre TEXT, subgenre TEXT",
                                     genre="Puzzle", subgenre="Escape room"))
    assert consulta(s, "SELECT genre, subgenre FROM games") == [("Quebra-cabeça", "Sala de fuga")]


def test_abrir_de_novo_nao_repete_a_atualizacao(tmp_path):
    pasta = banco_antigo(tmp_path / "dados", 3)
    antes = consulta(servico.Servico(pasta), "SELECT * FROM games")
    de_novo = servico.Servico(pasta)
    assert de_novo.upgraded_from == 0
    assert consulta(de_novo, "SELECT * FROM games") == antes
    assert len(list(de_novo.backups_dir.glob("backlog-antes-da-versao-*.db"))) == 1


def test_dados_de_versao_mais_nova_sao_avisados_e_preservados(s):
    jogo(s, "Do Futuro")
    with s.db() as db:
        db.execute("ALTER TABLE games ADD COLUMN novidade TEXT DEFAULT 'x'")
        db.execute("PRAGMA user_version = 99")
        db.commit()
    de_novo = servico.Servico(s.data_dir)
    assert de_novo.newer_data
    assert store.schema_version(de_novo.db_path) == 99
    assert nomes(de_novo) == ["Do Futuro"]
