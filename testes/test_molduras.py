"""Nada passa da moldura: nem nas janelinhas, nem nos cartões e quadros das telas.

A letra de cada cara tem uma largura diferente, então o que cabe numa pode não caber na outra.
"""
import pytest

import molduras

pytestmark = pytest.mark.telas
CARAS = pytest.mark.parametrize("cara", ["retro", "futurista"])


def preparar(janela, sem_avisos, cara, largura=1320):
    j = sem_avisos(janela)
    j.svc.add_time(j.jogos["playing"], {"h": "1", "m": "2", "s": "3"})
    j.pedir("cara", {"cara": cara})
    j.pedir("tamanho", {"w": largura, "h": 820})
    return j


def ir(j, pagina, **params):
    j.pedir("ir", {"page": pagina, "params": params})
    j.esperar(150)


def aberta(j):
    return next(p for p in molduras.janelinhas(j) if p.property("opened"))


@CARAS
@pytest.mark.parametrize("largura", [980, 1320])
@pytest.mark.parametrize("acao", ["pararCronometro", "anotarTempo", "zerar", "sugerir", "atalhos"])
def test_janelinhas_do_dia_a_dia(janela, sem_avisos, cara, largura, acao):
    j = preparar(janela, sem_avisos, cara, largura)
    ir(j, "home")
    if acao == "pararCronometro":
        j.ponte.startStopwatch(j.jogos["playing"])
    j.pedir(acao, {"id": j.jogos["playing"]})
    j.esperar(250)
    popup = aberta(j)
    assert molduras.depois_de_assentar(j, lambda: molduras.vazamentos_da_janelinha(j, popup)) == []
    assert popup.property("width") <= largura - 40
    j.ponte.discardStopwatch()


@CARAS
def test_todas_as_outras_janelinhas(janela, sem_avisos, cara):
    j = preparar(janela, sem_avisos, cara)
    vistas, ruins = set(), []
    for pagina, params in (("home", {}), ("library", {}), ("favorites", {}), ("settings", {"abrir": "avancado"}),
                           ("game", {"id": j.jogos["played"], "editar": True})):
        ir(j, pagina, **params)
        for popup in molduras.janelinhas(j):
            if not molduras.shiboken6.isValid(popup):
                continue
            quem = (molduras.classe(popup).split("_")[0], popup.property("titulo"))
            if quem in vistas:
                continue
            vistas.add(quem)
            molduras.abrir(j, popup)
            fora = molduras.depois_de_assentar(j, lambda p=popup: molduras.vazamentos_da_janelinha(j, p))
            ruins += [(quem, f) for f in fora]
            molduras.fechar(j, popup)
    assert len(vistas) >= 12 and ruins == []


@CARAS
@pytest.mark.parametrize("contando", [False, True])
def test_inicio_em_qualquer_largura(janela, sem_avisos, cara, contando):
    j = preparar(janela, sem_avisos, cara)
    if contando:
        j.ponte.startStopwatch(j.jogos["playing"])
    ir(j, "home")
    ruins = {}
    for largura in range(980, 1641, 30):
        j.pedir("tamanho", {"w": largura, "h": 820})
        j.esperar(60)
        if fora := molduras.depois_de_assentar(j, lambda: molduras.vazamentos_da_tela(j)):
            ruins[largura] = fora[:3]
    j.ponte.discardStopwatch()
    assert ruins == {}


@CARAS
@pytest.mark.parametrize("largura", [980, 1200, 1500])
def test_quadros_das_outras_telas(janela, sem_avisos, cara, largura):
    j = preparar(janela, sem_avisos, cara, largura)
    paginas = [("library", {}), ("diary", {}), ("favorites", {}), ("retro", {}), ("add", {}),
               *(("stats", {"aba": a}) for a in ("geral", "generos", "consoles", "fila")),
               *(("settings", {"aba": a, "abrir": "avancado"}) for a in ("dados", "personalizar", "app")),
               *(("game", {"id": j.jogos[s], "editar": e}) for s in ("played", "playing", "backlog") for e in (False, True))]
    ruins = {}
    for pagina, params in paginas:
        ir(j, pagina, **params)
        if fora := molduras.depois_de_assentar(j, lambda: molduras.vazamentos_da_tela(j)):
            ruins[pagina, str(params)] = fora[:3]
    assert ruins == {}
