"""Página do jogo para ler e editar, notas sempre iguais, Início curto e a Retrospectiva única."""
import json
import time

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage
from PySide6.QtTest import QTest

import catalog
import store
from apoio import consulta, jogo, so_no_computador


# ------------------------------------------------- regras
def test_cores_das_notas_formam_uma_escala_legivel():
    cores = [QColor(catalog.SCORES[n][1]) for n in range(1, 12)]
    tons = [c.hslHue() for c in cores]
    tons = [t - 360 if t > 300 else t for t in tons]
    assert tons == sorted(tons) and len(set(tons)) == 11              # do vermelho ao verde, e o azul no fim
    for _nome, cor in catalog.SCORES.values():
        claro, escuro = sorted((catalog._luminance(cor), catalog._luminance(catalog.text_on(cor))), reverse=True)
        assert (claro + .05) / (escuro + .05) >= 4.5, cor


def test_inicio_comeca_curto_e_guarda_a_escolha(s):
    assert set(s.ui()["hidden"]) == {"stalled", "favorites", "hundred", "reviews", "scores", "genres", "activity"}
    assert s.set_ui("hidden", [])["hidden"] == []                      # mostrar tudo é uma escolha e continua valendo
    assert s.ui()["hidden"] == []
    assert s.set_ui("hidden", ["genres"])["hidden"] == ["genres"]


def test_quem_ja_tinha_escolhido_as_secoes_nao_perde_a_escolha(s):
    with s.db() as db:
        store.set_setting(db, "ui_home_hidden", "scores,activity")     # como a 7.0 guardava
        db.commit()
    assert s.ui()["hidden"] == ["scores", "activity"]


# ------------------------------------------------- telas
def tela(j, arquivo):
    return next(i for i in j.itens() if i.metaObject().className().startswith(arquivo + "_QML"))


def visiveis(j, tipo):
    return [i for i in j.itens() if i.metaObject().className().startswith(tipo + "_QML") and i.isVisible()]


def textos(j, raiz=None):
    return [str(i.property("text")) for i in j.itens(raiz) if i.isVisible() and i.property("text")]


def abrir(j, alvo, **mais):
    j.pedir("ir", {"page": "game", "params": {"id": alvo, **mais}})
    j.esperar(300)
    return tela(j, "Jogo")


def tecla(j, qual):
    QTest.keyClick(j.janela, qual)
    j.esperar(150)


def campo(j, nome):
    return next(i for i in j.itens() if i.isVisible() and i.property("nomeLeitor") == nome and i.property("cursorPosition") is not None)


@pytest.mark.telas
@so_no_computador
def test_jogo_abre_para_ler_e_editar_mostra_os_campos(janela, sem_avisos):
    j = sem_avisos(janela)
    alvo = j.jogos["played"]
    j.svc.update_game(alvo, {"playtime": "15h", "review": "Primeira linha.\n<b>Segunda</b> linha."})
    pagina = abrir(j, alvo)
    miolo = textos(j, pagina)
    assert any(t.startswith("15:00:00") for t in miolo) and "Primeira linha.\n<b>Segunda</b> linha." in miolo
    assert not visiveis(j, "CamposJogo") and not visiveis(j, "Notas") and not visiveis(j, "Situacoes")
    assert "Remover da biblioteca" not in miolo
    j.clicar("Editar")
    assert visiveis(j, "CamposJogo") and visiveis(j, "Notas") and "Remover da biblioteca" in textos(j, pagina)
    j.clicar("Pronto")
    assert not visiveis(j, "CamposJogo")
    tecla(j, Qt.Key.Key_E)
    assert pagina.property("editando") is True
    tecla(j, Qt.Key.Key_Escape)                                        # o 1º Esc volta à leitura; o 2º sai do jogo
    assert pagina.property("editando") is False and j.aberta("Jogo")
    tecla(j, Qt.Key.Key_Escape)
    assert not j.aberta("Jogo")


@pytest.mark.telas
def test_pronto_salva_o_que_foi_digitado_e_nao_esconde_um_erro(janela, sem_avisos):
    j = sem_avisos(janela)
    alvo = j.jogos["played"]
    pagina = abrir(j, alvo, editar=True)
    data = campo(j, "Iniciado em, dia, mês e ano")
    antes = consulta(j.svc, "SELECT started_on FROM games WHERE id = ?", alvo)
    data.setProperty("text", "45/13/2020")
    j.pedir("pagina", {"f": "terminar"})
    assert pagina.property("editando") is True                         # a data não vale: continua à mostra
    assert consulta(j.svc, "SELECT started_on FROM games WHERE id = ?", alvo) == antes
    assert any("nício" in a or "ata" in a for a in json.loads(j.pedir("avisos")))
    data.setProperty("text", "02/01/2020")
    j.clicar("Pronto")
    assert pagina.property("editando") is False
    assert consulta(j.svc, "SELECT started_on FROM games WHERE id = ?", alvo) == [("2020-01-02",)]
    assert any("02/01/2020" in t for t in textos(j, pagina))


@pytest.mark.telas
def test_escrever_opiniao_e_sair_sem_clicar_em_pronto_guarda(janela, sem_avisos):
    j = sem_avisos(janela)
    alvo = jogo(j.svc, "Sem opinião", "played")
    abrir(j, alvo)
    j.clicar("Escrever a sua opinião")
    j.esperar(200)
    for letra in "gostei muito":
        QTest.keyClick(j.janela, letra)
    j.pedir("ir", {"page": "home", "params": {}})
    j.esperar(200)
    assert consulta(j.svc, "SELECT review FROM games WHERE id = ?", alvo) == [("gostei muito",)]


@pytest.mark.telas
def test_proximo_jogo_continua_editando(janela, sem_avisos):
    j = sem_avisos(janela)
    abrir(j, j.jogos["playing"], editar=True)
    j.clicar("Próximo")
    j.esperar(200)
    pagina = tela(j, "Jogo")
    assert pagina.property("jogoId") != j.jogos["playing"] and pagina.property("editando") is True


@pytest.mark.telas
@so_no_computador
def test_dar_nota_com_um_clique_e_tirar_clicando_de_novo(janela, sem_avisos):
    j = sem_avisos(janela)
    alvo = j.jogos["played"]
    j.svc.update_game(alvo, {"score": 3})
    abrir(j, alvo, editar=True)

    def clicar_na_nota(n):
        j.janela.grabWindow()
        casas = [i for i in j.itens(visiveis(j, "Notas")[0]) if i.property("modelData") is not None and i.width() == i.height()]
        assert len(casas) == 11
        centro = casas[n - 1].mapToScene(casas[n - 1].boundingRect().center()).toPoint()
        QTest.mouseClick(j.janela, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, centro)
        j.esperar(150)
        return consulta(j.svc, "SELECT score FROM games WHERE id = ?", alvo)[0][0]

    assert [clicar_na_nota(n) for n in (1, 6, 11, 11)] == [1, 6, 11, None]


@pytest.mark.telas
@so_no_computador
def test_retrospectiva_salva_a_imagem_sem_as_opinioes(janela, sem_avisos, tmp_path, monkeypatch):
    j = sem_avisos(janela)
    j.dia(monkeypatch, f"{time.strftime('%Y')}-12-10")
    j.svc.update_game(j.jogos["played"], {"review": "segredo da opinião"})
    j.pedir("tamanho", {"w": 1320, "h": 900})
    j.pedir("ir", {"page": "home", "params": {}})
    j.esperar(400)
    j.clicar("Ver a retrospectiva")
    assert j.aberta("Retrospectiva")
    pagina = tela(j, "Retrospectiva")
    cartao = next(i for i in j.itens(pagina) if i.objectName() == "cartao")
    assert any("segredo" in t for t in textos(j, pagina)) and not any("segredo" in t for t in textos(j, cartao))
    foto = tmp_path / "ano.png"
    j.ponte.dialog_override = lambda *_: str(foto)
    j.clicar("Salvar como imagem")
    j.esperar(800)
    imagem = QImage(str(foto))
    assert (imagem.width(), imagem.height()) == (round(cartao.width() * 2), round(cartao.height() * 2))
    j.pedir("ir", {"page": "retro", "params": {"ano": "1999"}})        # ano vazio não mostra os dados de outro
    j.esperar(200)
    vazio = textos(j, tela(j, "Retrospectiva"))
    assert not {"Gêneros do ano", "Tudo o que você zerou", "Salvar como imagem"} & set(vazio)


@pytest.mark.telas
def test_diario_nao_repete_o_resumo_do_ano(janela, sem_avisos):
    j = sem_avisos(janela)
    j.pedir("ir", {"page": "diary", "params": {}})
    j.esperar(200)
    assert "Diário" in textos(j) and "Resumo do ano" not in textos(j)
