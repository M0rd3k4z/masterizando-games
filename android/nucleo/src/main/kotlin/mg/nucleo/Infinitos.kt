package mg.nucleo

import java.time.LocalDate
import java.time.temporal.ChronoUnit

/** Jogos infinitos (futebol, basquete...): não se zeram, então têm a sua própria conta. Igual ao regras/infinitos.py do computador. */
object Infinitos {
    /** O que as Estatísticas contam deles. Em `tempo`, o `extra` de cada linha é o total do jogo em todos os anos. */
    data class Resumo(val titulo: String, val texto: String, val tempo: Trecho, val meses: Trecho?, val jogatinas: Trecho?)
    data class NoInicio(val jogo: Jogo, val esteAno: String, val quando: String)

    /** O tempo todo dele, com o pós-zeramento de quando ele estava em Zerado. */
    private fun tudoDe(j: Jogo) = (j.segundos ?: 0) + j.depois
    private fun faz(dia: String?, hoje: LocalDate): Long = lerDia(dia)?.let { ChronoUnit.DAYS.between(it, hoje) } ?: -1
    private fun tempoOuZero(s: Long) = if (s >= 60) duracao(s) else "0h"

    /** Há quanto tempo, quanto neste ano (ou no do fim) e quando foi a última vez. */
    fun doJogo(j: Jogo, t: Tudo): String {
        val dias = t.soInfinitos.jogatinas.filter { it.jogo == j.id }.map { it.dia }
        val fim = j.terminou
        val ano = fim?.take(4) ?: t.hoje.year.toString()
        val noAno = Ritmo.horasDoAno(t.soInfinitos, ano)[j.id] ?: 0
        val desde = (listOf(j.comecou.orEmpty()) + dias).filter { lerDia(it) != null }.minOrNull()
        val ultima = dias.maxOrNull()?.let { faz(it, t.hoje) } ?: -1
        return listOfNotNull(
            if (fim != null) (if (desde != null && desde < fim) "Você jogou de ${dataParaLer(desde)} a ${dataParaLer(fim)}." else "Você finalizou em ${dataParaLer(fim)}.")
            else if (desde != null && faz(desde, t.hoje) > 0) "Você joga desde ${dataParaLer(desde)}." else null,
            if (noAno >= 60 && tudoDe(j) - noAno >= 60) "Em $ano, foram ${duracao(noAno)}." else null,
            if (fim == null && ultima >= 0) "A última jogatina foi ${haQuantoTempo(ultima)}." else null).joinToString(" ")
    }

    /** Um ano, ou todos (com `ano` vazio). */
    fun resumo(tudo: Tudo, ano: String): Resumo? {
        val t = tudo.soInfinitos
        if (t.jogos.isEmpty() || t.jogos.none { it.infinito }) return null
        val meses = DoubleArray(12)
        if (ano.isNotEmpty()) for ((dia, quem) in t.porDia) if (dia.year.toString() == ano) meses[dia.monthValue - 1] += Ritmo.somar(quem.values)
        val segundos = if (ano.isEmpty()) t.jogos.associate { it.id to tudoDe(it) } else Ritmo.horasDoAno(t, ano)
        fun s(j: Jogo) = segundos[j.id] ?: 0
        val agora = ano.isEmpty() || ano == t.hoje.year.toString()
        val em = if (ano.isEmpty()) "Você" else "Em $ano, você"
        val total = segundos.values.sum()
        val titulo = if (total >= 60) "$em passou ${Historia.porExtenso(total)} nos jogos infinitos."
            else if (agora) "$em ainda não jogou nenhum dos seus infinitos." else "$em não jogou nenhum dos seus infinitos."
        // cada ano mostra os que se jogou ou finalizou nele; o de agora, também os que continuam
        val doAno = if (ano.isEmpty()) t.jogos else t.jogos.filter { s(it) >= 60 || it.terminou?.take(4) == ano || (ano == t.hoje.year.toString() && !it.finalizado) }
        val ordem = doAno.sortedWith(compareBy({ -s(it) }, { -tudoDe(it) }, { chave(it.nome) }))
        val maior = if (ordem.isEmpty()) 0L else s(ordem[0])
        val linhas = ordem.map { j -> Fato(j.nome, tempoOuZero(s(j)), if (maior > 0) s(j) / maior.toFloat() else 0f, maior > 0 && s(j) == maior, j, listOfNotNull(if (tudoDe(j) - s(j) >= 60) "${duracao(tudoDe(j))} ao todo" else null, if (j.finalizado) "finalizado em ${dataParaLer(j.terminou)}" else null).joinToString(", ")) }
        val fechados = ordem.filter { it.finalizado && (ano.isEmpty() || it.terminou?.take(4) == ano) }.sortedWith(compareBy({ it.terminou }, { it.id })).map { it.nome }
        val fim = if (fechados.isEmpty()) "" else "Você finalizou ${if (fechados.size <= 3) juntarPalavras(fechados) else "${fechados.size} deles"}. "
        val tempo = if (maior < 60) Trecho("Os seus jogos infinitos.", "", linhas)
            else if (ordem.size == 1) Trecho("${ordem[0].nome} ${if (agora) "é" else "foi"} o seu jogo infinito.", "", linhas)
            else if (linhas.count { it.destaque } > 1) Trecho("O seu tempo se divide por igual entre os infinitos.", "", linhas)
            else Trecho("${ordem[0].nome} ${if (agora) "é o infinito que mais toma" else "foi o infinito que mais tomou"} o seu tempo.", "${duracao(maior)} de ${duracao(total)}.", linhas)
        return Resumo(titulo, fim + "Eles ficam à parte: não entram nos zerados, na meta, nas médias nem nos recordes.", tempo,
            if (ano.isEmpty()) null else porMes(meses.map { arredondar(it) }), jogatinas(t, if (ano.isEmpty()) t.jogatinas else t.jogatinas.filter { it.dia.take(4) == ano }))
    }

    /** Um mês só não tem com o que comparar. */
    private fun porMes(meses: List<Long>): Trecho? {
        if (meses.count { it >= 60 } < 2) return null
        val pico = meses.max()
        val n = meses.indexOf(pico)
        return Trecho("${MESES[n].replaceFirstChar { it.uppercase() }} foi o mês em que você mais jogou os infinitos: ${horas(pico)}.", "Horas por mês. Sem cronômetro, o tempo do jogo é dividido entre os dias dele.",
            meses.mapIndexed { m, s -> Fato(MESES_CURTOS[m], if (s >= 60) horas(s) else "", s / pico.toFloat(), m == n) })
    }

    private fun jogatinas(t: Tudo, todas: List<Jogatina>): Trecho? {
        val vezes = todas.filter { it.segundos >= 60 }
        if (vezes.isEmpty()) return null
        fun nome(v: Jogatina) = t.porId[v.jogo]?.nome.orEmpty()
        val longa = vezes.maxWith(compareBy({ it.segundos }, { it.dia }, { it.id }))
        val ultima = vezes.maxWith(compareBy({ it.dia }, { it.id }))
        val ha = faz(ultima.dia, t.hoje)
        return Trecho(if (vezes.size > 1) "Foram ${plural(vezes.size, "jogatina", "jogatinas")} em ${plural(vezes.distinctBy { it.dia }.size, "dia", "dias")}." else "Foi uma jogatina até agora.", "Contam as do cronômetro e as que você anotou.", listOf(
            Fato("Em média", duracao(arredondar(vezes.sumOf { it.segundos }.toDouble() / vezes.size)), extra = "por jogatina"),
            Fato("A mais longa", duracao(longa.segundos), extra = "${nome(longa)}, em ${dataParaLer(longa.dia)}"),
            Fato("A última", if (ha >= 0) haQuantoTempo(ha) else dataParaLer(ultima.dia), extra = nome(ultima))))
    }

    /** Os que estão em aberto, do jogado há menos tempo ao mais antigo, com as horas deste ano. Só saem quando a pessoa finaliza. */
    fun doInicio(tudo: Tudo): List<NoInicio> {
        val t = tudo.soInfinitos
        val lista = t.jogos.filter { it.infinito && !it.finalizado }
        if (lista.isEmpty()) return emptyList()
        val noAno = Ritmo.horasDoAno(t, t.hoje.year.toString())
        val vezes = t.jogatinas.groupBy { it.jogo }
        fun jogou(j: Jogo) = (vezes[j.id].orEmpty().map { it.dia } + j.comecou.orEmpty() + j.terminou.orEmpty()).max()
        return lista.sortedWith(compareByDescending<Jogo> { jogou(it) }.thenByDescending { it.mudado }.thenByDescending { it.id })
            .map { j -> val ha = faz(jogou(j), t.hoje); NoInicio(j, tempoOuZero(noAno[j.id] ?: 0), if (ha >= 0 && j.id in vezes) "jogou ${haQuantoTempo(ha)}" else "") }
    }
}
