package mg.nucleo

import java.math.BigDecimal
import java.math.RoundingMode
import java.security.MessageDigest
import java.text.Normalizer
import java.time.DateTimeException
import java.time.Instant
import java.time.LocalDate
import java.time.OffsetDateTime
import java.time.ZoneId
import java.time.temporal.ChronoUnit
import java.util.concurrent.ConcurrentHashMap
import kotlin.math.pow

/** Algo que não pode ser feito, com a mensagem pronta para a pessoa ler. */
class Aviso(mensagem: String) : Exception(mensagem)

/** Arredonda como o computador: na metade exata, vai para o par (2,5 vira 2). */
fun arredondar(x: Double): Long = BigDecimal(x).setScale(0, RoundingMode.HALF_EVEN).toLong()

// ---------- Comparação de textos ----------
private val ESPACOS = Regex("[\\s\\u001c-\\u001f\\u0085\\u00a0]+")
fun palavras(texto: String): List<String> = texto.split(ESPACOS).filter { it.isNotEmpty() }
fun limpo(texto: String?): String = palavras(texto.orEmpty()).joinToString(" ")

private class Lembrar(private val conta: (String) -> String) : (String?) -> String {
    private val guardado = ConcurrentHashMap<String, String>()
    override fun invoke(texto: String?): String {
        val t = texto.orEmpty()
        return guardado[t] ?: conta(t).also { if (guardado.size < 32768) guardado[t] = it }
    }
}

private fun marca(ponto: Int) = when (Character.getType(ponto).toByte()) {
    Character.NON_SPACING_MARK, Character.COMBINING_SPACING_MARK, Character.ENCLOSING_MARK -> true
    else -> false
}

private inline fun String.pontos(fazer: (Int) -> Unit) {
    var i = 0
    while (i < length) {
        val p = codePointAt(i)
        fazer(p)
        i += Character.charCount(p)
    }
}

/** Minúsculas para comparar: "ß" e "ss" são iguais, como no computador. */
private fun minusculas(texto: String) = texto.replace("ß", "ss").replace("ẞ", "ss").lowercase(java.util.Locale.ROOT).replace('ς', 'σ')

fun semAcento(texto: String): String = buildString {
    Normalizer.normalize(texto, Normalizer.Form.NFKD).pontos { if (!marca(it)) appendCodePoint(it) }
}

private fun palavrasDoNome(texto: String): List<String> {
    val sem = StringBuilder()
    var latina = false
    Normalizer.normalize(texto, Normalizer.Form.NFKD).pontos { p ->
        if (marca(p)) {
            if (!latina) sem.appendCodePoint(p)
        } else {
            latina = p < 0x250
            sem.appendCodePoint(p)
        }
    }
    val junto = minusculas(Normalizer.normalize(sem, Normalizer.Form.NFC))
    return palavras(buildString { junto.pontos { if (Character.isLetterOrDigit(it) || Character.getType(it) == Character.LETTER_NUMBER.toInt() || Character.getType(it) == Character.OTHER_NUMBER.toInt() || marca(it)) appendCodePoint(it) else append(' ') } })
}

private val ELES = Regex("(?<![\\p{L}\\p{N}_])[lL]{2,3}(?![\\p{L}\\p{N}_])")
private fun elesParaUm(texto: String) = ELES.replace(texto) { "I".repeat(it.value.length) }

/** Compara categorias: sem acento, sem maiúsculas, espaços normalizados. */
val chave: (String?) -> String = Lembrar { limpo(minusculas(semAcento(it))) }

/** Compara nomes de jogos: ignora acento, pontuação e espaços. */
val chaveDoNome: (String?) -> String = Lembrar {
    val t = elesParaUm(it)
    palavrasDoNome(t).joinToString("").ifEmpty { limpo(minusculas(t)) }
}

private val ROMANOS = mapOf("ii" to "2", "iii" to "3", "iv" to "4", "vi" to "6", "vii" to "7", "viii" to "8", "ix" to "9")

/** Busca por nome: além do de cima, "II" e "2" se encontram. */
val chaveDaBusca: (String?) -> String = Lembrar { palavrasDoNome(elesParaUm(it)).joinToString("") { p -> ROMANOS[p] ?: p } }

private val FORA_DO_BASICO = Regex("[^a-z0-9]")
val solta: (String?) -> String = Lembrar { FORA_DO_BASICO.replace(chave(it), "") }

fun oficial(valor: String?, opcoes: Iterable<String>): String? {
    val v = limpo(valor).ifEmpty { return null }
    val procurada = chave(v)
    return opcoes.firstOrNull { chave(it) == procurada } ?: v
}

fun juntarSemRepetir(base: Iterable<String>, mais: Iterable<String?>): List<String> {
    val tudo = base.toMutableList()
    val vistas = tudo.mapTo(HashSet()) { chave(it) }
    for (item in mais) limpo(item).let { if (it.isNotEmpty() && vistas.add(chave(it))) tudo += it }
    return tudo
}

// ---------- Gênero e subgênero ----------
data class Listas(val consoles: List<String>, val generos: List<String>, val tipos: Map<String, List<String>>)

fun listasPadrao(consoles: List<String> = CORES_DOS_CONSOLES.keys.toList()) = Listas(consoles, GENEROS.keys.toList(), GENEROS)

private fun escolher(opcoes: Iterable<String>, valor: String?): String? {
    val procurada = solta(valor).ifEmpty { return null }
    return opcoes.firstOrNull { solta(it) == procurada }
}

private val antigos by lazy { PARES_ANTIGOS.entries.associate { (g, tipos) -> solta(g) to tipos.entries.associate { (t, par) -> (if (t == "*") "*" else solta(t)) to par } } }
private val apelidosDeGenero by lazy { APELIDOS_DE_GENERO.entries.associate { solta(it.key) to it.value } }
private val apelidosDeSubgenero by lazy { APELIDOS_DE_SUBGENERO.entries.associate { solta(it.key) to it.value } }

fun subgeneroEm(genero: String?, valor: String?, tipos: Map<String, List<String>>): String? {
    val opcoes = juntarSemRepetir(tipos[genero].orEmpty(), GENEROS[genero].orEmpty())
    escolher(opcoes, valor)?.let { return it }
    return if (valor.isNullOrEmpty()) null else apelidosDeSubgenero[solta(valor)]?.let { escolher(opcoes, it) }
}

/** Leva (gênero, tipo) de qualquer versão ou planilha para a lista padrão; o que não tem equivalente fica como está. */
fun converterGenero(generoDado: String?, subgeneroDado: String?, tipos: Map<String, List<String>> = emptyMap()): Pair<String?, String?> {
    val genero = limpo(generoDado).ifEmpty { null }
    val sub = limpo(subgeneroDado).ifEmpty { null }
    if (genero == null) {
        val apelido = sub?.let { apelidosDeGenero[solta(it)] }
        return if (apelido?.second != null) apelido else null to sub
    }
    val padrao = escolher(juntarSemRepetir(tipos.keys, GENEROS.keys), genero)
    if (padrao != null) {
        if (sub == null) return padrao to null
        subgeneroEm(padrao, sub, tipos)?.let { return padrao to it }
    }
    val antigo = antigos[solta(genero)]
    if (antigo != null && sub != null) antigo[solta(sub)]?.let { return it }
    val (alvo, reserva) = antigo?.get("*") ?: if (padrao != null) padrao to null else apelidosDeGenero[solta(genero)] ?: return genero to sub
    if (sub == null) return alvo to reserva
    return alvo to (subgeneroEm(alvo, sub, tipos) ?: reserva ?: sub)
}

// ---------- Cores ----------
private fun claridade(cor: String): Double {
    val c = cor.removePrefix("#")
    val l = (0..2).map { c.substring(it * 2, it * 2 + 2).toInt(16) / 255.0 }.map { if (it <= 0.04045) it / 12.92 else ((it + 0.055) / 1.055).pow(2.4) }
    return 0.2126 * l[0] + 0.7152 * l[1] + 0.0722 * l[2]
}

fun letraSobre(cor: String): String = claridade(cor).let { if ((it + 0.05) / 0.05 >= 1.05 / (it + 0.05)) "#000000" else "#FFFFFF" }

private val coresGuardadas = ConcurrentHashMap<String, String>()
private val coresPorChave by lazy { CORES_DOS_CONSOLES.entries.reversed().associate { chave(it.key) to it.value } }
fun corDoConsole(nome: String?): String {
    if (nome.isNullOrEmpty()) return "#3B4150"
    return coresGuardadas.getOrPut(nome) {
        val procurada = chave(nome)
        coresPorChave[procurada] ?: CORES_DE_RESERVA[(MessageDigest.getInstance("MD5").digest(procurada.toByteArray())[0].toInt() and 255) % CORES_DE_RESERVA.size]
    }
}

fun nomeDaNota(nota: Int?) = NOTAS[nota]?.first.orEmpty()
fun corDaNota(nota: Int?) = NOTAS[nota]?.second ?: "#3B4150"
fun corDaDificuldade(codigo: String?) = DIFICULDADES[codigo]?.second ?: "#3B4150"

// ---------- Tempo jogado e datas ----------
const val MAXIMO_DE_SEGUNDOS = 99_999L * 3600
private val SO_NUMERO = Regex("\\d+(?:[.,]\\d+)?")
private val HORA_E_MINUTO = Regex("(\\d+)\\s*h\\s*(\\d{1,2})")
private val UNIDADES = Regex("(?:(\\d+)\\s*h(?:oras?|rs?)?)?\\s*(?:(\\d+)\\s*m(?:in(?:utos?)?)?)?\\s*(?:(\\d+)\\s*s(?:eg(?:undos?)?)?)?")

class Invalido(texto: String) : Exception(texto)

private fun numero(t: String): Long = t.toLongOrNull()?.takeIf { it <= 10_000_000_000 } ?: throw Invalido(t)

/** O que a pessoa digitou (69:48:09, 1:17, 1h17, 45min, 2,5) em segundos. Vazio devolve null. */
fun lerDuracao(texto: String?): Long? {
    val t = texto.orEmpty().replace('\u00a0', ' ').trim().lowercase()
    if (t.isEmpty()) return null
    val total: Long
    if (':' in t) {
        val partes = t.split(":").map { it.trim() }
        if (partes.size !in 2..3 || partes.any { p -> p.isEmpty() || p.any { it !in '0'..'9' } }) throw Invalido(t)
        val (h, m) = partes.map(::numero)
        val s = partes.getOrNull(2)?.let(::numero) ?: 0
        if (m > 59 || s > 59) throw Invalido(t)
        total = h * 3600 + m * 60 + s
    } else if (SO_NUMERO.matches(t)) {
        total = arredondar(t.replace(',', '.').toDouble().also { if (it > 1e9) throw Invalido(t) } * 3600)
    } else {
        val curto = HORA_E_MINUTO.matchEntire(t)
        if (curto != null) {
            val m = numero(curto.groupValues[2])
            if (m > 59) throw Invalido(t)
            total = numero(curto.groupValues[1]) * 3600 + m * 60
        } else {
            val g = UNIDADES.matchEntire(t)?.groupValues?.drop(1) ?: throw Invalido(t)
            if (g.all { it.isEmpty() }) throw Invalido(t)
            val (h, m, s) = g.map { if (it.isEmpty()) 0 else numero(it) }
            total = h * 3600 + m * 60 + s
        }
    }
    if (total > MAXIMO_DE_SEGUNDOS) throw Invalido(t)
    return total.takeIf { it > 0 }
}

private fun dois(n: Long) = n.toString().padStart(2, '0')

/** Para ler: 69h 48min, 2h, 37min, 45s. */
fun duracao(segundos: Long?): String {
    if (segundos == null || segundos == 0L) return ""
    if (segundos < 60) return "${segundos}s"
    val minutos = arredondar(segundos / 60.0)
    val h = minutos / 60
    val m = minutos % 60
    return if (h > 0 && m > 0) "${h}h ${dois(m)}min" else if (h > 0) "${h}h" else "${m}min"
}

/** Para editar, igual ao da planilha: 69:48:09. */
fun horasExatas(segundos: Long?): String =
    if (segundos == null || segundos == 0L) "" else "${segundos / 3600}:${dois(segundos % 3600 / 60)}:${dois(segundos % 60)}"

/** Duração estimada, sempre aproximada: ≈ 12h, ≈ 1h 30min. */
fun estimativa(segundos: Long?): String =
    if (segundos == null || segundos == 0L) "" else if (segundos >= 36000) "≈ ${arredondar(segundos / 3600.0)}h" else "≈ " + duracao(segundos)

/** Total de horas para números grandes: 312h, 5h, 40min. */
fun horas(segundos: Long?): String =
    if (segundos == null || segundos == 0L) "0h" else if (segundos < 3600) "${maxOf(1, arredondar(segundos / 60.0))}min" else "${arredondar(segundos / 3600.0)}h"

fun dataParaLer(iso: String?): String {
    if (iso.isNullOrEmpty()) return ""
    val p = iso.take(10).split("-")
    return if (p.size == 3) p.reversed().joinToString("/") else iso
}

private val DATA_ISO = Regex("(\\d{4})-(\\d{1,2})-(\\d{1,2})")
private val DATA_BR = Regex("(\\d{1,2})[/.\\-](\\d{1,2})[/.\\-](\\d{2}|\\d{4})")
private val DATA_JUNTA = Regex("(\\d{2})(\\d{2})(\\d{4})")

/** Data digitada em AAAA-MM-DD. Aceita 07/11/2026, 7/11/26, 07112026, 2026-11-07 e "hoje". */
fun lerData(texto: String?, hoje: LocalDate = LocalDate.now()): String? {
    val t = palavras(texto.orEmpty()).joinToString("")
    if (t.isEmpty()) return null
    if (chave(t) in setOf("hoje", "today")) return hoje.toString()
    val iso = DATA_ISO.matchEntire(t)?.groupValues
    val br = (DATA_BR.matchEntire(t) ?: DATA_JUNTA.matchEntire(t))?.groupValues
    val ano: Int
    val mes: Int
    val dia: Int
    if (iso != null) {
        ano = iso[1].toInt(); mes = iso[2].toInt(); dia = iso[3].toInt()
    } else if (br != null) {
        dia = br[1].toInt(); mes = br[2].toInt()
        ano = br[3].toInt().let { if (br[3].length == 2) it + (if (it <= hoje.year % 100 + 1) 2000 else 1900) else it }
    } else throw Invalido(t)
    val data = try { LocalDate.of(ano, mes, dia) } catch (e: DateTimeException) { throw Invalido(t) }
    if (data.year !in 1950..2100) throw Invalido(t)
    return data.toString()
}

fun numeroComVirgula(valor: Double, casas: Int = 1): String = BigDecimal(valor).setScale(casas, RoundingMode.HALF_EVEN).toPlainString().replace('.', ',')

fun plural(n: Int, um: String, varios: String) = "$n ${if (n == 1) um else varios}"

fun juntarPalavras(p: List<String>): String = if (p.size < 2) p.joinToString("") else p.dropLast(1).joinToString(", ") + " e " + p.last()

fun haQuantoTempo(dias: Long?): String = when {
    dias == null -> ""
    dias <= 0 -> "hoje"
    dias == 1L -> "ontem"
    dias < 14 -> "há $dias dias"
    dias < 60 -> "há ${dias / 7} semanas"
    dias < 365 -> "há ${dias / 30} meses"
    dias / 365 == 1L -> "há 1 ano"
    else -> "há ${dias / 365} anos"
}

fun lerDia(iso: String?): LocalDate? = try { iso?.takeIf { it.length >= 10 }?.let { LocalDate.parse(it.substring(0, 10)) } } catch (e: DateTimeException) { null }

fun diasDesde(iso: String?, hoje: LocalDate = LocalDate.now()): Long? = lerDia(iso)?.let { ChronoUnit.DAYS.between(it, hoje) }

fun lerInstante(texto: String?): Instant? {
    val t = texto?.trim()?.replace(' ', 'T').orEmpty()
    return try {
        OffsetDateTime.parse(t).toInstant()
    } catch (e: DateTimeException) {
        try { java.time.LocalDateTime.parse(t).atZone(ZoneId.systemDefault()).toInstant() } catch (e: DateTimeException) { lerDia(t)?.takeIf { t.length == 10 }?.atStartOfDay(ZoneId.systemDefault())?.toInstant() }
    }
}

/** O dia, neste aparelho, de um instante guardado em UTC. */
fun diaLocal(instante: String?, reserva: String? = null): String? {
    lerInstante(instante)?.let { return it.atZone(ZoneId.systemDefault()).toLocalDate().toString() }
    val t = instante.orEmpty().take(10)
    return if (Regex("\\d{4}-\\d{2}-\\d{2}").matches(t)) t else reserva
}

/** Tudo o que depende de "agora" passa por aqui, para os testes poderem fingir outro dia. */
object Agora {
    @Volatile var instante: () -> Instant = { Instant.now() }
    fun hoje(): LocalDate = instante().atZone(ZoneId.systemDefault()).toLocalDate()
    fun iso(): String = instante().truncatedTo(ChronoUnit.SECONDS).atOffset(java.time.ZoneOffset.UTC).format(java.time.format.DateTimeFormatter.ofPattern("uuuu-MM-dd'T'HH:mm:ss")) + "+00:00"
}
