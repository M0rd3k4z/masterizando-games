"""Cronômetro e tempo exato: nada se perde, e o total do jogo é sempre a soma certa."""
import json
import sqlite3
from datetime import date, timedelta

import pytest

import resumos
import servico
import store
from apoio import consulta, jogo, nomes

HOJE = date.today()
ONTEM = HOJE - timedelta(days=1)


def dma(dia):
    return f"{dia:%d/%m/%Y}"


class Relogio:
    """No lugar de time.monotonic: só anda quando o teste manda."""
    def __init__(self, s):
        self.agora = 1000.0
        s._clock = lambda: self.agora

    def andar(self, segundos):
        self.agora += segundos


def total(s, numero):
    return consulta(s, "SELECT playtime_seconds FROM games WHERE id = ?", numero)[0][0]


def vezes(s, numero):
    return [(v["day"], v["time"]) for v in s.game(numero)["sessions"]]


def hms(h="", m="", s="", **mais):
    return {"h": h, "m": m, "s": s, **mais}


# ---------------- tempo digitado ----------------
def test_somar_guarda_o_tempo_exato_e_o_dia(s):
    a = jogo(s, "Aurora", "playing", playtime="10:00:00")
    s.add_time(a, hms("1", "23", "45", day=dma(ONTEM)))
    jogo_ = s.add_time(a, hms("", "", "15"))
    assert total(s, a) == 36000 + 5025 + 15
    assert jogo_["playtimeEdit"] == "11:24:00"
    assert vezes(s, a) == [(dma(HOJE), "0:00:15"), (dma(ONTEM), "1:23:45")]
    assert jogo_["sessionsTime"] == "1:24:00"


def test_total_certo_troca_o_total_e_nao_vira_uma_vez_jogada(s):
    a = jogo(s, "Aurora", "playing", playtime="10h")
    s.add_time(a, hms("7", "0", "1", total=True))
    assert total(s, a) == 7 * 3600 + 1
    assert vezes(s, a) == []


@pytest.mark.parametrize("campos, mensagem", [
    (hms("", "", ""), "zerado"), (hms("0", "00", "0"), "zerado"), (hms("1", "60", "0"), "minutos vão de 0 a 59"),
    (hms("1", "0", "60"), "segundos vão de 0 a 59"), (hms("2h"), "só números"), (hms("-1"), "só números"),
    (hms("1,5"), "só números"), (hms("²"), "só números"), (hms("999999"), "grande demais"),
    (hms("1", day="31/02/2026"), "Data inválida"), (hms("1", day=dma(HOJE + timedelta(days=1))), "depois de hoje"),
    (hms("99999"), "passa do máximo")])
def test_tempo_que_nao_vale_nao_muda_nada(s, campos, mensagem):
    a = jogo(s, "Aurora", "playing", playtime="10h")
    with pytest.raises(ValueError, match=mensagem):
        s.add_time(a, campos)
    assert total(s, a) == 36000 and vezes(s, a) == []


def test_corrigir_e_apagar_acertam_o_total(s):
    a = jogo(s, "Aurora", "playing", playtime="10h")
    vez = s.add_time(a, hms("2"))["sessions"][0]["id"]
    s.update_session(vez, hms("0", "30", "0", day=dma(ONTEM)))
    assert total(s, a) == 36000 + 1800 and vezes(s, a) == [(dma(ONTEM), "0:30:00")]
    s.delete_session(vez)
    assert total(s, a) == 36000 and vezes(s, a) == []
    with pytest.raises(ValueError, match="não existe mais"):
        s.delete_session(vez)


def test_apagar_depois_de_corrigir_o_total_nunca_fica_negativo(s):
    a = jogo(s, "Aurora", "playing")
    vez = s.add_time(a, hms("5"))["sessions"][0]["id"]
    s.add_time(a, hms("1", total=True))
    s.delete_session(vez)
    assert total(s, a) is None


def test_lixeira_devolve_as_vezes_jogadas(s):
    a = jogo(s, "Aurora", "playing")
    s.add_time(a, hms("1", "2", "3", day=dma(ONTEM)))
    antes = consulta(s, "SELECT day, seconds, created_at FROM sessions")
    ficha = s.delete_game(a)["trashId"]
    assert consulta(s, "SELECT * FROM sessions") == []
    a = s.undo_delete(ficha)["id"]
    assert consulta(s, "SELECT day, seconds, created_at FROM sessions") == antes and total(s, a) == 3723


# ---------------- diário e números ----------------
def test_diario_junta_as_vezes_do_dia_e_nao_conta_as_horas_em_dobro(s):
    dia = date(2024, 5, 10)
    a = jogo(s, "Aurora", "played", playtime="10h", started_on="01/05/2024", finished_on="20/05/2024")
    s.add_time(a, hms("1", day=dma(dia)))
    s.add_time(a, hms("0", "0", "30", day=dma(dia)))
    d = s.diary({"year": "2024"})
    assert [(e["kind"], e["day"], e["time"]) for e in d["entries"]] == [
        ("finished", "20", "11h"), ("session", "10", "1:00:30"), ("started", "01", "")]
    assert d["entries"][0]["monthSummary"] == "1 zerado, 1 começado, 11h, 1:00:30 jogando"
    assert [e["name"] for e in s.diary({"year": "2024", "kind": "session"})["entries"]] == ["Aurora"]
    assert s.year_summary("2024")["time"] == "11h"
    assert s.home()["time"] == "11h"


def test_dia_jogado_aparece_no_mapa_e_tira_de_parado(s):
    a = jogo(s, "Aurora", "playing", started_on=dma(HOJE - timedelta(days=200)))
    with s.db() as db:
        db.execute("UPDATE games SET updated_at = '2020-01-01T00:00:00+00:00'")
        db.execute("DELETE FROM activity")
        db.commit()
    assert s.home()["stalled"] and s.home()["heat"]["activeDays"] == 0
    s.add_time(a, hms("1", day=dma(ONTEM)))
    casa = s.home()
    assert not casa["stalled"] and casa["heat"]["activeDays"] == 1


# ---------------- cronômetro ----------------
def test_conta_pausa_continua_e_guarda(s):
    a = jogo(s, "Aurora", "playing", playtime="1h")
    r = Relogio(s)
    s.start_stopwatch(a)
    r.andar(100)
    s.start_stopwatch(a)                     # clicar de novo não recomeça
    r.andar(.6)
    s.pause_stopwatch()
    r.andar(5000)                            # pausado não conta
    assert s.stopwatch_seconds() == 100 and not s.stopwatch()["running"]
    s.start_stopwatch(a)
    r.andar(20.5)
    assert s.stopwatch_seconds() == 121      # os pedaços de segundo também somam
    jogo_ = s.finish_stopwatch(hms("0", "2", "1", day=s.stopwatch()["day"]))
    assert jogo_["playtimeEdit"] == "1:02:01" and vezes(s, a) == [(dma(HOJE), "0:02:01")]
    assert not s.stopwatch()["active"] and s.setting("stopwatch") is None


def test_um_de_cada_vez_e_so_para_quem_esta_jogando(s):
    a, b = jogo(s, "Aurora", "playing"), jogo(s, "Bravura", "playing")
    with pytest.raises(ValueError, match="você está jogando, já zerou ou são infinitos"):
        s.start_stopwatch(jogo(s, "Fila", "backlog"))
    r = Relogio(s)
    s.start_stopwatch(a)
    r.andar(60)
    with pytest.raises(ValueError, match="está em “Aurora”"):
        s.start_stopwatch(b)
    assert s.stopwatch()["gameId"] == a and s.stopwatch_seconds() == 60


def test_o_aplicativo_caiu_e_o_tempo_volta_para_a_pessoa_decidir(s):
    a = jogo(s, "Aurora", "playing", playtime="1h")
    r = Relogio(s)
    s.start_stopwatch(a)
    r.andar(3700)
    s.save_stopwatch()
    r.andar(9)                               # o que passou depois da última gravação
    de_novo = servico.Servico(s.data_dir)    # abriu de novo, sem ter fechado direito
    r2 = Relogio(de_novo)
    w = de_novo.stopwatch()
    assert w["active"] and w["recovered"] and not w["running"] and w["name"] == "Aurora"
    r2.andar(50000)                          # o tempo com o app fechado não conta
    assert de_novo.stopwatch_seconds() == 3700
    assert total(de_novo, a) == 3600         # nada entra no total sem a pessoa confirmar
    de_novo.start_stopwatch(a)
    r2.andar(1)
    assert de_novo.stopwatch_seconds() == 3701 and not de_novo.stopwatch()["recovered"]


def test_tempo_errado_ou_banco_travado_nao_zera_o_cronometro(s):
    a = jogo(s, "Aurora", "playing")
    r = Relogio(s)
    s.start_stopwatch(a)
    r.andar(90)
    with pytest.raises(ValueError):
        s.finish_stopwatch(hms("0", "75", "0"))
    with s.db() as db:
        db.execute("CREATE TRIGGER trava BEFORE INSERT ON sessions BEGIN SELECT RAISE(ABORT, 'falhou'); END")
        db.commit()
    with pytest.raises(sqlite3.Error):
        s.finish_stopwatch(hms("0", "1", "30"))
    assert total(s, a) is None               # ou entra tudo, ou nada
    assert s.stopwatch_seconds() == 90 and s.setting("stopwatch")


def test_descartar_nao_mexe_no_total(s):
    a = jogo(s, "Aurora", "playing", playtime="1h")
    r = Relogio(s)
    s.start_stopwatch(a)
    r.andar(90)
    s.discard_stopwatch()
    assert total(s, a) == 3600 and not s.stopwatch()["active"]
    assert not servico.Servico(s.data_dir).stopwatch()["active"]


def test_remover_o_jogo_guarda_o_tempo_junto(s):
    a = jogo(s, "Aurora", "playing", playtime="1h")
    r = Relogio(s)
    s.start_stopwatch(a)
    r.andar(90)
    ficha = s.delete_game(a)["trashId"]
    assert not s.stopwatch()["active"] and s.setting("stopwatch") is None
    a = s.undo_delete(ficha)["id"]
    assert total(s, a) == 3690 and vezes(s, a) == [(dma(HOJE), "0:01:30")]


@pytest.mark.parametrize("lixo", ["", "x", "null", "[]", "{}", '{"game_id":1,"seconds":"a","day":"2026-01-01"}',
                                  '{"game_id":99,"seconds":5,"day":"2026-01-01"}', '{"game_id":1,"seconds":5,"day":"x"}'])
def test_cronometro_gravado_errado_nao_impede_de_abrir(s, lixo):
    jogo(s, "Aurora", "playing")
    s.set_setting("stopwatch", lixo)
    assert not servico.Servico(s.data_dir).stopwatch()["active"]


# ---------------- cópias ----------------
def test_restaurar_com_o_cronometro_ligado_pede_para_guardar_antes(s, tmp_path):
    a = jogo(s, "Aurora", "playing")
    copia = tmp_path / "copia.zip"
    s.make_backup(copia)
    r = Relogio(s)
    s.start_stopwatch(a)
    r.andar(60)
    with pytest.raises(ValueError, match="antes de restaurar"):
        s.restore(copia)
    assert s.stopwatch_seconds() == 60
    s.finish_stopwatch(hms("0", "1"))
    s.restore(copia)
    assert vezes(s, a) == []


def test_copia_leva_as_vezes_jogadas_e_o_tempo_ainda_nao_guardado(s, novo, tmp_path):
    a = jogo(s, "Aurora", "playing")
    s.add_time(a, hms("1", "2", "3"))
    r = Relogio(s)
    s.start_stopwatch(a)
    r.andar(60)
    s.save_stopwatch()
    copia = tmp_path / "copia.zip"
    s.make_backup(copia)
    outro = novo("outro")
    jogo(outro, "De antes")
    volta = outro.restore(copia)
    assert vezes(outro, a) == [(dma(HOJE), "1:02:03")] and total(outro, a) == 3723
    assert outro.stopwatch()["recovered"] and outro.stopwatch_seconds() == 60
    outro.undo_restore(volta["undo"])        # desfazer não fica preso no cronômetro que veio na cópia
    assert nomes(outro) == ["De antes"] and not outro.stopwatch()["active"]


def test_dados_da_7_0_continuam_iguais_e_a_copia_de_antes_fica(s):
    """O formato 6 é o 7 sem a tabela das vezes jogadas."""
    a = jogo(s, "Aurora", "played", playtime="12:34:56", score="9", review="Boa")
    s.add_replay(a, {"finished_on": "01/02/2024", "playtime": "3h"})
    with s.db() as db:
        db.execute("DROP TABLE sessions")
        db.execute("PRAGMA user_version = 6")
        db.commit()
    tabelas = ("games", "replays", "activity", "settings", "achievements", "top10")
    antes = {t: consulta(s, f"SELECT * FROM {t}") for t in tabelas}
    novo_ = servico.Servico(s.data_dir)
    assert novo_.upgraded_from == 6 and store.schema_version(novo_.db_path) == 7
    assert {t: consulta(novo_, f"SELECT * FROM {t}") for t in tabelas} == antes
    copia, = novo_.backups_dir.glob("backlog-antes-da-versao-2.0.1-*.db")
    assert store.schema_version(copia) == 6
    assert novo_.add_time(a, hms("0", "0", "4"))["playtimeEdit"] == "12:35:00"
