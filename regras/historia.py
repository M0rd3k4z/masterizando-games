"""A história que as Estatísticas contam: cada trecho tem uma frase com a conclusão e os dados que a sustentam.

As frases saem dos dados, então mudam com a biblioteca (inclusive com empates, um jogo só ou nada ainda). Um trecho sem
dados volta vazio (`{}`), e a tela não o mostra.
"""
from collections import Counter

import catalog
import library

NUMEROS = {2: "Dois", 3: "Três", 4: "Quatro", 5: "Cinco"}
SITUACOES = (("played", "Zerados"), ("playing", "Jogando"), ("dropped", "Abandonados"), ("backlog", "Na fila"),
             ("wishlist", "Desejados"))


def _jogos(n) -> str:
    return catalog.plural(n, "jogo", "jogos")


def _horas(segundos) -> str:
    """O total por extenso: 603 horas, 1 hora, 40 minutos."""
    if segundos < 3600:
        return catalog.plural(max(1, round(segundos / 60)), "minuto", "minutos")
    return catalog.plural(round(segundos / 3600), "hora", "horas")


def _parte(segundos, total) -> str:
    if segundos < 3600:
        return f"São {_horas(segundos)} de um total de {_horas(total)}."
    return f"São {round(segundos / 3600)} das suas {_horas(total)}."


def _maiores(contagem) -> list:
    pico = max(contagem.values(), default=0)
    return [chave for chave, n in contagem.items() if n == pico and n]


def _maiuscula(texto) -> str:
    return texto[:1].upper() + texto[1:]


def abertura(jogos, segundos, ano, meta) -> dict:
    zerados = [r for r in jogos if r["status"] == "played"]
    if not jogos:
        return {}
    tempo = f" e passou {_horas(segundos)} jogando" if segundos else ""
    if not zerados:
        return {"titulo": f"Você tem {_jogos(len(jogos))}{tempo}.", "texto": "Nenhum zerado ainda. O primeiro muda esta frase."}
    neste = sum(1 for r in zerados if (r["finished_on"] or "")[:4] == ano)
    if neste == len(zerados) > 1:
        texto = f"Todos em {ano}"
    else:
        texto = f"{neste} em {ano}" if neste else f"Nenhum em {ano} até agora"
    if meta and neste > meta:
        texto += f", {neste - meta} a mais que a sua meta de {meta}."
    elif meta and neste == meta:
        texto += ", exatamente a sua meta."
    elif meta:
        texto += f". {'Falta' if meta - neste == 1 else 'Faltam'} {meta - neste} para a sua meta de {meta}."
    else:
        texto += "."
    return {"titulo": f"Você já zerou {_jogos(len(zerados))}{tempo}.", "texto": texto}


def meses(jogos, hoje, cartao) -> dict:
    """Os últimos 12 meses, cada um com os jogos que terminaram nele."""
    chaves = []
    for n in reversed(range(12)):
        ano, mes = divmod(hoje.year * 12 + hoje.month - 1 - n, 12)
        chaves.append((f"{ano:04d}-{mes + 1:02d}", ano, mes))
    por_mes = {chave: [] for chave, _ano, _mes in chaves}
    for r in sorted(jogos, key=lambda r: r["finished_on"] or ""):
        if r["status"] == "played" and (r["finished_on"] or "")[:7] in por_mes:
            por_mes[r["finished_on"][:7]].append(r)
    total = sum(map(len, por_mes.values()))
    if not total:
        return {}
    quantos = {chave: len(lista) for chave, lista in por_mes.items()}
    tops = _maiores(quantos)
    nomes = [catalog.MONTHS[mes] for chave, _ano, mes in chaves if chave in tops]
    com_jogo = sum(1 for n in quantos.values() if n)
    if len(tops) > 3 or total == 1:
        titulo = f"Você zerou jogos em {com_jogo} dos últimos 12 meses." if total > 1 else "Um jogo zerado nos últimos 12 meses."
    elif len(tops) == 1:
        titulo = f"{_maiuscula(nomes[0])} foi o mês em que você mais zerou."
    else:
        titulo = f"{_maiuscula(catalog.join_words(nomes))} foram os meses em que você mais zerou."
    conta = f"{quantos[tops[0]]} dos {total} jogos zerados nos últimos 12 meses. " if len(tops) == 1 and total > 1 else ""
    return {"titulo": titulo, "texto": conta + "Cada capa é um jogo, no mês em que você terminou.",
            "pico": max(quantos.values()),
            "meses": [{"nome": catalog.MONTHS_SHORT[mes], "ano": str(ano) if n == 0 or mes == 0 else "", "quantos": quantos[chave],
                       "top": len(tops) <= 3 and chave in tops, "jogos": [cartao(r) for r in por_mes[chave]]}
                      for n, (chave, ano, mes) in enumerate(chaves)]}


def tempo(jogos, rejogadas, cartao) -> dict:
    """Os jogos que mais levaram tempo, e quantos deles já somam mais da metade."""
    soma = Counter({r["id"]: r["playtime_seconds"] or 0 for r in jogos})
    for vez in rejogadas:
        if vez["game_id"] in soma:
            soma[vez["game_id"]] += vez["playtime_seconds"] or 0
    ordem = sorted((r for r in jogos if soma[r["id"]] > 0), key=lambda r: (-soma[r["id"]], catalog.key(r["name"])))
    if not ordem:
        return {}
    total = sum(soma[r["id"]] for r in ordem)
    metade = parcial = 0
    for r in ordem:
        metade += 1
        parcial += soma[r["id"]]
        if parcial * 2 > total:
            break
    if len(ordem) < 4:
        titulo, metade = f"{ordem[0]['name']} é o jogo em que você passou mais tempo.", 1
        texto = f"{catalog.fmt_duration(soma[ordem[0]['id']])} de {catalog.fmt_duration(total)}."
    elif metade == 1:
        titulo, texto = f"{ordem[0]['name']} levou mais da metade do seu tempo.", _parte(parcial, total)
    elif metade <= 5:
        titulo, texto = f"{NUMEROS[metade]} jogos levaram mais da metade do seu tempo.", _parte(parcial, total)
    else:
        titulo, metade = "O seu tempo se divide entre muitos jogos.", 0
        texto = f"São {_horas(total)} em {_jogos(len(ordem))}. O mais longo é {ordem[0]['name']}."
    linhas = [{"jogo": cartao(r), "nome": r["name"], "segundos": soma[r["id"]], "tempo": catalog.fmt_duration(soma[r["id"]]),
               "destaque": n < metade} for n, r in enumerate(ordem[:5])]
    if resto := ordem[5:]:
        segundos = sum(soma[r["id"]] for r in resto)
        linhas.append({"jogo": None, "nome": f"Os outros {len(resto)} jogos" if len(resto) > 1 else "O outro jogo",
                       "segundos": segundos, "tempo": catalog.fmt_duration(segundos), "destaque": False})
    maior = max(linha["segundos"] for linha in linhas)
    for linha in linhas:
        linha["pct"] = round(linha["segundos"] / maior * 100, 1)
    return {"titulo": titulo, "texto": texto, "linhas": linhas}


def notas(jogos, cartao) -> dict:
    com_nota = [r for r in jogos if r["score"]]
    if not com_nota:
        return {}
    quantos = Counter(r["score"] for r in com_nota)
    tops = sorted(_maiores(quantos))
    media = catalog.fmt_number(sum(r["score"] for r in com_nota) / len(com_nota))
    if len(com_nota) == 1 or quantos[tops[0]] == 1:
        titulo, texto, tops = f"A sua nota média é {media}.", f"Você deu nota a {_jogos(len(com_nota))}.", []
    elif len(tops) == 1:
        titulo = f"A nota que você mais dá é {tops[0]} ({catalog.score_label(tops[0])})."
        texto = f"Ela foi para {quantos[tops[0]]} dos {len(com_nota)} jogos com nota. A sua média é {media}."
    elif len(tops) <= 3:
        titulo = f"As notas que você mais dá são {catalog.join_words([str(n) for n in tops])}."
        texto = f"Cada uma foi para {quantos[tops[0]]} jogos. A sua média é {media}."
    else:
        titulo, texto, tops = f"A sua nota média é {media}.", f"As notas se espalham bem entre {_jogos(len(com_nota))}.", []
    melhores = sorted(com_nota, key=lambda r: (-r["score"], -(r["playtime_seconds"] or 0), catalog.key(r["name"])))[:5]
    return {"titulo": titulo, "texto": texto, "comuns": tops, "melhores": [cartao(r) for r in melhores]}


def _espera(numeros) -> str:
    fila, ritmo = numeros["backlog"], numeros["paceMonths"]
    if not fila:
        return "A sua fila está vazia."
    if not ritmo:
        return f"{_jogos(fila)} esperando na fila."
    if ritmo >= 24:
        quanto = f"uns {round(ritmo / 12)} anos"
    else:
        quanto = f"uns {ritmo} meses" if ritmo > 1 else "cerca de 1 mês"
    return f"{_jogos(fila)} na fila: no seu ritmo, {quanto}."


def adiante(jogos, numeros) -> dict:
    if not jogos:
        return {}
    quantos = Counter(r["status"] for r in jogos)
    ritmo = f"Você zerou {numeros['pace']} nos últimos 12 meses. " if numeros["pace"] and numeros["backlog"] else ""
    return {"titulo": _espera(numeros), "texto": f"{ritmo}A barra é a sua biblioteca inteira, {_jogos(len(jogos))}.",
            "partes": [{"chave": chave, "nome": nome, "jogos": quantos[chave]} for chave, nome in SITUACOES if quantos[chave]]}


def _tabela(grupos) -> list:
    """Linhas de nome, jogos, tempo e média, com as barras de cada coluna medidas pela maior dela."""
    jogos = max((g["games"] for g in grupos), default=0) or 1
    segundos = max((g["seconds"] for g in grupos), default=0) or 1
    melhor = _melhor_media(grupos)
    return [{"nome": g["label"], "jogos": g["games"], "pctJogos": round(g["games"] / jogos * 100, 1),
             "tempo": catalog.fmt_duration(g["seconds"]), "pctTempo": round(g["seconds"] / segundos * 100, 1),
             "topJogos": g["games"] == jogos, "topTempo": g["seconds"] == segundos, "topMedia": g is melhor,
             "media": catalog.fmt_number(g["avg"]) if g["avg"] else ""} for g in grupos]


def _melhor_media(grupos) -> dict | None:
    """Com uma nota só não há média: concorre quem tem duas ou mais, e empate não tem vencedor."""
    aptos = sorted((g for g in grupos if len(g["scores"]) >= 2), key=lambda g: -g["avg"])
    if len(aptos) < 2 or catalog.fmt_number(aptos[0]["avg"]) == catalog.fmt_number(aptos[1]["avg"]):
        return None
    return aptos[0]


def _explicar(grupos, de) -> str:
    melhor = _melhor_media(grupos)
    media = (f"Entre os que têm duas notas ou mais, a melhor média é a {de} {melhor['label']}: {catalog.fmt_number(melhor['avg'])}. "
             if melhor else "")
    return media + "Contam só os jogos zerados."


def generos(grupos) -> dict:
    """`grupos`: os gêneros dos jogos zerados, do que tem mais jogos ao que tem menos."""
    if not grupos:
        return {}
    tops = [g["label"] for g in grupos if g["games"] == grupos[0]["games"]]
    demorado = max(grupos, key=lambda g: g["seconds"])
    if len(grupos) == 1:
        titulo = f"Até agora, você só zerou jogos de {tops[0]}."
    elif len(tops) > 2:
        titulo = "Você zera de tudo um pouco."
        if demorado["seconds"]:
            titulo += f" {demorado['label']} levou mais tempo."
    else:
        titulo = f"{tops[0]} é o que você mais zera" if len(tops) == 1 else f"{tops[0]} e {tops[1]} são os que você mais zera"
        if not demorado["seconds"]:
            titulo += "."
        elif demorado["label"] in tops:
            titulo += " e também o que levou mais tempo." if len(tops) == 1 else f". {demorado['label']} levou mais tempo."
        else:
            titulo += f", mas {demorado['label']} levou mais tempo."
    return {"titulo": titulo, "texto": _explicar(grupos, "de"), "linhas": _tabela(grupos)}


def consoles(grupos) -> dict:
    if not grupos:
        return {}
    total = sum(g["games"] for g in grupos)
    tops = [g["label"] for g in grupos if g["games"] == grupos[0]["games"]]
    if len(grupos) == 1:
        titulo = f"Tudo o que você zerou foi no mesmo lugar: {tops[0]}."
    elif len(tops) == 1:
        titulo = f"{tops[0]} é onde você mais zera: {grupos[0]['games']} de {total} jogos."
    elif len(tops) == 2:
        titulo = f"{tops[0]} e {tops[1]} são onde você mais zera."
    else:
        titulo = f"Você zerou jogos em {len(grupos)} consoles diferentes."
    return {"titulo": titulo, "texto": _explicar(grupos, "do"), "linhas": _tabela(grupos)}


def anos(grupos) -> dict:
    """Só quando há o que comparar: dois anos ou mais."""
    if len(grupos) < 2:
        return {}
    ordem = sorted(grupos, key=lambda g: g["label"], reverse=True)
    pico = max(g["games"] for g in ordem)
    tops = [g["label"] for g in ordem if g["games"] == pico]
    titulo = (f"{tops[0]} foi o ano em que você mais zerou." if len(tops) == 1 else
              f"{catalog.join_words(sorted(tops))} empatam como os anos em que você mais zerou.")
    return {"titulo": titulo, "texto": "Pela data em que você terminou cada jogo.", "linhas": _tabela(ordem)}


def dificuldade(jogos) -> dict:
    quantos = Counter(r["difficulty"] for r in jogos if r["difficulty"] in catalog.DIFFICULTIES)
    if not quantos:
        return {}
    tops, total, pico = _maiores(quantos), sum(quantos.values()), max(quantos.values())
    nomes = [catalog.DIFFICULTIES[c][0] for c in sorted(tops, key=catalog.DIFFICULTY_RANK.get)]
    titulo = (f"{nomes[0]} é a dificuldade mais comum: {pico} de {_jogos(total)}." if len(tops) == 1 else
              f"{catalog.join_words(nomes)} são as dificuldades mais comuns.")
    return {"titulo": titulo, "texto": "Da mais fácil para a mais difícil, nos jogos em que você anotou.",
            "linhas": [{"nome": f"{catalog.DIFFICULTIES[c][0]} ({c})", "jogos": quantos[c], "pct": round(quantos[c] / pico * 100, 1),
                        "destaque": c in tops} for c in sorted(catalog.DIFFICULTIES, key=catalog.DIFFICULTY_RANK.get)]}


def fila(jogos, numeros, balanco) -> dict:
    desejos, muito = numeros["wishlist"], numeros["high"]
    texto = []
    if desejos:
        texto.append(f"Há mais {desejos} na lista de desejos." if numeros["backlog"] else f"Há {_jogos(desejos)} na lista de desejos.")
    if muito:
        texto.append("1 é um jogo que você quer muito." if muito == 1 else f"{muito} são jogos que você quer muito.")
    if numeros["someday"]:
        texto.append(f"Sem contar {_jogos(numeros['someday'])} em “talvez um dia”.")
    saldo = {}
    entrou, saiu = balanco["in"], balanco["out"]
    if entrou or saiu:
        como = "A fila está crescendo" if entrou > saiu else "A fila está diminuindo" if saiu > entrou else "A fila ficou do mesmo tamanho"
        saldo = {"titulo": f"{como}: {'entrou' if entrou == 1 else 'entraram'} {entrou} e {'saiu' if saiu == 1 else 'saíram'} {saiu}.",
                 "texto": "Nos últimos 6 meses. Um jogo sai da fila quando você começa, zera ou abandona."}
    na_fila = [r for r in jogos if r["status"] == "backlog" and r["interest"] != "someday"]
    medidos = [r for r in na_fila if r["estimate_seconds"]]
    duracao = {}
    if na_fila:
        soma = _horas(sum(r["estimate_seconds"] for r in medidos)) if medidos else ""
        faixas = Counter(library.estimate_band(r["estimate_seconds"]) for r in medidos)
        pico = max(faixas.values(), default=1)
        if not medidos:
            titulo = "Nenhum jogo da fila tem duração anotada."
        elif len(medidos) == len(na_fila):
            titulo = f"Zerar a fila toda levaria cerca de {soma}."
        else:
            so = "Só " if len(medidos) * 2 < len(na_fila) else ""
            titulo = f"{so}{len(medidos)} dos {len(na_fila)} jogos da fila {'tem' if len(medidos) == 1 else 'têm'} duração anotada."
        duracao = {"titulo": titulo,
                   "texto": "Anote a duração na página de cada jogo para saber quanto tempo a fila levaria." if not medidos else
                            "" if len(medidos) == len(na_fila) else f"Só {'esse soma' if len(medidos) == 1 else 'esses somam'} cerca de {soma}.",
                   "linhas": [{"nome": library.ESTIMATE_FILTERS[k][0], "jogos": faixas[k], "pct": round(faixas[k] / pico * 100, 1),
                               "destaque": faixas[k] == pico} for k in library.ESTIMATE_FILTERS if k != "none"] if medidos else []}
    return {"titulo": _espera(numeros), "texto": " ".join(texto), "saldo": saldo, "duracao": duracao}
