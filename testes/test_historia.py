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
