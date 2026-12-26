"""As linhas do visual: quanto se jogou em cada semana (a onda do Início) e em cada dia (a roda do ano).

Uma jogatina anotada conta no dia dela. O resto do tempo de um jogo não tem dia certo: é repartido por igual entre o
começo e o fim (ou hoje, se ainda está jogando). Jogo sem data nenhuma não entra.
"""
from collections import defaultdict
from datetime import date, timedelta

import store

MESES = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
SEMANAS_MIN, SEMANAS_MAX = 16, 52


def _dia(texto):
    try:
        return date.fromisoformat((texto or "")[:10])
    except ValueError:
        return None


def horas_por_dia(jogos, rejogadas, jogatinas, hoje) -> dict:
    """{dia: segundos}, até hoje."""
    dias, contado = defaultdict(float), defaultdict(int)
    for vez in jogatinas:
        contado[vez["game_id"]] += vez["seconds"]
        if (dia := _dia(vez["day"])) and dia <= hoje:
            dias[dia] += vez["seconds"]

    def repartir(segundos, comeco, fim):
        comeco, fim = comeco or fim, fim or comeco
        if segundos <= 0 or comeco is None:
            return
        fim = min(max(comeco, fim), hoje)
        if comeco > hoje:
            return
        quantos = (fim - comeco).days + 1
        for n in range(quantos):
            dias[comeco + timedelta(n)] += segundos / quantos

    for jogo in jogos:
        fim = _dia(jogo["finished_on"]) or (hoje if jogo["status"] == "playing" else None)
        repartir((jogo["playtime_seconds"] or 0) - contado[jogo["id"]], _dia(jogo["started_on"]), fim)
    for vez in rejogadas:
        repartir(vez["playtime_seconds"] or 0, _dia(vez["started_on"]), _dia(vez["finished_on"]))
    return dias


def _faixa(segunda) -> str:
    domingo = segunda + timedelta(6)
    if segunda.month == domingo.month:
        return f"{segunda.day} a {domingo.day} de {MESES[segunda.month - 1]}"
    return f"{segunda.day} de {MESES[segunda.month - 1]} a {domingo.day} de {MESES[domingo.month - 1]}"


class Linhas:
    def ritmo(self, ano=None) -> dict:
        """`semanas` e `dias` em décimos de hora; `faixas` diz de que dia a que dia é cada semana."""
        hoje = date.today()
        ano = int(ano or hoje.year)
        with self.db() as db:
            dias = horas_por_dia(db.execute("SELECT id, status, started_on, finished_on, playtime_seconds FROM games").fetchall(),
                                 db.execute("SELECT started_on, finished_on, playtime_seconds FROM replays").fetchall(),
                                 store.list_sessions(db), hoje)
        esta = hoje - timedelta(hoje.weekday())
        soma = defaultdict(float)
        for dia, segundos in dias.items():
            soma[dia - timedelta(dia.weekday())] += segundos
        antigas = [(esta - s).days // 7 + 1 for s, v in soma.items() if v > 0]
        quantas = min(SEMANAS_MAX, max(SEMANAS_MIN, max(antigas, default=0)))
        segundas = [esta - timedelta(weeks=n) for n in reversed(range(quantas))]
        primeiro = date(ano, 1, 1)
        total = (date(ano + 1, 1, 1) - primeiro).days
        return {"semanas": [round(soma[s] / 360) for s in segundas], "faixas": [_faixa(s) for s in segundas],
                "dias": [round(dias.get(primeiro + timedelta(n), 0) / 360) for n in range(total)],
                "hoje": (hoje - primeiro).days if ano == hoje.year else -1}
