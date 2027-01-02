"""As linhas do visual: quanto se jogou em cada semana (a onda do Início) e em cada dia (a roda do ano).

Uma jogatina anotada conta no dia dela. O resto do tempo de um jogo não tem dia certo: é repartido por igual entre o
começo e o fim (ou hoje, se ainda está jogando). Jogo sem data nenhuma não entra.
"""
import json
import math
from collections import defaultdict
from datetime import date, timedelta

import catalog
import store

MESES = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
SUAVE = .8       # quanto uma semana se mistura com as vizinhas no desenho


def _dia(texto):
    try:
        return date.fromisoformat((texto or "")[:10])
    except ValueError:
        return None


def pos(vez) -> bool:
    """Uma jogatina de depois de zerar: conta no dia dela, mas não está no tempo do jogo."""
    return "post" in vez.keys() and bool(vez["post"])


def abrir_o_ano(db, hoje) -> bool:
    """A passagem de ano. Na primeira vez que o app abre num ano novo, guarda quanto cada jogo já tinha de tempo: o que veio
    antes fica no ano que acabou, e só o que se jogar depois conta no novo. Sem isso, as horas de um jogo em andamento,
    que são repartidas até hoje, escorreriam de um ano para o outro."""
    visto = store.get_setting(db, "ano_aberto", "")
    if not visto:      # dados de uma versão que não anotava o ano: vale o da última vez em que se mexeu num jogo
        mexido = (db.execute("SELECT MAX(updated_at) FROM games").fetchone()[0] or "")[:4]
        visto = mexido if mexido.isdigit() and int(mexido) < hoje.year else ""
    if visto.isdigit() and int(visto) >= hoje.year:
        return False
    if visto.isdigit():
        limite = date(int(visto) + 1, 1, 1)
        depois = defaultdict(int)
        for vez in store.list_sessions(db):
            if not pos(vez) and (dia := _dia(vez["day"])) and dia >= limite:
                depois[vez["game_id"]] += vez["seconds"]
        foto = {str(r["id"]): max(0, (r["playtime_seconds"] or 0) - depois[r["id"]])
                for r in db.execute("SELECT id, status, playtime_seconds FROM games") if r["playtime_seconds"] or r["status"] in ("playing", catalog.ENDLESS)}
        store.set_setting(db, f"virada_{limite.year}", json.dumps(foto))
    store.set_setting(db, "ano_aberto", str(hoje.year))
    return True


def viradas(db) -> list:
    """[(primeiro dia do ano, {id do jogo: segundos que ele já tinha})], do ano mais antigo ao mais novo."""
    todas = []
    for chave, valor in db.execute("SELECT key, value FROM settings WHERE key LIKE 'virada_%'"):
        try:
            todas.append((date(int(chave[7:]), 1, 1), {int(k): int(v) for k, v in json.loads(valor).items()}))
        except (ValueError, TypeError, AttributeError):
            continue
    return sorted(todas, key=lambda v: v[0])


def jogos_por_dia(jogos, rejogadas, jogatinas, hoje, passagens=()) -> dict:
    """{dia: {id do jogo: segundos}}, até hoje. Só entram as jogatinas e as rejogadas dos jogos da lista."""
    dias, vezes = defaultdict(lambda: defaultdict(float)), defaultdict(list)
    ids = {jogo["id"] for jogo in jogos}
    jogatinas = [vez for vez in jogatinas if vez["game_id"] in ids]
    for vez in jogatinas:
        dia = _dia(vez["day"])
        if not pos(vez):
            vezes[vez["game_id"]].append((dia, vez["seconds"]))
        if dia and dia <= hoje:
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
        total, quem = jogo["playtime_seconds"] or 0, jogo["id"]
        comeco = _dia(jogo["started_on"])
        # num infinito sem a data do começo, o tempo não medido não é de dia nenhum: fica só no total dele
        andando = jogo["status"] == "playing" or (jogo["status"] == catalog.ENDLESS and comeco)
        fim = _dia(jogo["finished_on"]) or (hoje if andando else None)
        antes = 0
        for limite, foto in passagens:
            if quem not in foto or limite > hoje or (comeco and comeco >= limite) or (fim and fim < limite):
                continue
            ate = min(foto[quem], total)
            anotado = sum(s for dia, s in vezes[quem] if dia and dia < limite and (antes == 0 or not comeco or dia >= comeco))
            repartir(quem, ate - antes - anotado, comeco, limite - timedelta(1))
            comeco, antes = limite, ate
        anotado = sum(s for dia, s in vezes[quem] if not antes or not dia or dia >= comeco)
        repartir(quem, total - antes - anotado, comeco, fim)
    for vez in rejogadas:
        if "game_id" in vez.keys() and vez["game_id"] not in ids:
            continue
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


def frase_dos_meses(dias, inicio, fim, hoje, estimado) -> dict:
    """O mês do ano em que mais se jogou, e de onde vêm as horas."""
    soma = defaultdict(float)
    for dia, segundos in dias.items():
        if inicio <= dia <= fim:
            soma[dia.month] += segundos
    deste_ano = inicio.year == hoje.year
    if not soma or max(soma.values()) < 60:
        if not deste_ano:
            return {"titulo": "", "texto": ""}
        return {"titulo": f"O seu {inicio.year} de jogos começa agora.", "texto": "As horas que você jogar aparecem aqui, semana a semana."}
    mes, segundos = max(soma.items(), key=lambda m: m[1])
    nome, horas = catalog.MONTHS[mes - 1].capitalize(), ("cerca de " if estimado else "") + catalog.fmt_hours(segundos)
    if deste_ano and hoje.month == 1:
        titulo = f"{nome}: {horas} de jogo até agora."
    else:
        titulo = f"{nome} {'já é' if deste_ano and mes == hoje.month else 'foi'} o mês em que você mais jogou: {horas}."
    return {"titulo": titulo,
            "texto": "Horas por semana. Sem cronômetro, o tempo do jogo é dividido entre os dias dele." if estimado else
                     "Horas por semana, contadas pelo cronômetro."}


def _faixa(primeiro, ultimo) -> str:
    if primeiro == ultimo:
        return f"{primeiro.day} de {MESES[primeiro.month - 1]}"
    if primeiro.month == ultimo.month:
        return f"{primeiro.day} a {ultimo.day} de {MESES[ultimo.month - 1]}"
    return f"{primeiro.day} de {MESES[primeiro.month - 1]} a {ultimo.day} de {MESES[ultimo.month - 1]}"


class Linhas:
    def passar_o_ano(self) -> None:
        """Também com o app aberto na virada, ou depois de restaurar uma cópia do ano passado."""
        with self.db() as db:
            if abrir_o_ano(db, date.today()):
                db.commit()

    def horas_do_ano(self, db, ano, jogos=None, rejogadas=None) -> dict:
        """{id do jogo: segundos jogados naquele ano}. Um jogo que atravessa o ano conta um pedaço em cada um."""
        por_jogo = defaultdict(float)
        dias = jogos_por_dia(jogos if jogos is not None else db.execute("SELECT * FROM games").fetchall(),
                             rejogadas if rejogadas is not None else store.list_replays(db), store.list_sessions(db), date.today(), viradas(db))
        for dia, quem in dias.items():
            if dia.year == int(ano):
                for jogo, segundos in quem.items():
                    por_jogo[jogo] += segundos
        return {jogo: round(segundos) for jogo, segundos in por_jogo.items() if segundos >= 1}

    def ritmo(self, ano=None) -> dict:
        """`semanas` e `dias` do ano, em décimos de hora; `faixas` diz de que dia a que dia é cada semana, e `quem`, com que jogos."""
        hoje = date.today()
        ano = int(ano or hoje.year)
        with self.db() as db:
            jogos = db.execute("SELECT id, name, status, started_on, finished_on, playtime_seconds FROM games WHERE status != ?",
                               (catalog.ENDLESS,)).fetchall()
            sessoes = self._jogatinas(db, jogos)
            por_jogo = jogos_por_dia(jogos, store.list_replays(db), sessoes, hoje, viradas(db))
        nomes = {j["id"]: j["name"] for j in jogos}
        primeiro, ultimo = date(ano, 1, 1), date(ano, 12, 31)
        dias = {dia: sum(quem.values()) for dia, quem in por_jogo.items() if primeiro <= dia <= ultimo}
        soma, quem = defaultdict(float), defaultdict(lambda: defaultdict(float))
        for dia, segundos in dias.items():
            segunda = dia - timedelta(dia.weekday())
            soma[segunda] += segundos
            for jogo, parte in por_jogo[dia].items():
                quem[segunda][jogo] += parte
        antes = primeiro - timedelta(primeiro.weekday())
        todas = (ultimo - antes).days // 7 + 1
        feitas = min(todas, max(1, (hoje - antes).days // 7 + 1))
        segundas = [antes + timedelta(weeks=n) for n in range(feitas)]
        semanas = [round(soma[s] / 360) for s in segundas]

        def jogados(segunda):
            lista = [nomes.get(j, "") for j, _s in sorted(quem[segunda].items(), key=lambda p: -p[1])]
            return catalog.join_words(lista[:2] + ([f"mais {len(lista) - 2}"] if len(lista) > 2 else []))

        medido = sum(vez["seconds"] for vez in sessoes if (vez["day"] or "")[:4] == str(ano))
        estimado = sum(dias.values()) > medido * 1.1
        total = (ultimo - primeiro).days + 1
        frase = frase_dos_meses(dias, primeiro, ultimo, hoje, estimado) if jogos else {"titulo": "", "texto": ""}
        return {"semanas": semanas, "faixas": [_faixa(max(s, primeiro), min(s + timedelta(6), ultimo)) for s in segundas],
                "quem": [jogados(s) for s in segundas], "alturas": alturas(semanas), "estimado": estimado, "todas": todas,
                "meses": [{"nome": nome, "semana": ((date(ano, n + 1, 1) - antes).days) / 7} for n, nome in enumerate(MESES)],
                **frase,
                "dias": [round(dias.get(primeiro + timedelta(n), 0) / 360) for n in range(total)],
                "nomesDias": [f"{(primeiro + timedelta(n)).day} de {MESES[(primeiro + timedelta(n)).month - 1]}" for n in range(total)],
                "tituloAno": frase["titulo"],
                "hoje": (hoje - primeiro).days if ano == hoje.year else -1}
