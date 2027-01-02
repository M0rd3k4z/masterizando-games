package mg.nucleo

import java.time.LocalDate
import java.time.temporal.ChronoUnit
import kotlin.math.abs
import kotlin.math.exp

/** Quanto se jogou em cada dia, a passagem de ano e a onda do Início. Igual ao regras/linhas.py do computador. */
object Ritmo {
    /** Quanto cada jogo já tinha de tempo no dia 1º de um ano. */
    data class Virada(val limite: LocalDate, val foto: Map<Long, Long>)

    /** Uma semana do ano: os décimos de hora, de que dia a que dia é e com que jogos. */
    data class Semana(val decimos: Int, val faixa: String, val quem: String, val altura: Double)
    data class Ano(val ano: Int, val semanas: List<Semana>, val todas: Int, val dias: List<Int>, val hoje: Int, val estimado: Boolean, val titulo: String, val texto: String)

    private const val SUAVE = .8

    /**
     * A passagem de ano. Na primeira vez que o aplicativo abre num ano novo, guarda quanto cada jogo já tinha de tempo: o que veio antes fica
     * no ano que acabou, e só o que se jogar depois conta no novo.
     */
    fun abrirOAno(b: Banco, hoje: LocalDate = Agora.hoje()): Boolean {
        var visto = Dados.ajuste(b, "ano_aberto").orEmpty()
        if (visto.toIntOrNull()?.let { it >= hoje.year } == true) return false
        if (visto.isEmpty()) {      // dados de uma versão que não anotava o ano: vale o da última vez em que se mexeu num jogo
            val mexido = b.valor("SELECT MAX(updated_at) FROM games")?.toString().orEmpty().take(4)
            if (mexido.toIntOrNull()?.let { it < hoje.year } == true) visto = mexido
        }
        val ano = visto.toIntOrNull()
        b.junto {
            if (ano != null) {
                val limite = LocalDate.of(ano + 1, 1, 1)
                val depois = HashMap<Long, Long>()
                for (v in Dados.jogatinas(b).map(::jogatina)) if (!v.depois && lerDia(v.dia)?.let { it >= limite } == true) depois.merge(v.jogo, v.segundos, Long::plus)
                val foto = LinkedHashMap<String, Long>()
                for (l in b.ler("SELECT id, status, playtime_seconds FROM games")) {
                    val s = l.numero("playtime_seconds") ?: 0
                    if (s != 0L || l["status"] == "playing" || l["status"] == INFINITO) foto["${l.id}"] = maxOf(0, s - (depois[l.id] ?: 0))
                }
                Dados.guardarAjuste(b, "virada_${limite.year}", Json.escrever(foto))
            }
            Dados.guardarAjuste(b, "ano_aberto", hoje.year.toString())
        }
        return true
    }

    fun viradas(b: Banco): List<Virada> = b.ler("SELECT key, value FROM settings WHERE key LIKE 'virada_%'").mapNotNull { l ->
        val ano = l.texto("key").removePrefix("virada_").toIntOrNull() ?: return@mapNotNull null
        val foto = Json.ler(l.texto("value")) as? Map<*, *> ?: return@mapNotNull null
        Virada(LocalDate.of(ano, 1, 1), foto.entries.mapNotNull { (k, v) -> k.toString().toLongOrNull()?.let { id -> (v as? Number)?.let { id to it.toLong() } } }.toMap())
    }.sortedBy { it.limite }

    /** {dia: {jogo: segundos}}. Uma jogatina conta no dia dela; o resto do tempo do jogo é repartido por igual entre o começo e o fim. */
    fun porDia(jogos: List<Jogo>, rejogadas: List<Rejogada>, jogatinas: List<Jogatina>, hoje: LocalDate, passagens: List<Virada> = emptyList()): Map<LocalDate, Map<Long, Double>> {
        val dias = LinkedHashMap<LocalDate, LinkedHashMap<Long, Double>>()
        val vezes = HashMap<Long, ArrayList<Pair<LocalDate?, Long>>>()
        fun por(dia: LocalDate, quem: Long, s: Double) { dias.getOrPut(dia) { LinkedHashMap() }.merge(quem, s, Double::plus) }
        for (v in jogatinas) {
            val dia = lerDia(v.dia)
            if (!v.depois) vezes.getOrPut(v.jogo) { ArrayList() } += dia to v.segundos      // o pós-zeramento conta no dia dele, mas não está no tempo do jogo
            if (dia != null && dia <= hoje) por(dia, v.jogo, v.segundos.toDouble())
        }
        fun repartir(quem: Long, segundos: Long, de: LocalDate?, ate: LocalDate?) {
            val comeco = de ?: ate ?: return
            if (segundos <= 0 || comeco > hoje) return
            val fim = minOf(maxOf(comeco, ate ?: comeco), hoje)
            val quantos = ChronoUnit.DAYS.between(comeco, fim).toInt() + 1
            for (n in 0 until quantos) por(comeco.plusDays(n.toLong()), quem, segundos.toDouble() / quantos)
        }
        for (j in jogos) {
            val total = j.segundos ?: 0
            var comeco = lerDia(j.comecou)
            // num infinito sem a data do começo, o tempo não medido não é de dia nenhum: fica só no total dele
            val fim = lerDia(j.terminou) ?: if (j.situacao == "playing" || (j.infinito && comeco != null)) hoje else null
            var antes = 0L
            val dele = vezes[j.id].orEmpty()
            for (v in passagens) {
                val foto = v.foto[j.id] ?: continue
                val inicio = comeco
                if (v.limite > hoje || (inicio != null && inicio >= v.limite) || (fim != null && fim < v.limite)) continue
                val ate = minOf(foto, total)
                val anotado = dele.sumOf { (dia, s) -> if (dia != null && dia < v.limite && (antes == 0L || inicio == null || dia >= inicio)) s else 0L }
                repartir(j.id, ate - antes - anotado, inicio, v.limite.minusDays(1))
                comeco = v.limite
                antes = ate
            }
            val inicio = comeco
            val anotado = dele.sumOf { (dia, s) -> if (antes == 0L || dia == null || inicio == null || dia >= inicio) s else 0L }
            repartir(j.id, total - antes - anotado, inicio, fim)
        }
        for (r in rejogadas) repartir(r.jogo, r.segundos ?: 0, lerDia(r.comecou), lerDia(r.terminou))
        return dias
    }

    /** Soma números quebrados sem perder as migalhas, como o computador faz. */
    internal fun somar(valores: Iterable<Double>): Double {
        var total = 0.0
        var sobra = 0.0
        for (x in valores) {
            val t = total + x
            sobra += if (abs(total) >= abs(x)) (total - t) + x else (x - t) + total
            total = t
        }
        return if (sobra != 0.0) total + sobra else total
    }

    /** {jogo: segundos jogados naquele ano}. Um jogo que atravessa o ano conta um pedaço em cada um. */
    fun horasDoAno(t: Tudo, ano: String): Map<Long, Long> {
        val soma = LinkedHashMap<Long, Double>()
        for ((dia, quem) in t.porDia) if (dia.year.toString() == ano) for ((j, s) in quem) soma.merge(j, s, Double::plus)
        return soma.filterValues { it >= 1 }.mapValues { arredondar(it.value) }
    }

    /** O valor num ponto da linha, arredondado pelos vizinhos. Nas pontas, a primeira e a última semana se repetem. */
    fun suave(valores: List<Int>, lugar: Double, largura: Double = SUAVE): Double {
        var soma = 0.0
        var peso = 0.0
        for (i in (lugar - 3 * largura).toInt() - 1..(lugar + 3 * largura).toInt() + 1) {
            val d = (lugar - i) / largura
            val perto = exp(-d * d)
            peso += perto
            soma += perto * valores[i.coerceIn(0, valores.size - 1)]
        }
        return soma / peso
    }

    private fun faixa(a: LocalDate, b: LocalDate): String = when {
        a.isEqual(b) -> "${a.dayOfMonth} de ${MESES_CURTOS[a.monthValue - 1]}"
        a.monthValue == b.monthValue -> "${a.dayOfMonth} a ${b.dayOfMonth} de ${MESES_CURTOS[b.monthValue - 1]}"
        else -> "${a.dayOfMonth} de ${MESES_CURTOS[a.monthValue - 1]} a ${b.dayOfMonth} de ${MESES_CURTOS[b.monthValue - 1]}"
    }

    private fun frase(dias: Map<LocalDate, Double>, ano: Int, hoje: LocalDate, estimado: Boolean): Pair<String, String> {
        val soma = LinkedHashMap<Int, Double>()
        for ((dia, s) in dias) soma.merge(dia.monthValue, s, Double::plus)
        val deste = ano == hoje.year
        val maior = soma.entries.maxByOrNull { it.value }
        if (maior == null || maior.value < 60) return if (deste) "O seu $ano de jogos começa agora." to "As horas que você jogar aparecem aqui, semana a semana." else "" to ""
        val nome = MESES[maior.key - 1].replaceFirstChar { it.uppercase() }
        val quanto = (if (estimado) "cerca de " else "") + horasDe(maior.value)
        val titulo = if (deste && hoje.monthValue == 1) "$nome: $quanto de jogo até agora."
            else "$nome ${if (deste && maior.key == hoje.monthValue) "já é" else "foi"} o mês em que você mais jogou: $quanto."
        return titulo to if (estimado) "Horas por semana. Sem cronômetro, o tempo do jogo é dividido entre os dias dele." else "Horas por semana, contadas pelo cronômetro."
    }
    private fun horasDe(s: Double) = if (s < 3600) "${maxOf(1, arredondar(s / 60))}min" else "${arredondar(s / 3600)}h"

    fun ano(t: Tudo, ano: Int): Ano {
        val hoje = t.hoje
        val primeiro = LocalDate.of(ano, 1, 1)
        val ultimo = LocalDate.of(ano, 12, 31)
        val dias = LinkedHashMap<LocalDate, Double>()
        for ((dia, quem) in t.porDia) if (dia in primeiro..ultimo) dias[dia] = somar(quem.values)
        val soma = HashMap<LocalDate, Double>()
        val quem = HashMap<LocalDate, LinkedHashMap<Long, Double>>()
        for ((dia, s) in dias) {
            val segunda = dia.minusDays(dia.dayOfWeek.value - 1L)
            soma.merge(segunda, s, Double::plus)
            for ((j, parte) in t.porDia.getValue(dia)) quem.getOrPut(segunda) { LinkedHashMap() }.merge(j, parte, Double::plus)
        }
        val antes = primeiro.minusDays(primeiro.dayOfWeek.value - 1L)
        val todas = (ChronoUnit.DAYS.between(antes, ultimo) / 7).toInt() + 1
        val feitas = minOf(todas, maxOf(1, Math.floorDiv(ChronoUnit.DAYS.between(antes, hoje), 7L).toInt() + 1))
        val segundas = (0 until feitas).map { antes.plusWeeks(it.toLong()) }
        val decimos = segundas.map { arredondar((soma[it] ?: 0.0) / 360).toInt() }
        val pontos = decimos.indices.map { suave(decimos, it.toDouble()) }
        val pico = pontos.maxOrNull()?.takeIf { it > 0 } ?: 1.0
        fun jogados(s: LocalDate): String {
            val l = quem[s].orEmpty().entries.sortedByDescending { it.value }.map { t.porId[it.key]?.nome.orEmpty() }
            return juntarPalavras(l.take(2) + if (l.size > 2) listOf("mais ${l.size - 2}") else emptyList())
        }
        val medido = t.jogatinas.filter { it.dia.take(4) == ano.toString() }.sumOf { it.segundos }
        val estimado = somar(dias.values) > medido * 1.1
        val (titulo, texto) = if (t.jogos.isEmpty()) "" to "" else frase(dias, ano, hoje, estimado)
        return Ano(ano, segundas.mapIndexed { n, s -> Semana(decimos[n], faixa(maxOf(s, primeiro), minOf(s.plusDays(6), ultimo)), jogados(s), pontos[n] / pico) }, todas,
            (0 until ultimo.dayOfYear).map { arredondar((dias[primeiro.plusDays(it.toLong())] ?: 0.0) / 360).toInt() }, if (ano == hoje.year) hoje.dayOfYear - 1 else -1, estimado, titulo, texto)
    }
}
