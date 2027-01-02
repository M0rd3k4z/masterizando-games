package mg.nucleo

import java.time.LocalDate
import kotlin.math.abs

/** Um cronômetro de cada vez. O Android fecha sozinho o aplicativo que ficou para trás: a contagem gravada segue valendo ao voltar. */
class Cronometro(private val a: Acervo) {
    companion object {
        const val AJUSTE = "stopwatch"
        private const val MESMO_APARELHO = 90.0

        /** Segundos desde que o aparelho ligou, contando o tempo dormindo. O Android troca isto ao abrir. */
        @Volatile var relogio: () -> Double = { System.nanoTime() / 1e9 }
        @Volatile var parede: () -> Double = { System.currentTimeMillis() / 1000.0 }
    }

    data class Contagem(val jogo: Long, val segundos: Double, val desde: Double?, val dia: String, val voltou: Boolean, val depois: Boolean = false) { val contando get() = desde != null }

    var agora: Contagem? = null; private set

    val segundos: Long get() = agora?.let { minOf((it.segundos + (it.desde?.let { d -> maxOf(0.0, relogio() - d) } ?: 0.0)).toLong(), MAXIMO_DE_SEGUNDOS) } ?: 0

    private fun nome() = agora?.let { a.banco.valor("SELECT name FROM games WHERE id = ?", it.jogo) }?.toString().orEmpty()

    private fun ondeEstava(m: Map<*, *>): Double? {
        val r = (m["clock"] as? Number)?.toDouble() ?: return null
        val p = (m["wall"] as? Number)?.toDouble() ?: return null
        val passou = relogio() - r
        return if (passou >= 0 && abs(parede() - p - passou) <= MESMO_APARELHO) r else null
    }

    /** Ao abrir, a contagem ligada continua; depois de restaurar uma cópia, volta pausada. */
    fun abrir(continuar: Boolean = false) {
        agora = null
        val m = Json.ler(a.ajuste(AJUSTE)) as? Map<*, *> ?: return
        val jogo = (m["game_id"] as? Number)?.toLong() ?: return
        val segundos = (m["seconds"] as? Number)?.toLong() ?: return
        val dia = lerDia(m["day"] as? String)?.toString() ?: return
        val desde = if (continuar) ondeEstava(m) else null
        if ((segundos > 0 || desde != null) && a.banco.existe("SELECT 1 FROM games WHERE id = ?", jogo)) agora = Contagem(jogo, segundos.toDouble(), desde, dia, desde == null, ((m["post"] as? Number)?.toInt() ?: 0) != 0)
    }

    /** Grava o que contou até agora, sem parar de contar. */
    fun guardar() {
        val c = agora ?: return
        val m = linkedMapOf<String, Any?>("game_id" to c.jogo, "day" to c.dia, "seconds" to segundos)
        if (c.depois) m["post"] = 1
        if (c.contando) { m["clock"] = relogio(); m["wall"] = parede() }
        a.guardarAjuste(AJUSTE, Json.escrever(m))
    }

    fun comecar(jogo: Long) {
        val l = a.linha(jogo)
        val c = agora
        if (c != null && c.jogo != jogo) throw Aviso("O cronômetro está em “${nome()}”. Conclua essa jogatina antes de começar outra.")
        if (c == null && l["status"] != "playing" && l["status"] != "played" && l["status"] != INFINITO) throw Aviso("O cronômetro é para os jogos que você está jogando, já zerou ou são infinitos.")
        if (c == null && l["status"] == INFINITO && l.cheio("finished_on") != null) throw Aviso("Este jogo foi finalizado. Toque em “Voltar a jogar” na página dele para usar o cronômetro.")
        val novo = c ?: Contagem(jogo, 0.0, null, Agora.hoje().toString(), false, l["status"] == "played")
        agora = novo.copy(desde = novo.desde ?: relogio(), voltou = false)
        guardar()
    }

    fun pausar() {
        val c = agora ?: return
        agora = c.copy(segundos = c.segundos + (c.desde?.let { maxOf(0.0, relogio() - it) } ?: 0.0), desde = null, voltou = false)
        guardar()
    }

    fun descartar() { a.guardarAjuste(AJUSTE, null); agora = null }

    /** Guarda o tempo conferido na tela e zera o cronômetro: os dois juntos, ou nenhum. */
    fun concluir(horas: String?, minutos: String?, segundos: String?, dia: String?) {
        val c = agora ?: throw Aviso("O cronômetro já foi parado.")
        val s = campos(horas, minutos, segundos)
        val d = campoDia(dia)
        val depois = c.depois && a.linha(c.jogo)["status"] == "played"
        a.banco.junto {
            if (!depois) somar(c.jogo, s)
            Dados.inserirJogatina(a.banco, c.jogo, d, s, depois = depois)
            a.guardarAjuste(AJUSTE, null)
        }
        agora = null
    }

    internal fun guardarDoRemovido(jogo: Long) {
        val c = agora?.takeIf { it.jogo == jogo } ?: return
        val l = a.linha(jogo)
        val depois = c.depois && l["status"] == "played"
        val s = if (depois) segundos else minOf(segundos, MAXIMO_DE_SEGUNDOS - (l.numero("playtime_seconds") ?: 0))
        if (s > 0) { if (!depois) somar(jogo, s); Dados.inserirJogatina(a.banco, jogo, c.dia, s, depois = depois) }
        a.guardarAjuste(AJUSTE, null)
    }
    internal fun esquecerSe(jogo: Long) { if (agora?.jogo == jogo) agora = null }
    internal fun precisaConcluir() { if (agora != null) throw Aviso("O cronômetro está em “${nome()}”. Conclua essa jogatina antes de restaurar uma cópia.") }

    // ---------- Jogatinas ----------
    /** Horas, minutos e segundos digitados. Campo vazio vale zero. */
    fun campos(h: String?, m: String?, s: String?): Long {
        val (horas, minutos, segundos) = listOf(h, m, s).map { v ->
            val t = v.orEmpty().trim()
            if (t.any { it !in '0'..'9' }) throw Aviso("Escreva só números nas horas, nos minutos e nos segundos.")
            t.take(9).ifEmpty { "0" }.toLong()
        }
        if (minutos > 59) throw Aviso("Os minutos vão de 0 a 59.")
        if (segundos > 59) throw Aviso("Os segundos vão de 0 a 59.")
        val total = horas * 3600 + minutos * 60 + segundos
        if (total == 0L) throw Aviso("O tempo está zerado. Preencha as horas, os minutos ou os segundos.")
        if (total > MAXIMO_DE_SEGUNDOS) throw Aviso("Esse tempo é grande demais.")
        return total
    }

    private fun campoDia(dia: String?): String {
        val hoje = Agora.hoje()
        val d = campoData(dia, "Data") ?: hoje.toString()
        if (LocalDate.parse(d) > hoje) throw Aviso("O dia em que você jogou não pode ser depois de hoje.")
        return d
    }

    private fun somar(jogo: Long, mudanca: Long) {
        val total = maxOf(0, (a.linha(jogo).numero("playtime_seconds") ?: 0) + mudanca)
        if (total > MAXIMO_DE_SEGUNDOS) throw Aviso("Com esse tempo, o total do jogo passa do máximo.")
        Dados.mudarJogo(a.banco, jogo, mapOf("playtime_seconds" to total.takeIf { it > 0 }))
    }

    private fun soZerados(l: Linha) { if (l["status"] != "played") throw Aviso("O pós-zeramento é para os jogos que você já zerou.") }

    /** Anota um tempo digitado: soma ao total e entra no diário; com `corrigirTotal`, vira o total; com `depois`, é pós-zeramento e não mexe no total. */
    fun anotar(jogo: Long, h: String?, m: String?, s: String?, dia: String?, corrigirTotal: Boolean = false, depois: Boolean = false) {
        val total = campos(h, m, s)
        val l = a.linha(jogo)
        if (depois) { soZerados(l); Dados.inserirJogatina(a.banco, jogo, campoDia(dia), total, depois = true); return }
        if (corrigirTotal) return Dados.mudarJogo(a.banco, jogo, mapOf("playtime_seconds" to total))
        val d = campoDia(dia)
        a.banco.junto { somar(jogo, total); Dados.inserirJogatina(a.banco, jogo, d, total) }
    }

    private fun jogatinaCerta(id: Long) = a.banco.ler("SELECT * FROM sessions WHERE id = ?", id).firstOrNull()?.let(::jogatina) ?: throw Aviso("Essa jogatina não existe mais.")

    /** `depois` diz de que lado do zeramento ela foi; sem dizer, continua onde está. */
    fun salvarJogatina(id: Long, h: String?, m: String?, s: String?, dia: String?, depois: Boolean? = null) {
        val total = campos(h, m, s)
        val d = campoDia(dia)
        val j = jogatinaCerta(id)
        val fica = depois ?: j.depois
        if (fica && !j.depois) soZerados(a.linha(j.jogo))
        val mudanca = (if (fica) 0 else total) - (if (j.depois) 0 else j.segundos)      // no tempo do jogo só está o que veio antes de zerar
        a.banco.junto { if (mudanca != 0L) somar(j.jogo, mudanca); a.banco.fazer("UPDATE sessions SET day = ?, seconds = ?, post = ? WHERE id = ?", d, total, if (fica) 1 else 0, id) }
    }

    fun removerJogatina(id: Long) {
        val j = jogatinaCerta(id)
        a.banco.junto { if (!j.depois) somar(j.jogo, -j.segundos); a.banco.fazer("DELETE FROM sessions WHERE id = ?", id) }
    }
}
