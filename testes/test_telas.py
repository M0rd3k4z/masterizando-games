"""Abre as telas principais sem mostrar janela. Qualquer aviso no backlog.log reprova."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

import nativo
import servico
from apoio import jogo
from janela import Janela

pytestmark = pytest.mark.telas
RAIZ = Path(nativo.__file__).parent

TELAS = {
    "início": ("Inicio", "home", {}), "biblioteca": ("Biblioteca", "library", {}), "adicionar": ("Adicionar", "add", {}),
    "diário": ("Diario", "diary", {}), "favoritos": ("Favoritos", "favorites", {}),
    **{f"estatísticas/{a}": ("Estatisticas", "stats", {"aba": a})
       for a in ("geral", "generos", "consoles", "fila")},
    "retrospectiva": ("Retrospectiva", "retro", {}), "retrospectiva vazia": ("Retrospectiva", "retro", {"ano": "1999"}),
    **{f"ajustes/{a}": ("Ajustes", "settings", {"aba": a, "abrir": "avancado"}) for a in ("dados", "personalizar", "app")},
}


@pytest.fixture(scope="module", params=[True, False], ids=["com jogos", "vazio"])
def cheia_ou_vazia(request, tmp_path_factory):
    j = Janela(tmp_path_factory.mktemp("telas"), request.param)
    yield j
    j.fechar()


def test_abrir_o_app_nao_gera_avisos(cheia_ou_vazia):
    inicio = cheia_ou_vazia.registro.read_text()
    assert " WARNING " not in inicio and " ERROR " not in inicio, inicio


@pytest.mark.parametrize("cara", ["retro", "futurista"])
@pytest.mark.parametrize("tela", TELAS)
def test_tela(cheia_ou_vazia, sem_avisos, tela, cara):
    j = sem_avisos(cheia_ou_vazia)
    j.pedir("cara", {"cara": cara})
    arquivo, pagina, params = TELAS[tela]
    for tamanho in ({"w": 1320, "h": 880}, {"w": 980, "h": 620}):
        j.pedir("tamanho", tamanho)
        j.pedir("ir", {"page": pagina, "params": params})
        j.esperar()
        assert j.aberta(arquivo)
        assert not j.janela.grabWindow().isNull()


@pytest.mark.parametrize("editar", [False, True], ids=["lendo", "editando"])
@pytest.mark.parametrize("situacao", ["played", "playing", "dropped", "backlog", "wishlist"])
def test_pagina_do_jogo(cheia_ou_vazia, sem_avisos, situacao, editar):
    if not cheia_ou_vazia.jogos:
        pytest.skip("precisa de jogos")
    j = sem_avisos(cheia_ou_vazia)
    j.pedir("ir", {"page": "game", "params": {"id": j.jogos[situacao], "editar": editar}})
    j.esperar()
    assert j.aberta("Jogo")


def test_app_inteiro_abre_tira_foto_e_fecha(tmp_path):
    """Pelo mesmo caminho de quem usa: `nativo.py`, do começo ao fim, em outro processo."""
    dados = tmp_path / "dados"
    jogo(servico.Servico(dados), "Aurora", "played", capa=1)
    ambiente = os.environ | {"BACKLOG_DATA_DIR": str(dados), "BACKLOG_IR": '{"page":"retro","params":{}}',
                             "BACKLOG_SCREENSHOT": str(tmp_path / "foto.png"), "BACKLOG_SCREENSHOT_DELAY": "2500"}
    fim = subprocess.run([sys.executable, str(RAIZ / "nativo.py")], env=ambiente, timeout=60, capture_output=True, text=True)
    registro = (dados / "backlog.log").read_text()
    assert fim.returncode == 0, fim.stderr + registro
    assert (tmp_path / "foto.png").stat().st_size > 10_000
    assert "Masterizando Games 1.7 aberto" in registro
    assert " WARNING " not in registro and " ERROR " not in registro, registro
