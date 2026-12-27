"""As linhas do visual saem do que a pessoa jogou."""
from datetime import date, timedelta

from apoio import jogo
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


def test_ritmo_tem_as_semanas_ate_hoje_e_o_ano_inteiro(novo):
    s, hoje = novo(), date.today()
    assert s.ritmo()["semanas"] == [0] * 16
    jogo(s, "Longo", "played", started_on=(hoje - timedelta(700)).strftime("%d/%m/%Y"), finished_on=hoje.strftime("%d/%m/%Y"), playtime="701h")
    r = s.ritmo()
    assert len(r["semanas"]) == len(r["faixas"]) == 52 and all(v == 70 for v in r["semanas"][:-1])
    assert r["dias"][r["hoje"]] == 10 and len(r["dias"]) in (365, 366) and s.ritmo(1999)["hoje"] == -1


def test_a_onda_e_a_roda_saem_desenhadas():
    from PySide6.QtCore import QSize

    import ponte
    desenho = ponte.LinesProvider()
    for pedido in ("onda/0-0-12-80-3", "onda/0", "onda/", "roda/" + "-".join(["0", "7"] * 182) + "/40", "roda/0-0/-1"):
        imagem = desenho.requestImage(pedido, None, QSize(300, 200))
        assert (imagem.width(), imagem.height()) == (300, 200)
        assert any(imagem.pixelColor(x, y).alpha() for x in range(0, 300, 3) for y in range(200)), pedido


def test_a_onda_mede_do_zero_e_diz_o_mes_e_os_jogos(novo):
    s, hoje = novo(), date.today()
    assert s.ritmo()["titulo"] == "" and set(s.ritmo()["alturas"]) == {0}
    dia = lambda n: (hoje - timedelta(n)).strftime("%d/%m/%Y")      # noqa: E731
    jogo(s, "Longo", "played", started_on=dia(111), finished_on=dia(0), playtime="112h")
    jogo(s, "Curto", "played", started_on=dia(70), finished_on=dia(70), playtime="30h")
    r = s.ritmo()
    alta = r["alturas"].index(1)
    assert r["semanas"][alta] == 370 and r["quem"][alta] == "Curto e Longo" and r["quem"][0] == "Longo"
    calma = r["alturas"][2]
    assert .15 < calma < .4      # a semana calma tem 7h de 37h: baixa, mas não no chão
    assert r["estimado"] and "cerca de" in r["titulo"] and "Sem cronômetro" in r["texto"]
    assert len(r["nomesDias"]) == len(r["dias"]) and r["nomesDias"][0] == "1 de jan"
    assert all(0 <= m["semana"] < len(r["semanas"]) for m in r["meses"])
