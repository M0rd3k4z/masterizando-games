"""A história que as Estatísticas contam: cada trecho tem uma frase com a conclusão e os dados que a sustentam.

As frases saem dos dados, então mudam com a biblioteca (inclusive com empates, um jogo só ou nada ainda). Um trecho sem
dados volta vazio (`{}`), e a tela não o mostra.
"""
from collections import Counter
from datetime import date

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


def abertura_do_ano(jogos, segundos, ano, meta, hoje) -> dict:
    """A frase de um ano só. `jogos`: os que terminaram nele e, no ano de agora, os que ainda estão andando."""
    agora = ano == str(hoje.year)
    feitos = sum(1 for r in jogos if r["status"] == "played")
    tempo = f"passou {_horas(segundos)} jogando" if segundos >= 60 else ""
    if feitos:
        titulo = f"Em {ano}, você {'já ' if agora else ''}zerou {_jogos(feitos)}{f' e {tempo}' if tempo else ''}."
    elif tempo:
        titulo = f"Em {ano}, você {tempo}."
    elif agora:
        titulo = f"{ano} está só começando."
    else:
        return {}
    texto = ""
    if meta and feitos > meta:
        texto = f"{feitos - meta} a mais que a sua meta de {meta}."
    elif meta and feitos == meta:
        texto = f"Exatamente a sua meta de {meta}."
    elif meta:
        texto = f"{'Falta' if meta - feitos == 1 else 'Faltam'} {meta - feitos} para a sua meta de {meta}." if agora else f"A meta era {meta}."
    elif not feitos:
        texto = "Nenhum jogo zerado ainda." if agora else "Nenhum jogo zerado nesse ano."
    return {"titulo": titulo, "texto": texto}


def passagem(jogos, foto, ano, cartao) -> dict:
    """Os jogos que atravessaram a virada com a pessoa. `foto`: quanto cada um já tinha de tempo no dia 1º."""
    vieram = sorted((r for r in jogos if r["id"] in foto and (r["status"] == "playing" or (r["status"] in ("played", "dropped")
                     and (r["finished_on"] or "")[:4] == ano)) and (r["started_on"] or "0")[:4] < ano), key=lambda r: -foto[r["id"]])
    if not vieram:
        return {}
    um = len(vieram) == 1
    return {"titulo": f"{_jogos(len(vieram))} {'veio' if um else 'vieram'} de {int(ano) - 1} com você.",
            "texto": f"O tempo de antes ficou em {int(ano) - 1}. Aqui só contam as horas de {ano}.",
            "jogos": [cartao(r) | {"antes": f"{catalog.fmt_duration(foto[r['id']])} antes" if foto[r["id"]] >= 60 else ""} for r in vieram]}


def meses(jogos, hoje, cartao, ano="") -> dict:
    """Os 12 meses do ano (ou os últimos 12), cada um com os jogos que terminaram nele."""
    periodo = f"em {ano}" if ano else "nos últimos 12 meses"
    if ano:
        hoje = date(int(ano), 12, 31)
    chaves = []
    for n in reversed(range(12)):
        quando, mes = divmod(hoje.year * 12 + hoje.month - 1 - n, 12)
        chaves.append((f"{quando:04d}-{mes + 1:02d}", quando, mes))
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
        titulo = f"Você zerou jogos em {com_jogo} {f'meses de {ano}' if ano else 'dos últimos 12 meses'}." if total > 1 else f"Um jogo zerado {periodo}."
    elif len(tops) == 1:
        titulo = f"{_maiuscula(nomes[0])} foi o mês em que você mais zerou."
    else:
        titulo = f"{_maiuscula(catalog.join_words(nomes))} foram os meses em que você mais zerou."
    conta = f"{quantos[tops[0]]} dos {total} jogos zerados {periodo}. " if len(tops) == 1 and total > 1 else ""
    return {"titulo": titulo, "texto": conta + "Cada capa é um jogo, no mês em que você terminou.",
            "pico": max(quantos.values()),
            "meses": [{"nome": catalog.MONTHS_SHORT[mes], "ano": str(quando) if n == 0 or mes == 0 else "", "quantos": quantos[chave],
                       "top": len(tops) <= 3 and chave in tops, "jogos": [cartao(r) for r in por_mes[chave]]}
                      for n, (chave, quando, mes) in enumerate(chaves)]}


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
    muitos = bool(resto) and segundos > 2 * linhas[0]["segundos"]      # aí a barra dos outros esmagaria as que interessam: fica só o número
    maior = linhas[0]["segundos"] if muitos else max(linha["segundos"] for linha in linhas)
    for linha in linhas:
        linha["pct"] = 0 if muitos and linha["jogo"] is None else round(linha["segundos"] / maior * 100, 1)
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


def adiante(jogos, numeros, ano="") -> dict:
    if not jogos:
        return {}
    quantos = Counter(r["status"] for r in jogos)
    ritmo = f"Você zerou {numeros['pace']} nos últimos 12 meses. " if numeros["pace"] and numeros["backlog"] else ""
    return {"titulo": _espera(numeros), "texto": ritmo + (f"A barra mostra os jogos de {ano}, com a fila." if ano else f"A barra é a sua biblioteca inteira, {_jogos(len(jogos))}."),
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


# --------------------------------------------------------------------------
# O seu jeito de jogar
# --------------------------------------------------------------------------
DIAS = ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo")
DURACOES = ((2, "Até 2h", "até 2 horas"), (5, "De 2h a 5h", "2 a 5 horas"), (10, "De 5h a 10h", "5 a 10 horas"),
            (float("inf"), "Mais de 10h", "mais de 10 horas"))


def _data(texto):
    try:
        return date.fromisoformat(texto or "")
    except ValueError:
        return None


def _espera_em_dias(jogo):
    comeco, fim = _data(jogo["started_on"]), _data(jogo["finished_on"])
    return (fim - comeco).days + 1 if comeco and fim and fim >= comeco else 0


def do_comeco_ao_fim(jogos) -> dict:
    medidos = [(d, r) for r in jogos if r["status"] == "played" and (d := _espera_em_dias(r))]
    if len(medidos) < 4:
        return {}
    dias = sorted(d for d, _r in medidos)
    meio = dias[(len(dias) - 1) // 2]
    faixas = (("No mesmo dia", 1, 1), ("Até 1 semana", 2, 7), ("Até 1 mês", 8, 31), ("Mais de 1 mês", 32, float("inf")))
    quantos = [sum(1 for d in dias if a <= d <= b) for _nome, a, b in faixas]
    demorado, jogo = max(medidos, key=lambda m: m[0])
    return {"titulo": "Metade dos seus jogos você zerou no mesmo dia em que começou." if meio == 1 else
                      f"Metade dos seus jogos você zerou em até {meio} dias.",
            "texto": f"O mais demorado foi {jogo['name']}: {demorado} dias entre começar e terminar." if demorado > 1 else "",
            "linhas": [{"nome": faixas[n][0], "jogos": q, "pct": round(q / max(quantos) * 100, 1),
                        "destaque": q == max(quantos) and quantos.count(q) == 1} for n, q in enumerate(quantos)]}


def duracao_e_nota(jogos) -> dict:
    """A média de nota por tamanho de jogo. Só compara tamanhos com três jogos ou mais."""
    grupos = [[] for _ in DURACOES]
    for r in jogos:
        if r["status"] == "played" and r["score"] and r["playtime_seconds"]:
            grupos[next(n for n, (ate, *_x) in enumerate(DURACOES) if r["playtime_seconds"] <= ate * 3600)].append(r["score"])
    medias = {n: sum(g) / len(g) for n, g in enumerate(grupos) if len(g) >= 3}
    if len(medias) < 2:
        return {}
    alto, baixo = max(medias, key=medias.get), min(medias, key=medias.get)
    if medias[alto] - medias[baixo] < .5:
        titulo, texto, alto = "O tamanho do jogo quase não muda a sua nota.", "Nota média por duração.", -1
    else:
        titulo = f"As suas maiores notas vão para jogos de {DURACOES[alto][2]}."
        texto = (f"Média {catalog.fmt_number(medias[alto])} em {len(grupos[alto])} jogos, contra {catalog.fmt_number(medias[baixo])} "
                 f"nos de {DURACOES[baixo][2]}.")
    return {"titulo": titulo, "texto": texto,
            "linhas": [{"nome": f"{DURACOES[n][1]} ({_jogos(len(g))})", "jogos": catalog.fmt_number(medias[n]),
                        "pct": round(medias[n] / 11 * 100, 1), "destaque": n == alto} for n, g in enumerate(grupos) if n in medias]}


def dia_da_semana(jogos) -> dict:
    quantos = Counter(d.weekday() for r in jogos if r["status"] == "played" and (d := _data(r["finished_on"])))
    total = sum(quantos.values())
    if total < 5:
        return {}
    tops = sorted(_maiores(quantos))
    pico = quantos[tops[0]]
    if len(tops) == 1:
        titulo = f"{_maiuscula(DIAS[tops[0]])} é o dia em que você mais zera: {_jogos(pico)}."
    elif len(tops) == 2:
        titulo = f"{_maiuscula(DIAS[tops[0]])} e {DIAS[tops[1]]} são os dias em que você mais zera."
    else:
        titulo, tops = "Você zera em qualquer dia da semana.", []
    fim = quantos[5] + quantos[6]
    return {"titulo": titulo, "texto": f"No fim de semana, foram {fim} de {total}." if fim else "Nenhum no fim de semana.", "comuns": [catalog.WEEKDAYS_SHORT[n] for n in tops],
            "barras": [{"value": catalog.WEEKDAYS_SHORT[n], "label": DIAS[n], "games": quantos[n], "pct": round(quantos[n] / pico * 100, 1)}
                       for n in range(7)]}


def abandono(jogos, cartao) -> dict:
    largados = [r for r in jogos if r["status"] == "dropped"]
    if not largados:
        return {}
    cedo = sum(1 for r in largados if 0 < (r["playtime_seconds"] or 0) < 3600)
    zerados = sum(1 for r in jogos if r["status"] == "played")
    if not cedo:
        quando = ""
    elif len(largados) == 1:
        quando = " antes de completar 1 hora"
    else:
        quando = f", {cedo} deles antes de completar 1 hora" if cedo > 1 else ", um deles antes de completar 1 hora"
    vezes = round(zerados / len(largados))
    ordem = sorted(largados, key=lambda r: (not (r["drop_reason"] or "").strip(), -(_data(r["finished_on"]) or date.min).toordinal()))
    return {"titulo": f"Você abandonou {_jogos(len(largados))}{quando}.",
            "texto": f"Para cada um que largou, zerou {vezes}." if vezes >= 2 else "",
            "linhas": [{"jogo": cartao(r), "tempo": catalog.fmt_duration(r["playtime_seconds"]),
                        "motivo": " ".join((r["drop_reason"] or "").split())} for r in ordem[:5]]}


def pos_zeramento(jogos, segundos, ano, cartao) -> dict:
    """As horas jogadas depois de zerar. `segundos`: {id do jogo: quanto, no período}."""
    ordem = sorted((r for r in jogos if segundos.get(r["id"], 0) >= 60), key=lambda r: (-segundos[r["id"]], catalog.key(r["name"])))
    if not ordem:
        return {}
    total, maior = sum(segundos[r["id"]] for r in ordem), segundos[ordem[0]["id"]]
    if len(ordem) == 1:
        titulo = f"Depois de zerar {ordem[0]['name']}, você jogou mais {_horas(total)}."
    else:
        titulo = f"Você passou {_horas(total)} em {_jogos(len(ordem))} que já tinha zerado."
    return {"titulo": titulo, "texto": f"O pós-zeramento conta nas suas horas{f' de {ano}' if ano else ''}, mas não no tempo que você levou para zerar.",
            "linhas": [{"jogo": cartao(r), "nome": r["name"], "tempo": catalog.fmt_duration(segundos[r["id"]]),
                        "total": ", ".join(x for x in (f"{catalog.fmt_duration(r['playtime_seconds'])} para zerar" if r["playtime_seconds"] else "", "100%" if r["hundred"] else "") if x),
                        "pct": round(segundos[r["id"]] / maior * 100, 1), "destaque": segundos[r["id"]] == maior} for r in ordem[:8]]}


# --------------------------------------------------------------------------
# As outras telas
# --------------------------------------------------------------------------
def meta_do_ano(feitos, meta, hoje) -> str:
    if not meta:      # em janeiro, a pergunta; depois, quem não quer meta fica em paz
        return f"Quantos jogos você quer zerar em {hoje.year}?" if hoje.month == 1 else ""
    if feitos > meta:
        return f"Meta batida: você queria zerar {meta} e já zerou {feitos}."
    if feitos == meta:
        return f"Meta batida: os {meta} jogos que você queria."
    falta = meta - feitos
    frase = f"{'Falta' if falta == 1 else 'Faltam'} {_jogos(falta)} para a sua meta de {meta}."
    passou = hoje.timetuple().tm_yday
    previsto = round(feitos / passou * 365)
    if passou >= 45 and previsto > feitos:       # no começo do ano, o ritmo ainda não diz nada
        frase += f" Nesse ritmo, você fecha o ano com {previsto}."
    return frase


def ultimo_zerado(jogos, hoje) -> str:
    datas = [d for r in jogos if r["status"] == "played" and (d := _data(r["finished_on"])) and d <= hoje]
    return f"o último foi {catalog.fmt_ago((hoje - max(datas)).days)}" if datas else ""


def biblioteca(jogos, situacao, numeros, hoje) -> str:
    """Uma frase para cada aba da Biblioteca. Os infinitos só contam na deles."""
    if situacao != catalog.ENDLESS:
        jogos = [r for r in jogos if r["status"] != catalog.ENDLESS]
    grupo = [r for r in jogos if r["status"] == situacao] if situacao else jogos
    if not grupo:
        return ""
    segundos = sum(r["playtime_seconds"] or 0 for r in grupo)
    if situacao == "played":
        ultimo = ultimo_zerado(jogos, hoje)
        return f"{len(grupo)} zerado{'s' if len(grupo) > 1 else ''}" + (f" em {_horas(segundos)}" if segundos else "") + (f"; {ultimo}" if ultimo else "") + "."
    if situacao == "playing":
        return f"{len(grupo)} em andamento" + (f", {_horas(segundos)} até agora." if segundos else ".")
    if situacao == "dropped":
        cedo = sum(1 for r in grupo if 0 < (r["playtime_seconds"] or 0) < 3600)
        return f"{len(grupo)} abandonado{'s' if len(grupo) > 1 else ''}" + (f", {cedo} antes de completar 1 hora." if cedo else ".")
    if situacao == "backlog":
        return _espera(numeros)
    if situacao == catalog.ENDLESS:
        fechados = sum(1 for r in grupo if r["finished_on"])
        return (f"{len(grupo)} infinito{'s' if len(grupo) > 1 else ''}" + (f", {fechados} finalizado{'s' if fechados > 1 else ''}" if fechados else "")
                + (f", {_horas(segundos)} até agora." if segundos else "."))
    if situacao == "wishlist":
        muito = sum(1 for r in grupo if r["interest"] == "high")
        return f"{_jogos(len(grupo))} na lista de desejos" + (f", {muito} que você quer muito." if muito else ".")
    zerados, fila = sum(1 for r in jogos if r["status"] == "played"), sum(1 for r in jogos if r["status"] == "backlog")
    if zerados and fila >= 2 * zerados:
        return f"{_jogos(len(jogos))}. Para cada um que você zerou, {round(fila / zerados)} esperam na fila."
    return f"{_jogos(len(jogos))}" + (f", {zerados} zerado{'s' if zerados > 1 else ''}." if zerados else ".")


def diario(entradas, resumo_meses, ano, hoje, resumir) -> dict:
    """O ano do Diário numa linha do tempo: uma marca por acontecimento, com o lugar de cada mês na lista."""
    meses = []
    ultimo = hoje.month if ano == str(hoje.year) else 12
    for mes in range(ultimo, 0, -1):
        chave = f"{ano}-{mes:02d}"
        daqui = [(n, e["kind"]) for n, e in enumerate(entradas) if e["date"][:7] == chave]
        meses.append({"nome": catalog.MONTHS_SHORT[mes - 1], "completo": _maiuscula(catalog.MONTHS[mes - 1]), "indice": daqui[0][0] if daqui else -1,
                      "marcas": [tipo for _n, tipo in reversed(daqui)]})
    quantos = Counter({chave: sum(m["counts"].values()) for chave, m in resumo_meses.items()})
    if not quantos:
        return {}
    tops = _maiores(quantos)
    if len(quantos) > 1 and len(tops) == 1 and quantos[tops[0]] > 1:
        titulo = f"{_maiuscula(catalog.MONTHS[int(tops[0][5:7]) - 1])} foi o mês mais movimentado de {ano}."
        resumo = resumir(resumo_meses[tops[0]]["counts"], 0)
        texto = f"{_maiuscula(resumo)}." if resumo else ""
    else:
        titulo, texto = f"O seu {ano}, mês a mês.", ""
    return {"titulo": titulo, "texto": texto, "meses": meses}


def favoritos(escolhidos, jogos) -> dict:
    """O que os favoritos têm em comum."""
    if len(escolhidos) < 2:
        return {}
    total = len(escolhidos)
    fatos, titulo = [], ""
    for campo, em in (("genre", "são de"), ("console", "você jogou no")):
        quantos = Counter(r[campo] for r in escolhidos if r[campo])
        tops = _maiores(quantos)
        if len(tops) == 1 and quantos[tops[0]] >= 2:
            frase = f"{'Todos' if quantos[tops[0]] == total else f'{quantos[tops[0]]} dos {total}'} {em} {tops[0]}"
            if not titulo:
                titulo = frase + "."
            else:
                fatos.append(frase + ".")
    notas_, todas = [r["score"] for r in escolhidos if r["score"]], [r["score"] for r in jogos if r["score"]]
    if len(notas_) >= 2:
        fatos.append(f"A nota média deles é {catalog.fmt_number(sum(notas_) / len(notas_))}, e a da biblioteca, "
                     f"{catalog.fmt_number(sum(todas) / len(todas))}.")
    segundos, tudo = sum(r["playtime_seconds"] or 0 for r in escolhidos), sum(r["playtime_seconds"] or 0 for r in jogos)
    if segundos >= 3600:
        fatos.append(f"Juntos, levaram {_horas(segundos)}: {round(segundos / tudo * 100)}% de todo o seu tempo de jogo.")
    return {"titulo": titulo or "Os seus favoritos são bem diferentes entre si.", "fatos": fatos}


def do_jogo(jogo, jogos, hoje, depois=None, ate_o_cem=0) -> str:
    """O lugar de um jogo na história da pessoa, em poucas frases.

    `depois`: {id: segundos de pós-zeramento}; `ate_o_cem`: os deste jogo até o dia em que fez 100%."""
    depois = depois or {}
    mais = depois.get(jogo["id"], 0)
    frases, situacao = [], jogo["status"]
    outros = [r for r in jogos if r["id"] != jogo["id"]]
    comeco, segundos = _data(jogo["started_on"]), jogo["playtime_seconds"] or 0
    if situacao == "played" and (dias := _espera_em_dias(jogo)):
        frases.append("Você começou e zerou no mesmo dia." if dias == 1 else f"Do começo ao fim, foram {dias} dias.")
    elif situacao == "playing" and comeco and comeco <= hoje:
        frases.append(f"Você começou {catalog.fmt_ago((hoje - comeco).days)}.")
    elif situacao == "dropped" and segundos:
        frases.append(f"Você largou depois de {catalog.fmt_duration(segundos)}.")
    elif situacao in ("backlog", "wishlist"):
        dia = _data(catalog.local_day(jogo["created_at"]))
        if dia and (hoje - dia).days >= 1:
            onde, dias = "na fila" if situacao == "backlog" else "na lista de desejos", (hoje - dia).days
            frases.append(f"Está {onde} {'desde ontem' if dias == 1 else catalog.fmt_ago(dias)}.")
        do_genero = [r["score"] for r in outros if r["status"] == "played" and r["score"] and jogo["genre"] and catalog.key(r["genre"]) == catalog.key(jogo["genre"])]
        if len(do_genero) >= 2:
            frases.append(f"Aos jogos de {jogo['genre']}, você costuma dar {catalog.fmt_number(sum(do_genero) / len(do_genero))}.")
    if mais >= 60:
        frases.append(f"Depois de zerar, foram mais {catalog.fmt_duration(mais)}.")
    if jogo["hundred"] and ate_o_cem >= 60 and segundos:
        frases.append(f"Até o 100%, {catalog.fmt_duration(segundos + ate_o_cem)} ao todo.")
    com_tempo = [s for r in outros if (s := (r["playtime_seconds"] or 0) + depois.get(r["id"], 0))]
    if segundos and situacao in ("played", "playing") and len(com_tempo) >= 5:
        lugar = 1 + sum(1 for s in com_tempo if s > segundos + mais)
        if lugar == 1:
            frases.append("É o jogo que mais tomou o seu tempo.")
        elif lugar <= 5:
            frases.append(f"É o {lugar}º jogo que mais tomou o seu tempo.")
    notas_ = [r["score"] for r in outros if r["score"]]
    if jogo["score"] and len(notas_) >= 5:
        media = sum(notas_) / len(notas_)
        diferenca = jogo["score"] - media
        if jogo["score"] > max(notas_):
            frases.append("É a maior nota que você já deu.")
        elif jogo["score"] < min(notas_):
            frases.append("É a menor nota que você já deu.")
        elif abs(diferenca) >= 1:
            frases.append(f"A nota ficou {catalog.fmt_number(abs(diferenca))} {'acima' if diferenca > 0 else 'abaixo'} da média dos outros ({catalog.fmt_number(media)}).")
    return " ".join(frases)


def retrospectiva(ano, resumo, meta, anterior) -> dict:
    feitos = len(resumo["finished"])
    tempo = f" e somou {_horas(resumo['seconds'])} de jogo" if resumo["seconds"] else ""
    titulo = f"Em {ano}, você zerou {_jogos(feitos)}{tempo}." if feitos else f"Em {ano}, você ainda não zerou nenhum jogo."
    partes = []
    if anterior and feitos:
        partes.append(f"{abs(feitos - anterior)} a {'mais' if feitos > anterior else 'menos'} que em {int(ano) - 1}." if feitos != anterior else f"O mesmo que em {int(ano) - 1}.")
    if meta:
        partes.append(f"Meta de {meta} batida." if feitos >= meta else f"A meta era {meta}.")
    return {"titulo": titulo, "texto": " ".join(partes)}


# --------------------------------------------------------------------------
# Estatísticas Perpétuas: os recordes, seja qual for o ano
# --------------------------------------------------------------------------
def perpetuas(jogos, rejogadas, jogatinas, desde, cartao) -> dict:
    """Recordes de todos os tempos. Cada um só aparece quando há o que comparar."""
    if not jogos:
        return {}
    zerados = [r for r in jogos if r["status"] == "played"]
    depois = Counter()
    for v in jogatinas:
        depois[v["game_id"]] += v["seconds"] if v["post"] else 0
    segundos = sum(r["playtime_seconds"] or 0 for r in jogos) + sum(v["playtime_seconds"] or 0 for v in rejogadas) + sum(depois.values())
    grupos = []

    def recorde(lista, nome, valor, *partes):
        """`partes`: (título, jogos). Quem empata aparece junto: ninguém é escolhido para representar os outros."""
        partes = [{"nome": titulo, "jogos": [cartao(r) for r in sorted(iguais, key=lambda r: (-(r["playtime_seconds"] or 0), catalog.key(r["name"])))]}
                  for titulo, iguais in partes]
        nomes = [c["name"] for parte in partes for c in parte["jogos"]]
        lista.append({"nome": nome, "valor": valor, "partes": partes,
                      "texto": catalog.join_words(nomes) if len(nomes) <= 3 else f"{len(nomes)} jogos"})

    def extremo(lista, nome, jogos_, medida, mostrar, escolher=max):
        medidos = [(m, r) for r in jogos_ if (m := medida(r))]
        if medidos:
            alvo = escolher(m for m, _r in medidos)
            recorde(lista, nome, mostrar(alvo), ("", [r for m, r in medidos if m == alvo]))

    def mais_zerados(nome, chave, mostrar):
        """O mês, o dia ou o ano com mais jogos zerados. Se dois empatam, cada um vem com os seus jogos, o mais novo primeiro."""
        juntos = {}
        for r in zerados:
            if k := chave(r):
                juntos.setdefault(k, []).append(r)
        pico = max(map(len, juntos.values()), default=0)
        if pico > 1:
            recorde(marcas, nome, _jogos(pico), *((mostrar(k), juntos[k]) for k in sorted(juntos, reverse=True) if len(juntos[k]) == pico))
        return juntos

    zerar, notas_, marcas = [], [], []
    tempo_ = lambda r: r["playtime_seconds"] or 0      # noqa: E731
    dias = lambda d: catalog.plural(d, "dia", "dias") if d > 1 else "no mesmo dia"      # noqa: E731
    nota = lambda n: f"{n} ({catalog.score_label(n)})"      # noqa: E731
    for lista, medida, mostrar, maior, menor in (
            (zerar, tempo_, catalog.fmt_duration, "Maior tempo de jogo para zerar", "Menor tempo de jogo para zerar"),
            (zerar, _espera_em_dias, dias, "Mais dias entre começar e zerar", "Menos dias entre começar e zerar"),
            (notas_, lambda r: r["score"] or 0, nota, "Maior nota", "Menor nota")):
        if len({medida(r) for r in zerados if medida(r)}) > 1:      # com um valor só, o maior e o menor seriam o mesmo
            extremo(lista, maior, zerados, medida, mostrar)
            extremo(lista, menor, zerados, medida, mostrar, min)
    mais_zerados("Mais jogos zerados em um mês", lambda r: (r["finished_on"] or "")[:7] if len(r["finished_on"] or "") >= 7 else "",
                 lambda k: f"{catalog.MONTHS[int(k[5:7]) - 1]} de {k[:4]}")
    por_dia = mais_zerados("Mais jogos zerados em um dia", lambda r: r["finished_on"] if _data(r["finished_on"]) else "", catalog.fmt_date)
    if len({(r["finished_on"] or "")[:4] for r in zerados if r["finished_on"]}) > 1:
        mais_zerados("Ano com mais jogos zerados", lambda r: (r["finished_on"] or "")[:4], str)
    if por_dia:
        primeiro = min(por_dia)
        recorde(marcas, "Primeiro dia com jogo zerado" if len(por_dia[primeiro]) > 1 else "Primeiro jogo zerado", catalog.fmt_date(primeiro), ("", por_dia[primeiro]))
    longas = [v for v in jogatinas if v["seconds"] >= 60]
    if longas:
        pico = max(v["seconds"] for v in longas)
        quem = {v["game_id"] for v in longas if v["seconds"] == pico}
        recorde(marcas, "Jogatina mais longa no cronômetro", catalog.fmt_duration(pico), ("", [r for r in jogos if r["id"] in quem]))
    extremo(marcas, "Mais tempo de pós-zeramento", jogos, lambda r: depois[r["id"]] if depois[r["id"]] >= 60 else 0, catalog.fmt_duration)
    extremo(marcas, "Mais tempo jogado antes de abandonar", [r for r in jogos if r["status"] == "dropped"], tempo_, catalog.fmt_duration)
    for nome, lista in (("Para zerar", zerar), ("Nas notas", notas_), ("Marcas", marcas)):
        if lista:
            grupos.append({"nome": nome, "recordes": lista})
    # a jornada pode ter sido marcada depois dos primeiros jogos: vale o dia mais antigo de todos
    desde = min((d for d in (desde, *(r[c] for r in jogos for c in ("started_on", "finished_on"))) if _data(d)), default="")
    inicio = f"Desde {catalog.fmt_date(desde)}, você" if desde else "Você"
    feito = f" zerou {_jogos(len(zerados))}" if zerados else " ainda não zerou nenhum jogo"
    cem = sum(1 for r in jogos if r["hundred"])
    return {"titulo": f"{inicio}{feito}{f' e passou {_horas(segundos)} jogando' if segundos >= 60 else ''}.",
            "texto": "Os recordes de todos os seus anos juntos. Não mudam na virada do ano" + (f". {_jogos(cem)} com 100%." if cem else "."),
            "grupos": grupos}
