"""Teclados que seguram a palavra até ela terminar (acentos, sugestões) e a imagem comprida da Retrospectiva."""
import json

from apoio import jogo, nomes


def segurar(j, campo, palavra):
    """O que um teclado desses faz enquanto a pessoa ainda está no meio da palavra."""
    from PySide6.QtCore import QCoreApplication
    from PySide6.QtGui import QInputMethodEvent
    campo.forceActiveFocus()
    j.esperar(60)
    QCoreApplication.sendEvent(j.janela, QInputMethodEvent(palavra, []))
    j.esperar(400)


def campo_de(j, nome):
    return next(i for i in j.itens() if i.isVisible() and i.metaObject().className().startswith(("Campo_QML", "CampoLista_QML")) and nome in
                (i.property("nomeLeitor"), i.objectName(), i.property("placeholderText")))


def test_palavra_ainda_presa_no_teclado_ja_vale_ao_adicionar(janela, sem_avisos):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    j = sem_avisos(janela)
    j.pedir("ir", {"page": "add"})
    j.esperar(300)
    segurar(j, campo_de(j, "Nome do jogo"), "Metroid")
    QTest.keyClick(j.janela, Qt.Key.Key_Return)
    j.esperar(300)
    assert "Metroid" in nomes(j.svc)
    assert json.loads(j.pedir("avisos")) and not any("Informe" in a for a in json.loads(j.pedir("avisos")))


def test_busca_acompanha_a_palavra_sem_repetir_as_letras(janela, sem_avisos):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    j = sem_avisos(janela)
    j.pedir("ir", {"page": "library"})
    j.esperar(200)
    QTest.keyClick(j.janela, Qt.Key.Key_Slash)      # a busca só aparece quando é chamada
    j.esperar(150)
    busca = next(i for i in j.itens() if i.isVisible() and str(i.property("placeholderText")).startswith("Procurar"))
    segurar(j, busca, "wish")
    biblioteca = next(i for i in j.itens() if i.metaObject().className().startswith("Biblioteca_QML"))
    achados = biblioteca.property("dados").toVariant() if hasattr(biblioteca.property("dados"), "toVariant") else biblioteca.property("dados")
    assert len(achados["games"]) == 4 and all("wish" in g["name"] for g in achados["games"])
    assert busca.property("escrito") == "wish"


def test_limpar_tudo_aceita_a_palavra_presa_no_teclado(janela, sem_avisos):
    j = sem_avisos(janela)
    j.janela.setHeight(1900)
    j.pedir("ir", {"page": "settings", "params": {"aba": "dados"}})
    j.esperar(300)
    j.clicar("Limpar tudo")
    segurar(j, campo_de(j, "palavraLimpar"), "limpar")
    botao = next(i for i in j.itens() if i.objectName() == "confirmarLimpar")
    assert botao.isEnabled()
    j.clicar_em(botao)
    j.esperar(500)
    assert nomes(j.svc) == []


def test_retrospectiva_comprida_cabe_na_placa_de_video(janela, sem_avisos, tmp_path, monkeypatch):
    """A imagem do ano é bem mais alta que larga, e uma tela ampliada multiplica o tamanho: passava do que a placa desenha."""
    from PySide6.QtGui import QImage
    j = sem_avisos(janela)
    j.dia(monkeypatch, "2026-12-10")
    for n in range(60):
        jogo(j.svc, f"Zerado {n}", "played", capa=n, finished_on="05/03/2026", playtime="1h", score="8")
    j.pedir("ir", {"page": "retro", "params": {"ano": "2026"}})
    j.esperar(400)
    cartao = next(i for i in j.itens() if i.objectName() == "cartao")
    monkeypatch.setattr(j.ponte, "dialog_override", lambda *_: str(tmp_path / "ano.png"))
    j.pedir("prop", {"p": "objectName", "v": "retro"})
    j.pedir("pagina", {"f": "gerarImagem", "a": [str(tmp_path / "ano.png"), 2000]})
    j.esperar(900)
    imagem = QImage(str(tmp_path / "ano.png"))
    assert cartao.height() > 1000 and 1990 <= imagem.height() <= 2001
    assert abs(imagem.width() / imagem.height() - cartao.width() / cartao.height()) < .01
