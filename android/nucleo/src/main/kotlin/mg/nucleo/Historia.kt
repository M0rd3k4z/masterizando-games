package mg.nucleo

import java.time.LocalDate
import java.time.temporal.ChronoUnit

/** Jogos agrupados por um texto (gênero, console, ano), com o tempo e as notas deles. */
class Grupo(val nome: String, val jogos: Int, val segundos: Long, val notas: List<Int>) { val media get() = if (notas.isEmpty()) null else notas.average() }

/** Dos maiores para os menores, sem diferenciar acentos e maiúsculas. */
fun grupos(jogos: List<Jogo>, tempo: (Jogo) -> Long = { it.segundos ?: 0 }, por: (Jogo) -> String?): List<Grupo> {
    val m = LinkedHashMap<String, MutableList<Jogo>>()
    val nomes = HashMap<String, String>()
    for (j in jogos) { val n = por(j) ?: continue; if (n.isEmpty()) continue; val k = chave(n); nomes.putIfAbsent(k, n); m.getOrPut(k) { ArrayList() } += j }
    return m.map { (k, l) -> Grupo(nomes.getValue(k), l.size, l.sumOf(tempo), l.mapNotNull { it.nota }) }.sortedWith(compareBy({ -it.jogos }, { -it.segundos }, { chave(it.nome) }))
}

/** Uma linha de um trecho. `parte` vai de 0 a 1, medida pela maior; `destaque` é aquilo de que a frase fala. */
data class Fato(val nome: String, val valor: String, val parte: Float = 0f, val destaque: Boolean = false, val jogo: Jogo? = null, val extra: String = "")

/** Um trecho da história: a frase com a conclusão e o que a sustenta. Sem dados, não existe (null). */
data class Trecho(val titulo: String, val texto: String = "", val linhas: List<Fato> = emptyList())

data class MesDaHistoria(val nome: String, val ano: String, val top: Boolean, val jogos: List<Jogo>)
data class MesesDaHistoria(val titulo: String, val texto: String, val pico: Int, val meses: List<MesDaHistoria>)
data class NotasDaHistoria(val titulo: String, val texto: String, val comuns: List<Int>, val melhores: List<Jogo>)
data class LinhaDaTabela(val nome: String, val jogos: Int, val parteJogos: Float, val tempo: String, val parteTempo: Float, val topJogos: Boolean, val topTempo: Boolean, val topMedia: Boolean, val media: String)
data class Tabela(val titulo: String, val texto: String, val linhas: List<LinhaDaTabela>)
data class Passagem(val titulo: String, val texto: String, val jogos: List<Pair<Jogo, String>>)
data class ParteDoRecorde(val nome: String, val jogos: List<Jogo>)
data class Recorde(val nome: String, val valor: String, val texto: String, val partes: List<ParteDoRecorde>)
data class Perpetuas(val titulo: String, val texto: String, val grupos: List<Pair<String, List<Recorde>>>)
data class MesDoDiario(val nome: String, val completo: String, val lugar: Int, val marcas: List<String>)
data class DiarioDaHistoria(val titulo: String, val texto: String, val meses: List<MesDoDiario>)

/** Tudo o que as Estatísticas contam de um ano. */
class Livro(val ano: String, val este: Boolean, val anos: List<String>, val abertura: Trecho?, val passagem: Passagem?, val meses: MesesDaHistoria?, val tempo: Trecho?, val notas: NotasDaHistoria?, val adiante: Trecho?,
            val generos: Tabela?, val subgeneros: List<Pair<String, List<Fato>>>, val consoles: Tabela?, val dificuldade: Trecho?, val comecoAoFim: Trecho?, val duracaoNota: Trecho?, val diaSemana: Trecho?, val abandono: Trecho?,
            val fila: Trecho, val saldo: Trecho?, val duracao: Trecho?, val jogos: List<Jogo>, val infinitos: Infinitos.Resumo?, val posZeramento: Trecho?)

/** As frases saem dos dados. Igual ao regras/historia.py do computador: ferramentas/prova.py compara palavra por palavra. */
object Historia {
    private val NUMEROS = mapOf(2 to "Dois", 3 to "Três", 4 to "Quatro", 5 to "Cinco")
    private val PARTES = linkedMapOf("played" to "Zerados", "playing" to "Jogando", "dropped" to "Abandonados", "backlog" to "Na fila", "wishlist" to "Desejados")
    private val DIAS = listOf("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo")

    private fun jogos(n: Int) = plural(n, "jogo", "jogos")
    internal fun porExtenso(s: Long): String = if (s < 3600) plural(maxOf(1, arredondar(s / 60.0)).toInt(), "minuto", "minutos") else plural(arredondar(s / 3600.0).toInt(), "hora", "horas")
    private fun parte(s: Long, total: Long) = if (s < 3600) "São ${porExtenso(s)} de um total de ${porExtenso(total)}." else "São ${arredondar(s / 3600.0)} das suas ${porExtenso(total)}."
    private fun <T> maiores(m: Map<T, Int>): List<T> { val pico = m.values.maxOrNull() ?: 0; return m.filter { it.value == pico && pico > 0 }.keys.toList() }
    private fun maiuscula(t: String) = t.replaceFirstChar { it.uppercase() }
    private fun dia(t: String?) = lerDia(t)
    private fun f(parte: Number, todo: Number) = if (todo.toDouble() == 0.0) 0f else (parte.toDouble() / todo.toDouble()).toFloat()

    // ---------- Um ano ----------
    fun abertura(l: List<Jogo>, segundos: Long, ano: String, meta: Int, hoje: LocalDate): Trecho? {
        val agora = ano == hoje.year.toString()
        val feitos = l.count { it.situacao == "played" }
        val tempo = if (segundos >= 60) "passou ${porExtenso(segundos)} jogando" else ""
        val titulo = if (feitos > 0) "Em $ano, você ${if (agora) "já " else ""}zerou ${jogos(feitos)}${if (tempo.isNotEmpty()) " e $tempo" else ""}."
            else if (tempo.isNotEmpty()) "Em $ano, você $tempo." else if (agora) "$ano está só começando." else return null
        val texto = if (meta > 0 && feitos > meta) "${feitos - meta} a mais que a sua meta de $meta."
            else if (meta > 0 && feitos == meta) "Exatamente a sua meta de $meta."
            else if (meta > 0) (if (agora) "${if (meta - feitos == 1) "Falta" else "Faltam"} ${meta - feitos} para a sua meta de $meta." else "A meta era $meta.")
            else if (feitos == 0) (if (agora) "Nenhum jogo zerado ainda." else "Nenhum jogo zerado nesse ano.") else ""
        return Trecho(titulo, texto)
    }

    fun passagem(l: List<Jogo>, foto: Map<Long, Long>, ano: String): Passagem? {
        val vieram = l.filter { j -> j.id in foto && (j.situacao == "playing" || (!j.naFila && j.terminou?.take(4) == ano)) && (j.comecou ?: "0").take(4) < ano }.sortedByDescending { foto.getValue(it.id) }
        if (vieram.isEmpty()) return null
        val antes = ano.toInt() - 1
        return Passagem("${jogos(vieram.size)} ${if (vieram.size == 1) "veio" else "vieram"} de $antes com você.", "O tempo de antes ficou em $antes. Aqui só contam as horas de $ano.",
            vieram.map { j -> j to foto.getValue(j.id).let { if (it >= 60) "${duracao(it)} antes" else "" } })
    }

    fun meses(l: List<Jogo>, ano: String): MesesDaHistoria? {
        val porMes = LinkedHashMap<String, ArrayList<Jogo>>()
        for (m in 1..12) porMes["$ano-${m.toString().padStart(2, '0')}"] = ArrayList()
        for (j in l.sortedBy { it.terminou.orEmpty() }) if (j.situacao == "played") porMes[j.terminou.orEmpty().take(7)]?.add(j)
        val total = porMes.values.sumOf { it.size }
        if (total == 0) return null
        val quantos = porMes.mapValues { it.value.size }
        val tops = maiores(quantos)
        val nomes = tops.map { MESES[it.substring(5, 7).toInt() - 1] }
        val titulo = if (tops.size > 3 || total == 1) (if (total > 1) "Você zerou jogos em ${quantos.values.count { it > 0 }} meses de $ano." else "Um jogo zerado em $ano.")
            else if (tops.size == 1) "${maiuscula(nomes[0])} foi o mês em que você mais zerou." else "${maiuscula(juntarPalavras(nomes))} foram os meses em que você mais zerou."
        val conta = if (tops.size == 1 && total > 1) "${quantos.getValue(tops[0])} dos $total jogos zerados em $ano. " else ""
        return MesesDaHistoria(titulo, conta + "Cada capa é um jogo, no mês em que você terminou.", quantos.values.max(),
            porMes.entries.mapIndexed { n, (k, x) -> MesDaHistoria(MESES_CURTOS[n], if (n == 0) ano else "", tops.size <= 3 && k in tops, x) })
    }

    /** `tempo`: quanto cada jogo levou dentro do período. */
    fun tempo(l: List<Jogo>, tempo: Map<Long, Long>): Trecho? {
        fun s(j: Jogo) = tempo[j.id] ?: 0
        val ordem = l.filter { s(it) > 0 }.sortedWith(compareBy({ -s(it) }, { chave(it.nome) }))
        if (ordem.isEmpty()) return null
        val total = ordem.sumOf(::s)
        var metade = 0
        var parcial = 0L
        for (j in ordem) { metade++; parcial += s(j); if (parcial * 2 > total) break }
        val titulo: String
        val texto: String
        if (ordem.size < 4) { titulo = "${ordem[0].nome} é o jogo em que você passou mais tempo."; texto = "${duracao(s(ordem[0]))} de ${duracao(total)}."; metade = 1 }
        else if (metade == 1) { titulo = "${ordem[0].nome} levou mais da metade do seu tempo."; texto = parte(parcial, total) }
        else if (metade <= 5) { titulo = "${NUMEROS[metade]} jogos levaram mais da metade do seu tempo."; texto = parte(parcial, total) }
        else { titulo = "O seu tempo se divide entre muitos jogos."; texto = "São ${porExtenso(total)} em ${jogos(ordem.size)}. O mais longo é ${ordem[0].nome}."; metade = 0 }
        val resto = ordem.drop(5)
        val doResto = resto.sumOf(::s)
        val muitos = doResto > 2 * s(ordem[0])      // aí a barra dos outros esmagaria as que interessam: fica só o número
        val maior = if (muitos) s(ordem[0]) else maxOf(s(ordem[0]), doResto)
        return Trecho(titulo, texto, ordem.take(5).mapIndexed { n, j -> Fato(j.nome, duracao(s(j)), f(s(j), maior), n < metade, j) } +
            if (resto.isEmpty()) emptyList() else listOf(Fato(if (resto.size > 1) "Os outros ${resto.size} jogos" else "O outro jogo", duracao(doResto), if (muitos) 0f else f(doResto, maior))))
    }

    fun notas(l: List<Jogo>): NotasDaHistoria? {
        val com = l.filter { it.nota != null }
        if (com.isEmpty()) return null
        val quantos = Resumos.contar(com.map { it.nota!! })
        var tops = maiores(quantos).sorted()
        val media = numeroComVirgula(com.sumOf { it.nota!! }.toDouble() / com.size)
        val pico = quantos.getValue(tops[0])
        val titulo: String
        val texto: String
        if (com.size == 1 || pico == 1) { titulo = "A sua nota média é $media."; texto = "Você deu nota a ${jogos(com.size)}."; tops = emptyList() }
        else if (tops.size == 1) { titulo = "A nota que você mais dá é ${tops[0]} (${nomeDaNota(tops[0])})."; texto = "Ela foi para $pico dos ${com.size} jogos com nota. A sua média é $media." }
        else if (tops.size <= 3) { titulo = "As notas que você mais dá são ${juntarPalavras(tops.map { "$it" })}."; texto = "Cada uma foi para $pico jogos. A sua média é $media." }
        else { titulo = "A sua nota média é $media."; texto = "As notas se espalham bem entre ${jogos(com.size)}."; tops = emptyList() }
        return NotasDaHistoria(titulo, texto, tops, com.sortedWith(compareBy({ -it.nota!! }, { -(it.segundos ?: 0) }, { chave(it.nome) })).take(5))
    }

    private fun espera(q: Resumos.NumerosDaFila): String {
        if (q.fila == 0) return "A sua fila está vazia."
        if (q.mesesNoRitmo == 0) return "${jogos(q.fila)} esperando na fila."
        val quanto = if (q.mesesNoRitmo >= 24) "uns ${arredondar(q.mesesNoRitmo / 12.0)} anos" else if (q.mesesNoRitmo > 1) "uns ${q.mesesNoRitmo} meses" else "cerca de 1 mês"
        return "${jogos(q.fila)} na fila: no seu ritmo, $quanto."
    }

    fun adiante(l: List<Jogo>, q: Resumos.NumerosDaFila, ano: String): Trecho? {
        if (l.isEmpty()) return null
        val quantos = Resumos.contar(l.map { it.situacao })
        val ritmo = if (q.ritmo > 0 && q.fila > 0) "Você zerou ${q.ritmo} nos últimos 12 meses. " else ""
        return Trecho(espera(q), ritmo + "A barra mostra os jogos de $ano, com a fila.", PARTES.mapNotNull { (k, nome) -> quantos[k]?.let { Fato(nome, "$it", f(it, l.size), extra = k) } })
    }

    // ---------- Gêneros e consoles ----------
    private fun melhorMedia(g: List<Grupo>): Grupo? {
        val aptos = g.filter { it.notas.size >= 2 }.sortedByDescending { it.media }
        return if (aptos.size < 2 || numeroComVirgula(aptos[0].media!!) == numeroComVirgula(aptos[1].media!!)) null else aptos[0]
    }
    private fun tabela(titulo: String, g: List<Grupo>, texto: String): Tabela {
        val maisJogos = maxOf(1, g.maxOf { it.jogos })
        val maisTempo = maxOf(1L, g.maxOf { it.segundos })
        val melhor = melhorMedia(g)
        return Tabela(titulo, texto, g.map { LinhaDaTabela(it.nome, it.jogos, f(it.jogos, maisJogos), duracao(it.segundos), f(it.segundos, maisTempo), it.jogos == maisJogos, it.segundos == maisTempo, it === melhor, it.media?.let { m -> numeroComVirgula(m) }.orEmpty()) })
    }
    private fun explicar(g: List<Grupo>, de: String) = (melhorMedia(g)?.let { "Entre os que têm duas notas ou mais, a melhor média é a $de ${it.nome}: ${numeroComVirgula(it.media!!)}. " } ?: "") + "Contam só os jogos zerados."

    fun generos(g: List<Grupo>): Tabela? {
        if (g.isEmpty()) return null
        val tops = g.filter { it.jogos == g[0].jogos }.map { it.nome }
        val demorado = g.maxBy { it.segundos }
        val tem = demorado.segundos > 0
        val titulo = if (g.size == 1) "Até agora, você só zerou jogos de ${tops[0]}."
            else if (tops.size > 2) "Você zera de tudo um pouco." + if (tem) " ${demorado.nome} levou mais tempo." else ""
            else (if (tops.size == 1) "${tops[0]} é o que você mais zera" else "${tops[0]} e ${tops[1]} são os que você mais zera") +
                if (!tem) "." else if (demorado.nome in tops) (if (tops.size == 1) " e também o que levou mais tempo." else ". ${demorado.nome} levou mais tempo.") else ", mas ${demorado.nome} levou mais tempo."
        return tabela(titulo, g, explicar(g, "de"))
    }

    fun consoles(g: List<Grupo>): Tabela? {
        if (g.isEmpty()) return null
        val tops = g.filter { it.jogos == g[0].jogos }.map { it.nome }
        val titulo = if (g.size == 1) "Tudo o que você zerou foi no mesmo lugar: ${tops[0]}." else if (tops.size == 1) "${tops[0]} é onde você mais zera: ${g[0].jogos} de ${g.sumOf { it.jogos }} jogos."
            else if (tops.size == 2) "${tops[0]} e ${tops[1]} são onde você mais zera." else "Você zerou jogos em ${g.size} consoles diferentes."
        return tabela(titulo, g, explicar(g, "do"))
    }

    fun anos(l: List<Jogo>): Tabela? {
        val g = grupos(l.filter { it.situacao == "played" }) { it.terminou?.take(4) }
        if (g.size < 2) return null
        val ordem = g.sortedByDescending { it.nome }
        val pico = ordem.maxOf { it.jogos }
        val tops = ordem.filter { it.jogos == pico }.map { it.nome }
        return tabela(if (tops.size == 1) "${tops[0]} foi o ano em que você mais zerou." else "${juntarPalavras(tops.sorted())} empatam como os anos em que você mais zerou.", ordem, "Pela data em que você terminou cada jogo.")
    }

    fun dificuldade(l: List<Jogo>): Trecho? {
        val quantos = Resumos.contar(l.mapNotNull { it.dificuldade }.filter { it in DIFICULDADES })
        if (quantos.isEmpty()) return null
        val ordem = DIFICULDADES.keys.reversed()      // da mais fácil para a mais difícil
        val tops = maiores(quantos)
        val pico = quantos.values.max()
        val nomes = ordem.filter { it in tops }.map { DIFICULDADES.getValue(it).first }
        return Trecho(if (tops.size == 1) "${nomes[0]} é a dificuldade mais comum: $pico de ${jogos(quantos.values.sum())}." else "${juntarPalavras(nomes)} são as dificuldades mais comuns.",
            "Da mais fácil para a mais difícil, nos jogos em que você anotou.", ordem.map { Fato("${DIFICULDADES.getValue(it).first} ($it)", "${quantos[it] ?: 0}", f(quantos[it] ?: 0, pico), it in tops) })
    }

    // ---------- Fila ----------
    fun fila(q: Resumos.NumerosDaFila): Trecho = Trecho(espera(q), listOfNotNull(
        if (q.desejos > 0) (if (q.fila > 0) "Há mais ${q.desejos} na lista de desejos." else "Há ${jogos(q.desejos)} na lista de desejos.") else null,
        if (q.quero == 1) "1 é um jogo que você quer muito." else if (q.quero > 1) "${q.quero} são jogos que você quer muito." else null,
        if (q.talvez > 0) "Sem contar ${jogos(q.talvez)} em “talvez um dia”." else null).joinToString(" "))

    fun saldo(s: Resumos.Saldo): Trecho? {
        if (s.entrou == 0 && s.saiu == 0) return null
        val como = if (s.entrou > s.saiu) "A fila está crescendo" else if (s.saiu > s.entrou) "A fila está diminuindo" else "A fila ficou do mesmo tamanho"
        return Trecho("$como: ${if (s.entrou == 1) "entrou" else "entraram"} ${s.entrou} e ${if (s.saiu == 1) "saiu" else "saíram"} ${s.saiu}.", "Nos últimos 6 meses. Um jogo sai da fila quando você começa, zera ou abandona.")
    }

    fun duracaoDaFila(l: List<Jogo>): Trecho? {
        val fila = l.filter { it.situacao == "backlog" && it.vontade != "someday" }
        if (fila.isEmpty()) return null
        val com = fila.filter { it.estimados != null }
        val soma = if (com.isEmpty()) "" else porExtenso(com.sumOf { it.estimados!! })
        val faixas = Resumos.contar(com.map { Filtros.faixaDeDuracao(it.estimados) })
        val pico = faixas.values.maxOrNull() ?: 1
        val titulo = if (com.isEmpty()) "Nenhum jogo da fila tem duração anotada." else if (com.size == fila.size) "Zerar a fila toda levaria cerca de $soma."
            else "${if (com.size * 2 < fila.size) "Só " else ""}${com.size} dos ${fila.size} jogos da fila ${if (com.size == 1) "tem" else "têm"} duração anotada."
        val texto = if (com.isEmpty()) "Anote a duração na página de cada jogo para saber quanto tempo a fila levaria." else if (com.size == fila.size) "" else "Só ${if (com.size == 1) "esse soma" else "esses somam"} cerca de $soma."
        return Trecho(titulo, texto, if (com.isEmpty()) emptyList() else Filtros.DURACAO.filterKeys { it != Filtros.SEM }.map { (k, v) -> Fato(v.nome, "${faixas[k] ?: 0}", f(faixas[k] ?: 0, pico), faixas[k] == pico) })
    }

    // ---------- O seu jeito de jogar ----------
    private class Tamanho(val ate: Double, val nome: String, val frase: String)
    private val TAMANHOS = listOf(Tamanho(2.0, "Até 2h", "até 2 horas"), Tamanho(5.0, "De 2h a 5h", "2 a 5 horas"), Tamanho(10.0, "De 5h a 10h", "5 a 10 horas"), Tamanho(Double.MAX_VALUE, "Mais de 10h", "mais de 10 horas"))

    /** Dias entre começar e terminar, contando os dois; 0 quando não dá para saber. */
    private fun emDias(j: Jogo): Int { val a = dia(j.comecou) ?: return 0; val b = dia(j.terminou) ?: return 0; return if (b < a) 0 else ChronoUnit.DAYS.between(a, b).toInt() + 1 }

    fun doComecoAoFim(l: List<Jogo>): Trecho? {
        val medidos = l.filter { it.situacao == "played" }.map { emDias(it) to it }.filter { it.first > 0 }
        if (medidos.size < 4) return null
        val dias = medidos.map { it.first }.sorted()
        val meio = dias[(dias.size - 1) / 2]
        val faixas = listOf(Triple("No mesmo dia", 1, 1), Triple("Até 1 semana", 2, 7), Triple("Até 1 mês", 8, 31), Triple("Mais de 1 mês", 32, Int.MAX_VALUE))
        val quantos = faixas.map { (_, a, b) -> dias.count { it in a..b } }
        val pico = quantos.max()
        val (demorado, jogo) = medidos.maxBy { it.first }
        return Trecho(if (meio == 1) "Metade dos seus jogos você zerou no mesmo dia em que começou." else "Metade dos seus jogos você zerou em até $meio dias.",
            if (demorado > 1) "O mais demorado foi ${jogo.nome}: $demorado dias entre começar e terminar." else "", faixas.mapIndexed { n, x -> Fato(x.first, "${quantos[n]}", f(quantos[n], pico), quantos[n] == pico && quantos.count { it == pico } == 1) })
    }

    fun duracaoENota(l: List<Jogo>): Trecho? {
        val g = List(TAMANHOS.size) { ArrayList<Int>() }
        for (j in l) if (j.situacao == "played" && j.nota != null && j.segundos != null) g[TAMANHOS.indexOfFirst { j.segundos <= it.ate * 3600 }] += j.nota
        val medias = LinkedHashMap<Int, Double>()
        g.forEachIndexed { n, x -> if (x.size >= 3) medias[n] = x.sum().toDouble() / x.size }
        if (medias.size < 2) return null
        val alto = medias.maxBy { it.value }.key
        val baixo = medias.minBy { it.value }.key
        val iguais = medias.getValue(alto) - medias.getValue(baixo) < .5
        return Trecho(if (iguais) "O tamanho do jogo quase não muda a sua nota." else "As suas maiores notas vão para jogos de ${TAMANHOS[alto].frase}.",
            if (iguais) "Nota média por duração." else "Média ${numeroComVirgula(medias.getValue(alto))} em ${g[alto].size} jogos, contra ${numeroComVirgula(medias.getValue(baixo))} nos de ${TAMANHOS[baixo].frase}.",
            medias.map { (n, m) -> Fato("${TAMANHOS[n].nome} (${jogos(g[n].size)})", numeroComVirgula(m), f(m, 11), !iguais && n == alto) })
    }

    fun diaDaSemana(l: List<Jogo>): Trecho? {
        val quantos = Resumos.contar(l.filter { it.situacao == "played" }.mapNotNull { dia(it.terminou)?.dayOfWeek?.value?.minus(1) })
        val total = quantos.values.sum()
        if (total < 5) return null
        val tops = maiores(quantos).sorted()
        val pico = quantos.getValue(tops[0])
        val fim = (quantos[5] ?: 0) + (quantos[6] ?: 0)
        return Trecho(if (tops.size == 1) "${maiuscula(DIAS[tops[0]])} é o dia em que você mais zera: ${jogos(pico)}." else if (tops.size == 2) "${maiuscula(DIAS[tops[0]])} e ${DIAS[tops[1]]} são os dias em que você mais zera." else "Você zera em qualquer dia da semana.",
            if (fim > 0) "No fim de semana, foram $fim de $total." else "Nenhum no fim de semana.", (0..6).map { Fato(DIAS_CURTOS[it], "${quantos[it] ?: 0}", f(quantos[it] ?: 0, pico), tops.size <= 2 && it in tops) })
    }

    fun abandono(l: List<Jogo>): Trecho? {
        val largados = l.filter { it.situacao == "dropped" }
        if (largados.isEmpty()) return null
        val cedo = largados.count { (it.segundos ?: 0) in 1 until 3600 }
        val quando = if (cedo == 0) "" else if (largados.size == 1) " antes de completar 1 hora" else if (cedo > 1) ", $cedo deles antes de completar 1 hora" else ", um deles antes de completar 1 hora"
        val vezes = arredondar(l.count { it.situacao == "played" }.toDouble() / largados.size)
        return Trecho("Você abandonou ${jogos(largados.size)}$quando.", if (vezes >= 2) "Para cada um que largou, zerou $vezes." else "",
            largados.sortedWith(compareBy<Jogo> { it.motivo.isNullOrBlank() }.thenByDescending { dia(it.terminou) ?: LocalDate.MIN }).take(5).map { Fato(it.nome, it.tempo, jogo = it, extra = limpo(it.motivo)) })
    }

    /** As horas jogadas depois de zerar. `tempo`: {jogo: quanto, no período}. */
    fun posZeramento(l: List<Jogo>, tempo: Map<Long, Long>, ano: String): Trecho? {
        fun s(j: Jogo) = tempo[j.id] ?: 0
        val ordem = l.filter { s(it) >= 60 }.sortedWith(compareBy({ -s(it) }, { chave(it.nome) }))
        if (ordem.isEmpty()) return null
        val total = ordem.sumOf(::s)
        val maior = s(ordem[0])
        return Trecho(if (ordem.size == 1) "Depois de zerar ${ordem[0].nome}, você jogou mais ${porExtenso(total)}." else "Você passou ${porExtenso(total)} em ${jogos(ordem.size)} que já tinha zerado.",
            "O pós-zeramento conta nas suas horas de $ano, mas não no tempo que você levou para zerar.",
            ordem.take(8).map { j -> Fato(j.nome, duracao(s(j)), f(s(j), maior), s(j) == maior, j, listOfNotNull(j.segundos?.let { "${duracao(it)} para zerar" }, if (j.cem) "100%" else null).joinToString(", ")) })
    }

    // ---------- As outras telas ----------
    fun metaDoAno(feitos: Int, meta: Int, hoje: LocalDate): String {
        if (meta <= 0) return if (hoje.monthValue == 1) "Quantos jogos você quer zerar em ${hoje.year}?" else ""
        if (feitos > meta) return "Meta batida: você queria zerar $meta e já zerou $feitos."
        if (feitos == meta) return "Meta batida: os $meta jogos que você queria."
        val falta = meta - feitos
        val previsto = arredondar(feitos.toDouble() / hoje.dayOfYear * 365)
        return "${if (falta == 1) "Falta" else "Faltam"} ${jogos(falta)} para a sua meta de $meta." + if (hoje.dayOfYear >= 45 && previsto > feitos) " Nesse ritmo, você fecha o ano com $previsto." else ""
    }

    fun ultimoZerado(l: List<Jogo>, hoje: LocalDate): String =
        l.filter { it.situacao == "played" }.mapNotNull { dia(it.terminou) }.filter { it <= hoje }.maxOrNull()?.let { "o último foi ${haQuantoTempo(ChronoUnit.DAYS.between(it, hoje))}" }.orEmpty()

    /** Os infinitos só contam na aba deles. */
    fun biblioteca(todos: List<Jogo>, situacao: String, q: Resumos.NumerosDaFila, hoje: LocalDate): String {
        val l = if (situacao == INFINITO) todos else todos.filterNot { it.infinito }
        val g = if (situacao.isEmpty()) l else l.filter { it.situacao == situacao }
        if (g.isEmpty()) return ""
        val s = g.sumOf { it.segundos ?: 0 }
        val n = g.size
        return when (situacao) {
            "played" -> "$n zerado${if (n > 1) "s" else ""}" + (if (s > 0) " em ${porExtenso(s)}" else "") + ultimoZerado(l, hoje).let { if (it.isEmpty()) "" else "; $it" } + "."
            "playing" -> "$n em andamento" + if (s > 0) ", ${porExtenso(s)} até agora." else "."
            "dropped" -> "$n abandonado${if (n > 1) "s" else ""}" + g.count { (it.segundos ?: 0) in 1 until 3600 }.let { if (it > 0) ", $it antes de completar 1 hora." else "." }
            "backlog" -> espera(q)
            INFINITO -> "$n infinito${if (n > 1) "s" else ""}" + g.count { it.finalizado }.let { if (it > 0) ", $it finalizado${if (it > 1) "s" else ""}" else "" } + if (s > 0) ", ${porExtenso(s)} até agora." else "."
            "wishlist" -> "${jogos(n)} na lista de desejos" + g.count { it.vontade == "high" }.let { if (it > 0) ", $it que você quer muito." else "." }
            else -> {
                val zerados = l.count { it.situacao == "played" }
                val fila = l.count { it.situacao == "backlog" }
                if (zerados > 0 && fila >= 2 * zerados) "${jogos(n)}. Para cada um que você zerou, ${arredondar(fila.toDouble() / zerados)} esperam na fila."
                else jogos(n) + if (zerados > 0) ", $zerados zerado${if (zerados > 1) "s" else ""}." else "."
            }
        }
    }

    fun diario(d: Resumos.Diario, hoje: LocalDate): DiarioDaHistoria? {
        val quantos = d.meses.mapValues { it.value.contagem.values.sum() }
        if (quantos.isEmpty()) return null
        val ultimo = if (d.ano == hoje.year.toString()) hoje.monthValue else 12
        val meses = (ultimo downTo 1).map { m ->
            val k = "${d.ano}-${m.toString().padStart(2, '0')}"
            val aqui = d.entradas.withIndex().filter { it.value.dia.take(7) == k }
            MesDoDiario(MESES_CURTOS[m - 1], maiuscula(MESES[m - 1]), aqui.firstOrNull()?.index ?: -1, aqui.reversed().map { it.value.tipo })
        }
        val tops = maiores(quantos)
        if (quantos.size > 1 && tops.size == 1 && quantos.getValue(tops[0]) > 1) {
            val r = Resumos.resumoDoMes(d.meses.getValue(tops[0]).contagem, 0)
            return DiarioDaHistoria("${maiuscula(MESES[tops[0].substring(5, 7).toInt() - 1])} foi o mês mais movimentado de ${d.ano}.", if (r.isEmpty()) "" else "${maiuscula(r)}.", meses)
        }
        return DiarioDaHistoria("O seu ${d.ano}, mês a mês.", "", meses)
    }

    /** O que os favoritos têm em comum: a frase e os fatos. */
    fun favoritos(e: List<Jogo>, l: List<Jogo>): Pair<String, List<String>>? {
        if (e.size < 2) return null
        val fatos = ArrayList<String>()
        var titulo = ""
        for ((campo, em) in listOf<Pair<(Jogo) -> String?, String>>({ j: Jogo -> j.genero } to "são de", { j: Jogo -> j.console } to "você jogou no")) {
            val quantos = Resumos.contar(e.mapNotNull(campo))
            val tops = maiores(quantos)
            if (tops.size == 1 && quantos.getValue(tops[0]) >= 2) {
                val frase = "${if (quantos.getValue(tops[0]) == e.size) "Todos" else "${quantos.getValue(tops[0])} dos ${e.size}"} $em ${tops[0]}."
                if (titulo.isEmpty()) titulo = frase else fatos += frase
            }
        }
        val n = e.mapNotNull { it.nota }
        val todas = l.mapNotNull { it.nota }
        if (n.size >= 2) fatos += "A nota média deles é ${numeroComVirgula(n.sum().toDouble() / n.size)}, e a da biblioteca, ${numeroComVirgula(todas.sum().toDouble() / todas.size)}."
        val s = e.sumOf { it.segundos ?: 0 }
        if (s >= 3600) fatos += "Juntos, levaram ${porExtenso(s)}: ${arredondar(s.toDouble() / l.sumOf { it.segundos ?: 0 } * 100)}% de todo o seu tempo de jogo."
        return titulo.ifEmpty { "Os seus favoritos são bem diferentes entre si." } to fatos
    }

    fun doJogo(j: Jogo, t: Tudo): String = if (j.infinito) Infinitos.doJogo(j, t) else doJogo(j, t.comFim.jogos, t.hoje, j.cemEm?.let { cem -> t.jogatinas.filter { it.jogo == j.id && it.depois && it.dia <= cem }.sumOf { it.segundos } } ?: 0)

    /** O lugar de um jogo na história da pessoa. */
    fun doJogo(j: Jogo, l: List<Jogo>, hoje: LocalDate, ateOCem: Long = 0): String {
        val outros = l.filter { it.id != j.id }
        val s = j.segundos ?: 0
        val comecou = dia(j.comecou)
        val x = ArrayList<String>()
        val dias = emDias(j)
        if (j.situacao == "played" && dias > 0) x += if (dias == 1) "Você começou e zerou no mesmo dia." else "Do começo ao fim, foram $dias dias."
        else if (j.situacao == "playing" && comecou != null && comecou <= hoje) x += "Você começou ${haQuantoTempo(ChronoUnit.DAYS.between(comecou, hoje))}."
        else if (j.situacao == "dropped" && s > 0) x += "Você largou depois de ${duracao(s)}."
        else if (j.naFila) {
            val entrou = dia(diaLocal(j.criado))?.let { ChronoUnit.DAYS.between(it, hoje) } ?: 0
            if (entrou >= 1) x += "Está ${if (j.situacao == "backlog") "na fila" else "na lista de desejos"} ${if (entrou == 1L) "desde ontem" else haQuantoTempo(entrou)}."
            val doGenero = if (j.genero == null) emptyList() else outros.filter { it.situacao == "played" && it.nota != null && chave(it.genero) == chave(j.genero) }.map { it.nota!! }
            if (doGenero.size >= 2) x += "Aos jogos de ${j.genero}, você costuma dar ${numeroComVirgula(doGenero.sum().toDouble() / doGenero.size)}."
        }
        if (j.depois >= 60) x += "Depois de zerar, foram mais ${duracao(j.depois)}."
        if (j.cem && ateOCem >= 60 && s > 0) x += "Até o 100%, ${duracao(s + ateOCem)} ao todo."
        val tempos = outros.map { (it.segundos ?: 0) + it.depois }.filter { it > 0 }
        if (s > 0 && (j.situacao == "played" || j.situacao == "playing") && tempos.size >= 5) {
            val lugar = 1 + tempos.count { it > s + j.depois }
            if (lugar == 1) x += "É o jogo que mais tomou o seu tempo." else if (lugar <= 5) x += "É o ${lugar}º jogo que mais tomou o seu tempo."
        }
        val n = outros.mapNotNull { it.nota }
        if (j.nota != null && n.size >= 5) {
            val media = n.sum().toDouble() / n.size
            val d = j.nota - media
            if (j.nota > n.max()) x += "É a maior nota que você já deu."
            else if (j.nota < n.min()) x += "É a menor nota que você já deu."
            else if (kotlin.math.abs(d) >= 1) x += "A nota ficou ${numeroComVirgula(kotlin.math.abs(d))} ${if (d > 0) "acima" else "abaixo"} da média dos outros (${numeroComVirgula(media)})."
        }
        return x.joinToString(" ")
    }

    fun retrospectiva(ano: String, feitos: Int, segundos: Long, meta: Int, anterior: Int): Trecho {
        val tempo = if (segundos > 0) " e somou ${porExtenso(segundos)} de jogo" else ""
        val antes = ano.toInt() - 1
        return Trecho(if (feitos > 0) "Em $ano, você zerou ${jogos(feitos)}$tempo." else "Em $ano, você ainda não zerou nenhum jogo.", listOfNotNull(
            if (anterior > 0 && feitos > 0) (if (feitos == anterior) "O mesmo que em $antes." else "${kotlin.math.abs(feitos - anterior)} a ${if (feitos > anterior) "mais" else "menos"} que em $antes.") else null,
            if (meta > 0) (if (feitos >= meta) "Meta de $meta batida." else "A meta era $meta.") else null).joinToString(" "))
    }

    // ---------- Estatísticas Perpétuas ----------
    fun perpetuas(t: Tudo): Perpetuas? {
        val l = t.jogos
        if (l.isEmpty()) return null
        val zerados = l.filter { it.situacao == "played" }
        fun recorde(nome: String, valor: String, partes: List<Pair<String, List<Jogo>>>): Recorde {
            val p = partes.map { (n, x) -> ParteDoRecorde(n, x.sortedWith(compareBy({ -(it.segundos ?: 0) }, { chave(it.nome) }))) }
            val nomes = p.flatMap { x -> x.jogos.map { it.nome } }
            return Recorde(nome, valor, if (nomes.size <= 3) juntarPalavras(nomes) else "${nomes.size} jogos", p)
        }
        fun extremo(nome: String, de: List<Jogo>, medida: (Jogo) -> Long, mostrar: (Long) -> String, menor: Boolean = false): Recorde? {
            val medidos = de.map { medida(it) to it }.filter { it.first != 0L }
            if (medidos.isEmpty()) return null
            val alvo = if (menor) medidos.minOf { it.first } else medidos.maxOf { it.first }
            return recorde(nome, mostrar(alvo), listOf("" to medidos.filter { it.first == alvo }.map { it.second }))
        }
        fun par(maior: String, menor: String, medida: (Jogo) -> Long, mostrar: (Long) -> String): List<Recorde> =      // com um valor só, o maior e o menor seriam o mesmo
            if (zerados.map(medida).filter { it != 0L }.distinct().size < 2) emptyList() else listOfNotNull(extremo(maior, zerados, medida, mostrar), extremo(menor, zerados, medida, mostrar, true))
        fun maisZerados(nome: String, chaveDe: (Jogo) -> String, mostrar: (String) -> String): Recorde? {
            val juntos = zerados.filter { chaveDe(it).isNotEmpty() }.groupBy(chaveDe)
            val pico = juntos.values.maxOfOrNull { it.size } ?: 0
            return if (pico < 2) null else recorde(nome, jogos(pico), juntos.keys.sortedDescending().filter { juntos.getValue(it).size == pico }.map { mostrar(it) to juntos.getValue(it) })
        }
        val zerar = par("Maior tempo de jogo para zerar", "Menor tempo de jogo para zerar", { it.segundos ?: 0 }, ::duracao) +
            par("Mais dias entre começar e zerar", "Menos dias entre começar e zerar", { emDias(it).toLong() }) { if (it > 1) "$it dias" else "no mesmo dia" }
        val notas = par("Maior nota", "Menor nota", { (it.nota ?: 0).toLong() }) { "$it (${nomeDaNota(it.toInt())})" }
        val marcas = ArrayList<Recorde>()
        maisZerados("Mais jogos zerados em um mês", { it.terminou.orEmpty().let { d -> if (d.length >= 7) d.take(7) else "" } }) { "${MESES[it.substring(5, 7).toInt() - 1]} de ${it.take(4)}" }?.let { marcas += it }
        maisZerados("Mais jogos zerados em um dia", { if (dia(it.terminou) != null) it.terminou!! else "" }) { dataParaLer(it) }?.let { marcas += it }
        if (zerados.mapNotNull { it.terminou?.take(4) }.distinct().size > 1) maisZerados("Ano com mais jogos zerados", { it.terminou.orEmpty().take(4) }) { it }?.let { marcas += it }
        zerados.filter { dia(it.terminou) != null }.groupBy { it.terminou!! }.minByOrNull { it.key }?.let { (d, x) -> marcas += recorde(if (x.size > 1) "Primeiro dia com jogo zerado" else "Primeiro jogo zerado", dataParaLer(d), listOf("" to x)) }
        val longas = t.jogatinas.filter { it.segundos >= 60 }
        if (longas.isNotEmpty()) {
            val pico = longas.maxOf { it.segundos }
            val quem = longas.filter { it.segundos == pico }.mapTo(HashSet()) { it.jogo }
            marcas += recorde("Jogatina mais longa no cronômetro", duracao(pico), listOf("" to l.filter { it.id in quem }))
        }
        extremo("Mais tempo de pós-zeramento", l, { if (it.depois >= 60) it.depois else 0 }, ::duracao)?.let { marcas += it }
        extremo("Mais tempo jogado antes de abandonar", l.filter { it.situacao == "dropped" }, { it.segundos ?: 0 }, ::duracao)?.let { marcas += it }
        val s = Resumos.somar(l, t.rejogadas) + l.sumOf { it.depois }
        val desde = (listOf(t.jornada) + l.flatMap { listOf(it.comecou, it.terminou) }).filter { dia(it) != null }.minByOrNull { it!! }
        val cem = l.count { it.cem }
        return Perpetuas((if (desde != null) "Desde ${dataParaLer(desde)}, você" else "Você") + (if (zerados.isNotEmpty()) " zerou ${jogos(zerados.size)}" else " ainda não zerou nenhum jogo") + (if (s >= 60) " e passou ${porExtenso(s)} jogando" else "") + ".",
            "Os recordes de todos os seus anos juntos. Não mudam na virada do ano" + if (cem > 0) ". ${jogos(cem)} com 100%." else ".",
            listOf("Para zerar" to zerar, "Nas notas" to notas, "Marcas" to marcas).filter { it.second.isNotEmpty() })
    }

    // ---------- Tudo de um ano ----------
    fun anosComDados(t: Tudo): List<String> {
        val este = t.hoje.year.toString()
        return (t.comFim.jogos.flatMap { listOfNotNull(it.terminou, it.comecou) }.map { it.take(4) }.filter { it <= este } + t.jogatinas.map { it.dia.take(4) }.filter { it.isNotEmpty() } + if (t.jogos.isNotEmpty()) listOf(este) else emptyList()).distinct().sortedDescending()
    }

    /** Um jogo zerado ou abandonado é do ano em que terminou. O que está em andamento e a fila são do ano de agora. */
    fun livro(tudo: Tudo, ano: String): Livro {
        val t = tudo.comFim
        val este = ano == t.hoje.year.toString()
        val horas = Ritmo.horasDoAno(t, ano)
        val l = t.jogos.filter { if (it.situacao == "played" || it.situacao == "dropped") it.terminou?.take(4) == ano else este }
        val zerados = l.filter { it.situacao == "played" }
        val noAno: (Jogo) -> Long = { horas[it.id] ?: 0 }
        val g = grupos(zerados, noAno) { it.genero }
        val q = Resumos.numerosDaFila(t.jogos, t.hoje)
        return Livro(ano, este, anosComDados(tudo), if (t.jogos.isEmpty()) null else abertura(l, horas.values.sum(), ano, t.metas[ano.toInt()] ?: 0, t.hoje),
            if (este) passagem(t.jogos, t.viradas.firstOrNull { it.limite.year == t.hoje.year }?.foto.orEmpty(), ano) else null, meses(l, ano), tempo(t.jogos, horas), notas(l), if (este) adiante(l, q, ano) else null,
            generos(g), g.mapNotNull { x -> grupos(zerados.filter { chave(it.genero) == chave(x.nome) }, noAno) { it.subgenero ?: "Sem subgênero" }.takeIf { it.size > 1 }?.let { s -> x.nome to s.map { Fato(it.nome, "${it.jogos}", f(it.jogos, s[0].jogos), it === s[0] && s[1].jogos < s[0].jogos) } } },
            consoles(grupos(zerados, noAno) { it.console }), dificuldade(l), doComecoAoFim(l), duracaoENota(l), diaDaSemana(l), abandono(l), fila(q), saldo(Resumos.saldo(t, t.hoje)), duracaoDaFila(t.jogos), l, Infinitos.resumo(tudo, ano),
            posZeramento(t.jogos, t.jogatinas.filter { it.depois && it.dia.take(4) == ano }.groupBy { it.jogo }.mapValues { (_, v) -> v.sumOf { it.segundos } }, ano))
    }
}
