package mg.nucleo

import java.io.File
import java.time.LocalDate
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.UUID

/** O que uma ação rápida mudou num jogo, para desfazer só isso. */
data class Ficha(val jogo: Long, val campos: Map<String, Pair<Any?, Any?>>, val mudado: Pair<String, String>, val lugarNaFila: Int?, val registro: List<Long>)
data class Criado(val campo: String, val valor: String) { val nome get() = NOMES_DOS_CAMPOS.getValue(campo) }
data class Achado(val jogo: Jogo, val igual: Boolean)
data class Adicionado(val jogo: Long, val repetido: Jogo?, val criados: List<Criado>)
data class Salvo(val datas: List<String>, val criados: List<Criado>, val mudouSituacao: Boolean)
data class Mudados(val quantos: Int, val criados: List<Criado>, val fichas: List<Ficha>)
data class Renomeado(val quantos: Int, val campo: String, val novo: String, val jogos: Map<Long, String?>, val antes: String?, val depois: String?)
data class Removido(val lixo: Long, val nome: String)
data class NaLixeira(val id: Long, val nome: String, val capa: String?, val quando: String)

val NOMES_DOS_CAMPOS = linkedMapOf("console" to "console", "genre" to "gênero", "subgenre" to "subgênero")
val CAMPOS_DE_VARIOS = listOf("status", "console", "genre", "subgenre")
const val MAXIMO_DA_CAPA = 20 * 1024 * 1024
private val CAMPOS_AO_ADICIONAR = listOf("name", "status", "console", "genre", "subgenre", "started_on", "finished_on", "playtime", "score", "difficulty", "completion",
    "drop_reason", "review", "hundred", "estimate", "interest")

fun imagem(comeco: ByteArray): String? {
    fun em(i: Int, vararg v: Int) = comeco.size >= i + v.size && v.indices.all { (comeco[i + it].toInt() and 255) == v[it] }
    fun letras(i: Int, t: String) = em(i, *t.map { it.code }.toIntArray())
    return when {
        em(0, 0xff, 0xd8, 0xff) -> ".jpg"
        em(0, 0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a) -> ".png"
        letras(0, "RIFF") && letras(8, "WEBP") -> ".webp"
        letras(0, "GIF87a") || letras(0, "GIF89a") -> ".gif"
        else -> null
    }
}

fun texto(valor: String?, limite: Int): String? {
    val t = if (limite <= 200) limpo(valor) else valor.orEmpty().trim()
    return if (t.codePointCount(0, t.length) <= limite) t.ifEmpty { null } else t.substring(0, t.offsetByCodePoints(0, limite))
}

fun campoData(valor: String?, nome: String = "Data"): String? =
    try { lerData(valor, Agora.hoje()) } catch (e: Invalido) { throw Aviso("$nome inválida. Use dd/mm/aaaa (por exemplo, 07/11/2026).") }

fun campoTempo(valor: String?, nome: String = "Tempo"): Long? =
    try { lerDuracao(valor) } catch (e: Invalido) { throw Aviso("$nome inválido. Use horas, minutos e segundos (12:34:56), com minutos e segundos até 59.") }

/** A biblioteca de jogos: o que cada tela pede e o que cada botão faz. Quando algo não pode ser feito, levanta Aviso com a mensagem pronta. */
class Acervo(val pasta: File, val abre: AbreBanco) : AutoCloseable {
    val arquivo = File(pasta, "backlog.db")
    val capas = File(pasta, "capas")
    val copias = File(pasta, "backups")
    val provisorios = File(pasta, "tmp")
    lateinit var banco: Banco private set
    var problemaNaCopiaDoDia = false; private set
    val cronometro: Cronometro
    val seguranca: Copias

    init {
        for (p in listOf(pasta, capas, copias, provisorios)) p.mkdirs()
        val versao = if (arquivo.exists()) abre.abrir(arquivo, soLer = true).use { Dados.versao(it) } else 0
        if (versao > VERSAO_DOS_DADOS) throw Aviso("Estes jogos foram usados numa versão mais nova do Masterizando Games. Atualize o aplicativo para abrir.")
        banco = abre.abrir(arquivo)
        if (versao in 1 until VERSAO_DOS_DADOS) Dados.copiarPara(banco, arquivo, File(copias, "backlog-antes-da-versao-$VERSAO-${carimbo()}.db"))
        Dados.preparar(banco)
        try { Dados.copiaDoDia(banco, abre, arquivo, copias) } catch (e: Exception) { problemaNaCopiaDoDia = true }
        Dados.podarCopias(copias)
        apagarCapas(banco.junto { Dados.esvaziarLixeira(banco) })
        Ritmo.abrirOAno(banco)
        cronometro = Cronometro(this)
        seguranca = Copias(this)
        cronometro.abrir(continuar = true)
        val velho = System.currentTimeMillis() - 3_600_000
        provisorios.listFiles().orEmpty().filter { it.lastModified() < velho }.forEach { it.deleteRecursively() }
        for (p in listOf(pasta, capas)) p.listFiles { f -> f.name.startsWith(".restaurando-") && f.lastModified() < velho }.orEmpty().forEach { it.delete() }
    }

    override fun close() = banco.close()

    /** Fecha o banco, deixa `trocar` mexer no arquivo e abre de novo. */
    internal fun <T> comBancoFechado(trocar: () -> T): T {
        banco.close()
        try { return trocar() } finally { banco = abre.abrir(arquivo) }
    }

    internal fun carimbo(): String = Agora.instante().atZone(ZoneId.systemDefault()).format(DateTimeFormatter.ofPattern("uuuu-MM-dd_HHmmss"))

    // ---------- Ler ----------
    fun tudo(): Tudo {
        Ritmo.abrirOAno(banco)      // também com o aplicativo aberto na virada
        val fila = Dados.fila(banco).withIndex().associate { it.value to it.index + 1 }
        val linhas = banco.ler("SELECT * FROM games")
        val vezes = Dados.jogatinas(banco).map(::jogatina)
        val depois = vezes.filter { it.depois }.groupingBy { it.jogo }.fold(0L) { s, v -> s + v.segundos }
        return Tudo(linhas.map { jogo(it, fila[it.id] ?: 0, depois[it.id] ?: 0) }, Dados.rejogadas(banco).map(::rejogada), vezes,
            Dados.registro(banco).map(::registro), listas(linhas), banco.ler("SELECT position, game_id FROM top10 ORDER BY position").associate { it.numero("position")!!.toInt() to it.numero("game_id")!! },
            Ritmo.viradas(banco), banco.ler("SELECT key, value FROM settings WHERE key LIKE 'goal_%'").mapNotNull { l -> l.texto("key").removePrefix("goal_").toIntOrNull()?.let { it to maxOf(0, l.texto("value").toIntOrNull() ?: 0) } }.toMap(),
            ajuste("journey_start")?.ifEmpty { null }).also { it.comFim.porDia; it.soInfinitos.porDia }      // a conta dos dias fica pronta aqui, fora da linha que desenha a tela
    }

    /** As listas salvas mais os valores que já estão em uso. */
    fun listas(jogos: List<Linha> = banco.ler("SELECT console, genre, subgenre FROM games")): Listas =
        Dados.acrescentar(Dados.listas(banco), jogos.map { it["console"] as String? }, jogos.map { it["genre"] as String? }, jogos.map { it["genre"] as String? to it["subgenre"] as String? })

    fun ajuste(nome: String): String? = Dados.ajuste(banco, nome)
    fun guardarAjuste(nome: String, valor: Any?) = Dados.guardarAjuste(banco, nome, valor)

    internal fun linha(jogo: Long): Linha = banco.ler("SELECT * FROM games WHERE id = ?", jogo).firstOrNull() ?: throw Aviso("Esse jogo não existe mais.")
    fun jogo(id: Long): Jogo = jogo(linha(id), Dados.fila(banco).indexOf(id) + 1)

    // ---------- Capas ----------
    fun arquivoDaCapa(nome: String?): File? = nome?.takeIf { it.isNotEmpty() && '/' !in it }?.let { File(capas, it) }

    fun apagarCapas(nomes: Iterable<String?>) {
        val usadas = Dados.capasEmUso(banco)
        for (n in nomes) if (!n.isNullOrEmpty() && n !in usadas) arquivoDaCapa(n)?.delete()
    }

    fun guardarCapa(dados: ByteArray): String {
        if (dados.size > MAXIMO_DA_CAPA) throw Aviso("Imagem muito grande (máximo de 20 MB).")
        val fim = imagem(dados) ?: throw Aviso("Formato de imagem não suportado (use JPG, PNG, WEBP ou GIF).")
        val nome = "capa_${UUID.randomUUID().toString().replace("-", "")}$fim"
        val destino = File(capas, nome)
        try { destino.writeBytes(dados) } catch (e: Exception) { destino.delete(); throw e }
        return nome
    }

    fun trocarCapa(jogo: Long, nome: String?) {
        val antes = linha(jogo).cheio("cover")
        Dados.mudarJogo(banco, jogo, mapOf("cover" to nome))
        apagarCapas(listOf(antes))
    }

    // ---------- Conferir os campos ----------
    fun conferir(dados: Map<String, String?>, listas: Listas, atual: Linha? = null): MutableMap<String, Any?> {
        val c = LinkedHashMap<String, Any?>()
        if ("name" in dados) c["name"] = texto(dados["name"], 200) ?: throw Aviso("Informe o nome do jogo.")
        if ("status" in dados) c["status"] = dados["status"].takeIf { it in SITUACOES } ?: throw Aviso("Situação inválida.")
        if ("score" in dados) {
            val v = dados["score"]
            if (v.isNullOrEmpty() || v == "0") c["score"] = null
            else {
                val n = v.trim().toDoubleOrNull()?.toInt() ?: throw Aviso("Nota inválida.")
                if (n !in 1..11) throw Aviso("A nota vai de 1 a 11.")
                c["score"] = n
            }
        }
        for ((campo, limite) in LIMITES_DE_TEXTO) if (campo in dados) c[campo] = texto(dados[campo], limite)
        (c["console"] as String?)?.let { c["console"] = oficial(it, listas.consoles) }
        (c["genre"] as String?)?.let { c["genre"] = oficial(it, listas.generos) }
        val genero = if ("genre" in c) c["genre"] as String? else atual?.cheio("genre")
        val sub = c["subgenre"] as String?
        if (sub != null) {
            if (genero == null) throw Aviso("Escolha o gênero antes do subgênero.")
            c["subgenre"] = oficial(sub, listas.tipos[genero].orEmpty())
        } else if ("genre" in c && "subgenre" !in c && atual?.cheio("subgenre") != null) {
            if (genero == null || subgeneroEm(genero, atual.cheio("subgenre"), listas.tipos) == null) c["subgenre"] = null
        }
        if ("genre" in c && c["genre"] == null) c["subgenre"] = null
        for ((campo, nome) in NOMES_DAS_DATAS) if (campo in dados) c[campo] = campoData(dados[campo], nome)
        val comeco = if ("started_on" in c) c["started_on"] as String? else atual?.cheio("started_on")
        val fim = if ("finished_on" in c) c["finished_on"] as String? else atual?.cheio("finished_on")
        if (comeco != null && fim != null && fim < comeco) throw Aviso("A data de término não pode ser antes do início.")
        if ("playtime" in dados) c["playtime_seconds"] = campoTempo(dados["playtime"], "Tempo")
        if ("estimate" in dados) c["estimate_seconds"] = campoTempo(dados["estimate"], "Duração estimada")
        if ("interest" in dados) {
            val v = dados["interest"].orEmpty().trim().lowercase().let { if (it == "normal" || it == "none") "" else it }
            if (v !in VONTADES) throw Aviso("Vontade de jogar inválida.")
            c["interest"] = v.ifEmpty { null }
        }
        if ("difficulty" in dados) {
            val v = dados["difficulty"].orEmpty().trim().uppercase()
            if (v.isNotEmpty() && v !in DIFICULDADES) throw Aviso("Dificuldade inválida.")
            c["difficulty"] = v.ifEmpty { null }
        }
        if ("hundred" in dados) c["hundred"] = if (dados["hundred"].orEmpty().trim().lowercase() in setOf("1", "true", "on", "sim", "yes")) 1L else 0L
        return c
    }

    /** Mudar a situação preenche a data vazia com hoje; marcar 100% guarda a data de hoje. */
    private fun datasAutomaticas(atual: Linha, c: MutableMap<String, Any?>): List<String> {
        val postas = ArrayList<String>()
        val hoje = Agora.hoje().toString()
        val situacao = c["status"]
        if (situacao != null && situacao != atual["status"]) {
            val campo = DATA_AUTOMATICA[situacao]
            if (campo != null && campo !in c && atual.cheio(campo) == null) {
                val comeco = if ("started_on" in c) c["started_on"] as String? else atual.cheio("started_on")
                if (campo != "finished_on" || comeco == null || comeco <= hoje) { c[campo] = hoje; postas += campo }
            }
        }
        if ("hundred" in c) {
            val tinha = (atual.numero("hundred") ?: 0) != 0L
            if (c["hundred"] != 0L && !tinha && "hundred_on" !in c && atual.cheio("hundred_on") == null) { c["hundred_on"] = hoje; postas += "hundred_on" }
            else if (c["hundred"] == 0L && tinha) c["hundred_on"] = null
        }
        return postas
    }

    private fun novos(mudou: Map<String, Any?>, genero: String?, l: Listas): List<Criado> = NOMES_DOS_CAMPOS.keys.mapNotNull { campo ->
        val v = mudou[campo] as String? ?: return@mapNotNull null
        val opcoes = when (campo) { "console" -> l.consoles; "genre" -> l.generos; else -> l.tipos[genero].orEmpty() }
        if (opcoes.any { chave(it) == chave(v) }) null else Criado(campo, v)
    }

    // ---------- Adicionar, editar, remover ----------
    fun procurar(nome: String?, limite: Int = 6): List<Achado> {
        val procurado = chaveDaBusca(nome)
        if (procurado.length < 2) return emptyList()
        return banco.ler("SELECT * FROM games").mapNotNull { l ->
            val k = chaveDaBusca(l.texto("name"))
            val grau = if (k == procurado) 0 else if (k.startsWith(procurado) || (procurado.startsWith(k) && k.length >= 4)) 1 else if (procurado in k) 2 else return@mapNotNull null
            grau to l
        }.sortedWith(compareBy({ it.first }, { chave(it.second.texto("name")) })).take(limite).map { Achado(jogo(it.second), it.first == 0) }
    }

    /** Cadastra um jogo. Quando o nome já existe e `mesmoRepetido` é false, não cadastra e devolve o repetido. */
    fun adicionar(dados: Map<String, String?>, capa: String? = null, mesmoRepetido: Boolean = false): Adicionado = banco.junto {
        val listas = listas()
        val c = conferir(CAMPOS_AO_ADICIONAR.associateWith { dados[it].orEmpty() }, listas)
        val nome = c["name"] as String
        if (!mesmoRepetido) procurar(nome).firstOrNull { it.igual }?.let { return@junto Adicionado(0, it.jogo, emptyList()) }
        if (!capa.isNullOrEmpty()) c["cover"] = capa
        if (c["hundred"] == 1L) c["hundred_on"] = c["finished_on"] ?: Agora.hoje().toString()
        if (c["status"] !in SITUACOES_DA_FILA) c.remove("interest")
        val criados = novos(c, c["genre"] as String?, listas)
        val id = Dados.inserirJogo(banco, c)
        Dados.acertarConquistaDoCem(banco, id)
        Dados.registrar(banco, id, nome, "added", para = c["status"] as String)
        guardarAjuste("last_status", c["status"])
        Adicionado(id, null, criados)
    }

    fun salvar(jogo: Long, dados: Map<String, String?>): Salvo = banco.junto {
        val atual = linha(jogo)
        val listas = listas()
        val c = conferir(dados, listas, atual)
        if (c.isEmpty()) throw Aviso("Nada para atualizar.")
        val postas = datasAutomaticas(atual, c)
        val criados = novos(c.filter { (k, v) -> k in NOMES_DOS_CAMPOS && v != null && v != atual[k] }, if ("genre" in c) c["genre"] as String? else atual.cheio("genre"), listas)
        gravar(atual, c)
        Salvo(postas.mapNotNull { mapOf("started_on" to "início", "finished_on" to "término")[it] }, criados, c["status"]?.let { it != atual["status"] } ?: false)
    }

    /** Grava campos já conferidos e o que vem junto: conquista do 100%, histórico e lugar nos próximos. */
    internal fun gravar(atual: Linha, c: Map<String, Any?>) {
        val id = atual.id
        Dados.mudarJogo(banco, id, c)
        if ("hundred" in c || "hundred_on" in c) Dados.acertarConquistaDoCem(banco, id)
        val nome = (c["name"] ?: atual["name"]) as String?
        val situacao = (c["status"] ?: atual["status"]) as String
        if (situacao != atual["status"]) {
            Dados.registrar(banco, id, nome, "status", de = atual.texto("status"), para = situacao)
            if (situacao !in SITUACOES_DA_FILA) Dados.fila(banco).let { if (id in it) Dados.guardarFila(banco, it - id) }
        }
        if (c["hundred"] == 1L && (atual.numero("hundred") ?: 0) == 0L) Dados.registrar(banco, id, nome, "hundred")
    }

    /** Muda situação, console, gênero ou subgênero de vários jogos: ou todos mudam, ou nenhum. O que vier vazio fica como está. */
    fun mudarVarios(jogos: Collection<Long>, dados: Map<String, String?>, datas: Boolean = false): Mudados {
        val pedido = CAMPOS_DE_VARIOS.filter { !dados[it].isNullOrBlank() }.associateWith { dados[it] }
        if (jogos.isEmpty()) throw Aviso("Escolha pelo menos um jogo.")
        if (pedido.isEmpty()) throw Aviso("Escolha o que mudar: situação, console ou gênero.")
        if ("subgenre" in pedido && "genre" !in pedido) throw Aviso("Escolha o gênero antes do subgênero.")
        return banco.junto {
            val listas = listas()
            val fichas = ArrayList<Ficha>()
            val valores = LinkedHashMap<String, Any?>()
            for (id in jogos.distinct()) {
                val atual = linha(id)
                val c = conferir(pedido, listas, atual)
                if (datas) datasAutomaticas(atual, c)
                val muda = c.filter { (k, v) -> v != atual[k] }
                if (muda.isEmpty()) continue
                val antes = estado(id)
                gravar(atual, muda)
                fichas += ficha(id, antes, estado(id))
                for (k in NOMES_DOS_CAMPOS.keys) muda[k]?.let { valores[k] = it }
            }
            Mudados(fichas.size, novos(valores, oficial(pedido["genre"], listas.generos), listas), fichas)
        }
    }

    /** Desfaz mudarVarios. Jogo apagado ou que mudou de situação de novo fica como a pessoa deixou. */
    fun desfazerVarios(fichas: List<Ficha>): Int = banco.junto {
        fichas.reversed().count { f ->
            val situacao = banco.valor("SELECT status FROM games WHERE id = ?", f.jogo)
            val pode = situacao != null && ("status" !in f.campos || situacao == f.campos.getValue("status").second)
            if (pode) desfazerEm(f)
            pode
        }
    }

    /** "Ainda estou jogando": só marca que o jogo foi mexido hoje. */
    fun marcarHoje(jogo: Long) { linha(jogo); banco.fazer("UPDATE games SET updated_at = ? WHERE id = ?", Agora.iso(), jogo) }

    /** Muda a situação, e o que mais vier em `campos`, de uma vez: a ficha desfaz tudo junto. */
    fun mudarSituacao(jogo: Long, situacao: String, campos: Map<String, String?> = emptyMap()): Pair<Salvo, Ficha> = banco.junto {
        val antes = estado(jogo)
        val salvo = salvar(jogo, campos + ("status" to situacao))
        salvo to ficha(jogo, antes, estado(jogo))
    }

    /** Fecha um jogo infinito na data dada, com tempo, nota e opinião. */
    fun finalizar(jogo: Long, campos: Map<String, String?>): Pair<Salvo, Ficha> {
        if (linha(jogo)["status"] != INFINITO) throw Aviso("Só dá para finalizar os jogos infinitos.")
        if (campos["finished_on"].isNullOrBlank()) throw Aviso("Informe quando você parou de jogar.")
        return mudarSituacao(jogo, INFINITO, campos)
    }

    private class Estado(val campos: Linha, val mudado: String, val fila: List<Long>, val registro: List<Long>)
    private fun estado(jogo: Long) = linha(jogo).let { l -> Estado(l.filterKeys { it in CAMPOS_EDITAVEIS }, l.texto("updated_at"), Dados.fila(banco), Dados.registro(banco, jogo).map { it.id }) }
    private fun ficha(jogo: Long, antes: Estado, depois: Estado) = Ficha(jogo, antes.campos.filter { (k, v) -> v != depois.campos[k] }.mapValues { (k, v) -> v to depois.campos[k] },
        antes.mudado to depois.mudado, antes.fila.indexOf(jogo).takeIf { it >= 0 && jogo !in depois.fila }, depois.registro - antes.registro.toSet())

    /** Desfaz a mudança de situação. O que a pessoa trocou depois dela continua como está. */
    fun desfazer(f: Ficha) = banco.junto {
        if ("status" in f.campos && linha(f.jogo)["status"] != f.campos.getValue("status").second) throw Aviso("A situação desse jogo já mudou de novo depois disso.")
        desfazerEm(f)
    }

    private fun desfazerEm(f: Ficha) {
        val l = linha(f.jogo)
        Dados.mudarJogo(banco, f.jogo, f.campos.filter { (k, v) -> l[k] == v.second }.mapValues { it.value.first }, marcar = false)
        if (l["updated_at"] == f.mudado.second) banco.fazer("UPDATE games SET updated_at = ? WHERE id = ?", f.mudado.first, f.jogo)
        Dados.acertarConquistaDoCem(banco, f.jogo)
        for (r in f.registro) banco.fazer("DELETE FROM activity WHERE id = ?", r)
        val fila = Dados.fila(banco)
        if (f.lugarNaFila != null && f.jogo !in fila && fila.size < MAXIMO_NA_FILA)
            Dados.guardarFila(banco, fila.toMutableList().apply { add(minOf(f.lugarNaFila, size), f.jogo) })
    }

    fun remover(jogo: Long): Removido {
        val nome = linha(jogo).texto("name")
        val lixo = banco.junto { cronometro.guardarDoRemovido(jogo); Dados.jogarFora(banco, jogo)!! }
        cronometro.esquecerSe(jogo)
        return Removido(lixo, nome)
    }

    fun trazerDeVolta(lixo: Long): Jogo = jogo(banco.junto { Dados.trazerDaLixeira(banco, lixo) } ?: throw Aviso("Esse jogo não está mais na lixeira."))

    fun lixeira(): List<NaLixeira> = banco.ler("SELECT id, name, cover, deleted_at FROM trash ORDER BY id DESC").map { l ->
        NaLixeira(l.id, l.texto("name"), l.cheio("cover"),
            lerInstante(l.texto("deleted_at"))?.atZone(ZoneId.systemDefault())?.format(DateTimeFormatter.ofPattern("dd/MM/uuuu 'às' HH:mm")).orEmpty())
    }

    // ---------- Próximos e favoritos ----------
    fun entrarNaFila(jogo: Long): String = banco.junto {
        val l = linha(jogo)
        val fila = Dados.fila(banco)
        if (jogo in fila) return@junto "“${l.texto("name")}” já está em ${fila.indexOf(jogo) + 1}º nos próximos."
        if (l["status"] !in SITUACOES_DA_FILA) throw Aviso("Só entram em Próximos os jogos da fila ou da lista de desejos.")
        if (fila.size >= MAXIMO_NA_FILA) throw Aviso("Os $MAXIMO_NA_FILA lugares de Próximos estão ocupados. Tire um jogo de lá antes de colocar outro.")
        "“${l.texto("name")}” entrou em ${Dados.guardarFila(banco, fila + jogo).size}º nos próximos."
    }

    fun sairDaFila(jogo: Long) = banco.junto { Dados.guardarFila(banco, Dados.fila(banco) - jogo) }

    fun moverNaFila(jogo: Long, passo: Int) = banco.junto {
        val fila = Dados.fila(banco).toMutableList()
        val i = fila.indexOf(jogo)
        if (i >= 0) {
            fila.removeAt(i)
            fila.add((i + passo).coerceIn(0, fila.size), jogo)
            Dados.guardarFila(banco, fila)
        }
    }

    fun guardarFavoritos(posicoes: Map<Int, Long>) = banco.junto { Dados.guardarFavoritos(banco, posicoes.filter { (p, j) -> p in 1..10 && banco.existe("SELECT 1 FROM games WHERE id = ?", j) }) }

    /** Jogos para as janelas de escolher. `onde`: "" (todos), "fila" (podem entrar em Próximos) ou "favoritos" (ainda não são). */
    fun paraEscolher(t: Tudo, busca: String = "", onde: String = "", limite: Int = 60): List<Jogo> {
        val procurado = chaveDaBusca(busca)
        val ja = t.favoritos.values.toSet()
        return t.jogos.filter { j -> (onde != "fila" || (j.naFila && j.fila == 0)) && (onde != "favoritos" || j.id !in ja) && (procurado.isEmpty() || procurado in chaveDaBusca(j.nome)) }
            .sortedWith(compareBy({ if (procurado.isNotEmpty() && chaveDaBusca(it.nome).startsWith(procurado)) 0 else 1 },
                { if (onde == "fila") Filtros.pesoDaVontade(it) else if (onde == "favoritos") -(it.nota ?: 0) else 0 }, { chave(it.nome) })).take(limite)
    }

    // ---------- Rejogadas ----------
    private fun conferirRejogada(d: Map<String, String?>): Map<String, Any?> {
        val c = linkedMapOf<String, Any?>("started_on" to campoData(d["started_on"], "Data de início"), "finished_on" to campoData(d["finished_on"], "Data de término"),
            "playtime_seconds" to campoTempo(d["playtime"], "Tempo"), "console" to oficial(texto(d["console"], 60), listas().consoles), "note" to texto(d["note"], 2000))
        val comeco = c["started_on"] as String?
        val fim = c["finished_on"] as String?
        if (comeco != null && fim != null && fim < comeco) throw Aviso("A data de término não pode ser antes do início.")
        if (c.values.all { it == null }) throw Aviso("Preencha pelo menos a data ou o tempo da rejogada.")
        return c
    }

    fun adicionarRejogada(jogo: Long, d: Map<String, String?>) = banco.junto {
        val l = linha(jogo)
        Dados.inserirRejogada(banco, jogo, conferirRejogada(d))
        Dados.registrar(banco, jogo, l.texto("name"), "replay")
        banco.fazer("UPDATE games SET updated_at = ? WHERE id = ?", Agora.iso(), jogo)
    }

    private fun existeRejogada(id: Long) { if (!banco.existe("SELECT 1 FROM replays WHERE id = ?", id)) throw Aviso("Essa rejogada não existe mais.") }
    fun salvarRejogada(id: Long, d: Map<String, String?>) = banco.junto { existeRejogada(id); Dados.mudarRejogada(banco, id, conferirRejogada(d)) }
    fun removerRejogada(id: Long) { existeRejogada(id); banco.fazer("DELETE FROM replays WHERE id = ?", id) }

    // ---------- Ajustes ----------
    fun opcao(nome: String): String = ajuste(CHAVES_DAS_OPCOES.getValue(nome))?.takeIf { it in OPCOES.getValue(nome) } ?: OPCOES.getValue(nome)[0]
    fun mudarOpcao(nome: String, valor: String) { if (valor !in OPCOES[nome].orEmpty()) throw Aviso("Opção inválida."); guardarAjuste(CHAVES_DAS_OPCOES.getValue(nome), valor) }

    val secoesEscondidas: Set<String> get() = ajuste("ui_home_hidden")?.split(",")?.filter { it in SECOES_DO_INICIO }?.toSet() ?: (SECOES_DO_INICIO.keys - INICIO_CURTO.toSet())
    fun esconderSecoes(quais: Set<String>) = guardarAjuste("ui_home_hidden", SECOES_DO_INICIO.keys.filter { it in quais }.joinToString(",").ifEmpty { "-" })

    fun meta(ano: Int = Agora.hoje().year): Int = maxOf(0, ajuste("goal_$ano")?.toIntOrNull() ?: 0)
    fun mudarMeta(texto: String?, ano: Int = Agora.hoje().year): Int {
        val n = texto.orEmpty().trim().ifEmpty { "0" }.toIntOrNull() ?: throw Aviso("A meta é um número de jogos (por exemplo, 12).")
        if (n !in 0..999) throw Aviso("A meta vai de 1 a 999 jogos. Deixe vazio para ficar sem meta.")
        guardarAjuste("goal_$ano", if (n == 0) null else n)
        return n
    }

    fun mudarInicioDaJornada(texto: String?) = guardarAjuste("journey_start", campoData(texto))

    fun guardarListas(consoles: List<String>, generos: List<String>, tipos: Map<String, List<String>>) {
        val g = juntarSemRepetir(emptyList(), generos)
        Dados.guardarListas(banco, Listas(juntarSemRepetir(emptyList(), consoles), g, g.associateWith { n -> juntarSemRepetir(emptyList(), tipos.entries.firstOrNull { chave(it.key) == chave(n) }?.value.orEmpty()) }))
    }

    fun generosPadrao() = Dados.guardarListas(banco, listasPadrao(Dados.listas(banco).consoles))

    data class EmUso(val valor: String, val genero: String, val quantos: Int) { val nome get() = if (genero.isEmpty()) valor else "$valor ($genero)" }

    fun emUso(campo: String): List<EmUso> {
        if (campo !in NOMES_DOS_CAMPOS) throw Aviso("Campo inválido.")
        val pares = banco.ler("SELECT console, genre, subgenre FROM games").mapNotNull { l -> l.cheio(campo)?.let { it to if (campo == "subgenre") l.texto("genre") else "" } }
        return Resumos.contar(pares).map { (p, n) -> EmUso(p.first, p.second, n) }.sortedWith(compareBy({ chave(it.valor) }, { chave(it.genero) }))
    }

    /** Troca um console, gênero ou subgênero em todos os jogos e nas listas. Se o nome novo já existe, os dois se juntam. */
    fun renomear(campo: String, de: String?, para: String?, genero: String = ""): Renomeado {
        if (campo !in NOMES_DOS_CAMPOS) throw Aviso("Campo inválido.")
        val procurado = chave(texto(de, 60) ?: throw Aviso("Escolha o que renomear."))
        val novo = texto(para, 60) ?: throw Aviso("Escreva o nome novo.")
        val dentro = chave(genero)
        Dados.copiarPara(banco, arquivo, File(copias, "backlog-antes-de-renomear-${carimbo()}.db"))
        Dados.podarCopias(copias)
        return banco.junto {
            val antes = ajuste("taxonomy")
            val mudados = LinkedHashMap<Long, String?>()
            for (l in banco.ler("SELECT id, console, genre, subgenre FROM games")) {
                if (chave(l.texto(campo)) != procurado || (campo == "subgenre" && dentro.isNotEmpty() && chave(l.texto("genre")) != dentro) || l[campo] == novo) continue
                banco.fazer("UPDATE games SET $campo = ? WHERE id = ?", novo, l.id)
                mudados[l.id] = l[campo] as String?
            }
            val l = Dados.listas(banco)
            fun trocar(valores: List<String>) = juntarSemRepetir(emptyList(), valores.map { if (chave(it) == procurado) novo else it })
            Dados.guardarListas(banco, when (campo) {
                "console" -> l.copy(consoles = trocar(l.consoles))
                "genre" -> {
                    val tipos = LinkedHashMap<String, List<String>>()
                    for ((g, v) in l.tipos) (if (chave(g) == procurado) novo else g).let { tipos[it] = juntarSemRepetir(tipos[it].orEmpty(), v) }
                    l.copy(generos = trocar(l.generos), tipos = tipos)
                }
                else -> l.copy(tipos = l.tipos.mapValues { (g, v) -> if (dentro.isEmpty() || chave(g) == dentro) trocar(v) else v })
            })
            Renomeado(mudados.size, campo, novo, mudados, antes, ajuste("taxonomy"))
        }
    }

    fun desfazerRenomear(r: Renomeado): Int = banco.junto {
        var voltaram = 0
        for ((id, valor) in r.jogos) if (banco.existe("SELECT 1 FROM games WHERE id = ? AND ${r.campo} = ?", id, r.novo)) {
            banco.fazer("UPDATE games SET ${r.campo} = ? WHERE id = ?", valor, id)
            voltaram++
        }
        if (ajuste("taxonomy") == r.depois) guardarAjuste("taxonomy", r.antes)
        voltaram
    }

    /** `trocadas` e `novos` são nomes de jogos; os outros, nomes de arquivos. */
    data class CapasEmLote(val trocadas: List<String>, val novos: List<String>, val jaTinham: List<String>, val repetidas: List<String>, val grandes: List<String>, val invalidas: List<String>)

    /** O nome do arquivo é o nome do jogo. Sem jogo com esse nome, cadastra um novo na fila. */
    fun capasEmLote(imagens: List<Pair<String, () -> ByteArray>>, substituir: Boolean): CapasEmLote {
        val r = CapasEmLote(ArrayList(), ArrayList(), ArrayList(), ArrayList(), ArrayList(), ArrayList())
        fun List<String>.por(x: String) { (this as MutableList<String>).add(x) }
        val porNome = banco.ler("SELECT id, name, cover FROM games").groupBy { chaveDoNome(it.texto("name")) }
        fun guardar(arquivo: String, ler: () -> ByteArray): String? {
            val dados = ler()
            if (dados.size > MAXIMO_DA_CAPA) { r.grandes.por(arquivo); return null }
            return try { guardarCapa(dados) } catch (e: Aviso) { r.invalidas.por(arquivo); null }
        }
        val semJogo = ArrayList<Pair<String, () -> ByteArray>>()
        for ((arquivo, ler) in imagens) {
            val iguais = porNome[chaveDoNome(arquivo.substringBeforeLast('.', arquivo))]
            if (iguais == null) { semJogo += arquivo to ler; continue }
            val alvos = iguais.filter { substituir || it.cheio("cover") == null }
            if (alvos.isEmpty()) { r.jaTinham.por(arquivo); continue }
            val capa = guardar(arquivo, ler) ?: continue
            banco.junto { for (l in alvos) Dados.mudarJogo(banco, l.id, mapOf("cover" to capa), marcar = false) }
            alvos.forEach { r.trocadas.por(it.texto("name")) }
            apagarCapas(alvos.map { it.cheio("cover") })
        }
        val feitos = HashSet<String>()
        for ((arquivo, ler) in semJogo) {
            val nome = limpo(arquivo.substringBeforeLast('.', arquivo))
            val k = chaveDoNome(nome)
            if (k.isEmpty()) { r.invalidas.por(arquivo); continue }
            if (k in feitos) { r.repetidas.por(arquivo); continue }
            val capa = guardar(arquivo, ler) ?: continue
            try { adicionar(mapOf("name" to nome, "status" to "backlog"), capa, mesmoRepetido = true); feitos += k; r.novos.por(nome) } catch (e: Aviso) { apagarCapas(listOf(capa)); r.invalidas.por(arquivo) }
        }
        return r
    }
}
