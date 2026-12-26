"""Só no teste do visual: na primeira abertura, põe jogos inventados numa biblioteca vazia."""
from datetime import date, timedelta
from pathlib import Path

CAPAS = Path(__file__).resolve().parent / "recursos" / "amostra"


def semear(s) -> None:
    if s.setting("amostra", "") or s.home()["total"]:
        return
    hoje = date.today()
    dia = lambda n: (hoje - timedelta(days=n)).strftime("%d/%m/%Y")

    def jogo(nome, capa, situacao, **campos):
        return s.add_game({"name": nome, "status": situacao, **campos}, cover_file=s.save_cover_bytes((CAPAS / f"capa{capa}.png").read_bytes()),
                          confirm_dup=True)["id"]
    punhos = jogo("Punhos de Aço", 6, "played", console="PS2", started_on=dia(300), finished_on=dia(280), playtime="14h", score="7", genre="Luta")
    ilha = jogo("Ilha dos Ventos", 5, "played", console="Switch", started_on=dia(250), finished_on=dia(230), playtime="31h", score="9", genre="Aventura")
    orbita = jogo("Órbita 9", 4, "played", console="PC", started_on=dia(150), finished_on=dia(130), playtime="22h", score="8", genre="Tiro")
    espada = jogo("Espada do Norte", 3, "played", console="PS5", started_on=dia(110), finished_on=dia(70), playtime="64h", score="11", genre="RPG", hundred="1")
    jogo("Caverna de Cristal", 2, "played", console="PC", started_on=dia(30), finished_on=dia(13), playtime="18h", score="9", genre="Plataforma", hundred="1")
    s.queue_add(jogo("Órbita 9: Retorno", 4, "backlog", console="PC", estimate="20h", genre="Tiro"))
    s.queue_add(jogo("Ilha dos Ventos II", 5, "backlog", console="Switch", estimate="40h", interest="high", genre="Aventura"))
    jogo("Corrida Turbo", 1, "playing", console="Xbox 360", started_on=dia(21), playtime="7h 56min", estimate="18h", genre="Corrida")
    raposa = jogo("Raposa da Serra", 0, "playing", console="PC", started_on=dia(10), playtime="7h 02min", estimate="30h", genre="Plataforma")
    for n in (espada, orbita, ilha, punhos, raposa):
        s.add_favorite(n)
    s.set_setting(f"goal_{hoje.year}", 8)
    s.set_setting("amostra", "1")
