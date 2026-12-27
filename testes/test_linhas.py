"""As linhas do visual saem do que a pessoa jogou."""
from datetime import date

from apoio import jogo
from regras import linhas
from regras.linhas import horas_por_dia


def test_tempo_sem_dia_certo_e_repartido_e_a_jogatina_conta_no_dia_dela():
    hoje = date(2026, 6, 30)
    jogos = [{"id": 1, "status": "played", "started_on": "2026-06-01", "finished_on": "2026-06-10", "playtime_seconds": 36000 + 7200},
             {"id": 2, "status": "playing", "started_on": "2026-06-29", "finished_on": None, "playtime_seconds": 7200},
             {"id": 3, "status": "played", "started_on": None, "finished_on": None, "playtime_seconds": 999},
             {"id": 4, "status": "backlog", "started_on": None, "finished_on": None, "playtime_seconds": None}]
    dias = horas_por_dia(jogos, [], [{"game_id": 1, "day": "2026-06-20", "seconds": 7200}], hoje)
    assert dias[date(2026, 6, 1)] == dias[date(2026, 6, 10)] == 3600 and dias[date(2026, 6, 20)] == 7200
    assert dias[date(2026, 6, 29)] == dias[hoje] == 3600 and sum(dias.values()) == 36000 + 7200 + 7200


class Agosto(date):
    @classmethod
    def today(cls):
        return cls(2026, 8, 31)


def test_ritmo_tem_as_semanas_ate_hoje_e_o_ano_inteiro(novo, monkeypatch):
    monkeypatch.setattr(linhas, "date", Agosto)
    s = novo()
    assert s.ritmo()["semanas"] == [0] * 36 and s.ritmo()["todas"] == 53
    jogo(s, "Longo", "played", started_on="01/08/2025", finished_on="31/08/2026", playtime="396h")
    r = s.ritmo()
    assert len(r["semanas"]) == len(r["faixas"]) == 36 and all(v == 70 for v in r["semanas"][1:-1])
    assert r["semanas"][0] == 40 and r["faixas"][0] == "1 a 4 de jan"       # 2026 começou numa quinta-feira
    assert r["dias"][r["hoje"]] == 10 and len(r["dias"]) == 365 and s.ritmo(1999)["hoje"] == -1
    assert sum(s.ritmo(2025)["dias"]) == 1530 and len(s.ritmo(2025)["semanas"]) == 53


def test_a_onda_e_a_roda_saem_desenhadas():
    from PySide6.QtCore import QSize

    import ponte
    desenho = ponte.LinesProvider()
    for pedido in ("onda/0-0-12-80-3", "onda/0", "onda/", "roda/" + "-".join(["0", "7"] * 182) + "/40", "roda/0-0/-1"):
        imagem = desenho.requestImage(pedido, None, QSize(300, 200))
        assert (imagem.width(), imagem.height()) == (300, 200)
        assert any(imagem.pixelColor(x, y).alpha() for x in range(0, 300, 3) for y in range(200)), pedido


def test_a_onda_mede_do_zero_e_diz_o_mes_e_os_jogos(novo, monkeypatch):
    monkeypatch.setattr(linhas, "date", Agosto)
    s = novo()
    assert s.ritmo()["titulo"] == "" and set(s.ritmo()["alturas"]) == {0}
    jogo(s, "Longo", "played", started_on="12/05/2026", finished_on="31/08/2026", playtime="112h")
    jogo(s, "Curto", "played", started_on="22/06/2026", finished_on="22/06/2026", playtime="30h")
    r = s.ritmo()
    alta = r["alturas"].index(1)
    assert r["semanas"][alta] == 370 and r["quem"][alta] == "Curto e Longo" and r["quem"][-2] == "Longo" and r["quem"][0] == ""
    assert .15 < r["alturas"][-3] < .4 and r["alturas"][2] == 0      # a semana calma tem 7h de 37h; a parada, nada
    assert r["titulo"] == "Junho foi o mês em que você mais jogou: cerca de 60h." and "Sem cronômetro" in r["texto"]
    assert len(r["nomesDias"]) == len(r["dias"]) and r["nomesDias"][0] == "1 de jan"
    assert [m["nome"] for m in r["meses"]][0] == "jan" and len(r["meses"]) == 12
