"""Vocabulário do Masterizando Games, tirado da planilha "Jogos Zerados".

Notas, dificuldades, cores, consoles e a árvore Gênero → Tipo ficam aqui,
junto com as funções que formatam e interpretam tempos e datas.
"""
import hashlib
import re
import unicodedata
from datetime import date
from functools import lru_cache

STATUSES = {
    "played": "Zerado",
    "playing": "Jogando",
    "dropped": "Abandonado",
    "backlog": "Na fila",
    "wishlist": "Lista de desejos",
    "endless": "Infinito",
}
# Jogo sem fim (futebol, basquete...): tem tempo e jogatinas, mas não se zera. Fica à parte: nenhuma conta dos outros
# jogos o inclui, e ele tem os seus próprios números. Com data de término, está finalizado: a pessoa parou de jogar, e ele
# fica guardado naquele ano, como um FIFA que dá lugar ao seguinte.
ENDLESS = "endless"
# Uma frase curta para cada status (aparece ao escolher o status).
STATUS_HINTS = {
    "played": "Você terminou o jogo.",
    "playing": "Você está jogando agora.",
    "dropped": "Você largou o jogo no meio.",
    "backlog": "Você tem ou vai jogar, mas ainda não começou.",
    "wishlist": "Você quer, mas ainda não tem.",
    "endless": "Não tem fim, como futebol e basquete. Fica à parte, fora das contas dos zerados.",
}
# Ordem de "avanço" usada na importação: nunca volta um jogo para trás.
STATUS_RANK = {"wishlist": 0, "backlog": 0, "playing": 1, "played": 2, "dropped": 2, "endless": 3}

# Campos da jogatina que fazem sentido em cada status. Os outros ficam escondidos no
# formulário (na página do jogo, um campo que já tem valor continua aparecendo).
FIELD_STATUSES = {
    "started_on": ("playing", "played", "dropped", "endless"),
    "finished_on": ("played", "dropped", "endless"),
    "playtime": ("playing", "played", "dropped", "endless"),
    "difficulty": ("playing", "played", "dropped"),
    "completion": ("played",),
    "drop_reason": ("dropped",),
    "score": ("played", "dropped", "endless"),
    "hundred": ("played",),
    "review": ("playing", "played", "dropped", "endless"),
    "estimate": ("backlog", "wishlist", "playing"),
    "interest": ("backlog", "wishlist"),
}
# Situações de quem ainda não começou o jogo (a "fila").
QUEUE_STATUSES = ("backlog", "wishlist")
# Vontade de jogar um jogo da fila. "" é o normal.
INTERESTS = {"high": "Quero muito", "": "Quero jogar", "someday": "Talvez um dia"}
INTEREST_RANK = {"high": 0, "": 1, None: 1, "someday": 2}

# Ao mudar de status, a data que fica vazia é preenchida com a data de hoje.
STATUS_AUTO_DATE = {"playing": "started_on", "played": "finished_on", "dropped": "finished_on"}

# Escala de notas (1 a 11). Os nomes vêm da planilha; as cores são do aplicativo: do vermelho ao verde, para a
# ordem se ver de longe, e o azul só para o 11.
SCORES = {
    11: ("Jogo da vida", "#00B0F0"),
    10: ("Incrível", "#14804A"),
    9: ("Ótimo", "#4DB04F"),
    8: ("Muito bom", "#8CC63F"),
    7: ("Bom", "#C3D233"),
    6: ("Decente", "#EFD02B"),
    5: ("Tanto faz", "#F5AE1F"),
    4: ("Medíocre", "#F08A24"),
    3: ("Ruim", "#E8622C"),
    2: ("Terrível", "#CC3322"),
    1: ("Tragédia", "#A61B1B"),
}

# Dificuldade, do mais difícil ao mais fácil (mesma ordem da lista suspensa da planilha).
DIFFICULTIES = {
    "AAA": ("Imperdoável", "#7B0000"),
    "AA": ("Difícil", "#C00000"),
    "A": ("Complicado", "#FF0000"),
    "B": ("Médio", "#FFFF00"),
    "C": ("Fácil", "#92D050"),
}
DIFFICULTY_RANK = {"AAA": 5, "AA": 4, "A": 3, "B": 2, "C": 1}

# Cores de cada console, iguais às da coluna Console da planilha.
CONSOLE_COLORS = {
    "NES / FC": "#C0392B", "SNES / SFC": "#7D3C98", "N64": "#27AE60", "GameCube": "#5D6D7E",
    "Wii": "#AEB6BF", "Wii U": "#2980B9", "GB / GBC": "#58D68D", "GBA": "#8E44AD",
    "NDS": "#ABB2B9", "Virtual Boy": "#922B21", "Browser/Flash": "#E67E22", "WonderSwan": "#34495E",
    "Atari 2600": "#A04000", "Lynx": "#D35400", "MSX": "#2C3E50", "PC-FX": "#7B241C",
    "CD-i": "#616A6B", "Arcade": "#F1C40F", "Amstrad CPC": "#1ABC9C", "Xbox 360": "#107C10",
    "3DS": "#C0392B", "Switch 1/2": "#E60012", "Master System": "#2471A3", "Mega Drive": "#2E4053",
    "Sega CD": "#85929E", "32x": "#B03A2E", "Saturn": "#17202A", "Game Gear": "#48C9B0",
    "Dreamcast": "#5499C7", "PC": "#4F81BD", "PS1": "#808B96", "PS2": "#1B2631",
    "PS3": "#2C3E50", "PS4": "#21618C", "PS5": "#1A5276", "PSP": "#5D6D7E",
    "PC Engine": "#CB4335", "PCE CD": "#922B21", "Neo Geo": "#F4D03F", "NGPocket": "#5DADE2",
    "Mobile/Java": "#52BE80", "Sharp X68k": "#7D6608", "3DO": "#424949", "PC-98": "#6C3483",
}
FALLBACK_COLORS = ["#5D6D7E", "#2471A3", "#7D3C98", "#1ABC9C", "#A04000", "#2E4053", "#8E44AD", "#C0392B"]

DEFAULT_CONSOLES = list(CONSOLE_COLORS)

# Gêneros e subgêneros padrão: 1 gênero e 1 subgênero por jogo, nomes em português
# (com os termos que todo mundo usa em inglês, como FPS e Metroidvania).
GENRES = {
    "Ação": ["Ação e aventura", "Hack and slash", "Briga de rua", "Furtivo", "Mundo aberto", "Musou"],
    "Tiro": ["FPS", "TPS", "Run and gun", "Shoot 'em up", "Bullet hell", "Pistola de luz",
             "Battle royale", "Tático"],
    "Plataforma": ["2D", "3D", "2.5D", "Metroidvania", "Precisão", "Quebra-cabeça de plataforma",
                   "Cinematográfico", "Coleta de itens"],
    "Luta": ["2D", "3D", "Arena (estilo Smash)", "Luta livre"],
    "Aventura": ["Apontar e clicar", "Narrativa (escolhas)", "Exploração", "Investigação", "Filme interativo"],
    "RPG": ["JRPG", "RPG de ação", "RPG ocidental", "RPG tático", "Soulslike", "Roguelike", "MMORPG",
            "Exploração de masmorras"],
    "Estratégia": ["Tempo real", "Por turnos", "Tática", "4X", "Defesa de torres", "MOBA"],
    "Simulação": ["Vida", "Construção", "Gerenciamento", "Fazenda", "Veículos", "Profissão"],
    "Esporte": ["Futebol", "Basquete", "Futebol americano", "Tênis", "Golfe", "Radicais", "Olimpíadas",
                "Combate (boxe/MMA)"],
    "Corrida": ["Arcade", "Simulador", "Kart", "Combate veicular", "Fora de estrada"],
    "Quebra-cabeça": ["Lógica", "Física", "Blocos", "Combinação", "Sala de fuga", "Palavras"],
    "Ritmo": ["Instrumento", "Dança", "Batida", "Karaokê"],
    "Terror": ["Terror de sobrevivência", "Psicológico", "Ação", "Narrativo"],
    "Romance visual": ["Romance", "Mistério", "Cotidiano", "Drama"],
    "Cartas e tabuleiro": ["Construção de baralho", "Jogo de cartas", "Tabuleiro", "Cassino e sorte"],
    "Sandbox e sobrevivência": ["Sandbox", "Sobrevivência", "Criação de itens"],
    "Festa e casual": ["Minijogos", "Festa", "Quiz", "Incremental", "Educativo"],
    "Outro": ["Experimental", "Compilação", "Aplicativo"],
}

# Nomes que a lista padrão tinha em inglês até a versão 6.0 -> nome em português.
# A atualização do banco troca nos jogos e nas listas salvas; planilhas e cópias antigas
# continuam sendo entendidas (os nomes antigos viram apelidos, mais abaixo).
GENRE_RENAMES = {"Puzzle": "Quebra-cabeça", "Party e casual": "Festa e casual", "Visual novel": "Romance visual"}
SUBGENRE_RENAMES = {
    "Beat 'em up": "Briga de rua", "Puzzle-plataforma": "Quebra-cabeça de plataforma",
    "Collectathon": "Coleta de itens", "Point-and-click": "Apontar e clicar",
    "Dungeon crawler": "Exploração de masmorras", "Tower defense": "Defesa de torres",
    "Off-road": "Fora de estrada", "Escape room": "Sala de fuga",
    "Survival horror": "Terror de sobrevivência", "Deckbuilder": "Construção de baralho",
    "Card game": "Jogo de cartas", "Crafting": "Criação de itens", "Minigames": "Minijogos",
    "Party": "Festa", "Idle": "Incremental",
}

# Lista antiga (planilha "Jogos Zerados" e versões anteriores do app) -> lista padrão.
# Em cada gênero antigo: tipo antigo -> (gênero, subgênero), com None = sem subgênero.
# A chave "*" vale para os demais tipos: (gênero novo, subgênero usado quando o tipo não
# tem equivalente; None mantém o tipo original como subgênero personalizado).
LEGACY_PAIRS = {
    "Ação": {"Exploração 3D": ("Ação", "Ação e aventura"), "FPS": ("Tiro", "FPS"),
             "Rail Shooter": ("Tiro", "Pistola de luz"), "Survival Horror": ("Terror", "Terror de sobrevivência"),
             "Top-View": ("Ação", None), "Aventura": ("Ação", "Ação e aventura"),
             "Tiro em 3º pessoa": ("Tiro", "TPS")},
    "Shooter": {"Atirador": ("Tiro", None), "Direção 3D": ("Tiro", "Shoot 'em up"),
                "Direção Horizontal": ("Tiro", "Shoot 'em up"), "Direção Isométrica": ("Tiro", "Shoot 'em up"),
                "Direção Vertical": ("Tiro", "Shoot 'em up"), "Point-of-View": ("Tiro", "Pistola de luz"),
                "*": ("Tiro", None)},
    "RPG": {"Estilo Ocidental": ("RPG", "RPG ocidental"), "RPG Estratégico": ("RPG", "RPG tático"),
            "RPG Plataforma": ("RPG", "RPG de ação"), "RPG de Turno": ("RPG", "JRPG"),
            "Sobrevivência": ("Sandbox e sobrevivência", "Sobrevivência"), "Sui Generis": ("RPG", None)},
    "Plataforma": {"Elementos de RPG": ("Plataforma", None), "Ambiente 3D": ("Plataforma", "3D"),
                   "Cinemático": ("Plataforma", "Cinematográfico"), "Estilo Kaizo": ("Plataforma", "Precisão"),
                   "Explorativo": ("Plataforma", "Metroidvania"),
                   "Quebra-Cabeça": ("Plataforma", "Quebra-cabeça de plataforma"), "Run & Gun": ("Tiro", "Run and gun"),
                   "Visão de Cima": ("Plataforma", None)},
    "Luta": {"1ª Pessoa": ("Luta", None), "Esportivo": ("Esporte", "Combate (boxe/MMA)"),
             "Luta em Turno": ("Luta", None), "Luta em Área": ("Luta", "Arena (estilo Smash)")},
    "Briga de Rua": {"Musou": ("Ação", "Musou"), "*": ("Ação", "Briga de rua")},
    "Puzzle": {"Combativo": ("Quebra-cabeça", "Blocos"), "Combinativo": ("Quebra-cabeça", "Combinação"),
               "Conhecimentos": ("Festa e casual", "Quiz"), "Labirinto": ("Quebra-cabeça", "Lógica"),
               "Lógico": ("Quebra-cabeça", "Lógica"), "Variado": ("Quebra-cabeça", None)},
    "Esporte": {"Football": ("Esporte", "Futebol americano"), "Minigolfe": ("Esporte", "Golfe"),
                "Ski/Skate": ("Esporte", "Radicais"), "Original": ("Esporte", None)},
    "Corrida": {"Contra o Tempo": ("Corrida", "Arcade"), "Corrida Clássica": ("Corrida", "Arcade"),
                "Estilo Kart": ("Corrida", "Kart"), "Snowboard": ("Esporte", "Radicais"),
                "Visão Isométrica": ("Corrida", "Arcade"), "Visão Superior": ("Corrida", "Arcade")},
    "Estratégia": {"Turno/Isométrico": ("Estratégia", "Tática"), "Turno/Unidades": ("Estratégia", "Por turnos"),
                   "Gerenciamento": ("Simulação", "Gerenciamento")},
    "Simulação": {"Aérea": ("Simulação", "Veículos"), "Fazendinha": ("Simulação", "Fazenda"),
                  "Vida Real": ("Simulação", "Vida")},
    "Adventure": {"Sandbox": ("Sandbox e sobrevivência", "Sandbox"), "Narrativo": ("Aventura", "Narrativa (escolhas)"),
                  "*": ("Aventura", None)},
    "Card Game": {"Com História": ("Cartas e tabuleiro", "Construção de baralho"), "*": ("Cartas e tabuleiro", "Jogo de cartas")},
    "Ritmo": {"QTE": ("Ritmo", "Batida"), "Musical": ("Ritmo", "Instrumento")},
    "Visual Novel": {"Filme": ("Aventura", "Filme interativo"), "Ação em Cenas": ("Aventura", "Filme interativo"),
                     "Textual": ("Romance visual", None), "*": ("Romance visual", None)},
    "Escolhas": {"Terror": ("Terror", "Narrativo"), "Mistério": ("Aventura", "Investigação"),
                 "Point & Click": ("Aventura", "Narrativa (escolhas)"), "*": ("Aventura", "Narrativa (escolhas)")},
    "Mesa": {"Carteado": ("Cartas e tabuleiro", "Cassino e sorte"), "Cassino": ("Cartas e tabuleiro", "Cassino e sorte"),
             "Mahjong": ("Cartas e tabuleiro", "Tabuleiro"), "Sinuca": ("Esporte", "Sinuca"),
             "Block Breaker": ("Festa e casual", "Block breaker"), "Pinball": ("Festa e casual", "Pinball"),
             "*": ("Cartas e tabuleiro", None)},
    "Acessório": {"*": ("Tiro", "Pistola de luz")},
    "Outro": {"Arte": ("Outro", "Experimental"), "Educativo": ("Festa e casual", "Educativo"),
              "Game Show": ("Festa e casual", "Quiz"), "Inespecífico": ("Outro", None),
              "Minigame": ("Festa e casual", "Minijogos"), "Multigênero": ("Outro", None),
              "Musical": ("Ritmo", None), "Escolhas": ("Aventura", "Narrativa (escolhas)"),
              "Surrealista": ("Outro", "Experimental"), "Direção": ("Simulação", "Veículos"),
              "Gerenciamento de recursos": ("Simulação", "Gerenciamento")},
}

# Outros nomes comuns (inglês, IGDB/Backloggd, abreviações) para gêneros e subgêneros.
GENRE_ALIASES = {
    "action": ("Ação", None), "acao e aventura": ("Ação", "Ação e aventura"),
    "action-adventure": ("Ação", "Ação e aventura"), "beat em up": ("Ação", "Briga de rua"),
    "hack and slash/beat 'em up": ("Ação", None), "shooter": ("Tiro", None), "fps": ("Tiro", "FPS"),
    "platform": ("Plataforma", None), "plataformas": ("Plataforma", None), "platformer": ("Plataforma", None),
    "metroidvania": ("Plataforma", "Metroidvania"), "fighting": ("Luta", None), "adventure": ("Aventura", None),
    "point-and-click": ("Aventura", "Apontar e clicar"), "role-playing (rpg)": ("RPG", None),
    "role-playing": ("RPG", None), "jrpg": ("RPG", "JRPG"), "soulslike": ("RPG", "Soulslike"),
    "roguelike": ("RPG", "Roguelike"), "strategy": ("Estratégia", None),
    "real time strategy (rts)": ("Estratégia", "Tempo real"), "turn-based strategy (tbs)": ("Estratégia", "Por turnos"),
    "tactical": ("Estratégia", "Tática"), "moba": ("Estratégia", "MOBA"), "simulator": ("Simulação", None),
    "simulation": ("Simulação", None), "simulador": ("Simulação", None), "sport": ("Esporte", None),
    "sports": ("Esporte", None), "esportes": ("Esporte", None), "racing": ("Corrida", None),
    "puzzle": ("Quebra-cabeça", None), "music": ("Ritmo", None),
    "musica": ("Ritmo", None), "rhythm": ("Ritmo", None), "ritmo e musica": ("Ritmo", None),
    "horror": ("Terror", None), "survival horror": ("Terror", "Terror de sobrevivência"),
    "card & board game": ("Cartas e tabuleiro", None), "cartas": ("Cartas e tabuleiro", None),
    "tabuleiro": ("Cartas e tabuleiro", "Tabuleiro"), "sandbox": ("Sandbox e sobrevivência", "Sandbox"),
    "survival": ("Sandbox e sobrevivência", "Sobrevivência"), "sobrevivencia": ("Sandbox e sobrevivência", "Sobrevivência"),
    "party": ("Festa e casual", "Festa"), "casual": ("Festa e casual", None),
    "quiz/trivia": ("Festa e casual", "Quiz"), "pinball": ("Festa e casual", None),
    "outros": ("Outro", None), "other": ("Outro", None),
    "party e casual": ("Festa e casual", None), "visual novel": ("Romance visual", None),
    "novela visual": ("Romance visual", None), "festa": ("Festa e casual", "Festa"),
}
SUBGENRE_ALIASES = {
    "hack n slash": "Hack and slash", "hack & slash": "Hack and slash", "beat em up": "Briga de rua",
    "brawler": "Briga de rua", "stealth": "Furtivo", "open world": "Mundo aberto",
    "tiro em primeira pessoa": "FPS", "first person shooter": "FPS", "tiro em terceira pessoa": "TPS",
    "tiro em 3a pessoa": "TPS", "tiro em 3o pessoa": "TPS", "tiro em 3 pessoa": "TPS", "third person shooter": "TPS",
    "run n gun": "Run and gun", "shmup": "Shoot 'em up", "navinha": "Shoot 'em up", "nave": "Shoot 'em up",
    "rail shooter": "Pistola de luz", "light gun": "Pistola de luz", "pistolinha": "Pistola de luz",
    "point and click": "Apontar e clicar", "point & click": "Apontar e clicar",
    "narrativa": "Narrativa (escolhas)",
    "narrativo": "Narrativa (escolhas)", "escolhas": "Narrativa (escolhas)", "walking simulator": "Exploração",
    "fmv": "Filme interativo", "filme": "Filme interativo", "action rpg": "RPG de ação", "arpg": "RPG de ação",
    "crpg": "RPG ocidental", "srpg": "RPG tático", "rpg estrategico": "RPG tático", "souls like": "Soulslike",
    "roguelite": "Roguelike", "rogue lite": "Roguelike", "rts": "Tempo real", "tbs": "Por turnos",
    "turnos": "Por turnos", "city builder": "Construção", "tycoon": "Gerenciamento", "kart racing": "Kart",
    "rally": "Fora de estrada", "off road": "Fora de estrada", "match 3": "Combinação", "tetris": "Blocos",
    "rhythm": "Batida", "guitarra": "Instrumento", "musical": "Instrumento", "dating sim": "Romance",
    "tcg": "Jogo de cartas", "ccg": "Jogo de cartas", "card game": "Jogo de cartas",
    "deck builder": "Construção de baralho", "deckbuilding": "Construção de baralho",
    "board game": "Tabuleiro", "cassino": "Cassino e sorte", "survival": "Sobrevivência",
    "minigame": "Minijogos", "minigames": "Minijogos", "trivia": "Quiz", "clicker": "Incremental",
    "idle": "Incremental", "luta 2d": "2D", "luta 3d": "3D", "2d classico": "2D", "boxe": "Combate (boxe/MMA)",
    "mma": "Combate (boxe/MMA)", "wrestling": "Luta livre", "skate": "Radicais", "surreal": "Experimental",
    "collectathon": "Coleta de itens", "dungeon crawler": "Exploração de masmorras",
    "tower defense": "Defesa de torres", "escape room": "Sala de fuga",
    "survival horror": "Terror de sobrevivência", "crafting": "Criação de itens", "party": "Festa",
    "puzzle plataforma": "Quebra-cabeça de plataforma", "puzzle platformer": "Quebra-cabeça de plataforma",
}


# --------------------------------------------------------------------------
# Comparação de textos
# --------------------------------------------------------------------------
def _cached_text(fn):
    """Guarda o resultado por texto: os mesmos nomes e categorias são comparados milhares de vezes
    a cada busca e a cada filtro (numa biblioteca grande, a busca fica várias vezes mais rápida)."""
    cached = lru_cache(maxsize=32768)(fn)

    def wrapper(text):
        return cached(text if isinstance(text, str) else str(text or ""))

    wrapper.__name__ = fn.__name__
    wrapper.__doc__ = fn.__doc__
    return wrapper


def strip_accents(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if not unicodedata.combining(c))


def _words(text) -> list:
    """Palavras em minúsculas, só com letras e números de qualquer alfabeto.

    O acento sai das letras latinas (é = e). Nas outras escritas ele faz parte da letra (й não é и).
    """
    out, latin = [], False
    for char in unicodedata.normalize("NFKD", text):
        if unicodedata.combining(char):
            if latin:
                continue
        else:
            latin = char < "\u0250"
        out.append(char)
    text = unicodedata.normalize("NFC", "".join(out)).casefold()
    return "".join(c if c.isalnum() or unicodedata.category(c)[0] == "M" else " " for c in text).split()


@_cached_text
def key(text) -> str:
    """Chave para comparar categorias: sem acento, sem maiúsculas, espaços normalizados."""
    return " ".join(strip_accents(str(text or "")).casefold().split())


@_cached_text
def name_key(text) -> str:
    """Chave para comparar nomes de jogos: ignora acento, pontuação e espaços.

    Também trata "ll"/"lll" (L minúsculo) digitados no lugar de II/III.
    """
    text = re.sub(r"\b[lL]{2,3}\b", lambda m: "I" * len(m.group()), str(text or ""))
    letters = "".join(_words(text))
    return letters or " ".join(text.casefold().split())      # nome só com símbolos ("!!!"): compara como está


def canonical(value, options):
    """Devolve a grafia oficial de `value` se ele existir em `options` (sem diferenciar
    maiúsculas e acentos). Caso contrário, devolve o próprio valor limpo."""
    value = " ".join(str(value or "").split())
    if not value:
        return None
    wanted = key(value)
    for option in options:
        if key(option) == wanted:
            return option
    return value


def merge_unique(base, extra):
    """Junta listas sem repetir (sem diferenciar maiúsculas/acentos), mantendo a ordem."""
    result = list(base)
    seen = {key(x) for x in result}
    for item in extra:
        item = " ".join(str(item or "").split())
        if item and key(item) not in seen:
            seen.add(key(item))
            result.append(item)
    return result


_ROMAN = {"ii": "2", "iii": "3", "iv": "4", "vi": "6", "vii": "7", "viii": "8", "ix": "9"}


@_cached_text
def search_key(text) -> str:
    """Chave da busca por nome: ignora acentos, maiúsculas, espaços e pontuação, e trata
    números romanos como algarismos ("Guitar Hero ll", "II" e "2" se encontram)."""
    text = re.sub(r"\b[lL]{2,3}\b", lambda m: "I" * len(m.group()), str(text or ""))
    tokens = _words(text)
    return "".join(_ROMAN.get(t, t) for t in tokens)


# --------------------------------------------------------------------------
# Gênero e subgênero
# --------------------------------------------------------------------------
def default_taxonomy(consoles=None) -> dict:
    return {
        "consoles": list(consoles if consoles is not None else DEFAULT_CONSOLES),
        "genres": list(GENRES),
        "types": {genre: list(subs) for genre, subs in GENRES.items()},
    }


@_cached_text
def loose(text) -> str:
    """Comparação ainda mais solta: também ignora espaços e pontuação ("Hack & Slash")."""
    return re.sub(r"[^a-z0-9]", "", key(text))


def _pick(options, value):
    wanted = loose(value)
    if not wanted:
        return None
    return next((option for option in options if loose(option) == wanted), None)


_INDEX = {}


def _indexes():
    if not _INDEX:
        _INDEX["legacy"] = {loose(g): {("*" if t == "*" else loose(t)): pair for t, pair in types.items()}
                            for g, types in LEGACY_PAIRS.items()}
        _INDEX["genre_alias"] = {loose(k): v for k, v in GENRE_ALIASES.items()}
        _INDEX["sub_alias"] = {loose(k): v for k, v in SUBGENRE_ALIASES.items()}
    return _INDEX


def subgenre_in(genre, value, types=None):
    """Subgênero de `genre` que corresponde a `value` (pelo nome ou por um apelido conhecido)."""
    options = merge_unique((types or {}).get(genre, []), GENRES.get(genre, []))
    found = _pick(options, value)
    if not found and value:
        alias = _indexes()["sub_alias"].get(loose(value))
        found = _pick(options, alias) if alias else None
    return found


def convert_genre(genre, subgenre, types=None):
    """Leva (gênero, tipo) de qualquer versão ou planilha para a lista padrão.

    Devolve (gênero, subgênero). `types` são as listas atuais ({gênero: [subgêneros]}),
    para respeitar o que a pessoa acrescentou. Sem equivalente conhecido, o valor
    original fica como personalizado, para não perder informação.
    """
    types = types or {}
    genre = " ".join(str(genre or "").split()) or None
    sub = " ".join(str(subgenre or "").split()) or None
    if not genre:
        alias = _indexes()["genre_alias"].get(loose(sub)) if sub else None
        return alias if alias and alias[1] else (None, sub)
    known = merge_unique(list(types), GENRES)
    standard = _pick(known, genre)
    if standard:
        if not sub:
            return standard, None
        found = subgenre_in(standard, sub, types)
        if found:
            return standard, found
    legacy = _indexes()["legacy"].get(loose(genre))
    if legacy is not None and sub and loose(sub) in legacy:
        return legacy[loose(sub)]
    star = legacy.get("*") if legacy else None
    if star:
        target, fallback = star
    elif standard:
        target, fallback = standard, None
    else:
        alias = _indexes()["genre_alias"].get(loose(genre))
        if not alias:
            return genre, sub  # gênero personalizado
        target, fallback = alias
    if not sub:
        return target, fallback
    return target, subgenre_in(target, sub, types) or fallback or sub


# --------------------------------------------------------------------------
# Cores
# --------------------------------------------------------------------------
def _luminance(hex_color: str) -> float:
    hex_color = hex_color.lstrip("#")
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def text_on(hex_color: str) -> str:
    """Preto ou branco, o que tiver mais contraste sobre a cor de fundo."""
    lum = _luminance(hex_color)
    return "#000000" if (lum + 0.05) / 0.05 >= 1.05 / (lum + 0.05) else "#FFFFFF"


_CONSOLE_CACHE = {}


def console_color(name) -> str:
    if not name:
        return "#3B4150"
    found = _CONSOLE_CACHE.get(name)
    if found is None:
        if not _CONSOLE_CACHE:
            _CONSOLE_CACHE.update({console: color for console, color in CONSOLE_COLORS.items()})
        wanted = key(name)
        found = next((color for console, color in CONSOLE_COLORS.items() if key(console) == wanted), None)
        if found is None:
            digest = hashlib.md5(wanted.encode("utf-8")).digest()
            found = FALLBACK_COLORS[digest[0] % len(FALLBACK_COLORS)]
        if len(_CONSOLE_CACHE) < 5000:
            _CONSOLE_CACHE[name] = found
    return found


def score_label(score) -> str:
    return SCORES.get(score, ("", ""))[0]


def score_color(score) -> str:
    return SCORES.get(score, ("", "#3B4150"))[1]


def difficulty_color(code) -> str:
    return DIFFICULTIES.get(code, ("", "#3B4150"))[1]


# --------------------------------------------------------------------------
# Tempo jogado e datas
# --------------------------------------------------------------------------
MAX_SECONDS = 99_999 * 3600
_UNITS_RE = re.compile(
    r"^(?:(\d+)\s*h(?:oras?|rs?)?)?\s*(?:(\d+)\s*m(?:in(?:utos?)?)?)?\s*(?:(\d+)\s*s(?:eg(?:undos?)?)?)?$")


def parse_duration(text):
    """Converte o que a pessoa digitou em segundos.

    Aceita 69:48:09, 1:17, 1h17, 1h 17min, 45min, 30s e números de horas (2 ou 2,5).
    Vazio devolve None; formato inválido levanta ValueError.
    """
    text = str(text or "").replace(" ", " ").strip().lower()
    if not text:
        return None
    if ":" in text:
        parts = text.split(":")
        if len(parts) not in (2, 3) or not all(p.strip().isdigit() for p in parts):
            raise ValueError(text)
        hours, minutes = int(parts[0]), int(parts[1])
        seconds = int(parts[2]) if len(parts) == 3 else 0
        if minutes > 59 or seconds > 59:
            raise ValueError(text)
        total = hours * 3600 + minutes * 60 + seconds
    elif re.fullmatch(r"\d+(?:[.,]\d+)?", text):
        total = round(float(text.replace(",", ".")) * 3600)
    elif re.fullmatch(r"\d+\s*h\s*\d{1,2}", text):  # 1h17
        hours, minutes = (int(x) for x in re.findall(r"\d+", text))
        if minutes > 59:
            raise ValueError(text)
        total = hours * 3600 + minutes * 60
    else:
        match = _UNITS_RE.match(text)
        if not match or not any(match.groups()):
            raise ValueError(text)
        hours, minutes, seconds = (int(g) if g else 0 for g in match.groups())
        total = hours * 3600 + minutes * 60 + seconds
    if total > MAX_SECONDS:
        raise ValueError(text)
    return total or None


def fmt_duration(seconds) -> str:
    """Formato de leitura: 69h 48min, 2h, 37min, 45s."""
    if not seconds:
        return ""
    if seconds < 60:
        return f"{int(seconds)}s"
    hours, minutes = divmod(round(seconds / 60), 60)
    if hours and minutes:
        return f"{hours}h {minutes:02d}min"
    if hours:
        return f"{hours}h"
    return f"{minutes}min"


def fmt_hms(seconds) -> str:
    """Formato de edição, igual ao da planilha: 69:48:09."""
    if not seconds:
        return ""
    hours, rest = divmod(int(seconds), 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}"


def fmt_date(iso) -> str:
    """2026-06-11 -> 11/06/2026."""
    if not iso:
        return ""
    parts = str(iso)[:10].split("-")
    return "/".join(reversed(parts)) if len(parts) == 3 else str(iso)


_BR_DATE_RE = re.compile(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2}|\d{4})$")


def parse_date(text, today=None):
    """Data digitada -> AAAA-MM-DD. Vazio devolve None; formato inválido levanta ValueError.

    Aceita 07/11/2026, 7/11/26, 07-11-2026, 07.11.2026, 07112026, 2026-11-07 e "hoje".
    """
    raw = "".join(str(text or "").split())
    if not raw:
        return None
    today = today or date.today()
    if key(raw) in ("hoje", "today"):
        return today.isoformat()
    iso = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", raw)
    br = _BR_DATE_RE.match(raw) or re.fullmatch(r"(\d{2})(\d{2})(\d{4})", raw)
    if iso:
        year, month, day = (int(x) for x in iso.groups())
    elif br:
        day, month, year_text = int(br.group(1)), int(br.group(2)), br.group(3)
        year = int(year_text)
        if len(year_text) == 2:  # 26 -> 2026; 98 -> 1998
            year += 2000 if year <= today.year % 100 + 1 else 1900
    else:
        raise ValueError(raw)
    try:
        value = date(year, month, day)
    except ValueError:
        raise ValueError(raw) from None
    if not 1950 <= value.year <= 2100:
        raise ValueError(raw)
    return value.isoformat()


def fmt_number(value, decimals=1) -> str:
    return f"{value:.{decimals}f}".replace(".", ",")


def fmt_estimate(seconds) -> str:
    """Duração estimada, sempre aproximada: ≈ 12h, ≈ 1h 30min, ≈ 45min."""
    if not seconds:
        return ""
    hours = seconds / 3600
    if hours >= 10:
        return f"≈ {round(hours)}h"
    return "≈ " + fmt_duration(seconds)


def fmt_hours(seconds) -> str:
    """Total de horas para números grandes: 312h, 5h, 40min."""
    if not seconds:
        return "0h"
    if seconds < 3600:
        return f"{max(1, round(seconds / 60))}min"
    return f"{round(seconds / 3600)}h"


MONTHS = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
          "outubro", "novembro", "dezembro"]
MONTHS_SHORT = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
WEEKDAYS_SHORT = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]   # date.weekday(): 0 = segunda


def plural(count, one, many) -> str:
    """1 jogo, 2 jogos."""
    return f"{count} {one if count == 1 else many}"


def join_words(words) -> str:
    """janeiro; janeiro e maio; janeiro, março e maio."""
    return " e ".join(p for p in (", ".join(words[:-1]), *words[-1:]) if p)


def fmt_ago(days) -> str:
    """Há quanto tempo, em palavras: hoje, ontem, há 5 dias, há 3 semanas, há 4 meses, há 2 anos."""
    if days is None:
        return ""
    if days <= 0:
        return "hoje"
    if days == 1:
        return "ontem"
    if days < 14:
        return f"há {days} dias"
    if days < 60:
        return f"há {days // 7} semanas"
    if days < 365:
        return f"há {days // 30} meses"
    years = days // 365
    return "há 1 ano" if years == 1 else f"há {years} anos"


def local_day(stamp, fallback=None):
    """Data local (AAAA-MM-DD) de um instante guardado em UTC (2026-11-07T12:00:00+00:00)."""
    from datetime import datetime
    try:
        return datetime.fromisoformat(str(stamp)).astimezone().date().isoformat()
    except ValueError:
        text = str(stamp or "")[:10]
        return text if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text) else fallback
