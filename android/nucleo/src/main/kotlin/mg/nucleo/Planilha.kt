package mg.nucleo

import java.io.InputStream
import java.io.OutputStream
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.temporal.ChronoUnit

/** Importar e exportar a planilha, no formato "Jogos Zerados". Igual ao spreadsheet.py do computador. */
class Planilha(private val a: Acervo) {
    private companion object {
        val CABECALHOS = linkedMapOf(
            "name" to listOf("jogo", "nome"), "console" to listOf("console", "plataforma"), "genre" to listOf("genero"), "subgenre" to listOf("tipo", "subgenero"),
            "started_on" to listOf("iniciado", "inicio", "comecei"), "finished_on" to listOf("finalizado", "abandonado em", "data do drop", "terminei", "data de termino"),
            "playtime" to listOf("tempo"), "score" to listOf("nota"), "difficulty" to listOf("dif"), "completion" to listOf("condicao"), "drop_reason" to listOf("motivo", "por que abandonou"),
            "review" to listOf("review", "resenha", "opiniao", "anotacoes", "anotacao"), "status" to listOf("status", "situacao"),
            "hundred" to listOf("100%", "100", "platina", "platinado", "fiz 100"), "estimate" to listOf("duracao estimada", "estimativa"),
            "interest" to listOf("vontade de jogar", "interesse", "vontade"), "queue" to listOf("proximos", "ordem na fila"))
        val SITUACAO = mapOf("zerado" to "played", "jogado" to "played", "played" to "played", "jogando" to "playing", "em andamento" to "playing", "playing" to "playing",
            "dropado" to "dropped", "dropped" to "dropped", "abandonado" to "dropped", "infinito" to INFINITO, "sem fim" to INFINITO, "endless" to INFINITO, "backlog" to "backlog", "na fila" to "backlog", "fila" to "backlog", "wishlist" to "wishlist",
            "desejado" to "wishlist", "desejo" to "wishlist", "lista de desejos" to "wishlist")
        val VONTADE = mapOf("quero muito" to "high", "muito" to "high", "alta" to "high", "talvez um dia" to "someday", "talvez" to "someday", "um dia" to "someday", "baixa" to "someday")
        val COMPARADOS = listOf("console", "genre", "subgenre", "started_on", "finished_on", "playtime_seconds", "score", "difficulty", "completion", "drop_reason", "review", "hundred", "hundred_on",
            "estimate_seconds", "interest")
        val NOMES = mapOf("status" to "situação", "console" to "console", "genre" to "gênero", "subgenre" to "subgênero", "started_on" to "início", "finished_on" to "término", "playtime_seconds" to "tempo",
            "score" to "nota", "difficulty" to "dificuldade", "completion" to "condição", "drop_reason" to "motivo do abandono", "review" to "opinião", "hundred" to "100%", "hundred_on" to "data do 100%",
            "estimate_seconds" to "duração estimada", "interest" to "vontade de jogar")
        val ITEM_DO_TOP = Regex("^\\s*(\\d{1,2})\\s*[.)ºª°-]*\\s*(.*?)\\s*$")
        val META = Regex("^meta de (\\d{4})$")
        val SIM = setOf("sim", "s", "x", "yes", "y", "1", "100", "100%", "ok", "feito", "platinado", "platina", "ouro", "true", "✓", "✔", "☑")
        val DIZ_CEM = Regex("\\b100\\s*%|\\bplatin(a|ei|ou|ado|ada)\\b")
        val NEGA_CEM = Regex("\\b(nao|nem|nunca|sem|falt\\w*|quase|perto|longe|menos|exceto|ainda|desisti\\w*|quero|vou|queria|tentar|tentei|tentando|rumo|pretendo|talvez|proxim\\w*)\\b|\\?")
        val TRECHOS = Regex("[,;.()/+\\n]|\\bmas\\b|\\be\\b")
        private const val CABECALHO = "#1F2430"
    }

    // ---------- Células ----------
    private fun escrito(v: Any?): String? = when (v) {
        null -> null
        is Double -> if (v % 1.0 == 0.0) v.toLong().toString() else v.toString()
        is LocalDateTime -> v.toString().replace('T', ' ').let { if (it.length == 16) "$it:00" else it }
        else -> v.toString()
    }
    private fun texto(v: Any?): String? = if (v is Boolean) null else limpo(escrito(v)).takeIf { it.isNotEmpty() && it != "-" }
    private fun longo(v: Any?): String? = if (v is String) v.replace("\r\n", "\n").replace("\r", "\n").trim().takeIf { it.isNotEmpty() && it != "-" } else texto(v)
    private fun dia(v: Any?): String? = when (v) {
        is LocalDateTime -> v.toLocalDate().toString()
        is Double -> if (v > 20000 && v < 80000) Xlsx.data(v).toLocalDate().toString() else null
        is String -> v.trim().let { t ->
            Regex("(\\d{1,2})/(\\d{1,2})/(\\d{4}|\\d{2})").matchEntire(t)?.destructured?.let { (d, m, y) -> val n = y.toInt(); valida(if (y.length == 4) n else if (n < 69) 2000 + n else 1900 + n, m, d) }
                ?: Regex("(\\d{4})-(\\d{1,2})-(\\d{1,2})").matchEntire(t)?.destructured?.let { (y, m, d) -> valida(y.toInt(), m, d) }
        }
        else -> null
    }
    private fun valida(ano: Int, mes: String, dia: String) = try { LocalDate.of(ano, mes.toInt(), dia.toInt()).toString() } catch (e: java.time.DateTimeException) { null }
    private fun certos(s: Long?) = s?.takeIf { it in 1..MAXIMO_DE_SEGUNDOS }
    private fun tempo(v: Any?): Long? = certos(when (v) {
        is Tempo -> arredondar(v.segundos)
        is LocalDateTime -> if (v.year > 1900) null else arredondar(ChronoUnit.MILLIS.between(LocalDateTime.of(1899, 12, 30, 0, 0), v) / 1000.0)
        is Double -> arredondar(v * if (v >= 1 && v * 4 % 1.0 == 0.0) 3600 else 86400)
        is String -> if (texto(v) == null) null else try { lerDuracao(v) } catch (e: Invalido) { null }
        else -> null
    })
    private fun horas(v: Any?): Long? = if (v is Double) certos(arredondar(v * 3600)) else tempo(v)
    private fun nota(v: Any?): Long? = (if (v is String) v.trim().takeIf { t -> t.isNotEmpty() && t.all { it.isDigit() } }?.toDoubleOrNull() else v as? Double)?.let { arredondar(it) }?.takeIf { it in 1..11 }
    private fun cem(v: Any?): Pair<Boolean, String?> {
        dia(v)?.let { return true to it }
        if (v is Boolean) return v to null
        return (chave(escrito(v)).trim(' ', '.', '!') in SIM) to null
    }
    private fun dizCem(t: String?) = chave(t).split(TRECHOS).any { DIZ_CEM.containsMatchIn(it) && !NEGA_CEM.containsMatchIn(it) }

    // ---------- Ler ----------
    class Lida {
        val jogos = ArrayList<LinkedHashMap<String, Any?>>()
        var consoles = emptyList<String>()
        var generos = emptyList<String>()
        val tipos = LinkedHashMap<String, List<String>>()
        var jornada: String? = null
        var recado: String? = null
        val top = ArrayList<Triple<Int, String, String?>>()
        val conquistas = ArrayList<Pair<String, String?>>()
        val avisos = ArrayList<String>()
        val abas = ArrayList<Triple<String, String, Int>>()
        val rejogadas = ArrayList<Map<String, Any?>>()
        val fila = ArrayList<Triple<Int, String, String?>>()
        val metas = sortedMapOf<String, Int>()
    }

    fun ler(origem: InputStream): Lida {
        val abas = try { Xlsx.ler(origem) } catch (e: Aviso) { throw e } catch (e: Exception) { throw Aviso("Não consegui ler essa planilha. Salve como .xlsx e tente de novo.") }
        val l = Lida()
        val vistos = HashMap<Pair<String, Boolean>, MutableSet<String>>()
        for (aba in abas) if (!listas(aba, l) && !rejogadas(aba, l)) jogos(aba, l, vistos)
        paineis(abas, l)
        if (l.jogos.isEmpty()) l.avisos += "Não encontrei nenhuma aba com jogos (cabeçalho com Console/Gênero)."
        return l
    }

    private fun jogos(aba: Aba, l: Lida, vistos: MutableMap<Pair<String, Boolean>, MutableSet<String>>) {
        val inicio = (1..3).firstOrNull { texto(aba[1, it]) != null } ?: return
        val titulos = generateSequence(inicio) { it + 1 }.takeWhile { it <= aba.colunas && texto(aba[1, it]) != null }.map { chave(escrito(aba[1, it])) }.toList()
        val onde = LinkedHashMap<String, Int>()
        for ((campo, nomes) in CABECALHOS) {
            val i = titulos.indexOfFirst { it in nomes }.takeIf { it >= 0 } ?: titulos.indexOfFirst { t -> nomes.any { t.startsWith(it) } }
            if (i >= 0) onde[campo] = inicio + i
        }
        onde.putIfAbsent("name", inicio)
        if ("console" !in onde && "genre" !in onde) return
        if (listOf("started_on", "finished_on", "status", "playtime", "score").none { it in onde }) return
        val juntos = titulos.joinToString(" | ")
        val tipo = if ("data do drop" in juntos || "abandonado em" in juntos || "motivo" in juntos) "dropped" else if ("status" in onde) "status" else "zerados"
        var quantos = 0
        for (n in 2..aba.linhas) {
            fun v(campo: String) = onde[campo]?.let { aba[n, it] }
            val nome = texto(v("name")) ?: continue
            val fim = dia(v("finished_on"))
            val situacao = when (tipo) {
                "dropped" -> "dropped"
                "status" -> SITUACAO[chave(escrito(v("status")))] ?: if (fim != null) "played" else if (dia(v("started_on")) != null) "playing" else "backlog"
                else -> if (fim != null) "played" else "playing"
            }
            val naFila = situacao in SITUACOES_DA_FILA
            val j = linkedMapOf<String, Any?>("name" to nome, "status" to situacao, "console" to texto(v("console")), "genre" to texto(v("genre")), "subgenre" to texto(v("subgenre")),
                "started_on" to dia(v("started_on")), "finished_on" to fim, "playtime_seconds" to tempo(v("playtime")), "score" to nota(v("score")),
                "difficulty" to texto(v("difficulty"))?.uppercase()?.takeIf { it in DIFICULDADES }, "completion" to texto(v("completion")), "drop_reason" to longo(v("drop_reason")), "review" to longo(v("review")),
                "estimate_seconds" to horas(v("estimate")), "interest" to if (naFila) VONTADE[chave(escrito(v("interest")))] else null)
            (v("queue") as? Double)?.let { if (it in 1.0..99.0 && naFila) l.fila += Triple(it.toInt(), nome, j["console"] as String?) }
            var (fez, quando) = if ("hundred" in onde) cem(v("hundred")) else false to null
            if (!fez && dizCem(j["completion"] as String?)) fez = true
            if (fez && quando == null) quando = fim
            j["hundred"] = if (fez) 1L else 0L
            j["hundred_on"] = quando
            val cru = v("playtime")
            if (cru != null && cru != "" && cru != "-" && j["playtime_seconds"] == null) l.avisos += "“$nome”: não entendi o tempo “${escrito(cru)}”, deixei em branco."
            val consoles = vistos.getOrPut(chaveDoNome(nome) to naFila) { LinkedHashSet() }
            val console = chave(j["console"] as String?)
            if (console in consoles) { l.avisos += "“$nome” aparece mais de uma vez na planilha; usei a primeira."; continue }
            if (consoles.isNotEmpty() && ("" in consoles || console.isEmpty())) l.avisos += "“$nome” aparece com console e sem console; confira se são dois jogos mesmo."
            consoles += console
            l.jogos += j
            quantos++
        }
        l.abas += Triple(aba.nome, tipo, quantos)
    }

    private fun rejogadas(aba: Aba, l: Lida): Boolean {
        if (chave(escrito(aba[1, 1])) != "rejogada de") return false
        for (n in 2..aba.linhas) {
            val nome = texto(aba[n, 1]) ?: continue
            l.rejogadas += mapOf("name" to nome, "console" to texto(aba[n, 2]), "started_on" to dia(aba[n, 3]), "finished_on" to dia(aba[n, 4]), "playtime_seconds" to tempo(aba[n, 5]), "note" to longo(aba[n, 6]),
                "do_jogo" to texto(aba[n, 7]))
        }
        return true
    }

    private fun listas(aba: Aba, l: Lida): Boolean {
        if (chave(escrito(aba[1, 1])) != "console" || chave(escrito(aba[1, 2])) != "genero") return false
        fun coluna(c: Int) = (2..aba.linhas).map { texto(aba[it, c]) }
        if (aba.linhas < 2) return true
        l.consoles = juntarSemRepetir(l.consoles, coluna(1))
        l.generos = juntarSemRepetir(l.generos, coluna(2))
        for (c in 3..aba.colunas) texto(aba[1, c])?.let { l.tipos[it] = juntarSemRepetir(l.tipos[it].orEmpty(), coluna(c)) }
        return true
    }

    private fun paineis(abas: List<Aba>, l: Lida) {
        val achados = HashMap<String, Triple<Aba, Int, Int>>()
        for (aba in abas) for (n in aba.celulas.keys.sorted()) for ((c, v) in aba.celulas.getValue(n).toSortedMap()) {
            if (v !is String) continue
            var nome = chave(v).trimEnd(':').trim()
            if (nome == "10 jogos favoritos" || nome == "jogos favoritos") nome = "top 10 jogos favoritos"
            if (nome in setOf("criada em", "recadinho", "top 10 jogos favoritos", "conquistas")) achados.putIfAbsent(nome, Triple(aba, n, c))
            META.find(nome)?.let { m -> (aba[n, c + 1] as? Double)?.let { if (it in 1.0..999.0) l.metas.putIfAbsent(m.groupValues[1], it.toInt()) } }
        }
        achados["criada em"]?.let { (aba, n, c) -> l.jornada = (c + 1..c + 5).firstNotNullOfOrNull { dia(aba[n, it]) } }
        achados["recadinho"]?.let { (aba, n, c) -> l.recado = (aba[n + 1, c] as? String)?.trim()?.ifEmpty { null } }
        achados["top 10 jogos favoritos"]?.let { (aba, n, c) ->
            for (i in 1..10) {
                val m = escrito(aba[n + i, c])?.let { ITEM_DO_TOP.find(it) } ?: break
                val p = m.groupValues[1].toInt()
                if (p in 1..10 && m.groupValues[2].isNotEmpty()) l.top += Triple(p, m.groupValues[2], texto(aba[n + i, c + 1]))
            }
        }
        achados["conquistas"]?.let { (aba, n, c) ->
            for (r in n + 1..n + 3) {
                val nomes = (c until c + 6).filter { aba[r, it] is String }.associateBy { chave(aba[r, it] as String) }
                val titulo = nomes["conquista"] ?: continue
                for (x in r + 1 until r + 200) l.conquistas += (texto(aba[x, titulo]) ?: break) to nomes["data"]?.let { dia(aba[x, it]) }
                break
            }
        }
    }

    // ---------- Importar ----------
    class Relatorio {
        val novos = ArrayList<String>()
        val mudados = ArrayList<Pair<String, List<String>>>()
        val iguais = ArrayList<String>()
        val favoritos = ArrayList<String>()
        val conquistas = ArrayList<String>()
        val ajustes = ArrayList<String>()
        val listas = ArrayList<String>()
        val avisos = ArrayList<String>()
        var abas: List<Triple<String, String, Int>> = emptyList()
        var rejogadas = 0
        var fila: List<String> = emptyList()
        val temMudanca get() = novos.isNotEmpty() || mudados.isNotEmpty() || favoritos.isNotEmpty() || conquistas.isNotEmpty() || ajustes.isNotEmpty() || listas.isNotEmpty() || rejogadas > 0 || fila.isNotEmpty()
        val resumo get() = "Importação concluída: ${plural(novos.size, "novo", "novos")}, ${plural(mudados.size, "atualizado", "atualizados")}, ${iguais.size} sem mudanças. Uma cópia dos dados foi guardada antes."
        val extras: List<String> get() = buildList {
            if (listas.isNotEmpty()) add("Listas: ${listas.joinToString()} novos nas sugestões")
            if (favoritos.isNotEmpty()) add("Favoritos: ${favoritos.joinToString()}")
            if (conquistas.isNotEmpty()) add("Conquistas: ${conquistas.joinToString()}")
            if (rejogadas > 0) add(plural(rejogadas, "rejogada nova", "rejogadas novas"))
            if (fila.isNotEmpty()) add("Próximos: ${fila.joinToString()}")
            if (ajustes.isNotEmpty()) add("Também: ${ajustes.joinToString()}")
        }
    }

    private class SoParaVer : RuntimeException()

    /** O que mudaria, sem mudar nada: a mesma rotina, desfeita no fim. */
    fun previa(l: Lida, substituir: Boolean): Relatorio {
        val r = Relatorio()
        try { a.banco.junto { aplicar(l, substituir, r); throw SoParaVer() } } catch (e: SoParaVer) { }
        return r
    }

    fun importar(l: Lida, substituir: Boolean): Relatorio {
        Dados.copiarPara(a.banco, a.arquivo, java.io.File(a.copias, "backlog-antes-da-importacao-${a.carimbo()}.db"))
        Dados.podarCopias(a.copias)
        return Relatorio().also { r -> a.banco.junto { aplicar(l, substituir, r) } }
    }

    private fun vazio(v: Any?) = v == null || v == "" || v == 0L
    private fun filaDe(l: Linha) = l["status"] in SITUACOES_DA_FILA

    private fun combinar(linhas: List<Linha>, porNome: Map<String, List<Linha>>): Map<Int, Linha> {
        val chaves = linhas.map { chaveDoNome(it.texto("name")) }
        val vezes = Resumos.contar(chaves)
        fun console(e: Linha, r: Linha) = chave(e.texto("console")) == chave(r.texto("console"))
        val regras = listOf<(Linha, Linha, String) -> Boolean>({ e, r, _ -> console(e, r) && filaDe(e) == filaDe(r) }, { e, r, _ -> console(e, r) },
            { e, r, k -> vezes[k] == 1 || e.cheio("console") == null || r.cheio("console") == null })
        val alvos = HashMap<Int, Linha>()
        val usados = HashSet<Long>()
        for (regra in regras) linhas.forEachIndexed { i, e ->
            if (i in alvos) return@forEachIndexed
            porNome[chaves[i]].orEmpty().filter { it.id !in usados && regra(e, it, chaves[i]) }
                .maxWithOrNull(compareBy({ it["status"] == e["status"] }, { filaDe(it) == filaDe(e) }, { it["status"] == "played" }, { -it.id }))?.let { alvos[i] = it; usados += it.id }
        }
        return alvos
    }

    private fun aplicar(l: Lida, substituir: Boolean, r: Relatorio) {
        val b = a.banco
        r.avisos += l.avisos
        r.abas = l.abas
        var listas = Dados.listas(b)
        val antes = listas
        val vindas = l.tipos.flatMap { (g, ts) -> ts.map { converterGenero(g, it, antes.tipos) } } + l.generos.map { converterGenero(it, null, antes.tipos) }
        listas = Dados.acrescentar(listas, l.consoles, vindas.map { it.first }, vindas)
        val jogos = l.jogos.map { LinkedHashMap(it) }
        for (j in jogos) {
            j["console"] = oficial(j["console"] as String?, listas.consoles)
            val (g, s) = converterGenero(j["genre"] as String?, j["subgenre"] as String?, listas.tipos)
            j["genre"] = if (g.isNullOrEmpty()) g else oficial(g, listas.generos)
            j["subgenre"] = if (!g.isNullOrEmpty() && !s.isNullOrEmpty()) oficial(s, listas.tipos[j["genre"]].orEmpty()) else s
        }
        listas = Dados.acrescentar(listas, jogos.map { it["console"] as String? }, jogos.map { it["genre"] as String? }, jogos.map { it["genre"] as String? to it["subgenre"] as String? })
        fun somaram(depois: Int, antes: Int, nome: String) { if (depois > antes) r.listas += "${depois - antes} $nome" }
        somaram(listas.consoles.size, antes.consoles.size, "console(s)")
        somaram(listas.generos.size, antes.generos.size, "gênero(s)")
        somaram(listas.tipos.values.sumOf { it.size }, antes.tipos.values.sumOf { it.size }, "tipo(s)")
        Dados.guardarListas(b, listas)

        val porNome = b.ler("SELECT * FROM games ORDER BY id").groupBy { chaveDoNome(it.texto("name")) }
        val jogados = HashMap<Pair<String, String?>, Long>()
        val esperando = HashMap<Pair<String, String?>, Long>()
        fun lembrar(k: String, console: String?, id: Long, naFila: Boolean) { val m = if (naFila) esperando else jogados; m[k to chave(console)] = id; m.putIfAbsent(k to null, id) }
        fun achar(nome: String, console: String?, naFila: Boolean = false): Long? {
            val k = chaveDoNome(nome)
            val ordem = if (naFila) listOf(esperando, jogados) else listOf(jogados, esperando)
            for (c in listOf(k to chave(console), k to null)) for (m in ordem) m[c]?.let { return it }
            return null
        }
        val alvos = combinar(jogos, porNome)
        jogos.forEachIndexed { i, j ->
            val nome = j.texto("name")
            val k = chaveDoNome(nome)
            val naFila = filaDe(j)
            val atual = alvos[i]
            if (atual == null) {
                val mesmos = porNome[k].orEmpty()
                if (mesmos.isNotEmpty() && (j.cheio("console") == null || mesmos.any { chave(it.texto("console")) == chave(j.texto("console")) })) {
                    r.avisos += "“$nome” aparece em mais de uma aba; fiquei com a primeira."
                    return@forEachIndexed
                }
                val id = Dados.inserirJogo(b, j.filterValues { it != null }, mudado = (j["finished_on"] ?: j["started_on"])?.let { "${it}T12:00:00+00:00" })
                Dados.acertarConquistaDoCem(b, id)
                lembrar(k, j["console"] as String?, id, naFila)
                r.novos += nome
                return@forEachIndexed
            }
            lembrar(k, j["console"] as String?, atual.id, naFila)
            val muda = LinkedHashMap<String, Any?>()
            for (campo in COMPARADOS) { val novo = j[campo]; if (!vazio(novo) && novo != atual[campo] && (substituir || vazio(atual[campo]))) muda[campo] = novo }
            if (j["status"] != atual["status"] && (substituir || AVANCO_DA_SITUACAO.getValue(j.texto("status")) > (AVANCO_DA_SITUACAO[atual.texto("status")] ?: 0))) muda["status"] = j["status"]
            if (muda.isEmpty()) r.iguais += nome
            else {
                Dados.mudarJogo(b, atual.id, muda)
                Dados.acertarConquistaDoCem(b, atual.id)
                r.mudados += nome to muda.keys.map { NOMES[it] ?: it }
            }
        }
        for ((k, linhas) in porNome) for (x in linhas.sortedWith(compareBy({ it["status"] != "played" }, { it.id })))
            if ((k to chave(x.texto("console"))) !in (if (filaDe(x)) esperando else jogados)) lembrar(k, x["console"] as String?, x.id, filaDe(x))

        val topAtual = Dados.favoritos(b).associate { it.numero("position")!!.toInt() to it.id }
        var top = topAtual.toMap()
        for ((posicao, nome, console) in l.top) {
            val id = achar(nome, console)
            if (id == null) { r.avisos += "Favoritos: não achei “$nome” na biblioteca."; continue }
            if (top[posicao] == id) continue
            if (id in top.values) { if (!substituir) continue; top = top.filterValues { it != id } }
            if (posicao !in top || substituir) { top = top + (posicao to id); r.favoritos += "${posicao}º $nome" }
        }
        if (top != topAtual) Dados.guardarFavoritos(b, top)

        val sabidas = b.ler("SELECT title, achieved_on FROM achievements").mapTo(HashSet()) { chave(it.texto("title")) to it["achieved_on"] as String? }
        for ((titulo, quando) in l.conquistas) if (sabidas.add(chave(titulo) to quando)) { Dados.conquista(b, titulo, quando); r.conquistas += titulo }

        for ((ajuste, valor, nome) in listOf(Triple("journey_start", l.jornada, "data de início da jornada"), Triple("note", l.recado, "recadinho")) + l.metas.map { Triple("goal_${it.key}", it.value.toString(), "meta de ${it.key}") }) {
            val atual = Dados.ajuste(b, ajuste)
            if (!valor.isNullOrEmpty() && (substituir || atual.isNullOrEmpty()) && atual != valor) { Dados.guardarAjuste(b, ajuste, valor); r.ajustes += nome }
        }

        val marcas = Dados.rejogadas(b).mapTo(HashSet()) { listOf(it["game_id"], it["started_on"], it["finished_on"], it["playtime_seconds"]) }
        for (x in l.rejogadas) {
            val id = achar(x.texto("name"), x["do_jogo"] as String?)
            if (id == null) { r.avisos += "Rejogadas: não achei “${x["name"]}” na biblioteca."; continue }
            val marca = listOf(id, x["started_on"], x["finished_on"], x["playtime_seconds"])
            if (marca.drop(1).all { it == null } || !marcas.add(marca)) continue
            Dados.inserirRejogada(b, id, x + ("console" to oficial(x["console"] as String?, listas.consoles)))
            r.rejogadas++
        }

        Dados.guardarFila(b, Dados.fila(b))
        val filaAtual = Dados.fila(b)
        if (l.fila.isNotEmpty() && (substituir || filaAtual.isEmpty())) {
            val quer = l.fila.sortedWith(compareBy({ it.first }, { it.second })).map { achar(it.second, it.third, naFila = true) to it.second }
            val ids = quer.mapNotNull { it.first }
            if (ids.isNotEmpty()) { val nova = Dados.guardarFila(b, ids + (filaAtual - ids.toSet())); if (nova != filaAtual) r.fila = quer.filter { it.first in nova }.map { it.second } }
        }
    }

    // ---------- Exportar ----------
    fun nome() = "masterizando-games-${Agora.hoje()}.xlsx"

    fun exportar(saida: OutputStream) {
        val b = a.banco
        val jogos = b.ler("SELECT * FROM games ORDER BY COALESCE(started_on, finished_on, created_at), name COLLATE NOCASE")
        fun c(v: Any?, cor: String? = null) = Xlsx.Celula(v, cor)
        fun d(iso: Any?) = lerDia(iso as String?)
        fun console(j: Linha) = c(j["console"], j.cheio("console")?.let(::corDoConsole))
        fun nota(j: Linha) = c(j["score"], j.numero("score")?.let { corDaNota(it.toInt()) })
        fun dificuldade(j: Linha) = c(j["difficulty"], j.cheio("difficulty")?.let(::corDaDificuldade))
        fun tempo(j: Linha) = c(j.numero("playtime_seconds")?.takeIf { it > 0 }?.let { Tempo(it.toDouble()) })
        fun durar(j: Linha) = c(duracao(j.numero("estimate_seconds")).ifEmpty { null })
        fun folha(nome: String, titulos: List<String>, linhas: List<List<Xlsx.Celula>>, larguras: List<Int>) = Xlsx.Folha(nome, listOf(titulos.map { c(it, CABECALHO) }) + linhas, larguras, filtro = true)

        val depois = Dados.jogatinas(b).map(::jogatina).filter { it.depois }.groupBy { it.jogo }.mapValues { (_, v) -> v.sumOf { it.segundos } }
        val zerados = folha("Jogos Zerados", listOf("Jogo", "Console", "Gênero", "Subgênero", "Iniciado", "Finalizado", "Tempo", "Nota", "Dif.", "Condição de zeramento", "100%", "Opinião", "Duração estimada", "Situação", "Pós-zeramento"),
            jogos.filter { it["status"] == "played" || it["status"] == "playing" }.map { j -> listOf(c(j["name"]), console(j), c(j["genre"]), c(j["subgenre"]), c(d(j["started_on"])),
                c(if (j["status"] == "played") d(j["finished_on"]) else "-"), tempo(j), nota(j), dificuldade(j), c(j["completion"]),
                if ((j.numero("hundred") ?: 0) != 0L) c(d(j["hundred_on"]) ?: "Sim", "#F2C14E") else c(null), c(j["review"]), durar(j), c(SITUACOES[j["status"]]), c(depois[j.id]?.let { Tempo(it.toDouble()) })) },
            listOf(44, 14, 16, 20, 12, 12, 11, 7, 7, 34, 12, 50, 18, 12, 15))
        val abandonados = folha("Abandonados", listOf("Jogo", "Console", "Gênero", "Subgênero", "Iniciado", "Abandonado em", "Tempo", "Motivo do abandono", "Nota", "Dif.", "Condição de zeramento", "Opinião"),
            jogos.filter { it["status"] == "dropped" }.map { j -> listOf(c(j["name"]), console(j), c(j["genre"]), c(j["subgenre"]), c(d(j["started_on"])), c(d(j["finished_on"]) ?: "-"), tempo(j), c(j["drop_reason"]), nota(j),
                dificuldade(j), c(j["completion"]), c(j["review"])) }, listOf(44, 14, 16, 20, 12, 13, 11, 50, 7, 7, 30, 50))
        val lugar = Dados.fila(b).withIndex().associate { it.value to it.index + 1 }
        val espera = folha("Na fila e desejos", listOf("Jogo", "Situação", "Console", "Gênero", "Subgênero", "Duração estimada", "Vontade de jogar", "Próximos", "Iniciado", "Tempo", "Nota", "Dif.", "Anotações"),
            jogos.filter(::filaDe).sortedWith(compareBy({ lugar[it.id] ?: 99 }, { Filtros.PESO_DA_VONTADE[it.texto("interest")] ?: 1 })).map { j -> listOf(c(j["name"]), c(SITUACOES[j["status"]]), console(j), c(j["genre"]),
                c(j["subgenre"]), durar(j), c(j.cheio("interest")?.let { VONTADES[it] }), c(lugar[j.id]), c(d(j["started_on"])), tempo(j), nota(j), dificuldade(j), c(j["review"])) }, listOf(44, 16, 14, 16, 20, 18, 17, 10, 12, 11, 7, 7, 50))
        val semFim = jogos.filter { it["status"] == INFINITO }
        val infinitos = folha("Infinitos", listOf("Jogo", "Situação", "Console", "Gênero", "Subgênero", "Iniciado", "Finalizado", "Tempo", "Nota", "Dif.", "Opinião"),
            semFim.map { j -> listOf(c(j["name"]), c(SITUACOES[j["status"]]), console(j), c(j["genre"]), c(j["subgenre"]), c(d(j["started_on"])), c(d(j["finished_on"])), tempo(j), nota(j), dificuldade(j), c(j["review"])) }, listOf(44, 12, 14, 16, 20, 12, 12, 11, 7, 7, 50))
        val porId = jogos.associateBy { it.id }
        val rejogadas = folha("Rejogadas", listOf("Rejogada de", "Onde joguei", "Começo", "Fim", "Duração", "Anotação", "Console do jogo"),
            Dados.rejogadas(b).mapNotNull { x -> porId[x.numero("game_id")]?.let { j -> listOf(c(j["name"]), console(x), c(d(x["started_on"])), c(d(x["finished_on"])), tempo(x), c(x["note"]), c(j["console"])) } },
            listOf(44, 14, 12, 12, 11, 60, 16))

        fun forte(t: String) = listOf(Xlsx.Celula(t, forte = true))
        val top = Dados.favoritos(b).associateBy { it.numero("position")!!.toInt() }
        val painel = Xlsx.Folha("Painel", buildList {
            add(forte("MINHA LISTA DE JOGOS"))
            add(listOf(c("Criada em:"), c(d(Dados.ajuste(b, "journey_start")))))
            for (x in b.ler("SELECT key, value FROM settings WHERE key LIKE 'goal_%' ORDER BY key")) x.numero("value")?.let { add(listOf(c("Meta de ${x.texto("key").substring(5)}:"), c(it))) }
            add(emptyList()); add(forte("RECADINHO")); add(listOf(c(Dados.ajuste(b, "note")))); add(emptyList()); add(forte("10 JOGOS FAVORITOS"))
            for (p in 1..10) add(listOf(c("$p. ${top[p]?.texto("name").orEmpty()}".trimEnd()), c(top[p]?.get("console"))))
            add(emptyList()); add(forte("CONQUISTAS")); add(listOf(c("Conquista"), c("Data")))
            for (x in b.ler("SELECT title, achieved_on FROM achievements WHERE kind = 'manual' ORDER BY achieved_on IS NULL, achieved_on DESC, id DESC")) add(listOf(c(x["title"]), c(d(x["achieved_on"]))))
        }, listOf(52, 14))
        val l = a.listas(jogos)
        val altura = maxOf(l.consoles.size, l.generos.size, l.generos.maxOfOrNull { l.tipos[it].orEmpty().size } ?: 0)
        val listas = Xlsx.Folha("Listas", listOf((listOf("Console", "Gênero") + l.generos).map { Xlsx.Celula(it, forte = true) }) +
            (0 until altura).map { i -> listOf(c(l.consoles.getOrNull(i)), c(l.generos.getOrNull(i))) + l.generos.map { g -> c(l.tipos[g].orEmpty().getOrNull(i)) } })
        Xlsx.escrever(saida, listOf(zerados, abandonados, espera) + (if (semFim.isEmpty()) emptyList() else listOf(infinitos)) + listOf(rejogadas, painel, listas))
    }
}
