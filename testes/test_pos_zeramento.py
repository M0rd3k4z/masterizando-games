"""Pós-zeramento: as horas jogadas depois de zerar ficam à parte do tempo que levou para zerar."""
from datetime import date, timedelta

import pytest

import store
from apoio import consulta, jogo
from janela import Janela

HOJE = date.today()
ANO, PASSADO = str(HOJE.year), str(HOJE.year - 1)
H = lambda h, dia=HOJE, **mais: {"h": str(h), "m": "0", "s": "0", "day": dia.strftime("%d/%m/%Y"), **mais}      # noqa: E731


def zerado(s, nome="Aventura Inventada", horas=30, **campos):
    return jogo(s, nome, "played", **{"playtime": f"{horas}h", "started_on": f"01/05/{PASSADO}", "finished_on": f"20/06/{PASSADO}", "score": "9"} | campos)


def test_as_horas_de_depois_nao_mudam_o_tempo_para_zerar(s):
    alvo = zerado(s)
    zerado(s, "Curto", 5)
    antes = s.stats(PASSADO)["story"]
    g = s.add_time(alvo, H(100, post=True))
    assert (g["playtimeEdit"], g["postTime"], g["totalTime"]) == ("30:00:00", "100:00:00", "130:00:00")
    assert "Depois de zerar, foram mais 100h." in g["story"]
    assert s.stats(PASSADO)["story"] | {"perpetuas": 0} == antes | {"perpetuas": 0}      # o ano em que zerou continua igual
    recordes = {r["nome"]: (r["valor"], r["texto"]) for g_ in s.stats()["story"]["perpetuas"]["grupos"] for r in g_["recordes"]}
    assert recordes["Maior tempo de jogo para zerar"] == ("30h", "Aventura Inventada")
    assert recordes["Mais tempo de pós-zeramento"] == ("100h", "Aventura Inventada")


def test_entram_nas_horas_do_ano_em_que_foram_jogadas(s):
    alvo = zerado(s)
    zerado(s, "Outro", 10, hundred="1")
    s.add_time(alvo, H(12, post=True))
    x = s.stats(ANO)["story"]
    assert x["abertura"]["titulo"] == f"Em {ANO}, você passou 12 horas jogando."
    assert x["posZeramento"]["titulo"] == "Depois de zerar Aventura Inventada, você jogou mais 12 horas."
    linha, = x["posZeramento"]["linhas"]
    assert (linha["tempo"], linha["total"], linha["destaque"]) == ("12h", "30h para zerar", True)
    assert s.stats(PASSADO)["story"]["posZeramento"] == {}
    assert [e["what"] for e in s.diary({"year": ANO})["entries"]] == ["Jogou"]


def test_ate_o_cem_por_cento(s):
    alvo = zerado(s)
    s.add_time(alvo, H(70, HOJE - timedelta(2), post=True))
    s.update_game(alvo, {"hundred": "1", "hundred_on": (HOJE - timedelta(1)).strftime("%d/%m/%Y")})
    s.add_time(alvo, H(5, post=True))      # depois do 100%, já não conta para chegar lá
    assert "Depois de zerar, foram mais 75h. Até o 100%, 100h ao todo." in s.game(alvo)["story"]


def test_so_para_jogos_zerados(s):
    alvo = jogo(s, "Andando", "playing")
    with pytest.raises(ValueError, match="jogos que você já zerou"):
        s.add_time(alvo, H(1, post=True))


def test_corrigir_trocar_de_lado_e_apagar(s):
    alvo = zerado(s)
    s.add_time(alvo, H(10))      # anotou como se fosse de antes: entrou no tempo para zerar
    vez = s.game(alvo)["sessions"][0]["id"]
    assert s.game(alvo)["playtimeEdit"] == "40:00:00"
    g = s.update_session(vez, H(12, post=True))
    assert (g["playtimeEdit"], g["postTime"]) == ("30:00:00", "12:00:00")
    g = s.update_session(vez, H(15))      # sem dizer de que lado, fica onde está
    assert (g["playtimeEdit"], g["postTime"]) == ("30:00:00", "15:00:00")
    g = s.update_session(vez, H(3, post=False))
    assert (g["playtimeEdit"], g["postTime"]) == ("33:00:00", "")
    s.update_session(vez, H(3, post=True))
    g = s.delete_session(vez)
    assert (g["playtimeEdit"], g["postTime"]) == ("30:00:00", "")


def test_cronometro_num_jogo_zerado_conta_como_depois(s, novo):
    relogio = [1000.0]
    s._clock = lambda: relogio[0]
    alvo = zerado(s)
    s.start_stopwatch(alvo)
    relogio[0] += 7200
    s.save_stopwatch()
    de_novo = type(s)(s.data_dir)      # o app fechou no meio: ao voltar, ainda sabe que era de depois
    assert de_novo.stopwatch()["post"] and de_novo.stopwatch_seconds() == 7200
    g = de_novo.finish_stopwatch(H(2))
    assert (g["playtimeEdit"], g["postTime"]) == ("30:00:00", "2:00:00")


def test_ligado_antes_de_zerar_conta_para_zerar(s):
    alvo = jogo(s, "Andando", "playing", playtime="10h")
    s.start_stopwatch(alvo)
    s.update_game(alvo, {"status": "played"})
    g = s.finish_stopwatch(H(2))
    assert (g["playtimeEdit"], g["postTime"]) == ("12:00:00", "")


def test_lixeira_copia_e_virada_guardam(s, novo, tmp_path):
    alvo = zerado(s)
    s.add_time(alvo, H(100, post=True))
    s.undo_delete(s.delete_game(alvo)["trashId"])
    assert s.game(alvo)["postTime"] == "100:00:00"
    s.make_backup(str(tmp_path / "copia.zip"))
    outro = novo("outra")
    outro.restore(str(tmp_path / "copia.zip"))
    assert (outro.game(alvo)["playtimeEdit"], outro.game(alvo)["postTime"]) == ("30:00:00", "100:00:00")
    with s.db() as db:
        store.set_setting(db, "ano_aberto", PASSADO)
        db.execute("DELETE FROM settings WHERE key LIKE 'virada_%'")
        db.commit()
    s.passar_o_ano()
    assert consulta(s, "SELECT value FROM settings WHERE key = ?", f"virada_{ANO}") == [(f'{{"{alvo}": 108000}}',)]      # as 30h, inteiras


def test_dados_de_antes_ganham_o_campo_sozinhos(s):
    alvo = jogo(s, "Andando", "playing")
    s.add_time(alvo, H(2))
    with s.db() as db:
        db.execute("ALTER TABLE sessions DROP COLUMN post")
        db.commit()
    de_novo = type(s)(s.data_dir)
    assert de_novo.upgraded_from == 0 and de_novo.game(alvo)["sessions"][0]["post"] is False
    assert de_novo.game(alvo)["playtimeEdit"] == "2:00:00"


def test_zerado_que_vira_infinito_leva_as_horas_de_depois(s):
    alvo = zerado(s)
    s.add_time(alvo, H(10, post=True))
    s.update_game(alvo, {"status": "endless", "finished_on": ""})
    linha, = s.stats(ANO)["story"]["infinitos"]["tempo"]["linhas"]
    assert linha["tempo"].startswith(("10h", "11h", "12h")) and "40h ao todo" in linha["total"]


@pytest.mark.telas
def test_pela_tela(tmp_path, sem_avisos):
    j = Janela(tmp_path / "dados", False)
    try:
        sem_avisos(j)
        alvo = zerado(j.svc)
        j.pedir("ir", {"page": "game", "params": {"id": alvo}})
        j.esperar(300)
        j.clicar("Anotar tempo")
        visiveis = {str(i.property("text")) for i in j.itens() if i.isVisible()}
        assert "Depois de zerar" in visiveis
        campo = next(i for i in j.itens() if i.objectName() == "campoTempo" and i.isVisible())
        campo.setProperty("text", "100:00:00")
        j.clicar("Guardar")
        assert consulta(j.svc, "SELECT seconds, post FROM sessions") == [(360000, 1)]
        assert consulta(j.svc, "SELECT playtime_seconds FROM games") == [(108000,)]
        textos = {str(i.property("text")) for i in j.itens() if i.isVisible()}
        assert {"Para zerar", "30:00:00", "Depois de zerar", "100:00:00", "Ao todo", "130:00:00"} <= textos
        j.ponte.updateGame(alvo, {"status": "endless", "finished_on": ""})
        j.esperar(300)
        textos = {str(i.property("text")) for i in j.itens() if i.isVisible()}
        assert {"Tempo jogado", "130:00:00"} <= textos and not {"Para zerar", "Ao todo"} & textos
    finally:
        j.fechar()
