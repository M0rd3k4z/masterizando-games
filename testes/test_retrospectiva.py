"""Retrospectiva do ano. As datas são fixas, para o resultado não depender do dia em que o teste roda."""
from datetime import date

import pytest

from apoio import jogo


@pytest.fixture
def r(s):
    jogo(s, "Primeiro", "played", started_on="01/01/2024", finished_on="05/01/2024", playtime="10h", score="7",
         console="PS5", genre="RPG", review="curta")
    jogo(s, "Melhor", "played", started_on="01/03/2024", finished_on="09/03/2024", playtime="30h", score="11",
         console="PS5", genre="RPG", hundred="1", review="uma opinião bem maior\ncom duas linhas")
    jogo(s, "Último", "played", started_on="20/12/2023", finished_on="20/03/2024", playtime="5h", console="Switch",
         genre="Luta")
    jogo(s, "Do Ano Anterior", "played", finished_on="10/10/2023", playtime="100h", score="1")
    jogo(s, "Em Andamento", "playing", started_on="02/02/2024", playtime="50h")
    velho = jogo(s, "Clássico", "played", finished_on="01/01/2020", playtime="40h")
    s.add_replay(velho, {"started_on": "01/04/2024", "finished_on": "02/04/2024", "playtime": "6h"})
    return s.retrospective(2024)


def test_contagem_e_comparacao(r):
    assert (r["year"], r["finished"], r["finishedPrev"], r["finishedDelta"]) == ("2024", 3, 1, 2)
    assert (r["started"], r["hundred"], r["replays"], r["hasData"]) == (3, 1, 1, True)


def test_horas_somam_zerados_e_rejogadas(r):
    assert (r["timeYear"], r["timeGames"]) == ("51h", "45h")


def test_nota_media_e_melhores(r):
    assert (r["avg"], r["scored"]) == ("9,0", 2)
    assert r["best"]["name"] == "Melhor"
    assert [j["name"] for j in r["top"]] == ["Melhor", "Primeiro"]


def test_meses(r):
    assert [m["games"] for m in r["months"]] == [1, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    assert (r["busiestMonth"], r["busiestMonthGames"]) == ("março", 2)


def test_destaques(r):
    assert (r["first"]["name"], r["last"]["name"], r["longest"]["name"]) == ("Primeiro", "Último", "Melhor")
    assert (r["favConsole"], r["favGenre"]) == ("PS5", "RPG")
    assert [m["name"] for m in r["memories"]] == ["Melhor", "Primeiro"]


def test_ano_sem_nada(s):
    r = s.retrospective(1999)
    assert (r["hasData"], r["finished"], r["best"], r["busiestMonth"], r["timeYear"]) == (False, 0, None, "", "0h")


def test_ano_so_com_rejogada_ou_abandono_tem_o_que_mostrar(s):
    velho = jogo(s, "Clássico", "played", finished_on="01/01/2020")
    s.add_replay(velho, {"started_on": "01/04/2024", "finished_on": "02/04/2024", "playtime": "6h"})
    jogo(s, "Largado", "dropped", finished_on="01/01/2022", playtime="2h")
    assert [s.retrospective(a)["hasData"] for a in (2020, 2021, 2022, 2023, 2024)] == [True, False, True, False, True]
    assert s.retrospective(2024)["timeYear"] == "6h"


def test_primeiro_ano_com_registro(s):
    for ano in (2020, 2023):
        jogo(s, f"De {ano}", "played", finished_on=f"01/01/{ano}")
    assert [s.retrospective(a)["firstYear"] for a in (2020, 2021, 2023)] == [True, False, False]


@pytest.mark.parametrize("dia, texto", [("06/01/2024", "num sábado"), ("07/01/2024", "num domingo"),
                                        ("08/01/2024", "numa segunda-feira")])
def test_dia_da_semana_com_o_artigo_certo(s, dia, texto):
    jogo(s, "Aurora", "played", finished_on=dia)
    assert s.retrospective(2024)["weekday"] == texto


def test_horas_iguais_nas_tres_telas(s):
    ano = date.today().year
    a = jogo(s, "Zerado", "played", finished_on=f"01/01/{ano}", playtime="10h20")
    jogo(s, "Largado", "dropped", finished_on=f"01/01/{ano}", playtime="5h20")
    s.add_replay(a, {"finished_on": f"01/01/{ano}", "playtime": "1h"})
    r = s.retrospective(ano)
    assert r["timeYear"] == s.year_summary(ano)["time"] == s.home()["year"]["time"] == "17h"
    assert r["months"][0]["time"] == "16h 40min"


@pytest.mark.parametrize("meses, texto", [
    ([], ""), ([5], "maio"), ([1, 5], "janeiro e maio"), ([1, 3, 5], "janeiro, março e maio")])
def test_meses_empatados(s, meses, texto):
    for n in range(2):
        for mes in meses:
            jogo(s, f"Jogo {n} {mes}", "played", finished_on=f"01/{mes:02d}/2024", playtime=f"{mes}h")
    jogo(s, "Sozinho", "played" if meses else "playing", **({"finished_on": "01/12/2024"} if meses else {}))
    r = s.retrospective(2024)
    assert (r["busiestMonth"], r["busiestMonthCount"]) == (texto, len(meses))
    assert [i + 1 for i, m in enumerate(r["months"]) if m["top"]] == meses
