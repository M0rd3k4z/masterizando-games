package mg.nucleo

import java.io.File
import java.io.IOException
import java.time.LocalDate

/** O banco de dados: esquema, conversão das versões antigas, listas, fila, lixeira e cópias. Igual ao store.py do computador. */
object Dados {
    // ---------- Criar e atualizar ----------
    private fun completar(b: Banco, tabela: String, colunas: Map<String, String>) {
        val tem = b.ler("PRAGMA table_info($tabela)").mapTo(HashSet()) { it.texto("name") }
        for ((coluna, tipo) in colunas) if (coluna !in tem) b.fazer("ALTER TABLE $tabela ADD COLUMN $coluna $tipo")
    }

    fun versao(b: Banco): Int = b.numero("PRAGMA user_version").toInt()

    /** Cria o banco ou atualiza um antigo. Pode rodar quantas vezes for. */
    fun preparar(b: Banco) = b.junto {
        TABELAS.forEach { b.fazer(it) }
        completar(b, "games", COLUNAS_DOS_JOGOS)
        completar(b, "achievements", mapOf("kind" to "TEXT NOT NULL DEFAULT 'manual'"))
        completar(b, "sessions", mapOf("post" to "INTEGER NOT NULL DEFAULT 0"))      // 1: pós-zeramento, a única que não está somada no tempo do jogo
        val versao = versao(b)
        if (versao < 3) converterAntigos(b)
        if (versao < 4) converterGeneros(b)
        if (versao < 5) converterCem(b)
        if (versao < 6) converterNomes(b)
        if (versao < VERSAO_DOS_DADOS) b.fazer("PRAGMA user_version = $VERSAO_DOS_DADOS")
        INDICES.forEach { b.fazer(it) }
    }

    private fun converterAntigos(b: Banco) {
        val listas = listas(b)
        for (j in b.ler("SELECT id, rating, score, genres, genre, subgenre, platforms, console FROM games")) {
            val muda = LinkedHashMap<String, Any?>()
            val estrelas = (j["rating"] as? Number)?.toDouble()
            if (j["score"] == null && estrelas != null) arredondar(estrelas * 2).let { if (it in 1..10) muda["score"] = it }
            if (j.texto("genre").isEmpty() && j.texto("genres").isNotEmpty()) {
                val partes = j.texto("genres").split(",").map { it.trim() }.filter { it.isNotEmpty() }
                if (partes.isNotEmpty()) {
                    muda["genre"] = partes[0]
                    if (partes.size > 1 && j.texto("subgenre").isEmpty()) muda["subgenre"] = partes[1]
                }
            }
            if (j.texto("console").isEmpty() && j.texto("platforms").isNotEmpty() && ',' !in j.texto("platforms"))
                muda["console"] = oficial(j.texto("platforms"), listas.consoles)
            if (muda.isNotEmpty()) b.fazer("UPDATE games SET ${muda.keys.joinToString { "$it = ?" }} WHERE id = ?", *muda.values.toTypedArray(), j.id)
        }
    }

    private fun converterGeneros(b: Banco) {
        var convertidos = 0
        for (j in b.ler("SELECT id, genre, subgenre FROM games")) {
            if (j.texto("genre").isEmpty() && j.texto("subgenre").isEmpty()) continue
            val (genero, sub) = converterGenero(j["genre"] as String?, j["subgenre"] as String?)
            b.fazer("INSERT OR REPLACE INTO genre_review (game_id, old_genre, old_subgenre) VALUES (?, ?, ?)", j.id, j["genre"], j["subgenre"])
            if (genero != j["genre"] || sub != j["subgenre"]) b.fazer("UPDATE games SET genre = ?, subgenre = ? WHERE id = ?", genero, sub, j.id)
            convertidos++
        }
        guardarListas(b, listasPadrao(listas(b).consoles))
        if (convertidos > 0) guardarAjuste(b, "genre_review", "pending")
    }

    private fun converterCem(b: Banco) {
        for (j in b.ler("SELECT id, completion_tier, finished_on FROM games WHERE completion_tier IS NOT NULL AND completion_tier != ''"))
            if (chave(j.texto("completion_tier")) in setOf("ouro", "platina", "gold", "platinum", "100", "100%")) {
                b.fazer("UPDATE games SET hundred = 1, hundred_on = COALESCE(hundred_on, ?) WHERE id = ?", j["finished_on"], j.id)
                acertarConquistaDoCem(b, j.id)
            }
    }

    private val generosNovos by lazy { GENEROS_RENOMEADOS.entries.associate { chave(it.key) to it.value } }
    private val subgenerosNovos by lazy { SUBGENEROS_RENOMEADOS.entries.associate { chave(it.key) to it.value } }
    fun generoRenomeado(genero: String?) = generosNovos[chave(genero)] ?: genero
    fun subgeneroRenomeado(sub: String?) = subgenerosNovos[chave(sub)] ?: sub

    private fun converterNomes(b: Banco) {
        for (j in b.ler("SELECT id, genre, subgenre FROM games")) {
            val genero = generoRenomeado(j["genre"] as String?)
            val sub = subgeneroRenomeado(j["subgenre"] as String?)
            if (genero != j["genre"] || sub != j["subgenre"]) b.fazer("UPDATE games SET genre = ?, subgenre = ? WHERE id = ?", genero, sub, j.id)
        }
        if (ajuste(b, "taxonomy") == null) return
        val listas = listas(b)
        val tipos = LinkedHashMap<String, List<String>>()
        for ((g, subs) in listas.tipos) generoRenomeado(g)!!.let { tipos[it] = juntarSemRepetir(tipos[it].orEmpty(), subs.map(::subgeneroRenomeado)) }
        guardarListas(b, Listas(listas.consoles, juntarSemRepetir(emptyList(), listas.generos.map(::generoRenomeado)), tipos))
    }

    // ---------- Ajustes e listas ----------
    fun ajuste(b: Banco, nome: String): String? = b.valor("SELECT value FROM settings WHERE key = ?", nome)?.toString()

    fun guardarAjuste(b: Banco, nome: String, valor: Any?) {
        // sem "ON CONFLICT": o SQLite do Android 10 ainda não tem
        if (valor == null || valor == "") b.fazer("DELETE FROM settings WHERE key = ?", nome)
        else b.fazer("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", nome, valor.toString())
    }

    fun listas(b: Banco): Listas {
        val m = Json.ler(ajuste(b, "taxonomy")) as? Map<*, *> ?: return listasPadrao()
        fun textos(x: Any?) = (x as? List<*>).orEmpty().map { it.toString() }
        return Listas(textos(m["consoles"]), textos(m["genres"]), (m["types"] as? Map<*, *>).orEmpty().entries.associate { it.key.toString() to textos(it.value) })
    }

    fun guardarListas(b: Banco, l: Listas) =
        guardarAjuste(b, "taxonomy", Json.escrever(linkedMapOf("consoles" to l.consoles, "genres" to l.generos, "types" to l.tipos)))

    fun acrescentar(l: Listas, consoles: Iterable<String?> = emptyList(), generos: Iterable<String?> = emptyList(), pares: Iterable<Pair<String?, String?>> = emptyList()): Listas {
        var todos = juntarSemRepetir(l.generos, generos)
        val tipos = LinkedHashMap(l.tipos)
        for ((g, sub) in pares) {
            if (g.isNullOrEmpty() || sub.isNullOrEmpty()) continue
            val genero = oficial(g, todos) ?: continue
            todos = juntarSemRepetir(todos, listOf(genero))
            tipos[genero] = juntarSemRepetir(tipos[genero].orEmpty(), listOf(sub))
        }
        return Listas(juntarSemRepetir(l.consoles, consoles), todos, tipos)
    }

    // ---------- Jogos, favoritos e conquistas ----------
    fun inserirJogo(b: Banco, dados: Map<String, Any?>, criado: String? = null, mudado: String? = null): Long {
        val c = LinkedHashMap(dados.filterKeys { it in CAMPOS_EDITAVEIS })
        if ("status" !in c) c["status"] = "backlog"
        c["created_at"] = criado ?: Agora.iso()
        c["updated_at"] = mudado ?: c["created_at"]
        return b.inserir("INSERT INTO games (${c.keys.joinToString()}) VALUES (${c.keys.joinToString { "?" }})", *c.values.toTypedArray())
    }

    fun mudarJogo(b: Banco, id: Long, dados: Map<String, Any?>, marcar: Boolean = true) {
        val c = LinkedHashMap(dados.filterKeys { it in CAMPOS_EDITAVEIS })
        if (marcar) c["updated_at"] = Agora.iso()
        if (c.isNotEmpty()) b.fazer("UPDATE games SET ${c.keys.joinToString { "$it = ?" }} WHERE id = ?", *c.values.toTypedArray(), id)
    }

    fun favoritos(b: Banco) = b.ler("SELECT t.position, g.* FROM top10 t JOIN games g ON g.id = t.game_id ORDER BY t.position")

    fun guardarFavoritos(b: Banco, posicoes: Map<Int, Long>) {
        b.fazer("DELETE FROM top10")
        for ((posicao, jogo) in posicoes.toSortedMap()) b.fazer("INSERT INTO top10 (position, game_id) VALUES (?, ?)", posicao, jogo)
    }

    fun conquista(b: Banco, titulo: String, dia: String? = null, jogo: Long? = null, tipo: String = "manual") =
        b.inserir("INSERT INTO achievements (title, achieved_on, game_id, created_at, kind) VALUES (?, ?, ?, ?, ?)", titulo, dia, jogo, Agora.iso(), tipo)

    fun acertarConquistaDoCem(b: Banco, jogo: Long) {
        val j = b.ler("SELECT hundred, hundred_on FROM games WHERE id = ?", jogo).firstOrNull()
        val atual = b.ler("SELECT id FROM achievements WHERE game_id = ? AND kind = 'hundred'", jogo).firstOrNull()
        if (j != null && (j.numero("hundred") ?: 0) != 0L) {
            if (atual != null) b.fazer("UPDATE achievements SET achieved_on = ? WHERE id = ?", j["hundred_on"], atual.id)
            else conquista(b, TITULO_DO_CEM, j["hundred_on"] as String?, jogo, "hundred")
        } else if (atual != null) b.fazer("DELETE FROM achievements WHERE id = ?", atual.id)
    }

    // ---------- Próximos ----------
    fun fila(b: Banco): List<Long> = b.ler("SELECT game_id FROM up_next ORDER BY position").map { it.numero("game_id")!! }

    fun guardarFila(b: Banco, ids: Iterable<Long>): List<Long> {
        val certos = ids.distinct().filter { b.valor("SELECT status FROM games WHERE id = ?", it)?.toString() in SITUACOES_DA_FILA }.take(MAXIMO_NA_FILA)
        b.fazer("DELETE FROM up_next")
        certos.forEachIndexed { i, jogo -> b.fazer("INSERT INTO up_next (position, game_id) VALUES (?, ?)", i + 1, jogo) }
        return certos
    }

    // ---------- Rejogadas, jogatinas e registro ----------
    private const val ORDEM_DAS_REJOGADAS = "ORDER BY COALESCE(finished_on, started_on, created_at), id"
    fun rejogadas(b: Banco, jogo: Long? = null) =
        if (jogo == null) b.ler("SELECT * FROM replays $ORDEM_DAS_REJOGADAS") else b.ler("SELECT * FROM replays WHERE game_id = ? $ORDEM_DAS_REJOGADAS", jogo)

    fun inserirRejogada(b: Banco, jogo: Long, d: Map<String, Any?>, criada: String? = null) =
        b.inserir("INSERT INTO replays (game_id, started_on, finished_on, playtime_seconds, console, note, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            jogo, d["started_on"], d["finished_on"], d["playtime_seconds"], d["console"], d["note"], criada ?: Agora.iso())

    fun mudarRejogada(b: Banco, id: Long, dados: Map<String, Any?>) {
        val c = dados.filterKeys { it in CAMPOS_DA_REJOGADA }
        if (c.isNotEmpty()) b.fazer("UPDATE replays SET ${c.keys.joinToString { "$it = ?" }} WHERE id = ?", *c.values.toTypedArray(), id)
    }

    /** Da mais nova para a mais velha. */
    fun jogatinas(b: Banco, jogo: Long? = null) =
        if (jogo == null) b.ler("SELECT * FROM sessions ORDER BY day DESC, id DESC") else b.ler("SELECT * FROM sessions WHERE game_id = ? ORDER BY day DESC, id DESC", jogo)

    fun inserirJogatina(b: Banco, jogo: Long, dia: String, segundos: Long, criada: String? = null, depois: Boolean = false) =
        b.inserir("INSERT INTO sessions (game_id, day, seconds, created_at, post) VALUES (?, ?, ?, ?, ?)", jogo, dia, segundos, criada ?: Agora.iso(), if (depois) 1 else 0)

    fun registrar(b: Banco, jogo: Long?, nome: String?, tipo: String, de: String? = null, para: String? = null, dia: String? = null) =
        b.inserir("INSERT INTO activity (game_id, game_name, kind, from_status, to_status, day, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            jogo, nome.orEmpty(), tipo, de, para, dia ?: Agora.hoje().toString(), Agora.iso())

    fun registro(b: Banco, jogo: Long? = null) =
        if (jogo == null) b.ler("SELECT * FROM activity ORDER BY id") else b.ler("SELECT * FROM activity WHERE game_id = ? ORDER BY id", jogo)

    // ---------- Lixeira ----------
    /** Tira o jogo da biblioteca e guarda tudo dele. Devolve o número na lixeira. */
    fun jogarFora(b: Banco, jogo: Long): Long? {
        val j = b.ler("SELECT * FROM games WHERE id = ?", jogo).firstOrNull() ?: return null
        val fila = fila(b)
        val saiu = if (j.texto("status") in SITUACOES_DA_FILA) registrar(b, null, j.texto("name"), "removed", de = j.texto("status")) else null
        val tudo = linkedMapOf(
            "game" to j,
            "top10" to b.valor("SELECT position FROM top10 WHERE game_id = ?", jogo),
            "achievements" to b.ler("SELECT * FROM achievements WHERE game_id = ?", jogo),
            "genre_review" to b.ler("SELECT * FROM genre_review WHERE game_id = ?", jogo).firstOrNull(),
            "queue" to fila.indexOf(jogo).let { if (it >= 0) it + 1 else null },
            "replays" to b.ler("SELECT * FROM replays WHERE game_id = ?", jogo),
            "sessions" to b.ler("SELECT * FROM sessions WHERE game_id = ? ORDER BY id", jogo),
            "activity" to b.ler("SELECT id FROM activity WHERE game_id = ?", jogo).map { it.id },
            "removed_activity" to saiu,
        )
        val lixo = b.inserir("INSERT INTO trash (game_id, name, cover, data, deleted_at) VALUES (?, ?, ?, ?, ?)", jogo, j["name"], j["cover"], Json.escrever(tudo), Agora.iso())
        b.fazer("DELETE FROM achievements WHERE game_id = ? AND kind = 'hundred'", jogo)
        b.fazer("DELETE FROM games WHERE id = ?", jogo)
        guardarFila(b, fila - jogo)
        return lixo
    }

    @Suppress("UNCHECKED_CAST")
    fun trazerDaLixeira(b: Banco, lixo: Long): Long? {
        val item = b.ler("SELECT * FROM trash WHERE id = ?", lixo).firstOrNull() ?: return null
        val tudo = Json.ler(item.texto("data")) as? Linha ?: throw Aviso("Não consegui ler os dados guardados deste jogo.")
        fun varios(nome: String) = (tudo[nome] as? List<*>).orEmpty().filterIsInstance<Map<*, *>>() as List<Linha>
        val colunas = b.ler("PRAGMA table_info(games)").mapTo(HashSet()) { it.texto("name") }
        val j = LinkedHashMap((tudo["game"] as Linha).filterKeys { it in colunas })
        j["genre"] = generoRenomeado(j["genre"] as String?)
        j["subgenre"] = subgeneroRenomeado(j["subgenre"] as String?)
        if (b.existe("SELECT 1 FROM games WHERE id = ?", j["id"])) j.remove("id")
        val novo = b.inserir("INSERT INTO games (${j.keys.joinToString()}) VALUES (${j.keys.joinToString { "?" }})", *j.values.toTypedArray())
        val jogo = (j["id"] as? Number)?.toLong() ?: novo
        val posicao = tudo.numero("top10")
        if (posicao != null && !b.existe("SELECT 1 FROM top10 WHERE position = ?", posicao)) b.fazer("INSERT INTO top10 (position, game_id) VALUES (?, ?)", posicao, jogo)
        for (a in varios("achievements")) if (a["kind"] != "hundred") b.fazer("UPDATE achievements SET game_id = ? WHERE id = ? AND game_id IS NULL", jogo, a["id"])
        acertarConquistaDoCem(b, jogo)
        (tudo["genre_review"] as? Map<*, *>)?.let {
            b.fazer("INSERT OR REPLACE INTO genre_review (game_id, old_genre, old_subgenre) VALUES (?, ?, ?)", jogo, it["old_genre"], it["old_subgenre"])
        }
        for (r in varios("replays")) inserirRejogada(b, jogo, r, r["created_at"] as String?)
        for (s in varios("sessions")) inserirJogatina(b, jogo, s.texto("day"), s.numero("seconds")!!, s["created_at"] as String?, (s.numero("post") ?: 0) != 0L)
        for (a in (tudo["activity"] as? List<*>).orEmpty()) b.fazer("UPDATE activity SET game_id = ? WHERE id = ? AND game_id IS NULL", jogo, a)
        tudo["removed_activity"]?.let { b.fazer("DELETE FROM activity WHERE id = ? AND kind = 'removed'", it) }
        val lugar = tudo.numero("queue")?.toInt()
        if (lugar != null && lugar > 0 && j["status"] in SITUACOES_DA_FILA) {
            val fila = fila(b).toMutableList()
            if (fila.size < MAXIMO_NA_FILA) {
                fila.add(minOf(lugar - 1, fila.size), jogo)
                guardarFila(b, fila)
            }
        }
        b.fazer("DELETE FROM trash WHERE id = ?", lixo)
        return jogo
    }

    /** Apaga de vez o que está na lixeira há mais de 30 dias. Devolve as capas que eles usavam. */
    fun esvaziarLixeira(b: Banco, dias: Int = DIAS_NA_LIXEIRA): List<String> {
        val limite = Agora.instante().minusSeconds(dias * 86400L)
        val capas = ArrayList<String>()
        for (i in b.ler("SELECT id, cover, deleted_at FROM trash")) if (lerInstante(i.texto("deleted_at"))?.isBefore(limite) != false) {
            b.fazer("DELETE FROM trash WHERE id = ?", i.id)
            if (i.texto("cover").isNotEmpty()) capas += i.texto("cover")
        }
        return capas
    }

    /** Capas dos jogos, dos jogos na lixeira e as imagens de perfil das versões antigas. */
    fun capasEmUso(b: Banco): Set<String> {
        val tabelas = b.ler("SELECT name FROM sqlite_master WHERE type = 'table'").mapTo(HashSet()) { it.texto("name") }
        val usadas = b.ler("SELECT cover FROM games WHERE cover IS NOT NULL AND cover != ''").mapTo(HashSet()) { it.texto("cover") }
        if ("trash" in tabelas) b.ler("SELECT cover FROM trash WHERE cover IS NOT NULL AND cover != ''").mapTo(usadas) { it.texto("cover") }
        if ("settings" in tabelas) b.ler("SELECT value FROM settings WHERE key IN ('profile_avatar', 'profile_banner')").mapTo(usadas) { it.texto("value") }
        return usadas - ""
    }

    // ---------- Cópias do banco ----------
    /** Copia o banco inteiro. `destino` só aparece quando a cópia está completa. */
    fun copiarPara(b: Banco, arquivo: File, destino: File) {
        destino.parentFile!!.mkdirs()
        val parte = File(destino.parentFile, ".${destino.name}.parte")
        try {
            // dentro da transação ninguém mais grava; o banco não usa WAL, então o arquivo está completo
            b.junto { arquivo.copyTo(parte, overwrite = true) }
            if (!parte.renameTo(destino)) throw IOException("não consegui trocar ${destino.name}")
        } finally {
            parte.delete()
        }
    }

    fun abreCerto(abre: AbreBanco, arquivo: File): Boolean =
        arquivo.isFile && try { abre.abrir(arquivo, soLer = true).use { it.ler("SELECT 1 FROM games LIMIT 1") }; true } catch (e: Exception) { false }

    /** Uma cópia por dia ao abrir; guarda as últimas 14 que prestam. */
    fun copiaDoDia(b: Banco, abre: AbreBanco, arquivo: File, pasta: File, guardar: Int = 14, hoje: LocalDate = Agora.hoje()) {
        val destino = File(pasta, "backlog-diario-$hoje.db")
        if (!abreCerto(abre, destino)) copiarPara(b, arquivo, destino)
        val copias = pasta.listFiles { f -> f.name.startsWith("backlog-diario-") && f.name.endsWith(".db") }.orEmpty().sortedBy { it.name }
        if (copias.size > guardar) copias.filter { abreCerto(abre, it) }.dropLast(guardar).forEach { it.delete() }
    }

    fun podarCopias(pasta: File) {
        for ((prefixo, guardar) in COPIAS_DE_GARANTIA)
            pasta.listFiles { f -> f.name.startsWith(prefixo) }.orEmpty().sortedWith(compareBy({ it.lastModified() }, { it.name })).dropLast(guardar).forEach { it.delete() }
    }
}
