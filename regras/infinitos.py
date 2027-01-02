"""Jogos infinitos (futebol, basquete...): não se zeram, então têm a sua própria conta, longe da dos outros.

Um deles pode ser finalizado (o FIFA do ano que passou): ganha a data do fim, sai do Início e fica no ano em que acabou.

Tudo aqui olha só para eles; o resto das regras recebe a biblioteca já sem eles (`Servico._everything`).
"""
from collections import defaultdict
from datetime import date

import catalog
import store

from regras import historia, linhas


def _ultima(jogo, jogatinas) -> str:
    """O último dia em que se jogou, pelo que o app sabe."""
    return max([v["day"] or "" for v in jogatinas] + [jogo["started_on"] or "", jogo["finished_on"] or ""])


def _faz(dia, hoje) -> int:
    quando = historia._data(dia)
    return (hoje - quando).days if quando else -1


def do_jogo(jogo, jogatinas, no_ano, hoje) -> str:
    """A história de um infinito: há quanto tempo, quanto neste ano (ou no do fim) e quando foi a última vez."""
    frases = []
    desde = min((d for d in [jogo["started_on"] or "", *(v["day"] or "" for v in jogatinas)] if historia._data(d)), default="")
    fim = jogo["finished_on"] or ""
    if fim:
        frases.append(f"Você jogou de {catalog.fmt_date(desde)} a {catalog.fmt_date(fim)}." if desde and desde < fim else f"Você finalizou em {catalog.fmt_date(fim)}.")
    elif desde and _faz(desde, hoje) > 0:
        frases.append(f"Você joga desde {catalog.fmt_date(desde)}.")
    total = (jogo["playtime_seconds"] or 0) + sum(v["seconds"] for v in jogatinas if v["post"])
    if no_ano >= 60 and total - no_ano >= 60:
        frases.append(f"Em {fim[:4] or hoje.year}, foram {catalog.fmt_duration(no_ano)}.")
    if not fim and jogatinas and (faz := _faz(max(v["day"] or "" for v in jogatinas), hoje)) >= 0:
        frases.append(f"A última jogatina foi {catalog.fmt_ago(faz)}.")
    return " ".join(frases)


def resumo(jogos, segundos, meses, jogatinas, ano, hoje, cartao) -> dict:
    """O que as Estatísticas contam deles num ano, ou em todos (sem `ano`).

    `segundos`: {id: quanto se jogou no período}; `meses`: as horas de cada um dos 12 meses; `jogatinas`: as do período.
    """
    if not jogos:
        return {}
    if ano:      # cada ano mostra os que se jogou ou finalizou nele; o de agora, também os que continuam
        jogos = [r for r in jogos if segundos.get(r["id"], 0) >= 60 or (r["finished_on"] or "")[:4] == ano or (ano == str(hoje.year) and not r["finished_on"])]
    em = f"Em {ano}, você" if ano else "Você"
    total = sum(segundos.values())
    agora = not ano or ano == str(hoje.year)
    if total >= 60:
        titulo = f"{em} passou {historia._horas(total)} nos jogos infinitos."
    else:
        titulo = f"{em} ainda não jogou nenhum dos seus infinitos." if agora else f"{em} não jogou nenhum dos seus infinitos."
    ordem = sorted(jogos, key=lambda r: (-segundos.get(r["id"], 0), -r["tudo"], catalog.key(r["name"])))
    maior = segundos.get(ordem[0]["id"], 0) if ordem else 0
    lista = []
    for r in ordem:
        s, tudo = segundos.get(r["id"], 0), r["tudo"]
        resto = [f"{catalog.fmt_duration(tudo)} ao todo" if tudo - s >= 60 else "", f"finalizado em {catalog.fmt_date(r['finished_on'])}" if r["finished_on"] else ""]
        lista.append({"jogo": cartao(r), "nome": r["name"], "tempo": catalog.fmt_duration(s) if s >= 60 else "0h",
                      "total": ", ".join(x for x in resto if x),
                      "pct": round(s / maior * 100, 1) if maior else 0, "destaque": bool(maior) and s == maior})
    if maior < 60:
        tempo = {"titulo": "Os seus jogos infinitos.", "texto": ""}
    elif len(ordem) == 1:
        tempo = {"titulo": f"{ordem[0]['name']} {'é' if agora else 'foi'} o seu jogo infinito.", "texto": ""}
    elif sum(linha["destaque"] for linha in lista) > 1:
        tempo = {"titulo": "O seu tempo se divide por igual entre os infinitos.", "texto": ""}
    else:
        tempo = {"titulo": f"{ordem[0]['name']} {'é o infinito que mais toma' if agora else 'foi o infinito que mais tomou'} o seu tempo.", "texto": f"{catalog.fmt_duration(maior)} de {catalog.fmt_duration(total)}."}
    fechados = [r["name"] for r in sorted(ordem, key=lambda r: (r["finished_on"] or "", r["id"])) if r["finished_on"] and (not ano or r["finished_on"][:4] == ano)]
    fim = "" if not fechados else f"Você finalizou {catalog.join_words(fechados) if len(fechados) <= 3 else f'{len(fechados)} deles'}. "
    return {"titulo": titulo, "texto": fim + "Eles ficam à parte: não entram nos zerados, na meta, nas médias nem nos recordes.",
            "tempo": tempo | {"linhas": lista}, "meses": _meses(meses) if ano else {}, "jogatinas": _jogatinas(jogos, jogatinas, hoje)}


def _meses(meses) -> dict:
    """Um mês só não tem com o que comparar."""
    if sum(1 for s in meses if s >= 60) < 2:
        return {}
    pico = max(meses)
    n = meses.index(pico)
    return {"titulo": f"{catalog.MONTHS[n].capitalize()} foi o mês em que você mais jogou os infinitos: {catalog.fmt_hours(pico)}.",
            "texto": "Horas por mês. Sem cronômetro, o tempo do jogo é dividido entre os dias dele.",
            "linhas": [{"nome": catalog.MONTHS_SHORT[m], "jogos": catalog.fmt_hours(s) if s >= 60 else "", "pct": round(s / pico * 100, 1),
                        "destaque": m == n} for m, s in enumerate(meses)]}


def _jogatinas(jogos, jogatinas, hoje) -> dict:
    vezes = [v for v in jogatinas if v["seconds"] >= 60]
    if not vezes:
        return {}
    nomes = {r["id"]: r["name"] for r in jogos}
    longa = max(vezes, key=lambda v: (v["seconds"], v["day"] or "", v["id"]))
    dias = len({v["day"] for v in vezes})
    ultima = max(vezes, key=lambda v: (v["day"] or "", v["id"]))
    return {"titulo": f"Foram {catalog.plural(len(vezes), 'jogatina', 'jogatinas')} em {catalog.plural(dias, 'dia', 'dias')}." if len(vezes) > 1 else "Foi uma jogatina até agora.",
            "texto": "Contam as do cronômetro e as que você anotou.",
            "fatos": [{"nome": "Em média", "valor": catalog.fmt_duration(round(sum(v["seconds"] for v in vezes) / len(vezes))), "extra": "por jogatina"},
                      {"nome": "A mais longa", "valor": catalog.fmt_duration(longa["seconds"]), "extra": f"{nomes[longa['game_id']]}, em {catalog.fmt_date(longa['day'])}"},
                      {"nome": "A última", "valor": catalog.fmt_ago(_faz(ultima["day"], hoje)) if _faz(ultima["day"], hoje) >= 0 else catalog.fmt_date(ultima["day"]), "extra": nomes[ultima["game_id"]]}]}


class Infinitos:
    @staticmethod
    def _infinitos(db) -> list:
        # o pós-zeramento de quando ele estava em Zerado também é tempo dele
        depois = store.post_totals(db)
        return [dict(r) | {"tudo": (r["playtime_seconds"] or 0) + depois.get(r["id"], 0)}
                for r in db.execute("SELECT * FROM games WHERE status = ?", (catalog.ENDLESS,))]

    def infinitos(self, db, ano, hoje) -> dict:
        jogos = self._infinitos(db)
        if not jogos:
            return {}
        rejogadas, jogatinas = store.list_replays(db), self._jogatinas(db, jogos)
        if not ano:
            return resumo(jogos, {r["id"]: r["tudo"] for r in jogos}, [], jogatinas, "", hoje, self.card)
        segundos, meses = defaultdict(float), [0.0] * 12
        for dia, quem in linhas.jogos_por_dia(jogos, rejogadas, jogatinas, hoje, linhas.viradas(db)).items():
            if dia.year == int(ano):
                meses[dia.month - 1] += sum(quem.values())
                for jogo, s in quem.items():
                    segundos[jogo] += s
        return resumo(jogos, {k: round(s) for k, s in segundos.items() if s >= 1}, [round(s) for s in meses],
                      [v for v in jogatinas if (v["day"] or "")[:4] == str(ano)], str(ano), hoje, self.card)

    def infinitos_do_inicio(self, db, hoje, fila) -> list:
        """Os que estão em aberto, do jogado há menos tempo ao mais antigo, com as horas deste ano. Só saem quando a pessoa finaliza."""
        jogos = self._infinitos(db)
        if not jogos:
            return []
        vezes = defaultdict(list)
        for v in self._jogatinas(db, jogos):
            vezes[v["game_id"]].append(v)
        horas = self.horas_do_ano(db, hoje.year, jogos)
        achados = []
        for r in jogos:
            if r["finished_on"]:
                continue
            jogou = _ultima(r, vezes[r["id"]])
            faz = _faz(jogou, hoje)
            achados.append(((jogou, r["updated_at"] or "", r["id"]), self.card(r, fila) | {
                "esteAno": catalog.fmt_duration(horas.get(r["id"], 0)) if horas.get(r["id"], 0) >= 60 else "0h",
                "quando": f"jogou {catalog.fmt_ago(faz)}" if faz >= 0 and vezes[r["id"]] else ""}))
        return [carta for _ordem, carta in sorted(achados, key=lambda a: a[0], reverse=True)]

    def historia_do_infinito(self, jogo) -> str:
        hoje = date.today()
        with self.db() as db:
            vezes = store.list_sessions(db, jogo["id"])
            horas = self.horas_do_ano(db, (jogo["finished_on"] or str(hoje.year))[:4], [jogo])
        return do_jogo(jogo, vezes, horas.get(jogo["id"], 0), hoje)

    def finalizar(self, game_id, fields) -> tuple:
        """Fecha um infinito na data dada, com tempo, nota e opinião. Devolve (resultado, ficha para desfazer)."""
        with self.db() as db:
            if self._row(db, game_id)["status"] != catalog.ENDLESS:
                raise ValueError("Só dá para finalizar os jogos infinitos.")
        if not str(fields.get("finished_on") or "").strip():
            raise ValueError("Informe quando você parou de jogar.")
        return self.quick_status(game_id, catalog.ENDLESS, fields)
