"""`name_key`: quando dois nomes são o mesmo jogo."""
import pytest

import catalog
from apoio import bug


@pytest.mark.parametrize("um, outro", [
    ("Pokémon Edição", "pokemon edicao"), ("Zé: O Jogo!", "ze o jogo"), ("Meu  Jogo", "MeuJogo"),
    ("Saga II", "Saga ll"), ("Saga III", "Saga lll"), ("Ação & Reação", "acao reacao")])
def test_mesmo_jogo(um, outro):
    assert catalog.name_key(um) == catalog.name_key(outro) != ""


@pytest.mark.parametrize("um, outro", [("Saga I", "Saga II"), ("Saga 2", "Saga 3"), ("Aurora", "Aurora 2")])
def test_jogos_diferentes(um, outro):
    assert catalog.name_key(um) != catalog.name_key(outro)


@pytest.mark.parametrize("vazio", [None, "", "  ", "!!!"])
def test_sem_nome(vazio):
    assert catalog.name_key(vazio) == ""


@bug(12)
@pytest.mark.parametrize("um, outro", [("ゼルダ", "ポケモン"), ("Ведьмак", "Сталкер")])
def test_nomes_em_outros_alfabetos_sao_diferentes(um, outro):
    assert catalog.name_key(um) != catalog.name_key(outro)
