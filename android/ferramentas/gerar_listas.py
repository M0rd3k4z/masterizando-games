#!/usr/bin/env python3
"""Escreve Listas.kt a partir de catalog.py e regras/comum.py: o Android e o computador usam sempre as mesmas listas.

Uso: python android/ferramentas/gerar_listas.py [--conferir]
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / "vendor")]
import catalog as c  # noqa: E402
import store  # noqa: E402
from regras import comum  # noqa: E402

DESTINO = RAIZ / "android/nucleo/src/main/kotlin/mg/nucleo/Listas.kt"


def t(x):
    if x is None:
        return "null"
    if isinstance(x, bool):
        return str(x).lower()
    if isinstance(x, int):
        return str(x)
    return '"' + str(x).replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$").replace("\n", "\\n") + '"'


def lista(xs):
    return "listOf(" + ", ".join(t(x) for x in xs) + ")"


def mapa(nome, tipo, d, valor):
    return f"val {nome}: {tipo} = linkedMapOf(\n" + "".join(f"    {t(k)} to {valor(v)},\n" for k, v in d.items()) + ")\n"


def par(v):
    return f"({t(v[0])} to {t(v[1])})"


def gerar():
    p = ["// Gerado por android/ferramentas/gerar_listas.py a partir do código do computador. Não edite à mão.\npackage mg.nucleo\n"]
    p.append(f"const val VERSAO = {t(comum.VERSION)}\nconst val VERSAO_DOS_DADOS = {store.SCHEMA_VERSION}\nconst val MAXIMO_NA_FILA = {store.QUEUE_MAX}\n"
             f"const val DIAS_NA_LIXEIRA = {store.TRASH_DAYS}\nconst val TITULO_DO_CEM = {t(store.HUNDRED_TITLE)}\n")
    p.append(mapa("SITUACOES", "Map<String, String>", c.STATUSES, t))
    p.append(mapa("DICAS_DAS_SITUACOES", "Map<String, String>", c.STATUS_HINTS, t))
    p.append(mapa("AVANCO_DA_SITUACAO", "Map<String, Int>", c.STATUS_RANK, t))
    p.append(mapa("CAMPOS_POR_SITUACAO", "Map<String, List<String>>", c.FIELD_STATUSES, lista))
    p.append(f"val SITUACOES_DA_FILA = {lista(c.QUEUE_STATUSES)}\nconst val INFINITO = {t(c.ENDLESS)}\n")
    p.append(mapa("VONTADES", "Map<String, String>", c.INTERESTS, t))
    p.append(mapa("DATA_AUTOMATICA", "Map<String, String>", c.STATUS_AUTO_DATE, t))
    p.append(mapa("NOTAS", "Map<Int, Pair<String, String>>", c.SCORES, par))
    p.append(mapa("DIFICULDADES", "Map<String, Pair<String, String>>", c.DIFFICULTIES, par))
    p.append(mapa("PESO_DA_DIFICULDADE", "Map<String, Int>", c.DIFFICULTY_RANK, t))
    p.append(mapa("CORES_DOS_CONSOLES", "Map<String, String>", c.CONSOLE_COLORS, t))
    p.append(f"val CORES_DE_RESERVA = {lista(c.FALLBACK_COLORS)}\n")
    p.append(mapa("GENEROS", "Map<String, List<String>>", c.GENRES, lista))
    p.append(mapa("GENEROS_RENOMEADOS", "Map<String, String>", c.GENRE_RENAMES, t))
    p.append(mapa("SUBGENEROS_RENOMEADOS", "Map<String, String>", c.SUBGENRE_RENAMES, t))
    p.append(mapa("PARES_ANTIGOS", "Map<String, Map<String, Pair<String, String?>>>", c.LEGACY_PAIRS,
                  lambda d: "linkedMapOf(" + ", ".join(f"{t(k)} to {par(v)}" for k, v in d.items()) + ")"))
    p.append(mapa("APELIDOS_DE_GENERO", "Map<String, Pair<String, String?>>", c.GENRE_ALIASES, par))
    p.append(mapa("APELIDOS_DE_SUBGENERO", "Map<String, String>", c.SUBGENRE_ALIASES, t))
    p.append(f"val MESES = {lista(c.MONTHS)}\nval MESES_CURTOS = {lista(c.MONTHS_SHORT)}\nval DIAS_CURTOS = {lista(c.WEEKDAYS_SHORT)}\n")
    p.append(mapa("LIMITES_DE_TEXTO", "Map<String, Int>", comum.TEXT_LIMITS, t))
    p.append(mapa("NOMES_DAS_DATAS", "Map<String, String>", comum.DATE_LABELS, t))
    p.append(mapa("OPCOES", "Map<String, List<String>>", comum.UI_OPTIONS, lista))
    p.append(mapa("CHAVES_DAS_OPCOES", "Map<String, String>", comum.UI_KEYS, t))
    p.append(mapa("SECOES_DO_INICIO", "Map<String, String>", comum.HOME_SECTIONS, t))
    p.append(f"val INICIO_CURTO = {lista(comum.HOME_START)}\n")
    p.append(mapa("COLUNAS_DOS_JOGOS", "Map<String, String>", store.GAME_COLUMNS, t))
    p.append(f"val CAMPOS_EDITAVEIS = {lista(store.EDITABLE_FIELDS)}\nval CAMPOS_DA_REJOGADA = {lista(store.REPLAY_FIELDS)}\n")
    p.append(mapa("COPIAS_DE_GARANTIA", "Map<String, Int>", store.SAFETY_COPIES, t))
    comandos = lambda s: [" ".join(x.split()) for x in "\n".join(l for l in s.splitlines() if not l.strip().startswith("--")).split(";") if x.strip()]  # noqa: E731
    p.append("val TABELAS = listOf(\n" + "".join(f"    {t(x)},\n" for x in comandos(store.SCHEMA)) + ")\n")
    p.append("val INDICES = listOf(\n" + "".join(f"    {t(x)},\n" for x in comandos(store.INDEXES)) + ")\n")
    return "\n".join(p)


if __name__ == "__main__":
    novo = gerar()
    if "--conferir" in sys.argv:
        if DESTINO.read_text("utf-8") != novo:
            sys.exit("Listas.kt está diferente do código do computador. Rode: python android/ferramentas/gerar_listas.py")
        print("Listas.kt em dia")
    else:
        DESTINO.write_text(novo, "utf-8")
        print(len(novo.splitlines()), "linhas")
