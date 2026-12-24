"""`name_key`: quando dois nomes são o mesmo jogo."""
import re

import pytest

import catalog
from apoio import jogo, nomes


@pytest.mark.parametrize("um, outro", [
    ("Pokémon Edição", "pokemon edicao"), ("Zé: O Jogo!", "ze o jogo"), ("Meu  Jogo", "MeuJogo"),
    ("Saga II", "Saga ll"), ("Saga III", "Saga lll"), ("Ação & Reação", "acao reacao")])
def test_mesmo_jogo(um, outro):
    assert catalog.name_key(um) == catalog.name_key(outro) != ""


@pytest.mark.parametrize("um, outro", [("Saga I", "Saga II"), ("Saga 2", "Saga 3"), ("Aurora", "Aurora 2")])
def test_jogos_diferentes(um, outro):
    assert catalog.name_key(um) != catalog.name_key(outro)


@pytest.mark.parametrize("vazio", [None, "", "  "])
def test_sem_nome(vazio):
    assert catalog.name_key(vazio) == ""


@pytest.mark.parametrize("um, outro", [
    ("ゼルダ", "ポケモン"), ("ゼルダ 2", "ポケモン 2"), ("がき", "かき"), ("Ведьмак", "Сталкер"), ("й", "и"),
    ("की", "कि"), ("!!!", "???")])
def test_nomes_em_outros_alfabetos_sao_diferentes(um, outro):
    for chave in (catalog.name_key, catalog.search_key):
        if um != "!!!":
            assert chave(um) != chave(outro) and chave(um)
    assert catalog.name_key(um) != catalog.name_key(outro) != ""


@pytest.mark.parametrize("um, outro", [("ВЕДЬМАК", "ведьмак"), ("ゼルダ・伝説", "ゼルダ 伝説"), ("ｾﾞﾙﾀﾞ", "ゼルダ")])
def test_mesmo_jogo_em_outros_alfabetos(um, outro):
    assert catalog.name_key(um) == catalog.name_key(outro)


def test_nomes_latinos_continuam_com_a_mesma_chave():
    """A chave de antes, letra por letra, para tudo o que ela já entendia."""
    for nome in ("Pokémon: Edição Única™", "Saga ll", "S.T.A.L.K.E.R.", "NieR:Automata ver.1.22", "3ª Guerra", "It’s_Me", "½ Vida"):
        antiga = re.sub(r"[^a-z0-9]", "", catalog.strip_accents(re.sub(r"\bll\b", "II", nome)).casefold())
        assert catalog.name_key(nome) == antiga


def test_busca_encontra_nomes_em_outros_alfabetos(s):
    jogo(s, "ゼルダ")
    jogo(s, "ポケモン")
    assert [g["name"] for g in s.find_games("ゼルダ")] == ["ゼルダ"]
    assert [g["name"] for g in s.library({"q": "ポケ"})["games"]] == ["ポケモン"]
    assert "duplicate" in s.add_game({"name": "ゼルダ", "status": "backlog"})


def test_importacao_nao_descarta_o_segundo_jogo(novo, tmp_path):
    origem, destino = novo("origem"), novo("destino")
    for nome in ("ゼルダ", "ポケモン"):
        jogo(origem, nome)
    origem.export_sheet(tmp_path / "p.xlsx")
    destino.import_confirm(destino.import_preview(tmp_path / "p.xlsx")["token"])
    assert sorted(nomes(destino)) == sorted(["ゼルダ", "ポケモン"])
