package mg.nucleo

import java.io.File
import java.nio.file.Files
import java.time.Instant
import java.time.OffsetDateTime
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.fail

/** Refaz aqui o que ferramentas/prova.py fez nas regras do computador: cada resultado e cada mensagem têm de ser iguais. */
@Suppress("UNCHECKED_CAST")
class ProvaReal {
    private val pastas = File(System.getProperty("prova").ifEmpty { "/nao-existe" }).listFiles { f -> File(f, "prova.json").exists() }.orEmpty().sorted()

    private fun Any?.m() = this as Map<String, Any?>
    private fun Any?.l() = this as List<Any?>
    private fun igual(v: Any?): Any? = when (v) {      // 3 e 3.0, Int e Long: o que importa é o valor
        is Double -> if (v % 1.0 == 0.0) v.toLong() else Math.round(v * 1e9) / 1e9
        is Number -> v.toLong()
        is Pair<*, *> -> listOf(igual(v.first), igual(v.second))
        is List<*> -> v.map(::igual)
        is Map<*, *> -> v.entries.associate { it.key.toString() to igual(it.value) }
        else -> v
    }
    private fun conferir(quero: Any?, tenho: Any?, onde: String) {
        val q = igual(quero); val t = igual(tenho)
        if (q == t) return
        if (q is Map<*, *> && t is Map<*, *>) for (k in q.keys + t.keys) conferir(q[k], t[k], "$onde.$k")
        if (q is List<*> && t is List<*> && q.size == t.size) q.indices.forEach { conferir(q[it], t[it], "$onde[$it]") }
        throw Diferente("$onde\n  no computador: ${q.toString().take(600)}\n  em Kotlin:     ${t.toString().take(600)}")
    }

    private class Diferente(m: String) : Exception(m)
    private val diferencas = ArrayList<String>()
    private fun anotando(fazer: () -> Unit) { try { fazer() } catch (e: Diferente) { diferencas += e.message!! } }
    private fun concluir() { if (diferencas.isNotEmpty()) { println("DIFERENÇAS: ${diferencas.size}"); diferencas.take(25).forEach { println("DIF $it") }; fail("${diferencas.size} diferenças") } }

    @Test fun textosTemposEDatas() {
        for (p in pastas) {
            val t = Json.ler(File(p, "prova.json").readText()).m()["textos"].m()
            for (x in t["chaves"].l()) x.l().let { anotando { conferir(it.drop(1), listOf(chave(it[0] as String), chaveDoNome(it[0] as String), chaveDaBusca(it[0] as String), solta(it[0] as String)), "chaves de “${it[0]}”") } }
            for (x in t["tempos"].l()) x.l().let { anotando { conferir(it[1], try { lerDuracao(it[0] as String) } catch (e: Invalido) { "erro" }, "tempo “${it[0]}”") } }
            for (x in t["datas"].l()) x.l().let { anotando { conferir(it[1], try { lerData(it[0] as String) } catch (e: Invalido) { "erro" }, "data “${it[0]}”") } }
            for (x in t["generos"].l()) x.l().let { anotando { conferir(it.drop(2), converterGenero(it[0] as String, it[1] as String), "gênero ${it[0]}/${it[1]}") } }
            for (x in t["segundos"].l()) x.l().let { val s = it[0] as Long; anotando { conferir(it.drop(1), listOf(duracao(s), horasExatas(s), estimativa(s), horas(s)), "$s segundos") } }
            for (x in t["ha"].l()) x.l().let { anotando { conferir(it[1], haQuantoTempo(it[0] as Long?), "há ${it[0]} dias") } }
            for (x in t["cores"].l()) x.l().let { anotando { conferir(it[1], corDoConsole(it[0] as String), "cor de “${it[0]}”") } }
            for (x in t["letras"].l()) x.l().let { anotando { conferir(it[1], letraSobre(it[0] as String), "letra sobre ${it[0]}") } }
        }
        concluir()
    }

    private fun estado(a: Acervo): Map<String, Any?> {
        val colunas = listOf("id") + COLUNAS_DOS_JOGOS.keys
        fun t(sql: String) = a.banco.ler(sql).map { it.values.toList() }
        return mapOf("games" to t("SELECT ${colunas.joinToString()} FROM games ORDER BY id"), "up_next" to t("SELECT position, game_id FROM up_next ORDER BY position"),
            "top10" to t("SELECT position, game_id FROM top10 ORDER BY position"), "replays" to t("SELECT id, game_id, started_on, finished_on, playtime_seconds, console, note, created_at FROM replays ORDER BY id"),
            "sessions" to t("SELECT id, game_id, day, seconds, created_at, post FROM sessions ORDER BY id"), "achievements" to t("SELECT id, title, achieved_on, game_id, kind FROM achievements ORDER BY id"),
            "activity" to t("SELECT id, game_id, game_name, kind, from_status, to_status, day FROM activity ORDER BY id"), "trash" to t("SELECT id, game_id, name, cover, deleted_at FROM trash ORDER BY id"),
            "settings" to a.banco.ler("SELECT key, value FROM settings WHERE key NOT IN ('stopwatch', 'last_zip_backup') ORDER BY key").map { listOf(it["key"], if (it["key"] == "taxonomy") Json.ler(it.texto("value")) else it["value"]) })
    }

    private fun leituras(a: Acervo, quero: Map<String, Any?>, onde: String) {
        val t = a.tudo()
        for (f in quero["filtros"].l().map { it.m() }) {
            val r = Filtros.aplicar(t.jogos, f["args"].m() as Map<String, String?>, Dados.listas(a.banco))
            conferir(f - "args", mapOf("ids" to r.jogos.map { it.id }, "sort" to r.ordem, "desc" to r.decrescente, "counts" to r.porSituacao, "total" to r.total, "tab" to r.totalDaAba, "panel" to r.noPainel,
                "options" to r.opcoes.mapValues { (_, l) -> l.map { listOf(it.valor, it.nome, it.quantos, it.escolhida) } }, "chips" to r.etiquetas.map { listOf(it.nome, it.texto, it.tirar) }), "$onde filtros ${f["args"]}")
        }
        for (d in quero["diario"].l().map { it.m() }) {
            val r = Resumos.diario(t, d["year"] as String?, d["kind"] as String)
            conferir(d - "year" - "kind", mapOf("years" to r.anos, "chosen" to r.ano, "entries" to r.entradas.map { listOf(it.tipo, it.jogo.id, r.meses.getValue(it.dia.take(7)).resumo) },
                "counts" to Resumos.TIPOS.keys.filter { it.isNotEmpty() }.map { listOf(it, r.contagem[it] ?: 0) }), "$onde diário ${d["year"]} ${d["kind"]}")
        }
        for (y in quero["anos"].l().map { it.m() }) {
            val r = Resumos.ano(t.comFim.jogos, t.comFim.rejogadas, y["year"] as String)
            conferir(y - "year", mapOf("finished" to r.zerados.map { it.id }, "dropped" to r.abandonados.size, "started" to r.comecados.size, "hundred" to r.cem.size, "replays" to r.rejogadas.size, "seconds" to r.segundos,
                "avg" to r.media, "months" to r.meses, "busiest" to r.melhorMes, "genres" to r.generos, "consoles" to r.consoles, "best" to r.melhores.map { it.id }, "longest" to r.maisLongo?.id, "shortest" to r.maisCurto?.id), "$onde ano ${y["year"]}")
        }
        val q = Resumos.numerosDaFila(t.jogos)
        conferir(quero["fila"], mapOf("backlog" to q.fila, "wishlist" to q.desejos, "someday" to q.talvez, "high" to q.quero, "seconds" to q.segundos, "estimated" to q.comEstimativa, "bands" to q.faixas,
            "consoles" to q.consoles, "pace" to q.ritmo, "paceMonths" to q.mesesNoRitmo, "oldest" to q.maisAntigos.map { it.id }), "$onde fila")
        conferir(quero["saldo"], Resumos.saldo(t.comFim).meses.map { listOf(it.mes, it.nome, it.entrou, it.saiu) }, "$onde saldo")
        val m = Resumos.mapa(t.comFim)
        conferir(quero["mapa"], mapOf("levels" to m.semanas.map { s -> s.map { it.nivel } }, "labels" to m.meses, "active" to m.diasAtivos), "$onde mapa")
        conferir(quero["parados"], Resumos.parados(t.jogos).map { (j, d) -> listOf(j.id, d) }, "$onde parados")
        conferir(quero["cartoes"], t.jogos.map { j -> listOf(j.id, j.nomeDaSituacao, j.console?.let(::corDoConsole).orEmpty(), if (j.nota != null) corDaNota(j.nota) else "", if (j.nota != null) letraSobre(corDaNota(j.nota)) else "",
            j.tempo, j.duracaoEstimada, j.progresso, j.falta) }, "$onde cartões")
        for (x in quero["achar"].l()) x.l().let { conferir(it[1], a.procurar(it[0] as String).map { r -> listOf(r.jogo.id, r.igual) }, "$onde achar ${it[0]}") }
        for (x in quero["escolher"].l()) x.l().let { conferir(it[2], a.paraEscolher(t, it[0] as String, mapOf("all" to "", "queue" to "fila", "favorites" to "favoritos").getValue(it[1] as String)).map { j -> j.id }, "$onde escolher $it") }
    }

    /** Cada frase das telas, e os números que a sustentam. */
    /** Como `conferir`, mas anota a diferença de cada parte e segue em frente. */
    private fun cada(quero: Any?, tenho: Any?, onde: String) {
        if (quero is Map<*, *> && tenho is Map<*, *>) for (k in quero.keys + tenho.keys) anotando { conferir(quero[k], tenho[k], "$onde.$k") } else anotando { conferir(quero, tenho, onde) }
    }

    private fun historias(a: Acervo, quero: Map<String, Any?>, onde: String) {
        val t = a.tudo()
        fun tt(x: Trecho?) = x?.let { listOf(it.titulo, it.texto) }
        fun barras(x: Trecho?) = x?.let { h -> listOf(h.titulo, h.texto, h.linhas.map { listOf(it.nome, it.valor, it.destaque) }) }
        fun tabela(x: Tabela?) = x?.let { h -> listOf(h.titulo, h.texto, h.linhas.map { listOf(it.nome, it.jogos, it.tempo, it.topJogos, it.topTempo, it.media) }) }
        for (q in quero["anos"].l().map { it.m() }) {
            val ano = q["ano"] as String
            val l = Historia.livro(t, ano)
            cada(q, mapOf("ano" to ano, "anos" to l.anos, "abertura" to tt(l.abertura), "passagem" to l.passagem?.let { x -> listOf(x.titulo, x.texto, x.jogos.map { listOf(it.first.id, it.second) }) },
                "meses" to l.meses?.let { x -> listOf(x.titulo, x.texto, x.pico, x.meses.map { m -> listOf(m.top, m.jogos.map { it.id }) }) },
                "pos" to l.posZeramento?.let { x -> listOf(x.titulo, x.texto, x.linhas.map { listOf(it.jogo!!.id, it.valor, it.extra, it.destaque) }) },
                "tempo" to l.tempo?.let { x -> listOf(x.titulo, x.texto, x.linhas.map { listOf(it.nome, it.valor, it.destaque) }) },
                "notas" to l.notas?.let { x -> listOf(x.titulo, x.texto, x.comuns, x.melhores.map { it.id }) }, "adiante" to l.adiante?.let { x -> listOf(x.titulo, x.texto, x.linhas.map { listOf(it.nome, it.valor) }) },
                "generos" to tabela(l.generos), "consoles" to tabela(l.consoles), "dificuldade" to barras(l.dificuldade), "comecoAoFim" to barras(l.comecoAoFim), "duracaoNota" to barras(l.duracaoNota),
                "diaSemana" to barras(l.diaSemana), "abandono" to l.abandono?.let { x -> listOf(x.titulo, x.texto, x.linhas.map { listOf(it.jogo!!.id, it.valor, it.extra) }) },
                "fila" to tt(l.fila), "saldo" to tt(l.saldo), "duracao" to barras(l.duracao)), "$onde história de $ano")
        }
        for ((n, ano) in listOf("2024", "2025", "${t.hoje.year}").withIndex()) {
            val r = Ritmo.ano(t.comFim, ano.toInt())
            cada(quero["ritmo"].l()[n].m(), mapOf("titulo" to r.titulo, "texto" to r.texto, "semanas" to r.semanas.map { it.decimos }, "faixas" to r.semanas.map { it.faixa }, "quem" to r.semanas.map { it.quem },
                "todas" to r.todas, "dias" to r.dias, "hoje" to r.hoje, "estimado" to r.estimado), "$onde onda de $ano")
            val feitos = Resumos.ano(t.comFim.jogos, t.comFim.rejogadas, ano).zerados.size
            cada(quero["retro"].l()[n], tt(Historia.retrospectiva(ano, feitos, Ritmo.horasDoAno(t.comFim, ano).values.sum(), t.metas[ano.toInt()] ?: 0, Resumos.ano(t.jogos, t.rejogadas, "${ano.toInt() - 1}").zerados.size)), "$onde retrospectiva de $ano")
            cada(quero["biblioteca"].l()[n], listOf(ano, listOf("", "played", "dropped", "playing").map { s -> val f = mapOf("status" to s); Filtros.aplicar(Filtros.doAno(t.jogos, ano, f, t.hoje), f, Dados.listas(a.banco)).jogos.map { it.id } }, Filtros.anos(t.jogos, t.hoje)), "$onde biblioteca de $ano")
        }
        cada(quero["perpetuas"], Historia.perpetuas(t.comFim)?.let { p -> listOf(p.titulo, p.texto, p.grupos.map { (n, l) -> listOf(n, l.map { m -> listOf(m.nome, m.valor, m.texto, m.partes.map { x -> listOf(x.nome, x.jogos.map { it.id }) }) }) }) }, "$onde perpétuas")
        cada(quero["tabelaDosAnos"], tabela(Historia.anos(t.jogos)), "$onde tabela dos anos")
        cada(quero["infinitos"], listOf("2024", "2025", "${t.hoje.year}", "").map { Infinitos.resumo(t, it)?.let { x -> listOf(x.titulo, x.texto, x.tempo.titulo, x.tempo.texto, x.tempo.linhas.map { f -> listOf(f.jogo!!.id, f.valor, f.extra, f.destaque) },
            x.meses?.let { m -> listOf(m.titulo, m.linhas.map { f -> listOf(f.nome, f.valor, f.destaque) }) }, x.jogatinas?.let { m -> listOf(m.titulo, m.linhas.map { f -> listOf(f.nome, f.valor, f.extra) }) }) } }, "$onde infinitos")
        cada(quero["infinitosDoInicio"], Infinitos.doInicio(t).map { listOf(it.jogo.id, it.esteAno, it.quando) }, "$onde infinitos do início")
        val fila = Resumos.numerosDaFila(t.jogos, t.hoje)
        cada(quero["frases"], (listOf("") + SITUACOES.keys).map { Historia.biblioteca(t.jogos, it, fila, t.hoje) }, "$onde frases da biblioteca")
        val este = t.hoje.year.toString()
        cada(quero["inicio"], listOf(Historia.metaDoAno(Resumos.ano(t.jogos, t.rejogadas, este).zerados.size, t.metas[t.hoje.year] ?: 0, t.hoje), Historia.ultimoZerado(t.jogos.filter { it.terminou?.take(4) == este }, t.hoje),
            Historia.favoritos(t.favoritos.entries.sortedBy { it.key }.mapNotNull { t.porId[it.value] }, t.jogos)), "$onde início e favoritos")
        for (d in quero["diario"].l().map { it.l() }) {
            val r = Resumos.diario(t, d[0] as String, d[1] as String, t.hoje, esteAno = true)
            cada(d, listOf(d[0], d[1], r.ano, r.anos, if (r.anos.isEmpty()) null else Historia.diario(r, t.hoje)?.let { h -> listOf(h.titulo, h.texto, h.meses.map { listOf(it.nome, it.completo, it.lugar, it.marcas) }) }), "$onde diário de ${d[0]} ${d[1]}")
        }
        for (j in quero["jogos"].l().map { it.l() }) cada(j[1], Historia.doJogo(t.porId.getValue(j[0] as Long), t), "$onde história do jogo ${j[0]}")
    }

    private fun relatorio(r: Planilha.Relatorio) = mapOf("new" to r.novos, "updated" to r.mudados, "unchanged" to r.iguais, "top10" to r.favoritos, "achievements" to r.conquistas, "settings" to r.ajustes, "taxonomy" to r.listas,
        "warnings" to r.avisos, "sheets" to r.abas.map { listOf(it.first, it.second, it.third) }, "replays" to r.rejogadas, "queue" to r.fila)

    private fun planilhas(a: Acervo, p: File) {
        val planilha = Planilha(a)
        File(p, "daqui-do-kotlin.xlsx").outputStream().use { planilha.exportar(it) }
        for (x in Json.ler(File(p, "prova.json").readText()).m()["planilhas"].l().map { it.m() }) {
            Agora.instante = { OffsetDateTime.parse(x["agora"] as String).toInstant() }
            val onde = "${p.name}, planilha ${x["arquivo"]}, substituir ${x["substituir"]}"
            val antes = estado(a)
            val previa = planilha.previa(File(p, x["arquivo"] as String).inputStream().use { planilha.ler(it) }, x["substituir"] as Boolean)
            conferir(x["previa"], relatorio(previa), "$onde: prévia")
            conferir(antes, estado(a), "$onde: a prévia mudou os dados")
            conferir(x["feito"], relatorio(planilha.importar(File(p, x["arquivo"] as String).inputStream().use { planilha.ler(it) }, x["substituir"] as Boolean)), "$onde: importada")
            conferir(x["estado"], estado(a), "$onde: dados")
        }
        File(p, "final-do-kotlin.xlsx").outputStream().use { planilha.exportar(it) }
        println("${p.name}: planilhas iguais")
    }

    @Test fun cadaAcaoDaOMesmoResultado() {
        check(pastas.isNotEmpty()) { "rode antes ferramentas/prova.py" }
        for (p in pastas) {
            val casa = Files.createTempDirectory("prova").toFile()
            File(p, "inicio.db").copyTo(File(casa, "backlog.db"))
            val acoes = Json.ler(File(p, "prova.json").readText()).m()["acoes"].l().map { it.m() }
            try {
                Agora.instante = { OffsetDateTime.parse(acoes[0]["agora"] as String).toInstant() }
                val a = Acervo(casa, AbreDeTeste)
                val fichas = ArrayList<Ficha>()
                acoes.forEachIndexed { n, x ->
                    Agora.instante = { OffsetDateTime.parse(x["agora"] as String).toInstant() }
                    val g = x["args"].l()
                    fun id(i: Int = 0) = g[i] as Long
                    fun campos(i: Int) = g[i].m().mapValues { it.value?.toString() }
                    fun criados(l: List<Criado>) = l.map { listOf(it.campo, it.valor) }
                    var erro = ""
                    val r: Any? = try {
                        when (x["acao"]) {
                            "adicionar" -> a.adicionar(campos(0), mesmoRepetido = g[1] as Boolean).let { listOf(it.jogo, it.repetido?.id ?: 0, criados(it.criados)) }
                            "salvar" -> a.salvar(id(), campos(1)).let { listOf(it.datas, criados(it.criados), it.mudouSituacao) }
                            "situacao" -> a.mudarSituacao(id(), g[1] as String, if (g.size > 2) campos(2) else emptyMap()).let { fichas += it.second; it.first.datas }
                            "finalizar" -> a.finalizar(id(), campos(1)).let { fichas += it.second; it.first.datas }
                            "desfazer" -> { a.desfazer(fichas[id().toInt()]); null }
                            "varios" -> a.mudarVarios(g[0].l().map { it as Long }, campos(1), g[2] as Boolean).let { m -> listOf(m.quantos, criados(m.criados)) + if (g[3] as Boolean) listOf(a.desfazerVarios(m.fichas)) else emptyList() }
                            "remover" -> a.remover(id()).let { listOf(it.lixo, it.nome) }
                            "trazer" -> a.trazerDeVolta(id()).id
                            "entrar" -> a.entrarNaFila(id())
                            "sair" -> { a.sairDaFila(id()); null }
                            "mover" -> { a.moverNaFila(id(), id(1).toInt()); null }
                            "rejogada" -> { a.adicionarRejogada(id(), campos(1)); null }
                            "tirar_rejogada" -> { a.removerRejogada(id()); null }
                            "anotar" -> { val c = campos(1); a.cronometro.anotar(id(), c["h"], c["m"], c["s"], c["day"], c["total"] == "true", c["post"] == "true"); null }
                            "tirar_jogatina" -> { a.cronometro.removerJogatina(id()); null }
                            "mudar_jogatina" -> { val c = campos(1); a.cronometro.salvarJogatina(id(), c["h"], c["m"], c["s"], c["day"], c["post"]?.let { it == "true" }); null }
                            "renomear" -> a.renomear(g[0] as String, g[1] as String, g[2] as String, g[3] as String).let { listOf(it.quantos, if (g[4] as Boolean) a.desfazerRenomear(it) else -1) }
                            "meta" -> a.mudarMeta(g[0] as String)
                            "favoritos" -> { a.guardarFavoritos(g[0].m().entries.associate { it.key.toInt() to it.value as Long }); null }
                            "em_uso" -> a.emUso(g[0] as String).map { listOf(it.valor, it.genero, it.quantos) }
                            else -> fail("ação desconhecida: ${x["acao"]}")
                        }
                    } catch (e: Aviso) { erro = e.message!!; null }
                    val onde = "${p.name}, ação $n ${x["acao"]} $g"
                    conferir(x["erro"], erro, "$onde: mensagem")
                    conferir(x["resultado"], r, "$onde: resultado")
                    x["estado"]?.let { conferir(it, estado(a), "$onde: dados") }
                    x["leituras"]?.let { leituras(a, it.m(), onde) }
                    x["historias"]?.let { historias(a, it.m(), onde) }
                }
                println("${p.name}: ${acoes.size} ações iguais")
                // e a cópia de segurança: a do computador abre aqui, e a daqui vai ser aberta no computador
                val feita = a.seguranca.fazer(File(p, "copia-do-kotlin.zip"))
                File(p, "estado-do-kotlin.json").writeText(Json.escrever(estado(a)))
                assertEquals(0, feita.faltaram)
                val antes = estado(a)
                val r = a.seguranca.restaurar(File(p, "copia.zip"))
                conferir(antes - "settings", estado(a) - "settings", "${p.name}: cópia do computador restaurada")
                a.seguranca.desfazerRestaurar(r.desfazer)
                conferir(antes - "settings", estado(a) - "settings", "${p.name}: restauração desfeita")
                planilhas(a, p)
                a.close()
            } catch (e: Diferente) {
                diferencas += e.message!!
            } finally {
                Agora.instante = { Instant.now() }
                casa.deleteRecursively()
            }
        }
        concluir()
    }
}
