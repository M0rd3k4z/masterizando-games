// Gerado por android/ferramentas/gerar_listas.py a partir do código do computador. Não edite à mão.
package mg.nucleo

const val VERSAO = "2.0.1"
const val VERSAO_DOS_DADOS = 7
const val MAXIMO_NA_FILA = 5
const val DIAS_NA_LIXEIRA = 30
const val TITULO_DO_CEM = "100% concluído"

val SITUACOES: Map<String, String> = linkedMapOf(
    "played" to "Zerado",
    "playing" to "Jogando",
    "dropped" to "Abandonado",
    "backlog" to "Na fila",
    "wishlist" to "Lista de desejos",
    "endless" to "Infinito",
)

val DICAS_DAS_SITUACOES: Map<String, String> = linkedMapOf(
    "played" to "Você terminou o jogo.",
    "playing" to "Você está jogando agora.",
    "dropped" to "Você largou o jogo no meio.",
    "backlog" to "Você tem ou vai jogar, mas ainda não começou.",
    "wishlist" to "Você quer, mas ainda não tem.",
    "endless" to "Não tem fim, como futebol e basquete. Fica à parte, fora das contas dos zerados.",
)

val AVANCO_DA_SITUACAO: Map<String, Int> = linkedMapOf(
    "wishlist" to 0,
    "backlog" to 0,
    "playing" to 1,
    "played" to 2,
    "dropped" to 2,
    "endless" to 3,
)

val CAMPOS_POR_SITUACAO: Map<String, List<String>> = linkedMapOf(
    "started_on" to listOf("playing", "played", "dropped", "endless"),
    "finished_on" to listOf("played", "dropped", "endless"),
    "playtime" to listOf("playing", "played", "dropped", "endless"),
    "difficulty" to listOf("playing", "played", "dropped"),
    "completion" to listOf("played"),
    "drop_reason" to listOf("dropped"),
    "score" to listOf("played", "dropped", "endless"),
    "hundred" to listOf("played"),
    "review" to listOf("playing", "played", "dropped", "endless"),
    "estimate" to listOf("backlog", "wishlist", "playing"),
    "interest" to listOf("backlog", "wishlist"),
)

val SITUACOES_DA_FILA = listOf("backlog", "wishlist")
const val INFINITO = "endless"

val VONTADES: Map<String, String> = linkedMapOf(
    "high" to "Quero muito",
    "" to "Quero jogar",
    "someday" to "Talvez um dia",
)

val DATA_AUTOMATICA: Map<String, String> = linkedMapOf(
    "playing" to "started_on",
    "played" to "finished_on",
    "dropped" to "finished_on",
)

val NOTAS: Map<Int, Pair<String, String>> = linkedMapOf(
    11 to ("Jogo da vida" to "#00B0F0"),
    10 to ("Incrível" to "#14804A"),
    9 to ("Ótimo" to "#4DB04F"),
    8 to ("Muito bom" to "#8CC63F"),
    7 to ("Bom" to "#C3D233"),
    6 to ("Decente" to "#EFD02B"),
    5 to ("Tanto faz" to "#F5AE1F"),
    4 to ("Medíocre" to "#F08A24"),
    3 to ("Ruim" to "#E8622C"),
    2 to ("Terrível" to "#CC3322"),
    1 to ("Tragédia" to "#A61B1B"),
)

val DIFICULDADES: Map<String, Pair<String, String>> = linkedMapOf(
    "AAA" to ("Imperdoável" to "#7B0000"),
    "AA" to ("Difícil" to "#C00000"),
    "A" to ("Complicado" to "#FF0000"),
    "B" to ("Médio" to "#FFFF00"),
    "C" to ("Fácil" to "#92D050"),
)

val PESO_DA_DIFICULDADE: Map<String, Int> = linkedMapOf(
    "AAA" to 5,
    "AA" to 4,
    "A" to 3,
    "B" to 2,
    "C" to 1,
)

val CORES_DOS_CONSOLES: Map<String, String> = linkedMapOf(
    "NES / FC" to "#C0392B",
    "SNES / SFC" to "#7D3C98",
    "N64" to "#27AE60",
    "GameCube" to "#5D6D7E",
    "Wii" to "#AEB6BF",
    "Wii U" to "#2980B9",
    "GB / GBC" to "#58D68D",
    "GBA" to "#8E44AD",
    "NDS" to "#ABB2B9",
    "Virtual Boy" to "#922B21",
    "Browser/Flash" to "#E67E22",
    "WonderSwan" to "#34495E",
    "Atari 2600" to "#A04000",
    "Lynx" to "#D35400",
    "MSX" to "#2C3E50",
    "PC-FX" to "#7B241C",
    "CD-i" to "#616A6B",
    "Arcade" to "#F1C40F",
    "Amstrad CPC" to "#1ABC9C",
    "Xbox 360" to "#107C10",
    "3DS" to "#C0392B",
    "Switch 1/2" to "#E60012",
    "Master System" to "#2471A3",
    "Mega Drive" to "#2E4053",
    "Sega CD" to "#85929E",
    "32x" to "#B03A2E",
    "Saturn" to "#17202A",
    "Game Gear" to "#48C9B0",
    "Dreamcast" to "#5499C7",
    "PC" to "#4F81BD",
    "PS1" to "#808B96",
    "PS2" to "#1B2631",
    "PS3" to "#2C3E50",
    "PS4" to "#21618C",
    "PS5" to "#1A5276",
    "PSP" to "#5D6D7E",
    "PC Engine" to "#CB4335",
    "PCE CD" to "#922B21",
    "Neo Geo" to "#F4D03F",
    "NGPocket" to "#5DADE2",
    "Mobile/Java" to "#52BE80",
    "Sharp X68k" to "#7D6608",
    "3DO" to "#424949",
    "PC-98" to "#6C3483",
)

val CORES_DE_RESERVA = listOf("#5D6D7E", "#2471A3", "#7D3C98", "#1ABC9C", "#A04000", "#2E4053", "#8E44AD", "#C0392B")

val GENEROS: Map<String, List<String>> = linkedMapOf(
    "Ação" to listOf("Ação e aventura", "Hack and slash", "Briga de rua", "Furtivo", "Mundo aberto", "Musou"),
    "Tiro" to listOf("FPS", "TPS", "Run and gun", "Shoot 'em up", "Bullet hell", "Pistola de luz", "Battle royale", "Tático"),
    "Plataforma" to listOf("2D", "3D", "2.5D", "Metroidvania", "Precisão", "Quebra-cabeça de plataforma", "Cinematográfico", "Coleta de itens"),
    "Luta" to listOf("2D", "3D", "Arena (estilo Smash)", "Luta livre"),
    "Aventura" to listOf("Apontar e clicar", "Narrativa (escolhas)", "Exploração", "Investigação", "Filme interativo"),
    "RPG" to listOf("JRPG", "RPG de ação", "RPG ocidental", "RPG tático", "Soulslike", "Roguelike", "MMORPG", "Exploração de masmorras"),
    "Estratégia" to listOf("Tempo real", "Por turnos", "Tática", "4X", "Defesa de torres", "MOBA"),
    "Simulação" to listOf("Vida", "Construção", "Gerenciamento", "Fazenda", "Veículos", "Profissão"),
    "Esporte" to listOf("Futebol", "Basquete", "Futebol americano", "Tênis", "Golfe", "Radicais", "Olimpíadas", "Combate (boxe/MMA)"),
    "Corrida" to listOf("Arcade", "Simulador", "Kart", "Combate veicular", "Fora de estrada"),
    "Quebra-cabeça" to listOf("Lógica", "Física", "Blocos", "Combinação", "Sala de fuga", "Palavras"),
    "Ritmo" to listOf("Instrumento", "Dança", "Batida", "Karaokê"),
    "Terror" to listOf("Terror de sobrevivência", "Psicológico", "Ação", "Narrativo"),
    "Romance visual" to listOf("Romance", "Mistério", "Cotidiano", "Drama"),
    "Cartas e tabuleiro" to listOf("Construção de baralho", "Jogo de cartas", "Tabuleiro", "Cassino e sorte"),
    "Sandbox e sobrevivência" to listOf("Sandbox", "Sobrevivência", "Criação de itens"),
    "Festa e casual" to listOf("Minijogos", "Festa", "Quiz", "Incremental", "Educativo"),
    "Outro" to listOf("Experimental", "Compilação", "Aplicativo"),
)

val GENEROS_RENOMEADOS: Map<String, String> = linkedMapOf(
    "Puzzle" to "Quebra-cabeça",
    "Party e casual" to "Festa e casual",
    "Visual novel" to "Romance visual",
)

val SUBGENEROS_RENOMEADOS: Map<String, String> = linkedMapOf(
    "Beat 'em up" to "Briga de rua",
    "Puzzle-plataforma" to "Quebra-cabeça de plataforma",
    "Collectathon" to "Coleta de itens",
    "Point-and-click" to "Apontar e clicar",
    "Dungeon crawler" to "Exploração de masmorras",
    "Tower defense" to "Defesa de torres",
    "Off-road" to "Fora de estrada",
    "Escape room" to "Sala de fuga",
    "Survival horror" to "Terror de sobrevivência",
    "Deckbuilder" to "Construção de baralho",
    "Card game" to "Jogo de cartas",
    "Crafting" to "Criação de itens",
    "Minigames" to "Minijogos",
    "Party" to "Festa",
    "Idle" to "Incremental",
)

val PARES_ANTIGOS: Map<String, Map<String, Pair<String, String?>>> = linkedMapOf(
    "Ação" to linkedMapOf("Exploração 3D" to ("Ação" to "Ação e aventura"), "FPS" to ("Tiro" to "FPS"), "Rail Shooter" to ("Tiro" to "Pistola de luz"), "Survival Horror" to ("Terror" to "Terror de sobrevivência"), "Top-View" to ("Ação" to null), "Aventura" to ("Ação" to "Ação e aventura"), "Tiro em 3º pessoa" to ("Tiro" to "TPS")),
    "Shooter" to linkedMapOf("Atirador" to ("Tiro" to null), "Direção 3D" to ("Tiro" to "Shoot 'em up"), "Direção Horizontal" to ("Tiro" to "Shoot 'em up"), "Direção Isométrica" to ("Tiro" to "Shoot 'em up"), "Direção Vertical" to ("Tiro" to "Shoot 'em up"), "Point-of-View" to ("Tiro" to "Pistola de luz"), "*" to ("Tiro" to null)),
    "RPG" to linkedMapOf("Estilo Ocidental" to ("RPG" to "RPG ocidental"), "RPG Estratégico" to ("RPG" to "RPG tático"), "RPG Plataforma" to ("RPG" to "RPG de ação"), "RPG de Turno" to ("RPG" to "JRPG"), "Sobrevivência" to ("Sandbox e sobrevivência" to "Sobrevivência"), "Sui Generis" to ("RPG" to null)),
    "Plataforma" to linkedMapOf("Elementos de RPG" to ("Plataforma" to null), "Ambiente 3D" to ("Plataforma" to "3D"), "Cinemático" to ("Plataforma" to "Cinematográfico"), "Estilo Kaizo" to ("Plataforma" to "Precisão"), "Explorativo" to ("Plataforma" to "Metroidvania"), "Quebra-Cabeça" to ("Plataforma" to "Quebra-cabeça de plataforma"), "Run & Gun" to ("Tiro" to "Run and gun"), "Visão de Cima" to ("Plataforma" to null)),
    "Luta" to linkedMapOf("1ª Pessoa" to ("Luta" to null), "Esportivo" to ("Esporte" to "Combate (boxe/MMA)"), "Luta em Turno" to ("Luta" to null), "Luta em Área" to ("Luta" to "Arena (estilo Smash)")),
    "Briga de Rua" to linkedMapOf("Musou" to ("Ação" to "Musou"), "*" to ("Ação" to "Briga de rua")),
    "Puzzle" to linkedMapOf("Combativo" to ("Quebra-cabeça" to "Blocos"), "Combinativo" to ("Quebra-cabeça" to "Combinação"), "Conhecimentos" to ("Festa e casual" to "Quiz"), "Labirinto" to ("Quebra-cabeça" to "Lógica"), "Lógico" to ("Quebra-cabeça" to "Lógica"), "Variado" to ("Quebra-cabeça" to null)),
    "Esporte" to linkedMapOf("Football" to ("Esporte" to "Futebol americano"), "Minigolfe" to ("Esporte" to "Golfe"), "Ski/Skate" to ("Esporte" to "Radicais"), "Original" to ("Esporte" to null)),
    "Corrida" to linkedMapOf("Contra o Tempo" to ("Corrida" to "Arcade"), "Corrida Clássica" to ("Corrida" to "Arcade"), "Estilo Kart" to ("Corrida" to "Kart"), "Snowboard" to ("Esporte" to "Radicais"), "Visão Isométrica" to ("Corrida" to "Arcade"), "Visão Superior" to ("Corrida" to "Arcade")),
    "Estratégia" to linkedMapOf("Turno/Isométrico" to ("Estratégia" to "Tática"), "Turno/Unidades" to ("Estratégia" to "Por turnos"), "Gerenciamento" to ("Simulação" to "Gerenciamento")),
    "Simulação" to linkedMapOf("Aérea" to ("Simulação" to "Veículos"), "Fazendinha" to ("Simulação" to "Fazenda"), "Vida Real" to ("Simulação" to "Vida")),
    "Adventure" to linkedMapOf("Sandbox" to ("Sandbox e sobrevivência" to "Sandbox"), "Narrativo" to ("Aventura" to "Narrativa (escolhas)"), "*" to ("Aventura" to null)),
    "Card Game" to linkedMapOf("Com História" to ("Cartas e tabuleiro" to "Construção de baralho"), "*" to ("Cartas e tabuleiro" to "Jogo de cartas")),
    "Ritmo" to linkedMapOf("QTE" to ("Ritmo" to "Batida"), "Musical" to ("Ritmo" to "Instrumento")),
    "Visual Novel" to linkedMapOf("Filme" to ("Aventura" to "Filme interativo"), "Ação em Cenas" to ("Aventura" to "Filme interativo"), "Textual" to ("Romance visual" to null), "*" to ("Romance visual" to null)),
    "Escolhas" to linkedMapOf("Terror" to ("Terror" to "Narrativo"), "Mistério" to ("Aventura" to "Investigação"), "Point & Click" to ("Aventura" to "Narrativa (escolhas)"), "*" to ("Aventura" to "Narrativa (escolhas)")),
    "Mesa" to linkedMapOf("Carteado" to ("Cartas e tabuleiro" to "Cassino e sorte"), "Cassino" to ("Cartas e tabuleiro" to "Cassino e sorte"), "Mahjong" to ("Cartas e tabuleiro" to "Tabuleiro"), "Sinuca" to ("Esporte" to "Sinuca"), "Block Breaker" to ("Festa e casual" to "Block breaker"), "Pinball" to ("Festa e casual" to "Pinball"), "*" to ("Cartas e tabuleiro" to null)),
    "Acessório" to linkedMapOf("*" to ("Tiro" to "Pistola de luz")),
    "Outro" to linkedMapOf("Arte" to ("Outro" to "Experimental"), "Educativo" to ("Festa e casual" to "Educativo"), "Game Show" to ("Festa e casual" to "Quiz"), "Inespecífico" to ("Outro" to null), "Minigame" to ("Festa e casual" to "Minijogos"), "Multigênero" to ("Outro" to null), "Musical" to ("Ritmo" to null), "Escolhas" to ("Aventura" to "Narrativa (escolhas)"), "Surrealista" to ("Outro" to "Experimental"), "Direção" to ("Simulação" to "Veículos"), "Gerenciamento de recursos" to ("Simulação" to "Gerenciamento")),
)

val APELIDOS_DE_GENERO: Map<String, Pair<String, String?>> = linkedMapOf(
    "action" to ("Ação" to null),
    "acao e aventura" to ("Ação" to "Ação e aventura"),
    "action-adventure" to ("Ação" to "Ação e aventura"),
    "beat em up" to ("Ação" to "Briga de rua"),
    "hack and slash/beat 'em up" to ("Ação" to null),
    "shooter" to ("Tiro" to null),
    "fps" to ("Tiro" to "FPS"),
    "platform" to ("Plataforma" to null),
    "plataformas" to ("Plataforma" to null),
    "platformer" to ("Plataforma" to null),
    "metroidvania" to ("Plataforma" to "Metroidvania"),
    "fighting" to ("Luta" to null),
    "adventure" to ("Aventura" to null),
    "point-and-click" to ("Aventura" to "Apontar e clicar"),
    "role-playing (rpg)" to ("RPG" to null),
    "role-playing" to ("RPG" to null),
    "jrpg" to ("RPG" to "JRPG"),
    "soulslike" to ("RPG" to "Soulslike"),
    "roguelike" to ("RPG" to "Roguelike"),
    "strategy" to ("Estratégia" to null),
    "real time strategy (rts)" to ("Estratégia" to "Tempo real"),
    "turn-based strategy (tbs)" to ("Estratégia" to "Por turnos"),
    "tactical" to ("Estratégia" to "Tática"),
    "moba" to ("Estratégia" to "MOBA"),
    "simulator" to ("Simulação" to null),
    "simulation" to ("Simulação" to null),
    "simulador" to ("Simulação" to null),
    "sport" to ("Esporte" to null),
    "sports" to ("Esporte" to null),
    "esportes" to ("Esporte" to null),
    "racing" to ("Corrida" to null),
    "puzzle" to ("Quebra-cabeça" to null),
    "music" to ("Ritmo" to null),
    "musica" to ("Ritmo" to null),
    "rhythm" to ("Ritmo" to null),
    "ritmo e musica" to ("Ritmo" to null),
    "horror" to ("Terror" to null),
    "survival horror" to ("Terror" to "Terror de sobrevivência"),
    "card & board game" to ("Cartas e tabuleiro" to null),
    "cartas" to ("Cartas e tabuleiro" to null),
    "tabuleiro" to ("Cartas e tabuleiro" to "Tabuleiro"),
    "sandbox" to ("Sandbox e sobrevivência" to "Sandbox"),
    "survival" to ("Sandbox e sobrevivência" to "Sobrevivência"),
    "sobrevivencia" to ("Sandbox e sobrevivência" to "Sobrevivência"),
    "party" to ("Festa e casual" to "Festa"),
    "casual" to ("Festa e casual" to null),
    "quiz/trivia" to ("Festa e casual" to "Quiz"),
    "pinball" to ("Festa e casual" to null),
    "outros" to ("Outro" to null),
    "other" to ("Outro" to null),
    "party e casual" to ("Festa e casual" to null),
    "visual novel" to ("Romance visual" to null),
    "novela visual" to ("Romance visual" to null),
    "festa" to ("Festa e casual" to "Festa"),
)

val APELIDOS_DE_SUBGENERO: Map<String, String> = linkedMapOf(
    "hack n slash" to "Hack and slash",
    "hack & slash" to "Hack and slash",
    "beat em up" to "Briga de rua",
    "brawler" to "Briga de rua",
    "stealth" to "Furtivo",
    "open world" to "Mundo aberto",
    "tiro em primeira pessoa" to "FPS",
    "first person shooter" to "FPS",
    "tiro em terceira pessoa" to "TPS",
    "tiro em 3a pessoa" to "TPS",
    "tiro em 3o pessoa" to "TPS",
    "tiro em 3 pessoa" to "TPS",
    "third person shooter" to "TPS",
    "run n gun" to "Run and gun",
    "shmup" to "Shoot 'em up",
    "navinha" to "Shoot 'em up",
    "nave" to "Shoot 'em up",
    "rail shooter" to "Pistola de luz",
    "light gun" to "Pistola de luz",
    "pistolinha" to "Pistola de luz",
    "point and click" to "Apontar e clicar",
    "point & click" to "Apontar e clicar",
    "narrativa" to "Narrativa (escolhas)",
    "narrativo" to "Narrativa (escolhas)",
    "escolhas" to "Narrativa (escolhas)",
    "walking simulator" to "Exploração",
    "fmv" to "Filme interativo",
    "filme" to "Filme interativo",
    "action rpg" to "RPG de ação",
    "arpg" to "RPG de ação",
    "crpg" to "RPG ocidental",
    "srpg" to "RPG tático",
    "rpg estrategico" to "RPG tático",
    "souls like" to "Soulslike",
    "roguelite" to "Roguelike",
    "rogue lite" to "Roguelike",
    "rts" to "Tempo real",
    "tbs" to "Por turnos",
    "turnos" to "Por turnos",
    "city builder" to "Construção",
    "tycoon" to "Gerenciamento",
    "kart racing" to "Kart",
    "rally" to "Fora de estrada",
    "off road" to "Fora de estrada",
    "match 3" to "Combinação",
    "tetris" to "Blocos",
    "rhythm" to "Batida",
    "guitarra" to "Instrumento",
    "musical" to "Instrumento",
    "dating sim" to "Romance",
    "tcg" to "Jogo de cartas",
    "ccg" to "Jogo de cartas",
    "card game" to "Jogo de cartas",
    "deck builder" to "Construção de baralho",
    "deckbuilding" to "Construção de baralho",
    "board game" to "Tabuleiro",
    "cassino" to "Cassino e sorte",
    "survival" to "Sobrevivência",
    "minigame" to "Minijogos",
    "minigames" to "Minijogos",
    "trivia" to "Quiz",
    "clicker" to "Incremental",
    "idle" to "Incremental",
    "luta 2d" to "2D",
    "luta 3d" to "3D",
    "2d classico" to "2D",
    "boxe" to "Combate (boxe/MMA)",
    "mma" to "Combate (boxe/MMA)",
    "wrestling" to "Luta livre",
    "skate" to "Radicais",
    "surreal" to "Experimental",
    "collectathon" to "Coleta de itens",
    "dungeon crawler" to "Exploração de masmorras",
    "tower defense" to "Defesa de torres",
    "escape room" to "Sala de fuga",
    "survival horror" to "Terror de sobrevivência",
    "crafting" to "Criação de itens",
    "party" to "Festa",
    "puzzle plataforma" to "Quebra-cabeça de plataforma",
    "puzzle platformer" to "Quebra-cabeça de plataforma",
)

val MESES = listOf("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")
val MESES_CURTOS = listOf("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
val DIAS_CURTOS = listOf("seg", "ter", "qua", "qui", "sex", "sáb", "dom")

val LIMITES_DE_TEXTO: Map<String, Int> = linkedMapOf(
    "console" to 60,
    "genre" to 60,
    "subgenre" to 60,
    "completion" to 200,
    "drop_reason" to 2000,
    "review" to 10000,
)

val NOMES_DAS_DATAS: Map<String, String> = linkedMapOf(
    "started_on" to "Data de início",
    "finished_on" to "Data de término",
    "hundred_on" to "Data do 100%",
)

val OPCOES: Map<String, List<String>> = linkedMapOf(
    "coverSize" to listOf("m", "p", "g"),
    "start" to listOf("home", "library"),
    "scale" to listOf("1", "1.1", "1.25", "1.5"),
    "view" to listOf("grid", "table"),
)

val CHAVES_DAS_OPCOES: Map<String, String> = linkedMapOf(
    "coverSize" to "ui_cover_size",
    "start" to "ui_start",
    "scale" to "ui_scale",
    "view" to "ui_view",
    "hidden" to "ui_home_hidden",
)

val SECOES_DO_INICIO: Map<String, String> = linkedMapOf(
    "playing" to "Jogando agora",
    "endless" to "Infinitos",
    "queue" to "Próximos",
    "stalled" to "Parados",
    "favorites" to "Favoritos",
    "recent" to "Últimos zerados",
    "hundred" to "Vitrine do 100%",
    "reviews" to "Últimas opiniões",
    "year" to "O ano e a meta",
    "scores" to "Suas notas",
    "genres" to "Gêneros que você mais zera",
    "activity" to "Atividade",
)

val INICIO_CURTO = listOf("playing", "endless", "queue", "year", "recent")

val COLUNAS_DOS_JOGOS: Map<String, String> = linkedMapOf(
    "name" to "TEXT NOT NULL DEFAULT ''",
    "cover" to "TEXT",
    "status" to "TEXT NOT NULL DEFAULT 'backlog'",
    "console" to "TEXT",
    "genre" to "TEXT",
    "subgenre" to "TEXT",
    "started_on" to "TEXT",
    "finished_on" to "TEXT",
    "playtime_seconds" to "INTEGER",
    "score" to "INTEGER",
    "difficulty" to "TEXT",
    "completion" to "TEXT",
    "drop_reason" to "TEXT",
    "review" to "TEXT",
    "hundred" to "INTEGER NOT NULL DEFAULT 0",
    "hundred_on" to "TEXT",
    "estimate_seconds" to "INTEGER",
    "interest" to "TEXT",
    "summary" to "TEXT",
    "completion_tier" to "TEXT",
    "liked" to "INTEGER NOT NULL DEFAULT 0",
    "release_year" to "INTEGER",
    "igdb_id" to "INTEGER",
    "platforms" to "TEXT",
    "genres" to "TEXT",
    "rating" to "REAL",
    "created_at" to "TEXT NOT NULL DEFAULT ''",
    "updated_at" to "TEXT NOT NULL DEFAULT ''",
)

val CAMPOS_EDITAVEIS = listOf("name", "cover", "status", "console", "genre", "subgenre", "started_on", "finished_on", "playtime_seconds", "score", "difficulty", "completion", "drop_reason", "review", "hundred", "hundred_on", "estimate_seconds", "interest")
val CAMPOS_DA_REJOGADA = listOf("started_on", "finished_on", "playtime_seconds", "console", "note")

val COPIAS_DE_GARANTIA: Map<String, Int> = linkedMapOf(
    "backlog-antes-da-versao-" to 6,
    "backlog-antes-da-importacao-" to 5,
    "backlog-antes-de-restaurar-" to 3,
    "backlog-antes-de-renomear-" to 3,
    "backlog-antes-de-limpar-" to 5,
)

val TABELAS = listOf(
    "CREATE TABLE IF NOT EXISTS games ( id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL DEFAULT '', cover TEXT, status TEXT NOT NULL DEFAULT 'backlog', console TEXT, genre TEXT, subgenre TEXT, started_on TEXT, finished_on TEXT, playtime_seconds INTEGER, score INTEGER, difficulty TEXT, completion TEXT, drop_reason TEXT, review TEXT, hundred INTEGER NOT NULL DEFAULT 0, hundred_on TEXT, estimate_seconds INTEGER, interest TEXT, summary TEXT, completion_tier TEXT, liked INTEGER NOT NULL DEFAULT 0, release_year INTEGER, igdb_id INTEGER, platforms TEXT, genres TEXT, rating REAL, created_at TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL DEFAULT '' )",
    "CREATE TABLE IF NOT EXISTS settings ( key TEXT PRIMARY KEY, value TEXT )",
    "CREATE TABLE IF NOT EXISTS top10 ( position INTEGER PRIMARY KEY CHECK (position BETWEEN 1 AND 10), game_id INTEGER NOT NULL UNIQUE REFERENCES games(id) ON DELETE CASCADE )",
    "CREATE TABLE IF NOT EXISTS achievements ( id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, achieved_on TEXT, game_id INTEGER REFERENCES games(id) ON DELETE SET NULL, created_at TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'manual' )",
    "CREATE TABLE IF NOT EXISTS genre_review ( game_id INTEGER PRIMARY KEY REFERENCES games(id) ON DELETE CASCADE, old_genre TEXT, old_subgenre TEXT )",
    "CREATE TABLE IF NOT EXISTS trash ( id INTEGER PRIMARY KEY AUTOINCREMENT, game_id INTEGER NOT NULL, name TEXT NOT NULL, cover TEXT, data TEXT NOT NULL, deleted_at TEXT NOT NULL )",
    "CREATE TABLE IF NOT EXISTS up_next ( position INTEGER PRIMARY KEY, game_id INTEGER NOT NULL UNIQUE REFERENCES games(id) ON DELETE CASCADE )",
    "CREATE TABLE IF NOT EXISTS replays ( id INTEGER PRIMARY KEY AUTOINCREMENT, game_id INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE, started_on TEXT, finished_on TEXT, playtime_seconds INTEGER, console TEXT, note TEXT, created_at TEXT NOT NULL )",
    "CREATE TABLE IF NOT EXISTS sessions ( id INTEGER PRIMARY KEY AUTOINCREMENT, game_id INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE, day TEXT NOT NULL, seconds INTEGER NOT NULL, created_at TEXT NOT NULL )",
    "CREATE TABLE IF NOT EXISTS activity ( id INTEGER PRIMARY KEY AUTOINCREMENT, game_id INTEGER REFERENCES games(id) ON DELETE SET NULL, game_name TEXT NOT NULL, kind TEXT NOT NULL, from_status TEXT, to_status TEXT, day TEXT NOT NULL, created_at TEXT NOT NULL )",
)

val INDICES = listOf(
    "CREATE INDEX IF NOT EXISTS idx_games_status ON games(status)",
    "CREATE INDEX IF NOT EXISTS idx_games_finished ON games(finished_on)",
    "CREATE INDEX IF NOT EXISTS idx_replays_game ON replays(game_id)",
    "CREATE INDEX IF NOT EXISTS idx_sessions_game ON sessions(game_id)",
    "CREATE INDEX IF NOT EXISTS idx_activity_day ON activity(day)",
    "CREATE INDEX IF NOT EXISTS idx_activity_game ON activity(game_id)",
)
