"""Tudo o que se faz com o mouse também se alcança com o teclado, e o leitor de tela sabe o que é cada coisa."""
import re
from datetime import date, timedelta

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QAccessible
from PySide6.QtTest import QTest

from apoio import RAIZ_QML, consulta, jogo

pytestmark = pytest.mark.telas
TELAS = ("home", "library", "diary", "stats", "retro", "favorites", "settings", "add", "game", "game editando")


def tecla(j, qual, vezes=1):
    for _ in range(vezes):
        QTest.keyClick(j.janela, qual)
    j.esperar(120)


def foco(j):
    return j.janela.activeFocusItem()


def nome(item):
    parte = QAccessible.queryAccessibleInterface(item)
    return parte.text(QAccessible.Text.Name) if parte else ""


@pytest.mark.parametrize("tela", TELAS)
def test_tab_da_a_volta_na_tela_e_tudo_tem_nome(janela, sem_avisos, tela):
    j = sem_avisos(janela)
    params = {"id": j.jogos["played"], "editar": "editando" in tela} if "game" in tela else {}
    j.pedir("ir", {"page": tela.split()[0], "params": params})
    j.esperar(300)
    vistos, sem_nome = [], []
    for _ in range(260):
        QTest.keyClick(j.janela, Qt.Key.Key_Tab)
        item = foco(j)
        assert item is not None
        if vistos and item is vistos[0]:
            break
        vistos.append(item)
        if not nome(item).strip():
            sem_nome.append(item.metaObject().className() + " " + item.objectName())
    else:
        pytest.fail("o Tab não voltou ao começo: preso em " + foco(j).metaObject().className())
    assert len(vistos) > 8
    assert not sem_nome


def test_abrir_e_voltar_pela_biblioteca_sem_o_mouse(janela, sem_avisos):
    j = sem_avisos(janela)
    j.pedir("ir", {"page": "library", "params": {}})
    j.esperar(300)
    tecla(j, Qt.Key.Key_Down)
    tecla(j, Qt.Key.Key_Right, 2)
    escolhido = nome(foco(j))
    assert escolhido.startswith(j.svc.library({})["games"][2]["name"])
    tecla(j, Qt.Key.Key_M)
    assert any(str(i.property("text")) == "Abrir a página do jogo" and i.isVisible() for i in j.itens())
    tecla(j, Qt.Key.Key_Escape)
    tecla(j, Qt.Key.Key_Return)
    j.esperar(300)
    assert j.aberta("Jogo")
    tecla(j, Qt.Key.Key_Escape)
    j.esperar(400)
    assert j.aberta("Biblioteca") and nome(foco(j)) == escolhido       # volta para o mesmo jogo


def test_nota_pelas_setas(janela, sem_avisos):
    j = sem_avisos(janela)
    alvo = j.jogos["played"]
    j.svc.update_game(alvo, {"score": "6"})
    j.pedir("ir", {"page": "game", "params": {"id": alvo, "editar": True}})
    j.esperar(300)
    for _ in range(40):
        QTest.keyClick(j.janela, Qt.Key.Key_Tab)
        if nome(foco(j)).startswith("Nota:"):
            break
    tecla(j, Qt.Key.Key_Right)
    assert consulta(j.svc, "SELECT score FROM games WHERE id = ?", alvo) == [(7,)] and j.aberta("Jogo")
    assert nome(foco(j)).startswith("Nota: 7, Bom")


def test_a_tela_rola_ate_o_item_com_foco(janela, sem_avisos):
    j = sem_avisos(janela)
    j.pedir("tamanho", {"w": 1000, "h": 620})
    j.pedir("ir", {"page": "settings", "params": {}})
    j.esperar(300)
    for _ in range(60):
        QTest.keyClick(j.janela, Qt.Key.Key_Tab)
        j.esperar(5)
        item = foco(j)
        y = item.mapToScene(item.boundingRect().topLeft()).y()
        assert -1 <= y <= j.janela.height(), item.metaObject().className()


def _luz(cor):
    canais = [int(cor[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in canais]
    return .2126 * r + .7152 * g + .0722 * b


def test_cinzas_dos_textos_tem_contraste():
    temas = re.findall(r'bg: "#.*?apagado: "#\w+"', (RAIZ_QML / "Tema.qml").read_text(), re.S)
    assert len(temas) == 2                                             # retrô e futurista
    for tema in temas:
        cor = dict(re.findall(r'(\w+): "(#\w{6})"', tema))
        for texto in ("text", "text2", "muted", "faint"):
            for fundo in ("bg", "surface", "surface2"):
                claro, escuro = sorted((_luz(cor[texto]), _luz(cor[fundo])), reverse=True)
                assert (claro + .05) / (escuro + .05) >= 4.5, (texto, fundo, cor[texto])


def test_dias_de_jornada_contam_do_jogo_mais_antigo(s):
    dia = date.today() - timedelta(days=400)
    jogo(s, "Aurora", "played", finished_on=f"{dia:%d/%m/%Y}")
    assert s.stats()["journeyDays"] == 400
    s.set_journey(f"{date.today() - timedelta(days=30):%d/%m/%Y}")      # o que a pessoa escolheu continua valendo
    assert s.stats()["journeyDays"] == 30
