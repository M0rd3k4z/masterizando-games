"""As duas caras do aplicativo: retrô e futurista."""
import re

import pytest
from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor, QImage

import store
from apoio import RAIZ_QML, jogo, so_no_computador
from janela import Janela

RAIZ = RAIZ_QML.parent


def item(j, nome):
    return next(i for i in j.itens() if i.objectName() == nome)


def cor_do_topo(j):
    return j.janela.property("color").name()


def test_comeca_no_retro_e_guarda_a_escolha(novo, tmp_path):
    s = novo("a")
    assert s.ui()["cara"] == "retro"
    s.set_ui("cara", "futurista")
    assert s.ui()["cara"] == "futurista"
    with pytest.raises(ValueError):
        s.set_ui("cara", "azul")
    s.make_backup(tmp_path / "c.zip")
    outro = novo("b")
    outro.restore(tmp_path / "c.zip")
    assert outro.ui()["cara"] == "futurista"


def test_quem_usava_o_tema_claro_abre_no_retro(s):
    with s.db() as db:
        for nome, valor in (("theme", "light"), ("ui_accent", "rosa"), ("ui_fundo", "preto")):      # como a 1.0 guardava
            store.set_setting(db, nome, valor)
        db.commit()
    assert s.ui()["cara"] == "retro" and not {"theme", "accent", "fundo"} & set(s.ui())


@pytest.mark.telas
def test_botao_do_topo_troca_na_hora_sem_perder_o_que_foi_digitado(janela, sem_avisos):
    j = sem_avisos(janela)
    j.pedir("ir", {"page": "add", "params": {}})
    j.esperar(200)
    campo = next(i for i in j.itens() if i.property("nomeLeitor") == "Nome do jogo" or i.property("placeholderText") == "Ex.: Hollow Knight")
    campo.setProperty("text", "Aurora pela metade")
    cores = [cor_do_topo(j)]
    for esperada in ("futurista", "retro"):
        botao = item(j, "trocarCara")
        j.janela.grabWindow()
        j.clicar_em(botao)
        assert j.svc.ui()["cara"] == esperada
        cores.append(cor_do_topo(j))
    assert cores[0] == cores[2] != cores[1]
    assert campo.property("text") == "Aurora pela metade" and j.aberta("Adicionar")


@pytest.mark.telas
@pytest.mark.parametrize("cara", ["retro", "futurista"])
def test_barra_do_topo_cabe_em_qualquer_largura(janela, sem_avisos, cara):
    j = sem_avisos(janela)
    j.pedir("cara", {"cara": cara})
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
            busca = next(i for i in topo.childItems() if str(i.property("placeholderText")).startswith("Procurar"))
            if fim > topo.width() + 1 or busca.width() < 150:
                ruins.append((contando, largura, round(falta), round(fim - topo.width()), round(busca.width())))
    assert not ruins, ruins


@pytest.mark.telas
def test_o_topo_do_inicio_mostra_o_jogo_do_cronometro(janela, sem_avisos):
    j = sem_avisos(janela)
    andando = [n for n in (j.svc.game(i)["name"] for i in j.jogos.values()) if "playing" in n]
    outro = jogo(j.svc, "Zebra em andamento", "playing")
    jogo(j.svc, "Mais recente", "playing")
    for cara in ("retro", "futurista"):
        j.pedir("cara", {"cara": cara})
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
        for cara in ("retro", "futurista"):
            j.pedir("cara", {"cara": cara})
            j.pedir("ir", {"page": "library", "params": {}})
            j.pedir("ir", {"page": "home", "params": {}})
            j.esperar(200)
            assert item(j, "nomeDoDestaque").property("text") == "Nada em andamento"
        registro = j.registro.read_text()
        assert " WARNING " not in registro and " ERROR " not in registro, registro
    finally:
        j.fechar()


def test_molduras_tem_o_formato_de_cada_cara():
    from PySide6.QtCore import QSize
    from PySide6.QtGui import QColor

    import ponte
    desenhar = lambda pedido, w=60, h=40: ponte.FrameProvider().requestImage(pedido, None, QSize(w, h))  # noqa: E731
    retro = desenhar("r/3/2/60/24172f/7a5790")
    assert [retro.pixelColor(*p).alpha() for p in ((1, 1), (58, 1), (1, 38), (58, 38))] == [0, 0, 0, 0]
    assert retro.pixelColor(30, 0) == QColor("#7a5790") and retro.pixelColor(30, 20) == QColor("#24172f")
    assert {retro.pixelColor(x, y).alpha() for x in range(60) for y in range(40)} == {0, 255}      # pixel não tem meio-tom
    futurista = desenhar("f/12/1/60/160e13/a0324a")
    assert futurista.pixelColor(0, 0) == QColor("#a0324a") and futurista.pixelColor(58, 38).alpha() == 0
    vazada = desenhar("r/3/2/60/00000000/7a5790")
    assert vazada.pixelColor(30, 20).alpha() == 0 and vazada.pixelColor(30, 1).alpha() == 255
    dobro = desenhar("r/3/2/60/24172f/7a5790", 120, 80)                                             # tela ampliada
    assert dobro.pixelColor(5, 5).alpha() == 0 and dobro.pixelColor(60, 3) == QColor("#7a5790")


def test_nenhuma_tela_foge_das_caras():
    """Canto redondo, letra ou peso escolhidos direto na tela não acompanhariam a troca."""
    for arquivo in RAIZ_QML.glob("*.qml"):
        if arquivo.name in ("Tema.qml", "Caixa.qml"):
            continue
        texto = arquivo.read_text("utf-8")
        assert "Figtree" not in texto and "Bricolage" not in texto, arquivo.name
        assert not re.search(r"font\.weight: *Font\.", texto), arquivo.name
        for bloco in re.findall(r"\bRectangle \{[^{}]*", texto):
            assert not re.search(r"(?<![\w.])radius: *(?!0\b)\S", bloco), (arquivo.name, bloco[:80])


def test_letras_tem_licenca_e_acentos():
    from PySide6.QtGui import QRawFont
    from PySide6.QtWidgets import QApplication
    _app = QApplication.instance() or QApplication([])                 # sem ele o Qt não lê letras
    letras = sorted((RAIZ / "fontes").glob("*.ttf"))
    assert {f.name.split("-")[0] for f in letras} == {"Jersey10", "Oxanium", "Rajdhani"}
    assert len(list((RAIZ / "fontes").glob("LICENCA-*.txt"))) == 3
    for f in letras:
        letra = QRawFont(str(f), 20)
        assert all(letra.supportsCharacter(ord(c)) for c in "áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ“”…·%"), f.name


@pytest.mark.telas
def test_ctrl_t_troca_em_qualquer_tela(janela, sem_avisos):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    j = sem_avisos(janela)
    for tela, esperada in (("home", "futurista"), ("stats", "retro"), ("settings", "futurista")):
        j.pedir("ir", {"page": tela, "params": {}})
        j.esperar(100)
        QTest.keyClick(j.janela, Qt.Key.Key_T, Qt.KeyboardModifier.ControlModifier)
        j.esperar(100)
        assert j.svc.ui()["cara"] == esperada, tela


@pytest.mark.telas
def test_cena_muda_com_a_hora(janela, sem_avisos):
    j = sem_avisos(janela)
    j.pedir("ir", {"page": "home", "params": {}})
    j.esperar(300)                                                     # a página anterior sai de cena antes
    for hora, esperados in ((5, {"noite", "lua"}), (6, {"tarde", "sol", "tarde-predios"}), (18, {"tarde", "sol", "tarde-predios"}), (19, {"noite", "lua"})):
        next(i for i in j.itens() if i.metaObject().className().startswith("Destaque_QML")).setProperty("hora", hora)
        j.esperar(150)
        vistos = {i.property("source").fileName()[6:-4] for i in j.itens()
                  if i.isVisible() and i.property("source") is not None and "caras/retro-" in str(i.property("source"))}
        assert esperados <= vistos and len({"sol", "lua", "tarde", "noite"} & vistos) == 2, (hora, vistos)


@pytest.mark.telas
@so_no_computador
def test_capa_na_tv_e_nitida_e_mostra_o_topo(janela, sem_avisos):
    """Já foi feita em 43 x 35 pontos: uma foto virava um borrão, e a cabeça das pessoas ficava de fora."""
    j = sem_avisos(janela)
    ident = jogo(j.svc, "Listras", "playing", capa=5)
    capa = QImage(172, 258, QImage.Format.Format_RGB32)
    for y in range(258):
        for x in range(172):
            capa.setPixelColor(x, y, QColor("#ff0000" if y < 86 else "#ffffff" if x % 4 < 2 else "#000000"))
    with j.svc.db() as db:
        arquivo, = db.execute("SELECT cover FROM games WHERE id = ?", (ident,)).fetchone()
    assert capa.save(str(j.svc.covers_dir / arquivo), "PNG")
    j.ponte.startStopwatch(ident)
    j.pedir("cara", {"cara": "retro"})
    j.pedir("tamanho", {"w": 1200, "h": 800})
    j.pedir("ir", {"page": "home", "params": {}})
    j.esperar(500)
    tv = item(j, "capaNaTv")
    canto = tv.mapToScene(QPointF(0, 0)).toPoint()
    foto, escala = j.janela.grabWindow(), j.janela.devicePixelRatio()

    def ponto(x, y):
        return foto.pixelColor(int((canto.x() + x) * escala), int((canto.y() + y) * escala))
    assert ponto(86, 41).red() > 200 and ponto(86, 41).green() < 60                # a parte de cima da capa
    claros = [ponto(x, 121).lightness() for x in range(60, 100)]                  # listras de 2 pontos continuam separadas
    assert max(claros) > 200 and min(claros) < 60 and sum(abs(a - b) > 100 for a, b in zip(claros, claros[1:])) >= 15
    assert ponto(86, 42).red() < ponto(86, 41).red() - 30                          # linhas de TV antiga


@pytest.mark.skipif(not (RAIZ / "README.md").exists(), reason="dentro do AppImage não há página do projeto")
def test_pagina_do_projeto_usa_todas_as_imagens():
    usadas = set(re.findall(r'src="docs/imagens/([^"]+)"', (RAIZ / "README.md").read_text("utf-8")))
    assert usadas == {f.name for f in (RAIZ / "docs/imagens").iterdir()}
