"""O visual do aplicativo: um só, o mesmo em todas as telas."""
import re

import pytest
from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor, QImage

import store
from apoio import RAIZ_QML, jogo
from janela import Janela

RAIZ = RAIZ_QML.parent


def item(j, nome):
    return next(i for i in j.itens() if i.objectName() == nome)


def cor_do_topo(j):
    return j.janela.property("color").name()


def test_quem_usava_outro_visual_abre_neste(s):
    with s.db() as db:
        for nome, valor in (("theme", "light"), ("ui_accent", "rosa"), ("ui_fundo", "preto"), ("ui_cara", "futurista")):      # da 1.0 à 1.7
            store.set_setting(db, nome, valor)
        db.commit()
    assert not {"theme", "accent", "fundo", "cara"} & set(s.ui())


@pytest.mark.telas
def test_barra_do_topo_cabe_em_qualquer_largura(janela, sem_avisos):
    j = sem_avisos(janela)
    ruins = []
    for contando in (False, True):
        if contando:
            j.ponte.startStopwatch(j.jogos["playing"])
        for largura in (980, 1060, 1150, 1219, 1220, 1310, 1399, 1400, 1439, 1440, 1619, 1620, 1800):
            j.pedir("tamanho", {"w": largura, "h": 700})
            j.esperar(60)
            topo = item(j, "topo")
            falta = topo.implicitWidth() - topo.width()
            fim = max(i.x() + i.width() for i in topo.childItems() if i.isVisible())
            if fim > topo.width() + 1:
                ruins.append((contando, largura, round(falta), round(fim - topo.width())))
    assert not ruins, ruins


@pytest.mark.telas
def test_o_topo_do_inicio_mostra_o_jogo_do_cronometro(janela, sem_avisos):
    j = sem_avisos(janela)
    andando = [n for n in (j.svc.game(i)["name"] for i in j.jogos.values()) if "playing" in n]
    outro = jogo(j.svc, "Zebra em andamento", "playing")
    jogo(j.svc, "Mais recente", "playing")
    j.pedir("ir", {"page": "library", "params": {}})
    j.ponte.startStopwatch(outro)
    j.pedir("ir", {"page": "home", "params": {}})
    j.esperar(200)
    assert item(j, "nomeDoDestaque").property("text") == "Zebra em andamento", andando


@pytest.mark.telas
def test_inicio_sem_nada_em_andamento_convida(tmp_path, sem_avisos):
    j = Janela(tmp_path, False)
    try:
        jogo(j.svc, "Aurora", "backlog")
        j.pedir("ir", {"page": "library", "params": {}})
        j.pedir("ir", {"page": "home", "params": {}})
        j.esperar(200)
        assert item(j, "nomeDoDestaque").property("text") == "Nada em andamento"
        registro = j.registro.read_text()
        assert " WARNING " not in registro and " ERROR " not in registro, registro
    finally:
        j.fechar()


def test_nenhuma_tela_foge_do_visual():
    """Letra escolhida direto na tela não acompanharia o Tema, e nada das caras antigas pode ter ficado para trás."""
    for arquivo in RAIZ_QML.glob("*.qml"):
        texto = arquivo.read_text("utf-8")
        if arquivo.name != "Tema.qml":
            assert not re.search(r'font\.family: *"', texto), arquivo.name
        assert not re.search(r"futurista|Rajdhani|Oxanium|Jersey|Tema\.retro|Tema\.mais", texto), arquivo.name
    assert not (RAIZ / "recursos" / "caras").exists()


@pytest.mark.telas
def test_a_busca_aparece_quando_e_chamada(janela, sem_avisos):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    j = sem_avisos(janela)
    campo = next(i for i in item(j, "topo").childItems() if str(i.property("placeholderText")).startswith("Procurar"))
    assert not campo.isVisible()
    QTest.keyClick(j.janela, Qt.Key.Key_Slash)
    j.esperar(150)
    assert campo.isVisible() and campo.width() >= 150 and campo.property("activeFocus")


def test_letras_tem_licenca_e_acentos():
    from PySide6.QtGui import QRawFont
    from PySide6.QtWidgets import QApplication
    _app = QApplication.instance() or QApplication([])                 # sem ele o Qt não lê letras
    letras = sorted((RAIZ / "fontes").rglob("*.ttf"))
    assert {f.name.split("-")[0] for f in letras} == {"AdwaitaSans"}
    assert len(list((RAIZ / "fontes").glob("LICENCA-*.txt"))) == 1
    for f in letras:
        letra = QRawFont(str(f), 20)
        assert all(letra.supportsCharacter(ord(c)) for c in "áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ“”…·%"), f.name


@pytest.mark.skipif(not (RAIZ / "README.md").exists(), reason="dentro do AppImage não há página do projeto")
def test_pagina_do_projeto_usa_todas_as_imagens():
    usadas = set(re.findall(r'src="docs/imagens/([^"]+)"', (RAIZ / "README.md").read_text("utf-8")))
    assert usadas == {f.name for f in (RAIZ / "docs/imagens").iterdir()}
