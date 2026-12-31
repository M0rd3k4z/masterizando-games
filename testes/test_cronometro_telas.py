"""O cronômetro e o tempo exato pelas telas de verdade: cliques e teclado."""
import json

import pytest
from PySide6.QtCore import QMetaObject, Qt
from PySide6.QtTest import QTest

import servico
from apoio import consulta

pytestmark = pytest.mark.telas


class Relogio:
    def __init__(self, j):
        self.j, self.agora = j, 1000.0
        j.svc._clock = lambda: self.agora

    def andar(self, segundos):
        self.agora += segundos
        self.j.esperar(350)                  # o app olha o relógio 5 vezes por segundo


def visiveis(j, inicio):
    return [i for i in j.itens() if i.isVisible() and i.metaObject().className().startswith(inicio)]


def textos(j):
    return [str(i.property("text")) for i in visiveis(j, "Rotulo_QML")]


def janela_aberta(j, titulo):
    return any(t.startswith(titulo) for t in textos(j))


def digitar(j, texto):
    for letra in texto:
        QTest.keyClick(j.janela, letra)
    j.esperar(80)


def tecla(j, qual):
    QTest.keyClick(j.janela, qual)
    j.esperar(150)


def total(j, numero):
    return consulta(j.svc, "SELECT playtime_seconds FROM games WHERE id = ?", numero)[0][0]


def so_um_jogando(j):
    """Deixa um jogo só em "Jogando agora", para os botões do Início serem os dele."""
    alvo = j.jogos["playing"]
    with j.svc.db() as db:
        db.execute("UPDATE games SET status = 'backlog' WHERE status = 'playing' AND id != ?", (alvo,))
        db.commit()
    j.ponte.dataChanged.emit()
    j.esperar(200)
    return alvo


def test_iniciar_pausar_parar_corrigir_e_guardar(janela, sem_avisos):
    j = sem_avisos(janela)
    alvo, r = so_um_jogando(j), Relogio(j)
    relogio = next(i for i in j.itens() if i.objectName() == "relogio")
    assert not relogio.isVisible()
    j.clicar("Iniciar")
    r.andar(3725)
    assert relogio.isVisible() and textos(j).count("1:02:05") == 2      # no cartão e no topo
    j.pedir("ir", {"page": "stats"})
    j.esperar(300)
    assert "1:02:05" in textos(j)                                       # em qualquer tela
    j.pedir("ir", {"page": "home"})
    j.esperar(300)
    j.clicar("Pausar")
    r.andar(500)
    j.clicar("Continuar")
    r.andar(5)
    j.clicar("Concluir")
    assert janela_aberta(j, "Concluir a jogatina")
    assert [c.property("text") for c in visiveis(j, "Campo_QML") if c.property("font").pixelSize() == 26] == ["1", "02", "10"]
    tecla(j, Qt.Key.Key_Tab)
    digitar(j, "3")                                                     # 2 minutos viram 3
    j.clicar("Guardar")
    assert total(j, alvo) == 36000 + 3600 + 180 + 10
    assert consulta(j.svc, "SELECT game_id, seconds FROM sessions") == [(alvo, 3790)]
    assert not relogio.isVisible() and not janela_aberta(j, "Concluir a jogatina")


def test_fechar_a_janela_sem_guardar_deixa_pausado(janela, sem_avisos):
    j = sem_avisos(janela)
    alvo, r = so_um_jogando(j), Relogio(j)
    j.clicar("Iniciar")
    r.andar(100)
    j.clicar("Concluir")
    tecla(j, Qt.Key.Key_Escape)
    assert not janela_aberta(j, "Concluir a jogatina")
    r.andar(100)
    assert j.svc.stopwatch_seconds() == 100 and total(j, alvo) == 36000
    j.clicar("Concluir")
    j.clicar("Descartar")
    assert janela_aberta(j, "Descartar este tempo?") and j.svc.stopwatch_seconds() == 100


def test_anotar_digitando_com_dois_pontos(janela, sem_avisos):
    j = sem_avisos(janela)
    alvo = j.jogos["playing"]
    j.pedir("anotarTempo", {"id": alvo})
    j.esperar(200)
    digitar(j, "2h")                                                    # letra não entra
    digitar(j, ":5:7")
    tecla(j, Qt.Key.Key_Return)
    assert total(j, alvo) == 36000 + 2 * 3600 + 5 * 60 + 7
    j.pedir("anotarTempo", {"id": alvo})
    j.esperar(200)
    digitar(j, "0:75")
    tecla(j, Qt.Key.Key_Return)
    assert "Os minutos vão de 0 a 59." in json.loads(j.pedir("avisos"))
    assert janela_aberta(j, "Quanto você jogou?")                       # continua aberta para corrigir
    assert total(j, alvo) == 36000 + 7507


def test_zerei_com_o_cronometro_ligado_guarda_o_tempo_antes(janela, sem_avisos):
    j = sem_avisos(janela)
    alvo, r = j.jogos["playing"], Relogio(j)
    j.ponte.startStopwatch(alvo)
    r.andar(65)
    j.pedir("ir", {"page": "game", "params": {"id": alvo}})
    j.esperar(400)
    j.clicar("Zerado")
    assert janela_aberta(j, "Concluir a jogatina") and not janela_aberta(j, "Você zerou")
    j.clicar("Guardar")
    assert janela_aberta(j, "Você zerou")
    j.clicar("Marcar como zerado")
    assert consulta(j.svc, "SELECT status, playtime_seconds FROM games WHERE id = ?", alvo) == [("played", 36065)]


def test_abandonei_com_o_cronometro_ligado_guarda_o_tempo_antes(janela, sem_avisos):
    j = sem_avisos(janela)
    alvo, r = j.jogos["playing"], Relogio(j)
    j.ponte.startStopwatch(alvo)
    r.andar(65)
    j.pedir("ir", {"page": "game", "params": {"id": alvo}})
    j.esperar(400)
    j.clicar("Dropar")
    assert janela_aberta(j, "Concluir a jogatina") and not janela_aberta(j, "Você abandonou")
    j.clicar("Guardar")
    assert janela_aberta(j, "Você abandonou")
    j.clicar("Marcar como abandonado")
    assert consulta(j.svc, "SELECT status, playtime_seconds FROM games WHERE id = ?", alvo) == [("dropped", 36065)]


def test_tempo_na_pagina_do_jogo_se_salva_ao_sair(janela, sem_avisos):
    j = sem_avisos(janela)
    alvo = j.jogos["playing"]
    j.pedir("ir", {"page": "game", "params": {"id": alvo, "editar": True}})
    j.esperar(400)
    horas = next(i for i in j.itens() if i.objectName() == "horas" and i.isVisible())
    next(c for c in j.itens(horas) if c.metaObject().className().startswith("Campo_QML")).forceActiveFocus()
    digitar(j, "12:34:56")
    j.pedir("ir", {"page": "home"})
    j.esperar(300)
    assert total(j, alvo) == 12 * 3600 + 34 * 60 + 56


def test_corrigir_e_apagar_uma_vez_pela_pagina(janela, sem_avisos):
    j = sem_avisos(janela)
    alvo = j.jogos["playing"]
    vez = j.svc.add_time(alvo, {"h": "1"})["sessions"][0]
    j.pedir("tamanho", {"w": 1300, "h": 2200})
    j.pedir("ir", {"page": "game", "params": {"id": alvo, "editar": True}})
    j.esperar(400)
    assert vez["time"] in textos(j)
    dica = {str(b.property("dica")): b for b in visiveis(j, "Botao_QML")}
    dica["Corrigir"].clicked.emit()
    j.esperar(200)
    digitar(j, "0:30")
    j.clicar("Guardar")
    assert total(j, alvo) == 36000 + 1800 and "0:30:00" in textos(j)
    {str(b.property("dica")): b for b in visiveis(j, "Botao_QML")}["Apagar esta jogatina"].clicked.emit()
    j.esperar(200)
    j.clicar("Apagar")
    assert total(j, alvo) == 36000 and "0:30:00" not in textos(j)


def test_grava_enquanto_conta_e_avisa_uma_vez_se_nao_conseguir(janela):
    j = janela
    alvo, r = j.jogos["playing"], Relogio(j)
    j.ponte.startStopwatch(alvo)
    r.andar(11)
    assert json.loads(j.svc.setting("stopwatch"))["seconds"] == 11
    j.svc.save_stopwatch, bom = (lambda: (_ for _ in ()).throw(OSError(28, "cheio"))), j.svc.save_stopwatch
    r.andar(11)
    r.andar(11)
    avisos = [a for a in json.loads(j.pedir("avisos")) if "cronômetro continua contando" in a]
    assert len(avisos) == 1 and j.svc.stopwatch_seconds() == 33
    j.svc.save_stopwatch = bom
    r.andar(3)
    j.pedir("guardar")                       # é o que roda ao fechar a janela ou desligar o computador
    assert servico.Servico(j.svc.data_dir).stopwatch_seconds() == 36


def test_ao_abrir_pergunta_sobre_o_tempo_que_sobrou(tmp_path):
    from apoio import jogo
    from janela import Janela
    pasta = tmp_path / "dados"
    s = servico.Servico(pasta)
    alvo = jogo(s, "Aurora", "playing")
    s.set_setting("stopwatch", json.dumps({"game_id": alvo, "seconds": 3661, "day": "2026-01-02"}))
    j = Janela(pasta, False)
    try:
        j.esperar(300)
        assert janela_aberta(j, "Sobrou um tempo no cronômetro") and "1:01:01" in textos(j)
        j.clicar("Guardar")
        assert janela_aberta(j, "Concluir a jogatina")
        j.clicar("Guardar")
        assert consulta(j.svc, "SELECT game_id, day, seconds FROM sessions") == [(alvo, "2026-01-02", 3661)]
    finally:
        j.fechar()


@pytest.mark.telas
@pytest.mark.parametrize("falha", [False, True])
def test_ligar_por_um_cartao_do_inicio_que_a_tela_refaz(janela, sem_avisos, monkeypatch, falha):
    """Ligar o cronômetro refaz os cartões: a resposta chega quando o botão clicado já não existe."""
    j = janela
    j.pedir("ir", {"page": "library"})
    j.esperar(150)
    j.pedir("ir", {"page": "home"})
    j.esperar(300)
    if falha:
        def recusar(_id):
            j.ponte.dataChanged.emit()
            raise ValueError("Motivo inventado")
        monkeypatch.setattr(j.svc, "start_stopwatch", recusar)
    else:
        sem_avisos(j)
    botoes = [i for i in j.itens() if i.isVisible() and i.metaObject().className().startswith("Botao_QML")
              and i.property("text") == "Iniciar"]
    assert len(botoes) > 1
    QMetaObject.invokeMethod(botoes[-1], "click")       # o cartão pode estar mais embaixo do que cabe na janela
    j.esperar(300)
    if falha:
        assert "Motivo inventado" in j.pedir("avisos")
    else:
        assert j.svc.stopwatch()["running"]
        j.ponte.discardStopwatch()
