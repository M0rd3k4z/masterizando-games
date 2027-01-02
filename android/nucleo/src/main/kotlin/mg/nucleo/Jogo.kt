package mg.nucleo

/** Um jogo como está guardado. `fila` é o lugar em Próximos (0 quando não está lá). */
data class Jogo(
    val id: Long, val nome: String, val capa: String?, val situacao: String, val console: String?, val genero: String?, val subgenero: String?,
    val comecou: String?, val terminou: String?, val segundos: Long?, val nota: Int?, val dificuldade: String?, val conclusao: String?, val motivo: String?,
    val opiniao: String?, val cem: Boolean, val cemEm: String?, val estimados: Long?, val vontade: String?, val criado: String, val mudado: String, val fila: Int = 0,
    /** Segundos de pós-zeramento: jogados depois de zerar, à parte de `segundos`, que é o tempo que levou para zerar. */
    val depois: Long = 0,
) {
    val naFila get() = situacao in SITUACOES_DA_FILA
    /** Sem fim, como futebol e basquete: fica à parte, fora das contas dos outros. */
    val infinito get() = situacao == INFINITO
    /** Um infinito que a pessoa parou de jogar, como o FIFA do ano que passou: fica no ano em que acabou. */
    val finalizado get() = infinito && terminou != null
    val nomeDaSituacao get() = SITUACOES[situacao].orEmpty() + if (finalizado) " (finalizado)" else ""
    val tempo get() = duracao(segundos)
    val duracaoEstimada get() = estimativa(estimados)

    /** Quanto já foi, de 0 a 100, quando há estimativa e tempo jogado; -1 quando não dá para saber. */
    val progresso: Int get() {
        val e = estimados ?: 0
        val s = segundos ?: 0
        return if (e == 0L || s == 0L || infinito) -1 else if (s >= e) 100 else arredondar(s.toDouble() / e * 100).toInt()
    }
    val falta: String get() {
        val e = estimados ?: 0
        val s = segundos ?: 0
        return if (e == 0L || infinito) "" else if (s == 0L) estimativa(e) + " no total" else if (s >= e) "passou da estimativa" else "faltam " + estimativa(e - s)
    }
}

fun Linha.cheio(coluna: String): String? = texto(coluna).ifEmpty { null }

fun jogo(l: Linha, fila: Int = 0, depois: Long = 0) = Jogo(
    l.id, l.texto("name"), l.cheio("cover"), l.texto("status"), l.cheio("console"), l.cheio("genre"), l.cheio("subgenre"), l.cheio("started_on"), l.cheio("finished_on"),
    l.numero("playtime_seconds")?.takeIf { it != 0L }, l.numero("score")?.toInt()?.takeIf { it != 0 }, l.cheio("difficulty"), l.cheio("completion"), l.cheio("drop_reason"),
    l.cheio("review"), (l.numero("hundred") ?: 0) != 0L, l.cheio("hundred_on"), l.numero("estimate_seconds")?.takeIf { it != 0L }, l.cheio("interest"),
    l.texto("created_at"), l.texto("updated_at"), fila, depois)

data class Rejogada(val id: Long, val jogo: Long, val comecou: String?, val terminou: String?, val segundos: Long?, val console: String?, val nota: String?, val criada: String)
data class Jogatina(val id: Long, val jogo: Long, val dia: String, val segundos: Long, val criada: String, val depois: Boolean = false)
data class Registro(val id: Long, val jogo: Long?, val nome: String, val tipo: String, val de: String?, val para: String?, val dia: String)

fun rejogada(l: Linha) = Rejogada(l.id, l.numero("game_id")!!, l.cheio("started_on"), l.cheio("finished_on"), l.numero("playtime_seconds")?.takeIf { it != 0L }, l.cheio("console"), l.cheio("note"), l.texto("created_at"))
fun jogatina(l: Linha) = Jogatina(l.id, l.numero("game_id")!!, l.texto("day"), l.numero("seconds") ?: 0, l.texto("created_at"), (l.numero("post") ?: 0) != 0L)
fun registro(l: Linha) = Registro(l.id, l.numero("game_id"), l.texto("game_name"), l.texto("kind"), l.cheio("from_status"), l.cheio("to_status"), l.texto("day"))

/** Tudo o que as telas precisam, lido de uma vez. */
data class Tudo(val jogos: List<Jogo>, val rejogadas: List<Rejogada>, val jogatinas: List<Jogatina>, val registro: List<Registro>, val listas: Listas, val favoritos: Map<Int, Long>,
                val viradas: List<Ritmo.Virada> = emptyList(), val metas: Map<Int, Int> = emptyMap(), val jornada: String? = null, val hoje: java.time.LocalDate = Agora.hoje()) {
    /** Quanto se jogou em cada dia, e de quê. */
    val porDia by lazy { Ritmo.porDia(jogos, rejogadas, jogatinas, hoje, viradas) }
    /** A biblioteca sem os jogos infinitos: é com ela que se contam zerados, horas, médias e recordes. */
    val comFim: Tudo by lazy { separar { !it.infinito } }
    /** Só os jogos infinitos, para a conta deles. */
    val soInfinitos: Tudo by lazy { separar { it.infinito } }
    private fun separar(fica: (Jogo) -> Boolean): Tudo {
        val fora = jogos.filterNot(fica).mapTo(HashSet()) { it.id }
        return if (fora.isEmpty()) this else copy(jogos = jogos.filter(fica), rejogadas = rejogadas.filter { it.jogo !in fora }, jogatinas = jogatinas.filter { it.jogo !in fora }, registro = registro.filter { it.jogo !in fora })
    }
    val porId: Map<Long, Jogo> by lazy { jogos.associateBy { it.id } }
    val proximos: List<Jogo> by lazy { jogos.filter { it.fila > 0 }.sortedBy { it.fila } }
}
