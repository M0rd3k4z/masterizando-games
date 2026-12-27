"""As frases das Estatísticas dizem a verdade sobre os dados, também com pouco (ou nenhum) jogo."""
from datetime import date, timedelta

from apoio import jogo


def dia(n):
    return (date.today() - timedelta(n)).strftime("%d/%m/%Y")


def test_biblioteca_vazia_nao_inventa_nada(novo):
    h = novo().stats()["story"]
    assert h["fila"]["titulo"] == "A sua fila está vazia." and not h["fila"]["saldo"] and not h["fila"]["duracao"]
    assert not any(v for k, v in h.items() if k != "fila")


def test_so_a_fila_ainda_sem_zerar(novo):
    s = novo()
    jogo(s, "Um", "backlog")
    h = s.stats()["story"]
    assert h["abertura"]["titulo"] == "Você tem 1 jogo." and h["adiante"]["titulo"] == "1 jogo esperando na fila."
    assert h["fila"]["duracao"]["titulo"] == "Nenhum jogo da fila tem duração anotada." and not h["meses"] and not h["notas"]


def test_um_jogo_so_fala_no_singular(novo):
    s = novo()
    jogo(s, "Curto", "played", finished_on=dia(0), playtime="1h", score="7", genre="Ação", console="PC")
    h = s.stats()["story"]
    ano = date.today().year
    assert h["abertura"] == {"titulo": "Você já zerou 1 jogo e passou 1 hora jogando.", "texto": f"1 em {ano}."}
    assert h["meses"]["titulo"] == "Um jogo zerado nos últimos 12 meses." and len(h["meses"]["meses"]) == 12
    assert h["tempo"]["titulo"] == "Curto é o jogo em que você passou mais tempo." and h["notas"]["comuns"] == []
    assert h["generos"]["titulo"] == "Até agora, você só zerou jogos de Ação." and not h["anos"]


def test_quem_tomou_o_tempo_e_a_nota_mais_comum(novo):
    s = novo()
    for nome, horas, nota, genero in (("Bola", 70, 6, "Esporte"), ("Soco", 30, 7, "Luta"), ("Chute", 10, 7, "Luta"), ("Pulo", 10, 9, "Luta"),
                                      ("Tiro", 10, 7, "Tiro"), ("Mapa", 5, 8, "Tiro"), ("Fim", 5, 5, "Terror")):
        jogo(s, nome, "played", finished_on=dia(3), playtime=f"{horas}h", score=str(nota), genre=genero)
    s.set_goal(5)
    h = s.stats()["story"]
    assert h["tempo"]["titulo"] == "Dois jogos levaram mais da metade do seu tempo." and h["tempo"]["texto"] == "São 100 das suas 140 horas."
    assert [x["destaque"] for x in h["tempo"]["linhas"]] == [True, True, False, False, False, False]
    assert h["tempo"]["linhas"][-1]["nome"] == "Os outros 2 jogos" and h["tempo"]["linhas"][-1]["tempo"] == "10h"
    assert sum(x["segundos"] for x in h["tempo"]["linhas"]) == 140 * 3600
    assert h["notas"]["titulo"] == "A nota que você mais dá é 7 (Bom)." and h["notas"]["comuns"] == [7] and h["notas"]["melhores"][0]["name"] == "Pulo"
    assert h["generos"]["titulo"] == "Luta é o que você mais zera, mas Esporte levou mais tempo."
    assert "a melhor média é a de Luta: 7,7." in h["generos"]["texto"]      # Tiro ficou com 7,5; Esporte tem uma nota só


def test_empates_nao_escolhem_um_vencedor(novo):
    s = novo()
    for n, genero in enumerate(("Ação", "Luta", "Tiro")):
        jogo(s, f"J{n}", "played", finished_on=dia(1), score=str(6 + n), genre=genero, console=f"C{n}")
    h = s.stats()["story"]
    assert h["generos"]["titulo"] == "Você zera de tudo um pouco." and h["consoles"]["titulo"] == "Você zerou jogos em 3 consoles diferentes."
    assert h["notas"]["titulo"] == "A sua nota média é 7,0." and not h["tempo"]


def test_a_barra_da_biblioteca_soma_todos(novo):
    s = novo()
    for n, situacao in enumerate(("played", "playing", "dropped", "backlog", "wishlist", "backlog")):
        jogo(s, f"J{n}", situacao)
    r = s.stats()
    assert sum(p["jogos"] for p in r["story"]["adiante"]["partes"]) == r["total"] == 6


def test_o_jeito_de_jogar(novo):
    s = novo()
    for n in range(3):
        jogo(s, f"Curto {n}", "played", started_on="04/03/2026", finished_on="04/03/2026", playtime="1h", score="5")       # uma quarta-feira
        jogo(s, f"Longo {n}", "played", started_on="01/03/2026", finished_on="14/03/2026", playtime="20h", score="9")      # um sábado
    jogo(s, "Mais um", "played", started_on="04/03/2026", finished_on="04/03/2026", playtime="1h", score="5")
    jogo(s, "Largado", "dropped", playtime="30min", drop_reason="Travava")
    h = s.stats()["story"]
    assert h["comecoAoFim"]["titulo"] == "Metade dos seus jogos você zerou no mesmo dia em que começou."
    assert [x["jogos"] for x in h["comecoAoFim"]["linhas"]] == [4, 0, 3, 0] and "14 dias" in h["comecoAoFim"]["texto"]
    assert h["duracaoNota"]["titulo"] == "As suas maiores notas vão para jogos de mais de 10 horas."
    assert h["duracaoNota"]["texto"] == "Média 9,0 em 3 jogos, contra 5,0 nos de até 2 horas."
    assert h["diaSemana"]["titulo"] == "Quarta-feira é o dia em que você mais zera: 4 jogos." and h["diaSemana"]["comuns"] == ["qua"]
    assert h["abandono"]["titulo"] == "Você abandonou 1 jogo antes de completar 1 hora." and h["abandono"]["linhas"][0]["motivo"] == "Travava"


def test_a_meta_fala_do_que_falta_e_do_ritmo():
    from regras.historia import meta_do_ano
    assert meta_do_ano(3, 0, date(2026, 7, 2)) == ""
    assert meta_do_ano(34, 24, date(2026, 12, 26)) == "Meta batida: você queria zerar 24 e já zerou 34."
    assert meta_do_ano(5, 12, date(2026, 7, 2)) == "Faltam 7 jogos para a sua meta de 12. Nesse ritmo, você fecha o ano com 10."
    assert meta_do_ano(1, 2, date(2026, 1, 5)) == "Falta 1 jogo para a sua meta de 2."


def test_a_historia_de_um_jogo_e_das_outras_telas(novo):
    s = novo()
    for n in range(6):
        jogo(s, f"J{n}", "played", started_on=dia(30), finished_on=dia(30 - n), playtime=f"{n + 1}h", score="7", genre="Luta")
    maior = jogo(s, "Grande", "played", started_on=dia(3), finished_on=dia(3), playtime="50h", score="10", genre="Luta")
    fila = jogo(s, "Espera", "backlog", genre="Luta")
    achar = lambda j: j["id"] if isinstance(j, dict) else j      # noqa: E731
    assert s.game(achar(maior))["story"] == ("Você começou e zerou no mesmo dia. É o jogo que mais tomou o seu tempo. "
                                             "É a maior nota que você já deu.")
    assert s.game(achar(fila))["story"] == "Aos jogos de Luta, você costuma dar 7,4."
    assert s.library({"status": "played"})["story"] == "7 zerados em 71 horas; o último foi há 3 dias."
    assert s.library({"q": "Grande"})["story"] == ""
    s.save_favorites([achar(maior)])
    assert s.favorites()["story"] == {}
    s.add_favorite(s.library({"q": "J0"})["games"][0]["id"])
    h = s.favorites()["story"]
    assert h["titulo"] == "Todos são de Luta." and "A nota média deles é 8,5, e a da biblioteca, 7,4." in h["fatos"]


def test_a_linha_do_diario_aponta_para_o_lugar_do_mes(novo):
    s = novo()
    assert s.diary()["story"] == {}
    jogo(s, "A", "played", started_on="05/02/2025", finished_on="10/04/2025")
    jogo(s, "B", "dropped", started_on="06/04/2025", finished_on="20/04/2025")
    d = s.diary({"year": "2025"})
    meses = {m["nome"]: m for m in d["story"]["meses"]}
    assert d["story"]["titulo"] == "Abril foi o mês mais movimentado de 2025." and len(meses) == 12
    assert meses["abr"]["marcas"] == ["started", "finished", "dropped"] and meses["mar"]["indice"] == -1
    assert d["entries"][meses["fev"]["indice"]]["name"] == "A" and d["entries"][meses["fev"]["indice"]]["month"].startswith("Fevereiro")


def test_os_outros_jogos_nao_esmagam_as_barras(novo):
    s = novo()
    for n in range(40):
        jogo(s, f"J{n:02d}", "played", finished_on=dia(2), playtime="10h")
    linhas = s.stats()["story"]["tempo"]["linhas"]
    assert linhas[0]["pct"] == 100 and linhas[-1]["nome"] == "Os outros 35 jogos" and linhas[-1]["pct"] == 0 and linhas[-1]["tempo"] == "350h"
