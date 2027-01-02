package mg.nucleo

import java.time.LocalDate
import java.time.temporal.ChronoUnit
import kotlin.random.Random

/** Diário, retrospectiva, mapa de atividade, fila e "O que jogar agora". Igual ao resumos.py do computador. */
object Resumos {
    const val DIAS_PARADO = 60
    val NOMES = mapOf("finished" to "Zerou", "started" to "Começou", "dropped" to "Abandonou", "hundred" to "Fez 100%", "replay" to "Rejogou", "session" to "Jogou")
    val TIPOS = linkedMapOf("" to "Tudo", "finished" to "Zerados", "started" to "Começados", "dropped" to "Abandonados", "hundred" to "100%", "replay" to "Rejogadas", "session" to "Jogatinas")
    private val ORDEM = mapOf("finished" to 0, "hundred" to 1, "replay" to 2, "dropped" to 3, "session" to 4, "started" to 5)

    data class Evento(val dia: String, val tipo: String, val jogo: Jogo, val rejogada: Rejogada? = null, val segundos: Long = 0)
    data class Mes(val contagem: Map<String, Int>, val segundos: Long, val jogado: Long) { val resumo get() = resumoDoMes(contagem, segundos, jogado) }
    data class Diario(val anos: List<String>, val ano: String, val tipo: String, val entradas: List<Evento>, val meses: Map<String, Mes>, val contagem: Map<String, Int>)

    fun <T> contar(itens: Iterable<T>): Map<T, Int> = LinkedHashMap<T, Int>().apply { for (i in itens) merge(i, 1, Int::plus) }
    fun <T> maisComuns(itens: Iterable<T>, quantos: Int): List<Pair<T, Int>> = contar(itens).toList().sortedByDescending { it.second }.take(quantos)
    fun somar(jogos: Iterable<Jogo>, rejogadas: Iterable<Rejogada> = emptyList()) = jogos.sumOf { it.segundos ?: 0 } + rejogadas.sumOf { it.segundos ?: 0 }

    fun eventos(jogos: List<Jogo>, rejogadas: List<Rejogada> = emptyList(), jogatinas: List<Jogatina> = emptyList()): List<Evento> {
        val porId = jogos.associateBy { it.id }
        val e = ArrayList<Evento>()
        for (j in jogos) {
            if (j.infinito) continue      // de um jogo infinito, o diário só conta as jogatinas
            if (j.comecou != null && j.comecou != j.terminou) e += Evento(j.comecou, "started", j)
            if (j.terminou != null && (j.situacao == "played" || j.situacao == "dropped")) e += Evento(j.terminou, if (j.situacao == "played") "finished" else "dropped", j)
            if (j.cem && j.cemEm != null) e += Evento(j.cemEm, "hundred", j)
        }
        for (r in rejogadas) {
            val j = porId[r.jogo]?.takeUnless { it.infinito } ?: continue
            e += Evento(r.terminou ?: r.comecou ?: continue, "replay", j, r)
        }
        val dias = LinkedHashMap<Pair<String, Long>, Long>()
        for (s in jogatinas) dias.merge(s.dia to s.jogo, s.segundos, Long::plus)
        for ((k, segundos) in dias) porId[k.second]?.let { e += Evento(k.first, "session", it, segundos = segundos) }
        return e
    }

    fun diario(t: Tudo, ano: String? = null, tipo: String = "", hoje: LocalDate = Agora.hoje(), esteAno: Boolean = false): Diario {
        val todos = eventos(t.jogos, t.rejogadas, t.jogatinas)
        val este = hoje.year.toString()
        // a tela começa sempre no ano de agora, mesmo que ele ainda esteja em branco
        val anos = (todos.map { it.dia.take(4) } + if (esteAno && todos.isNotEmpty()) listOf(este) else emptyList()).distinct().sortedDescending()
        val escolhido = ano?.takeIf { it in anos } ?: este.takeIf { esteAno && it in anos } ?: anos.firstOrNull() ?: hoje.year.toString()
        val doAno = todos.filter { it.dia.take(4) == escolhido }
        val certo = tipo.takeIf { it in NOMES }.orEmpty()
        val entradas = doAno.filter { certo.isEmpty() || it.tipo == certo }
            .sortedWith(compareByDescending<Evento> { it.dia }.thenBy { ORDEM.getValue(it.tipo) }.thenBy { chave(it.jogo.nome) })
        val meses = doAno.groupBy { it.dia.take(7) }.mapValues { (_, l) ->
            Mes(contar(l.map { it.tipo }), l.sumOf { if (it.tipo == "finished" || it.tipo == "dropped") it.jogo.segundos ?: 0 else it.rejogada?.segundos ?: 0 },
                l.sumOf { if (it.tipo == "session") it.segundos else 0 })
        }
        return Diario(anos, escolhido, certo, entradas, meses, contar(doAno.map { it.tipo }))
    }

    fun resumoDoMes(c: Map<String, Int>, segundos: Long, jogado: Long = 0): String = buildList {
        c["finished"]?.let { add(plural(it, "zerado", "zerados")) }
        c["hundred"]?.let { add("$it com 100%") }
        c["replay"]?.let { add(plural(it, "rejogada", "rejogadas")) }
        c["dropped"]?.let { add(plural(it, "abandonado", "abandonados")) }
        c["started"]?.let { add(plural(it, "começado", "começados")) }
        if (segundos > 0) add(horas(segundos))
        if (jogado > 0) add("${horasExatas(jogado)} jogando")
    }.joinToString(", ")

    // ---------- Retrospectiva ----------
    data class Ano(val ano: String, val zerados: List<Jogo>, val abandonados: List<Jogo>, val comecados: List<Jogo>, val cem: List<Jogo>, val rejogadas: List<Rejogada>, val segundos: Long,
                   val media: Double?, val meses: List<Int>, val melhorMes: Int?, val generos: List<Pair<String, Int>>, val consoles: List<Pair<String, Int>>, val melhores: List<Jogo>,
                   val maisLongo: Jogo?, val maisCurto: Jogo?) {
        val primeiro get() = zerados.firstOrNull()
        val ultimo get() = zerados.lastOrNull()
    }

    fun anosComResumo(t: Tudo) = eventos(t.jogos, t.rejogadas).map { it.dia.take(4) }.distinct().sortedDescending()

    fun ano(jogos: List<Jogo>, rejogadas: List<Rejogada>, ano: String): Ano {
        val zerados = jogos.filter { it.situacao == "played" && it.terminou?.take(4) == ano }.sortedWith(compareBy({ it.terminou }, { chave(it.nome) }))
        val abandonados = jogos.filter { it.situacao == "dropped" && it.terminou?.take(4) == ano }
        val denovo = rejogadas.filter { (it.terminou ?: it.comecou)?.take(4) == ano }
        val notas = zerados.mapNotNull { it.nota }
        val meses = MutableList(12) { 0 }
        for (j in zerados) meses[j.terminou!!.substring(5, 7).toInt() - 1]++
        val comTempo = zerados.filter { it.segundos != null }
        return Ano(ano, zerados, abandonados, jogos.filter { it.comecou?.take(4) == ano }, jogos.filter { it.cem && it.cemEm?.take(4) == ano }, denovo,
            somar(zerados, denovo) + somar(abandonados), if (notas.isEmpty()) null else notas.sum().toDouble() / notas.size, meses,
            if (zerados.isEmpty()) null else meses.indices.maxByOrNull { meses[it] }, maisComuns(zerados.mapNotNull { it.genero }, 5), maisComuns(zerados.mapNotNull { it.console }, 5),
            zerados.filter { it.nota != null }.sortedByDescending { it.terminou }.sortedByDescending { it.nota }.take(5),
            comTempo.maxByOrNull { it.segundos!! }, comTempo.minByOrNull { it.segundos!! })
    }

    // ---------- Mapa de atividade ----------
    data class Dia(val dia: String, val quantos: Int, val nivel: Int, val futuro: Boolean)
    data class Mapa(val semanas: List<List<Dia>>, val meses: List<Pair<Int, String>>, val diasAtivos: Int)

    fun diasComAtividade(t: Tudo): Map<String, Int> {
        val pares = HashSet<Pair<String, Any>>()
        for (j in t.jogos) for (d in listOf(j.comecou, j.terminou, j.cemEm)) if (d != null) pares += d to j.id
        for (r in t.rejogadas) for (d in listOf(r.comecou, r.terminou)) if (d != null) pares += d to r.jogo
        for (a in t.registro) if (a.tipo != "removed") pares += a.dia to (a.jogo ?: a.nome)
        for (s in t.jogatinas) pares += s.dia to s.jogo
        return contar(pares.map { it.first })
    }

    fun mapa(t: Tudo, hoje: LocalDate = Agora.hoje(), quantas: Int = 26): Mapa {
        val dias = diasComAtividade(t)
        val primeiro = hoje.minusDays((hoje.dayOfWeek.value % 7).toLong()).minusWeeks(quantas - 1L)
        val meses = ArrayList<Pair<Int, String>>()
        var ultimo = 0
        val semanas = (0 until quantas).map { s ->
            val mes = primeiro.plusDays(s * 7L + 6).monthValue
            if (mes != ultimo) { meses += s to MESES_CURTOS[mes - 1]; ultimo = mes }
            (0 until 7).map { d ->
                val dia = primeiro.plusDays(s * 7L + d)
                val n = if (dia > hoje) 0 else dias[dia.toString()] ?: 0
                Dia(dataParaLer(dia.toString()), n, when { n == 0 -> 0; n == 1 -> 1; n == 2 -> 2; n <= 4 -> 3; else -> 4 }, dia > hoje)
            }
        }
        return Mapa(semanas, meses, semanas.sumOf { s -> s.count { it.quantos > 0 } })
    }

    // ---------- Fila ----------
    data class SaldoDoMes(val mes: String, val nome: String, val entrou: Int, val saiu: Int)
    data class Saldo(val meses: List<SaldoDoMes>) {
        val entrou get() = meses.sumOf { it.entrou }
        val saiu get() = meses.sumOf { it.saiu }
        val pico get() = maxOf(1, meses.maxOfOrNull { maxOf(it.entrou, it.saiu) } ?: 1)
    }

    fun saldo(t: Tudo, hoje: LocalDate = Agora.hoje(), quantos: Int = 6): Saldo {
        val entrou = HashMap<String, Int>()
        val saiu = HashMap<String, Int>()
        val anotados = HashSet<Long?>()
        for (a in t.registro) {
            val mes = a.dia.take(7)
            val era = a.de in SITUACOES_DA_FILA
            val agora = a.para in SITUACOES_DA_FILA
            if ((a.tipo == "added" && agora) || (a.tipo == "status" && agora && !era)) { entrou.merge(mes, 1, Int::plus); anotados += a.jogo }
            else if ((a.tipo == "status" && era && !agora) || (a.tipo == "removed" && era)) saiu.merge(mes, 1, Int::plus)
        }
        for (j in t.jogos) if (j.naFila && j.id !in anotados) diaLocal(j.criado)?.let { entrou.merge(it.take(7), 1, Int::plus) }
        return Saldo((quantos - 1 downTo 0).map { val m = hoje.withDayOfMonth(1).minusMonths(it.toLong()); val k = m.toString().take(7)
            SaldoDoMes(k, MESES_CURTOS[m.monthValue - 1], entrou[k] ?: 0, saiu[k] ?: 0) })
    }

    /** Jogos em "jogando" que ninguém mexe há tempo: (jogo, dias parado), do mais parado ao menos. */
    fun parados(jogos: List<Jogo>, hoje: LocalDate = Agora.hoje(), dias: Int = DIAS_PARADO): List<Pair<Jogo, Int>> = jogos.filter { it.situacao == "playing" }.mapNotNull { j ->
        val ultimo = listOfNotNull(diaLocal(j.mudado), j.comecou).maxOrNull()
        val parado = diasDesde(ultimo, hoje)?.toInt() ?: 0
        if (parado >= dias) j to parado else null
    }.sortedByDescending { it.second }

    data class NumerosDaFila(val fila: Int, val desejos: Int, val talvez: Int, val quero: Int, val segundos: Long, val comEstimativa: Int, val faixas: Map<String, Int>,
                             val consoles: List<Pair<String, Int>>, val ritmo: Int, val mesesNoRitmo: Int, val maisAntigos: List<Jogo>)

    fun numerosDaFila(jogos: List<Jogo>, hoje: LocalDate = Agora.hoje()): NumerosDaFila {
        val esperando = jogos.filter { it.naFila }
        val ativos = esperando.filter { it.vontade != "someday" }
        val fila = ativos.filter { it.situacao == "backlog" }
        val faixas = contar(ativos.map { Filtros.faixaDeDuracao(it.estimados) })
        val umAno = hoje.minusDays(365).toString()
        val ritmo = jogos.count { it.situacao == "played" && it.terminou.orEmpty() >= umAno }
        return NumerosDaFila(fila.size, ativos.size - fila.size, esperando.size - ativos.size, ativos.count { it.vontade == "high" }, fila.sumOf { it.estimados ?: 0 },
            fila.count { it.estimados != null }, Filtros.DURACAO.keys.associateWith { faixas[it] ?: 0 }, maisComuns(ativos.mapNotNull { it.console }, 8), ritmo,
            if (ritmo > 0 && fila.isNotEmpty()) arredondar(fila.size.toDouble() / ritmo * 12).toInt() else 0, ativos.sortedBy { it.criado }.take(5))
    }

    // ---------- O que jogar agora ----------
    data class Sugestao(val jogo: Jogo, val porque: String, val concorriam: Int)

    private fun resta(j: Jogo): Long? = if (j.estimados != null && j.situacao == "playing" && j.segundos != null) maxOf(j.estimados - j.segundos, 15 * 60L) else j.estimados

    fun concorrentes(jogos: List<Jogo>, de: List<String> = listOf("backlog", "playing"), faixa: String = "", genero: String = "", fora: Set<Long> = emptySet()): List<Jogo> {
        val procurado = chave(genero)
        return jogos.filter { j ->
            j.situacao in de && j.id !in fora && !(j.naFila && j.vontade == "someday") && (faixa.isEmpty() || Filtros.faixaDeDuracao(resta(j)) == faixa) &&
                (procurado.isEmpty() || chave(j.genero) == procurado)
        }
    }

    fun peso(j: Jogo): Double {
        var p = 1.0
        if (j.fila > 0) p += 7 - minOf(j.fila, 5)
        if (j.situacao == "playing") p += 2
        if (j.vontade == "high") p *= 2
        if (j.situacao == "wishlist") p *= 0.5
        return p
    }

    fun porque(j: Jogo, faixa: String, hoje: LocalDate = Agora.hoje()): String {
        if (j.fila > 0) return "Está em ${j.fila}º nos seus próximos."
        if (j.situacao == "playing") return "Você já começou este. Que tal continuar?"
        if (j.vontade == "high") return "Você marcou que quer muito jogar."
        if (faixa.isNotEmpty() && faixa != Filtros.SEM) return "Cabe no tempo que você tem."
        val espera = lerDia(diaLocal(j.criado))?.let { ChronoUnit.DAYS.between(it, hoje) } ?: 0
        return if (espera > 30) "Está ${if (j.situacao == "wishlist") "na lista de desejos" else "na fila"} ${haQuantoTempo(espera)}." else "Saiu no sorteio."
    }

    fun sugerir(jogos: List<Jogo>, de: List<String> = listOf("backlog", "playing"), faixa: String = "", genero: String = "", fora: Set<Long> = emptySet(), sorte: Random = Random): Sugestao? {
        val c = concorrentes(jogos, de, faixa, genero, fora).ifEmpty { return null }
        var alvo = sorte.nextDouble() * c.sumOf(::peso)
        val j = c.firstOrNull { alvo -= peso(it); alvo < 0 } ?: c.last()
        return Sugestao(j, porque(j, faixa), c.size)
    }
}
