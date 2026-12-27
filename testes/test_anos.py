"""A passagem de ano: cada ano fica com o que é dele, e os recordes não dependem de ano nenhum."""
import datetime as dt

import pytest

import resumos
import servico
import store
from apoio import jogo
from regras import biblioteca, diario, estatisticas, inicio, linhas


@pytest.fixture
def hoje(monkeypatch):
    """hoje("2027-01-05") muda o dia para o aplicativo inteiro."""
    def mudar(texto):
        class Data(dt.date):
            @classmethod
            def today(cls):
                return cls.fromisoformat(texto)
        for modulo in (biblioteca, diario, estatisticas, inicio, linhas, resumos, servico):
            if hasattr(modulo, "date"):
                monkeypatch.setattr(modulo, "date", Data)
        monkeypatch.setattr(store, "today_iso", lambda: texto)
    return mudar


def jogatina(s, quem, dia, segundos):
    """Uma jogatina anotada: entra no dia dela e no total do jogo."""
    with s.db() as db:
        store.add_session(db, quem, dia, segundos)
        db.execute("UPDATE games SET playtime_seconds = COALESCE(playtime_seconds, 0) + ? WHERE id = ?", (segundos, quem))
        db.commit()


def achar(s, nome):
    return s.library({"q": nome})["games"][0]["id"]


@pytest.fixture
def virada(novo, hoje):
    """Uma biblioteca de 2026, com um jogo no meio, já aberta em janeiro de 2027."""
    hoje("2026-12-26")
    s = novo()
    jogo(s, "Zerado", "played", started_on="01/05/2026", finished_on="10/05/2026", playtime="20h", score="9", genre="Ação", console="PC")
    jogo(s, "Largado", "dropped", started_on="01/06/2026", finished_on="02/06/2026", playtime="2h", genre="Ação")
    jogo(s, "Longo", "playing", started_on="01/12/2026", playtime="62h", genre="RPG")
    jogo(s, "Fila", "backlog")
    s.home()
    antes = s.stats("2026"), s.ritmo(2026)
    hoje("2027-01-05")
    s.home()      # é a primeira vez que abre em 2027
    return s, antes


def test_2026_fica_em_2026(virada, hoje):
    s, (antes, onda) = virada
    longo = achar(s, "Longo")
    for dia in ("2027-01-05", "2027-03-20", "2028-02-01"):
        hoje(dia)
        s.home()
        depois = s.stats("2026")["story"]
        assert depois["abertura"]["titulo"] == "Em 2026, você zerou 1 jogo e passou 84 horas jogando."
        assert depois["tempo"]["linhas"] == antes["story"]["tempo"]["linhas"]
        jogatina(s, longo, dia, 3600)
    # os 62h de dezembro continuam em dezembro, agora repartidos até o dia 31
    assert sum(s.ritmo(2026)["dias"]) == pytest.approx(840, abs=5) and sum(onda["dias"]) == pytest.approx(840, abs=5)
    assert s.stats("2027")["story"]["abertura"]["titulo"] == "Em 2027, você passou 2 horas jogando."
    assert s.stats("2028")["story"]["abertura"]["titulo"] == "Em 2028, você passou 1 hora jogando."


def test_2027_comeca_so_com_o_que_esta_andando(virada):
    s, _antes = virada
    r = s.stats("2027")
    h = r["story"]
    assert h["abertura"]["titulo"] == "2027 está só começando." and not h["tempo"] and not h["notas"] and not h["meses"] and not h["abandono"]
    assert h["passagem"]["titulo"] == "1 jogo veio de 2026 com você." and h["passagem"]["jogos"][0]["antes"] == "62h antes"
    assert r["anos"] == ["2027", "2026"] and r["counts"]["played"] == r["counts"]["dropped"] == 0
    inicio_ = s.home()
    assert inicio_["recent"] == [] and inicio_["ultimo"] == "" and [j["name"] for j in inicio_["playing"]] == ["Longo"]
    assert inicio_["year"]["finished"] == 0 and s.ritmo()["titulo"] == "O seu 2027 de jogos começa agora."
    assert not s.stats("2026")["story"]["passagem"] and not s.stats("2026")["story"]["adiante"]


def test_o_tempo_novo_conta_no_ano_novo_com_e_sem_cronometro(virada, hoje):
    s, _antes = virada
    longo = achar(s, "Longo")
    jogatina(s, longo, "2027-01-04", 7200)
    s.update_game(longo, {"playtime": "70h"})      # 62 de antes, 2 no cronômetro e 6 anotadas à mão
    assert s.stats("2027")["story"]["tempo"]["linhas"][0]["tempo"] == "8h"
    hoje("2027-02-10")
    s.update_game(longo, {"status": "played", "finished_on": "09/02/2027", "score": "8"})
    r = s.stats("2027")
    assert r["story"]["abertura"]["titulo"] == "Em 2027, você já zerou 1 jogo e passou 8 horas jogando."
    assert r["story"]["passagem"]["jogos"][0]["name"] == "Longo"
    assert s.stats("2026")["story"]["abertura"]["titulo"] == "Em 2026, você zerou 1 jogo e passou 84 horas jogando."


def test_biblioteca_e_diario_abrem_no_ano_de_agora(virada):
    s, _antes = virada
    nomes = lambda **a: sorted(g["name"] for g in s.library(a)["games"])      # noqa: E731
    assert nomes(ano="2027") == ["Fila", "Longo"] and nomes(ano="2026") == ["Largado", "Zerado"]
    assert nomes(ano="todos") == nomes() == ["Fila", "Largado", "Longo", "Zerado"]
    assert nomes(ano="2027", q="Zerado") == ["Zerado"]      # procurar acha em qualquer ano
    assert s.library({"ano": "2027"})["anos"] == ["2027", "2026"]
    assert s.diary({"esteAno": True})["year"] == "2027" and s.diary({"esteAno": True})["entries"] == []
    assert s.diary({"esteAno": True, "year": "2026"})["entries"]


def test_as_perpetuas_nao_mudam_com_o_ano(virada, hoje):
    s, (antes, _onda) = virada
    jogo(s, "Rápido", "played", started_on="03/01/2027", finished_on="03/01/2027", playtime="1h", score="4")
    p = s.stats("2027")["story"]["perpetuas"]
    assert p == s.stats("2026")["story"]["perpetuas"] == s.stats()["story"]["perpetuas"]
    recordes = {m["nome"]: (m["valor"], m["texto"]) for g in p["grupos"] for m in g["recordes"]}
    assert recordes["Maior tempo de jogo para zerar"] == ("20h", "Zerado") and recordes["Menor tempo de jogo para zerar"] == ("1h", "Rápido")
    assert recordes["Maior nota"][1] == "Zerado" and recordes["Menor nota"][1] == "Rápido"
    assert recordes["Mais dias entre começar e zerar"][0] == "10 dias" and recordes["Menos dias entre começar e zerar"][0] == "no mesmo dia"
    assert recordes["Mais tempo jogado antes de abandonar"] == ("2h", "Largado")
    assert "zerou 2 jogos e passou 85 horas" in p["titulo"]


def test_a_virada_vai_junto_na_copia_e_restaurar_uma_antiga_tambem_vira(novo, hoje, tmp_path):
    hoje("2026-12-26")
    s = novo()
    jogo(s, "Longo", "playing", started_on="01/12/2026", playtime="62h")
    s.home()
    zip_ = tmp_path / "antiga.zip"
    s.make_backup(zip_)
    hoje("2027-01-05")
    s.restore(zip_)
    assert s.stats("2027")["story"]["abertura"]["titulo"] == "2027 está só começando."
    assert "62 horas" in s.stats("2026")["story"]["abertura"]["titulo"]


def test_sem_mudar_de_ano_nada_e_anotado(novo, hoje):
    hoje("2026-12-26")
    s = novo()
    s.home()
    s.home()
    with s.db() as db:
        assert db.execute("SELECT COUNT(*) FROM settings WHERE key LIKE 'virada_%'").fetchone()[0] == 0
    hoje("2025-03-01")      # relógio do computador atrasado
    s.home()
    assert s.setting("ano_aberto") == "2026"


def test_dados_de_uma_versao_que_nao_anotava_o_ano(novo, hoje):
    hoje("2026-12-26")
    s = novo()
    jogo(s, "Longo", "playing", started_on="01/12/2026", playtime="62h")
    with s.db() as db:
        db.execute("DELETE FROM settings WHERE key = 'ano_aberto'")
        db.execute("UPDATE games SET updated_at = '2026-12-20T10:00:00+00:00'")
        db.commit()
    hoje("2027-01-09")
    assert s.home()["playing"] and s.stats("este")["story"]["abertura"]["titulo"] == "2027 está só começando."


def test_sem_data_do_fim_o_jogo_fica_no_ano_em_que_entrou(novo, hoje):
    hoje("2027-01-05")
    s = novo()
    jogo(s, "Sem data", "dropped")
    with s.db() as db:
        db.execute("UPDATE games SET created_at = '2026-11-02T12:00:00+00:00', started_on = NULL, finished_on = NULL")
        db.commit()
    assert s.library({"ano": "este"})["games"] == [] and len(s.library({"ano": "2026"})["games"]) == 1
    assert s.library({"ano": "este"})["anos"] == ["2027", "2026"]
    assert s.home()["year"]["frase"] == "Quantos jogos você quer zerar em 2027?"


def test_nas_perpetuas_quem_empata_aparece_junto(novo, hoje):
    hoje("2026-12-26")
    s = novo()
    for nome, dia, horas, nota in (("A", "10/05/2026", 5, 11), ("B", "10/05/2026", 9, 11), ("C", "20/06/2026", 9, 4), ("D", "20/06/2026", 1, 4),
                                   ("E", "01/07/2026", 1, 7)):
        jogo(s, nome, "played", started_on=dia, finished_on=dia, playtime=f"{horas}h", score=str(nota))
    jogo(s, "X", "dropped", playtime="3h")
    jogo(s, "Y", "dropped", playtime="3h")
    a, b = achar(s, "A"), achar(s, "B")
    jogatina(s, a, "2026-05-10", 1800)
    jogatina(s, b, "2026-05-10", 1800)
    marcas = {m["nome"]: m for g in s.stats()["story"]["perpetuas"]["grupos"] for m in g["recordes"]}
    nomes = {n: [(p["nome"], [j["name"] for j in p["jogos"]]) for p in m["partes"]] for n, m in marcas.items()}
    assert nomes["Maior nota"] == [("", ["B", "A"])] and marcas["Maior nota"]["texto"] == "B e A"      # o de mais horas primeiro
    assert nomes["Menor nota"] == [("", ["C", "D"])] and nomes["Menor tempo de jogo para zerar"] == [("", ["D", "E"])]
    # dois dias (e dois meses) empatados: cada um com os seus jogos
    assert nomes["Mais jogos zerados em um dia"] == [("20/06/2026", ["C", "D"]), ("10/05/2026", ["B", "A"])]
    assert nomes["Mais jogos zerados em um mês"] == [("junho de 2026", ["C", "D"]), ("maio de 2026", ["B", "A"])]
    assert marcas["Mais jogos zerados em um dia"]["texto"] == "4 jogos" and marcas["Mais jogos zerados em um dia"]["valor"] == "2 jogos"
    assert nomes["Primeiro dia com jogo zerado"] == [("", ["B", "A"])]
    assert nomes["Jogatina mais longa no cronômetro"] == [("", ["B", "A"])] and nomes["Mais tempo jogado antes de abandonar"] == [("", ["X", "Y"])]
    # todos no mesmo dia do começo ao fim: não há maior nem menor
    assert "Menos dias entre começar e zerar" not in nomes and "Ano com mais jogos zerados" not in nomes
