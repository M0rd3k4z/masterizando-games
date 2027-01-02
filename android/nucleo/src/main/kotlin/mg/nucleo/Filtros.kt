package mg.nucleo

/** Filtros, contagens e ordem da Biblioteca. Igual ao library.py do computador. */
object Filtros {
    private const val HORA = 3600L
    const val SEM = "none"

    class Faixa<T>(val nome: String, val serve: (T) -> Boolean)

    val NOTA = linkedMapOf<String, Faixa<Int?>>(
        "11" to Faixa("Jogo da vida (11)") { it == 11 },
        "10+" to Faixa("10 ou mais") { it != null && it >= 10 }, "9+" to Faixa("9 ou mais") { it != null && it >= 9 },
        "8+" to Faixa("8 ou mais") { it != null && it >= 8 }, "7+" to Faixa("7 ou mais") { it != null && it >= 7 },
        "6-" to Faixa("6 ou menos") { it != null && it <= 6 }, "4-" to Faixa("4 ou menos") { it != null && it <= 4 },
        SEM to Faixa("Sem nota") { it == null })
    val TEMPO = linkedMapOf<String, Faixa<Long?>>(
        "0-2" to Faixa("Até 2h") { it != null && it <= 2 * HORA }, "2-10" to Faixa("De 2h a 10h") { it != null && it > 2 * HORA && it <= 10 * HORA },
        "10-30" to Faixa("De 10h a 30h") { it != null && it > 10 * HORA && it <= 30 * HORA }, "30+" to Faixa("Mais de 30h") { it != null && it > 30 * HORA },
        SEM to Faixa("Sem tempo") { it == null })
    val CEM = linkedMapOf<String, Faixa<Jogo>>("sim" to Faixa("Fiz 100%") { it.cem }, "nao" to Faixa("Sem 100%") { !it.cem })
    val DURACAO = linkedMapOf<String, Faixa<Long?>>(
        "curto" to Faixa("Curto (até 10h)") { it != null && it <= 10 * HORA }, "medio" to Faixa("Médio (de 10h a 30h)") { it != null && it > 10 * HORA && it <= 30 * HORA },
        "longo" to Faixa("Longo (mais de 30h)") { it != null && it > 30 * HORA }, SEM to Faixa("Sem estimativa") { it == null })
    val VONTADE = linkedMapOf<String, Faixa<String?>>(
        "high" to Faixa("Quero muito") { it == "high" }, "normal" to Faixa("Quero jogar") { it.isNullOrEmpty() }, "someday" to Faixa("Talvez um dia") { it == "someday" })

    /** O ano em que um jogo que acabou entra: o do fim; sem ele, o do começo ou o do dia em que entrou no aplicativo. */
    private fun anoDoFim(j: Jogo) = (j.terminou ?: j.comecou ?: diaLocal(j.criado).orEmpty()).take(4)
    fun anos(jogos: List<Jogo>, hoje: java.time.LocalDate = Agora.hoje()): List<String> =
        if (jogos.isEmpty()) emptyList() else (jogos.filter { it.situacao == "played" || it.situacao == "dropped" || it.finalizado }.map(::anoDoFim).filter { it.isNotEmpty() } + hoje.year.toString()).distinct().sortedDescending()

    /** "2026" mostra o que terminou naquele ano; no ano de agora entram também os que estão andando, a fila e os desejos. Procurar um nome vale para a biblioteca inteira. */
    fun doAno(jogos: List<Jogo>, ano: String, filtros: Map<String, String?>, hoje: java.time.LocalDate = Agora.hoje()): List<Jogo> =
        if (ano.length != 4 || !filtros["q"].isNullOrEmpty() || !filtros["year"].isNullOrEmpty()) jogos
        else jogos.filter { if (it.situacao == "played" || it.situacao == "dropped" || it.finalizado) anoDoFim(it) == ano else ano == hoje.year.toString() }

    fun faixaDeDuracao(segundos: Long?) = DURACAO.entries.first { it.value.serve(segundos) }.key

    val PESO_DA_VONTADE = mapOf("high" to 0, "" to 1, "someday" to 2)
    fun pesoDaVontade(j: Jogo) = PESO_DA_VONTADE[j.vontade.orEmpty()] ?: 1
    private val ORDEM_DA_SITUACAO = mapOf("playing" to 0, "played" to 1, "dropped" to 2, "backlog" to 3, "wishlist" to 4, INFINITO to 5)

    /** Os valores vêm em listas para comparar primeiro um, depois o outro. */
    class Ordem(val nome: String, val decrescente: Boolean, val valor: (Jogo) -> List<Comparable<*>>?)

    private fun um(v: Comparable<*>?): List<Comparable<*>>? = if (v == null || v == "") null else listOf(v)
    val ORDENS = linkedMapOf(
        "updated" to Ordem("Última alteração", true) { um(it.mudado) }, "finished" to Ordem("Término", true) { um(it.terminou) },
        "started" to Ordem("Início", true) { um(it.comecou) }, "name" to Ordem("Nome", false) { listOf(chave(it.nome)) },
        "score" to Ordem("Nota", true) { um(it.nota) }, "playtime" to Ordem("Tempo jogado", true) { um(it.segundos) },
        "difficulty" to Ordem("Dificuldade", true) { um(PESO_DA_DIFICULDADE[it.dificuldade]) }, "console" to Ordem("Console", false) { um(chave(it.console)) },
        "genre" to Ordem("Gênero", false) { j -> j.genero?.let { listOf(chave(it), chave(j.subgenero)) } },
        "status" to Ordem("Situação", false) { listOf(ORDEM_DA_SITUACAO[it.situacao] ?: 9) }, "created" to Ordem("Adicionado em", true) { um(it.criado) },
        "estimate" to Ordem("Duração estimada", false) { um(it.estimados) },
        "priority" to Ordem("Prioridade da fila", false) { if (it.naFila) listOf(if (it.fila > 0) it.fila else 99, pesoDaVontade(it)) else null })

    val NOMES = listOf("q", "console", "genre", "sub", "score", "diff", "time", "year", "hundred", "est", "interest")
    val DO_PAINEL = NOMES - "q"
    val TITULOS = mapOf("console" to "Console", "genre" to "Gênero", "sub" to "Subgênero", "score" to "Nota", "diff" to "Dificuldade", "time" to "Tempo jogado",
        "year" to "Ano de término", "hundred" to "100%", "est" to "Duração estimada", "interest" to "Vontade de jogar")

    /** Filtros que só fazem sentido em algumas abas. */
    val SO_NESTAS_ABAS = mapOf("est" to listOf("backlog", "wishlist", "playing"), "interest" to listOf("backlog", "wishlist"))

    data class Opcao(val valor: String, val nome: String, val quantos: Int, val escolhida: Boolean)
    data class Etiqueta(val nome: String, val texto: String, val tirar: List<String>)
    data class Resultado(val jogos: List<Jogo>, val filtros: Map<String, String>, val ordem: String, val decrescente: Boolean, val porSituacao: Map<String, Int>,
                         val total: Int, val totalDaAba: Int, val opcoes: Map<String, List<Opcao>>) {
        val filtrado get() = NOMES.any { it in filtros }
        val noPainel get() = DO_PAINEL.count { it in filtros }
        val todos get() = porSituacao.filterKeys { it != INFINITO || "q" in filtros }.values.sum()
        val etiquetas: List<Etiqueta> by lazy {
            NOMES.mapNotNull { nome ->
                val v = filtros[nome] ?: return@mapNotNull null
                val texto = when {
                    nome == "q" -> "Busca: “$v”"
                    nome == "year" -> "Terminados em $v"
                    nome == "score" -> if (v == "11") "Jogo da vida" else "Nota: " + NOTA.getValue(v).nome.lowercase()
                    nome == "time" -> "Tempo: " + TEMPO.getValue(v).nome.lowercase()
                    nome == "diff" && v == SEM -> "Sem dificuldade"
                    nome == "sub" && v == SEM -> "Sem subgênero"
                    nome == "est" -> if (v == SEM) "Sem estimativa" else "Duração: " + DURACAO.getValue(v).nome.lowercase()
                    nome == "interest" -> VONTADE.getValue(v).nome
                    else -> opcoes[nome]?.firstOrNull { it.valor == v }?.nome ?: v
                }
                Etiqueta(nome, texto, if (nome == "genre") listOf("genre", "sub") else listOf(nome))
            }
        }
    }

    /** Só os filtros que valem; o que não é conhecido fica de fora. */
    fun validos(pedido: Map<String, String?>): Map<String, String> {
        fun p(n: String) = limpo(pedido[n])
        val f = linkedMapOf(
            "status" to p("status").takeIf { it in SITUACOES }, "q" to p("q").take(100), "console" to p("console").take(60), "genre" to p("genre").take(60),
            "sub" to p("sub").take(60), "score" to p("score").takeIf { it in NOTA }, "diff" to p("diff").takeIf { it in DIFICULDADES || it == SEM },
            "time" to p("time").takeIf { it in TEMPO }, "year" to p("year").takeIf { a -> a.length == 4 && a.all { it.isDigit() } }, "hundred" to p("hundred").takeIf { it in CEM },
            "est" to p("est").takeIf { it in DURACAO }, "interest" to p("interest").takeIf { it in VONTADE })
        if (f["genre"].isNullOrEmpty()) f["sub"] = null
        return LinkedHashMap<String, String>().apply { for ((k, v) in f) if (!v.isNullOrEmpty()) put(k, v) }
    }

    private fun teste(nome: String, v: String): (Jogo) -> Boolean = when (nome) {
        "status" -> { j -> j.situacao == v }
        "q" -> chaveDaBusca(v).let { procurada -> if (procurada.isEmpty()) { j -> j.nome.contains(v, ignoreCase = true) } else { j -> procurada in chaveDaBusca(j.nome) } }
        "console" -> chave(v).let { k -> { j -> chave(j.console) == k } }
        "genre" -> chave(v).let { k -> { j -> chave(j.genero) == k } }
        "sub" -> if (v == SEM) { j -> j.subgenero == null } else chave(v).let { k -> { j -> chave(j.subgenero) == k } }
        "score" -> NOTA.getValue(v).let { f -> { j -> f.serve(j.nota) } }
        "diff" -> if (v == SEM) { j -> j.dificuldade == null } else { j -> j.dificuldade == v }
        "time" -> TEMPO.getValue(v).let { f -> { j -> f.serve(j.segundos) } }
        "year" -> { j -> j.terminou?.take(4) == v }
        "hundred" -> CEM.getValue(v).serve
        "est" -> DURACAO.getValue(v).let { f -> { j -> j.situacao in SO_NESTAS_ABAS.getValue("est") && f.serve(j.estimados) } }
        "interest" -> VONTADE.getValue(v).let { f -> { j -> j.naFila && f.serve(j.vontade) } }
        else -> error(nome)
    }

    @Suppress("UNCHECKED_CAST")
    private val comparar = Comparator<List<Comparable<*>>> { a, b ->
        for (i in a.indices) { val c = (a[i] as Comparable<Any>).compareTo(b[i]); if (c != 0) return@Comparator c }
        0
    }

    fun ordenar(jogos: List<Jogo>, ordem: String, decrescente: Boolean): List<Jogo> {
        val valor = ORDENS.getValue(ordem).valor
        val (tem, falta) = jogos.sortedBy { chave(it.nome) }.map { it to valor(it) }.partition { it.second != null }
        val certo = if (decrescente) comparar.reversed() else comparar
        return tem.sortedWith { a, b -> certo.compare(a.second!!, b.second!!) }.map { it.first } + falta.map { it.first }
    }

    private fun naOrdem(valores: Iterable<String>, preferida: List<String>): List<String> {
        val lugar = preferida.withIndex().associate { chave(it.value) to it.index }
        return valores.sortedWith(compareBy({ lugar[chave(it)] ?: lugar.size }, { chave(it) }))
    }

    private fun contar(valores: List<String?>): Map<String, Int> = LinkedHashMap<String, Int>().apply { for (v in valores) if (v != null) merge(v, 1, Int::plus) }

    /** `pedido`: filtros por nome, mais "sort" e "dir" (asc ou desc). */
    fun aplicar(jogos: List<Jogo>, pedido: Map<String, String?>, listas: Listas): Resultado {
        val filtros = validos(pedido)
        val ordem = pedido["sort"]?.takeIf { it in ORDENS } ?: if (filtros["status"] in SITUACOES_DA_FILA) "priority" else "updated"
        val decrescente = when (pedido["dir"]) { "asc" -> false; "desc" -> true; else -> ORDENS.getValue(ordem).decrescente }
        val testes = filtros.mapValues { teste(it.key, it.value) }
        // cada jogo guarda em quais filtros falhou: assim as contagens de cada lista não refazem os testes
        val falhas = jogos.map { j -> j to testes.entries.filterNot { it.value(j) }.map { it.key } }
        // os infinitos só aparecem na aba deles e quando se procura um nome: a lista "Todos" é a dos jogos que têm fim
        val comEles = "q" in filtros || filtros["status"] == INFINITO
        val contam = if (comEles) falhas else falhas.filterNot { it.first.infinito }
        fun sem(vararg nomes: String) = contam.filter { (_, f) -> f.all { it in nomes } }.map { it.first }

        val opcoes = LinkedHashMap<String, List<Opcao>>()
        fun lista(nome: String, itens: List<Triple<String, String, Int>>) {
            val escolhido = filtros[nome].orEmpty()
            val l = itens.filter { it.third > 0 || it.first == escolhido }.map { Opcao(it.first, it.second, it.third, it.first == escolhido) }
            opcoes[nome] = if (escolhido.isNotEmpty() && l.none { it.escolhida }) l + Opcao(escolhido, escolhido, 0, true) else l
        }
        fun <T> faixas(nome: String, quais: Map<String, Faixa<T>>, de: List<Jogo>, valor: (Jogo) -> T) =
            lista(nome, quais.map { (k, f) -> Triple(k, f.nome, de.count { f.serve(valor(it)) }) })

        contar(sem("console").map { it.console }).let { c -> lista("console", c.keys.sortedBy { chave(it) }.map { Triple(it, it, c.getValue(it)) }) }
        contar(sem("genre", "sub").map { it.genero }).let { c -> lista("genre", naOrdem(c.keys, listas.generos).map { Triple(it, it, c.getValue(it)) }) }
        val genero = filtros["genre"]
        if (genero != null) {
            val de = sem("sub")
            val c = contar(de.map { it.subgenero })
            lista("sub", naOrdem(c.keys, listas.tipos[genero].orEmpty()).map { Triple(it, it, c.getValue(it)) } + Triple(SEM, "Sem subgênero", de.count { it.subgenero == null }))
        } else opcoes["sub"] = emptyList()
        faixas("score", NOTA, sem("score")) { it.nota }
        contar(sem("diff").map { it.dificuldade ?: SEM }).let { c ->
            lista("diff", DIFICULDADES.map { (k, v) -> Triple(k, "$k · ${v.first}", c[k] ?: 0) } + Triple(SEM, "Sem dificuldade", c[SEM] ?: 0))
        }
        faixas("time", TEMPO, sem("time")) { it.segundos }
        contar(sem("year").map { it.terminou?.take(4) }).let { c -> lista("year", c.keys.sortedDescending().map { Triple(it, it, c.getValue(it)) }) }
        faixas("hundred", CEM, sem("hundred")) { it }
        faixas("est", DURACAO, sem("est").filter { it.situacao in SO_NESTAS_ABAS.getValue("est") }) { it.estimados }
        faixas("interest", VONTADE, sem("interest").filter { it.naFila }) { it.vontade }

        val porSituacao = contar(falhas.filter { (_, f) -> f.all { it == "status" } }.map { it.first.situacao })
        val aba = filtros["status"]
        return Resultado(ordenar(sem(), ordem, decrescente), filtros, ordem, decrescente, SITUACOES.keys.associateWith { porSituacao[it] ?: 0 },
            contam.size, contam.count { aba == null || it.first.situacao == aba }, opcoes)
    }
}
