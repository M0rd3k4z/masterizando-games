"""As linhas do visual: quanto se jogou em cada semana (a onda do Início) e em cada dia (a roda do ano).

Uma jogatina anotada conta no dia dela. O resto do tempo de um jogo não tem dia certo: é repartido por igual entre o
começo e o fim (ou hoje, se ainda está jogando). Jogo sem data nenhuma não entra.
"""
import math
from collections import defaultdict
from datetime import date, timedelta

import catalog
import store

MESES = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
SEMANAS_MIN, SEMANAS_MAX = 16, 52
SUAVE = .8       # quanto uma semana se mistura com as vizinhas no desenho


def _dia(texto):
    try:
        return date.fromisoformat((texto or "")[:10])
    except ValueError:
        return None


def jogos_por_dia(jogos, rejogadas, jogatinas, hoje) -> dict:
    """{dia: {id do jogo: segundos}}, até hoje."""
    dias, contado = defaultdict(lambda: defaultdict(float)), defaultdict(int)
    for vez in jogatinas:
        contado[vez["game_id"]] += vez["seconds"]
        if (dia := _dia(vez["day"])) and dia <= hoje:
            dias[dia][vez["game_id"]] += vez["seconds"]

    def repartir(quem, segundos, comeco, fim):
        comeco, fim = comeco or fim, fim or comeco
        if segundos <= 0 or comeco is None:
            return
        fim = min(max(comeco, fim), hoje)
        if comeco > hoje:
            return
        quantos = (fim - comeco).days + 1
        for n in range(quantos):
            dias[comeco + timedelta(n)][quem] += segundos / quantos

    for jogo in jogos:
        fim = _dia(jogo["finished_on"]) or (hoje if jogo["status"] == "playing" else None)
        repartir(jogo["id"], (jogo["playtime_seconds"] or 0) - contado[jogo["id"]], _dia(jogo["started_on"]), fim)
    for vez in rejogadas:
        repartir(vez["game_id"] if "game_id" in vez.keys() else 0, vez["playtime_seconds"] or 0, _dia(vez["started_on"]), _dia(vez["finished_on"]))
    return dias


def horas_por_dia(jogos, rejogadas, jogatinas, hoje) -> dict:
    """{dia: segundos}, até hoje."""
    return {dia: sum(quem.values()) for dia, quem in jogos_por_dia(jogos, rejogadas, jogatinas, hoje).items()}


def suave(valores, lugar, largura) -> float:
    """O valor num ponto da linha, arredondado pelos vizinhos. Nas pontas, a primeira e a última semana se repetem."""
    soma = peso = 0
    for i in range(int(lugar - 3 * largura) - 1, int(lugar + 3 * largura) + 2):
        perto = math.exp(-((lugar - i) / largura) ** 2)
        peso += perto
        soma += perto * valores[min(max(i, 0), len(valores) - 1)]
    return soma / peso


def alturas(valores) -> list:
    """Onde a linha de cima passa em cada semana, de 0 (nada) a 1 (o ponto mais alto)."""
    pontos = [suave(valores, n, SUAVE) for n in range(len(valores))]
    pico = max(pontos, default=0) or 1
    return [round(p / pico, 4) for p in pontos]


def frase_dos_meses(dias, inicio, hoje, estimado) -> dict:
    """O mês em que mais se jogou, de `inicio` até hoje, e de onde vêm as horas."""
    soma = defaultdict(float)
    for dia, segundos in dias.items():
        if inicio <= dia <= hoje:
            soma[(dia.year, dia.month)] += segundos
    if not soma or max(soma.values()) < 60:
        return {"titulo": "", "texto": ""}
    (ano, mes), segundos = max(soma.items(), key=lambda m: m[1])
    nome, horas = catalog.MONTHS[mes - 1].capitalize(), catalog.fmt_hours(segundos)
    foi = "já é" if (ano, mes) == (hoje.year, hoje.month) else "foi"
    return {"titulo": f"{nome} {foi} o mês em que você mais jogou: {'cerca de ' if estimado else ''}{horas}.",
            "texto": "Horas por semana. Sem cronômetro, o tempo do jogo é dividido entre os dias dele." if estimado else
                     "Horas por semana, contadas pelo cronômetro."}


def _faixa(segunda) -> str:
    domingo = segunda + timedelta(6)
    if segunda.month == domingo.month:
        return f"{segunda.day} a {domingo.day} de {MESES[segunda.month - 1]}"
    return f"{segunda.day} de {MESES[segunda.month - 1]} a {domingo.day} de {MESES[domingo.month - 1]}"


class Linhas:
    def ritmo(self, ano=None) -> dict:
        """`semanas` e `dias` em décimos de hora; `faixas` diz de que dia a que dia é cada semana, e `quem`, com que jogos."""
        hoje = date.today()
        ano = int(ano or hoje.year)
        with self.db() as db:
            jogos = db.execute("SELECT id, name, status, started_on, finished_on, playtime_seconds FROM games").fetchall()
            sessoes = store.list_sessions(db)
            por_jogo = jogos_por_dia(jogos, store.list_replays(db), sessoes, hoje)
        nomes = {j["id"]: j["name"] for j in jogos}
        dias = {dia: sum(quem.values()) for dia, quem in por_jogo.items()}
        esta = hoje - timedelta(hoje.weekday())
        soma, quem = defaultdict(float), defaultdict(lambda: defaultdict(float))
        for dia, segundos in dias.items():
            segunda = dia - timedelta(dia.weekday())
            soma[segunda] += segundos
            for jogo, parte in por_jogo[dia].items():
                quem[segunda][jogo] += parte
        antigas = [(esta - s).days // 7 + 1 for s, v in soma.items() if v > 0]
        quantas = min(SEMANAS_MAX, max(SEMANAS_MIN, max(antigas, default=0)))
        segundas = [esta - timedelta(weeks=n) for n in reversed(range(quantas))]
        semanas = [round(soma[s] / 360) for s in segundas]

        def jogados(segunda):
            lista = [nomes.get(j, "") for j, _s in sorted(quem[segunda].items(), key=lambda p: -p[1])]
            return catalog.join_words(lista[:2] + ([f"mais {len(lista) - 2}"] if len(lista) > 2 else []))

        medido = sum(vez["seconds"] for vez in sessoes)
        estimado = sum(dias.values()) > medido * 1.1
        primeiro, ultimo = date(ano, 1, 1), date(ano, 12, 31)
        total = (ultimo - primeiro).days + 1
        no_ano = frase_dos_meses(dias, primeiro, min(ultimo, hoje), estimado)
        return {"semanas": semanas, "faixas": [_faixa(s) for s in segundas], "quem": [jogados(s) for s in segundas],
                "alturas": alturas(semanas), "estimado": estimado,
                # o nome do mês fica embaixo da primeira semana que começa nele
                "meses": [{"nome": MESES[s.month - 1], "semana": n} for n, s in enumerate(segundas) if s.day <= 7],
                **frase_dos_meses(dias, segundas[0], hoje, estimado),
                "dias": [round(dias.get(primeiro + timedelta(n), 0) / 360) for n in range(total)],
                "nomesDias": [f"{(primeiro + timedelta(n)).day} de {MESES[(primeiro + timedelta(n)).month - 1]}" for n in range(total)],
                "tituloAno": no_ano["titulo"],
                "hoje": (hoje - primeiro).days if ano == hoje.year else -1}
