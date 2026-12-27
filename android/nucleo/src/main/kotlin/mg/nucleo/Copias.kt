package mg.nucleo

import java.io.File
import java.io.IOException
import java.time.LocalDateTime
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.time.temporal.ChronoUnit
import java.util.UUID
import java.util.zip.CRC32
import java.util.zip.ZipEntry
import java.util.zip.ZipException
import java.util.zip.ZipFile
import java.util.zip.ZipOutputStream

/** Cópia de segurança (.zip), restauração e "Limpar tudo". O arquivo é o mesmo do computador, nos dois sentidos. */
class Copias(private val a: Acervo) {
    companion object {
        const val PALAVRA = "LIMPAR"
        const val ANTES_DE_LIMPAR = "backlog-antes-de-limpar-"
        const val ANTES_DE_RESTAURAR = "backlog-antes-de-restaurar-"
        private const val BANCO = "backlog.db"
        private val CAPA = Regex("^[A-Za-z0-9][A-Za-z0-9._-]{0,120}\\.(?:jpe?g|png|webp|gif)$", RegexOption.IGNORE_CASE)
        private const val MAXIMO_DO_BANCO = 2L * 1024 * 1024 * 1024
        private const val MAXIMO_DE_ARQUIVOS = 50_000
        private const val FOLGA = 10L * 1024 * 1024
        private val DO_APARELHO = setOf("auto_backup_on", "auto_backup_dir", "auto_backup_last", "last_zip_backup", "ui_window")
        private const val LEIA_ME = """Cópia de segurança do Masterizando Games
===================================

backlog.db  -> seus jogos, notas, favoritos, próximos, rejogadas, jogatinas, conquistas, selos de 100% e ajustes
capas/      -> as imagens das capas e do seu perfil

Para voltar esta cópia: abra o Masterizando Games, vá em Ajustes > Seus dados e escolha
"Restaurar uma cópia" com este arquivo .zip (não precisa descompactar).
"""
    }

    data class Feita(val jogos: Int, val capas: Int, val faltaram: Int)
    data class Restaurada(val mensagem: String, val desfazer: String, val jogos: Int)
    data class Limpeza(val jogos: Int, val desfazer: String)

    private fun provisorio() = File(a.provisorios, UUID.randomUUID().toString()).apply { mkdirs() }
    private fun local(formato: String, instante: Long) = java.time.Instant.ofEpochMilli(instante).atZone(ZoneId.systemDefault()).format(DateTimeFormatter.ofPattern(formato))

    fun nome() = "masterizando-games-copia-${a.carimbo()}.zip"

    // ---------- Fazer ----------
    /** Escreve a cópia inteira em `destino`, confere e só então dá o nome certo. */
    fun fazer(destino: File, lembrar: Boolean = true): Feita {
        a.cronometro.guardar()
        val obra = provisorio()
        val parte = File(destino.absoluteFile.parentFile, ".${UUID.randomUUID()}.parte")
        try {
            val banco = File(obra, BANCO)
            Dados.copiarPara(a.banco, a.arquivo, banco)
            val usadas = Dados.capasEmUso(a.banco)
            var capas = 0
            var faltaram = 0
            ZipOutputStream(parte.outputStream().buffered()).use { zip ->
                zip.putNextEntry(ZipEntry(BANCO)); banco.inputStream().use { it.copyTo(zip) }; zip.closeEntry()
                zip.putNextEntry(ZipEntry("LEIA-ME.txt")); zip.write(LEIA_ME.toByteArray()); zip.closeEntry()
                for (nome in usadas.sorted()) {
                    val f = File(a.capas, nome)
                    if (!CAPA.matches(nome) || !f.isFile) { faltaram++; continue }
                    val dados = f.readBytes()
                    // imagens já são comprimidas: guardar sem recomprimir é mais rápido
                    zip.putNextEntry(ZipEntry("capas/$nome").apply { method = ZipEntry.STORED; size = dados.size.toLong(); compressedSize = size; crc = CRC32().apply { update(dados) }.value })
                    zip.write(dados); zip.closeEntry()
                    capas++
                }
            }
            verificar(parte)
            destino.delete()
            if (!parte.renameTo(destino)) throw IOException("não consegui gravar ${destino.name}")
            if (lembrar) lembrar()
            return Feita(a.banco.numero("SELECT COUNT(*) FROM games").toInt(), capas, faltaram)
        } finally {
            parte.delete()
            obra.deleteRecursively()
        }
    }

    fun lembrar() = a.guardarAjuste("last_zip_backup", LocalDateTime.ofInstant(Agora.instante(), ZoneId.systemDefault()).truncatedTo(ChronoUnit.SECONDS).toString().let { if (it.length == 16) "$it:00" else it })

    /** Lê a cópia inteira de volta: o zip confere a soma de cada arquivo. */
    fun verificar(f: File) {
        try {
            ZipFile(f).use { z ->
                val lixo = ByteArray(65536)
                for (e in z.entries()) z.getInputStream(e).use { i -> while (i.read(lixo) >= 0) Unit }
                if (z.getEntry(BANCO) != null) return
            }
        } catch (e: IOException) { /* cai no aviso */ }
        throw Aviso("A cópia não foi gravada direito nesse lugar. Tente de novo ou escolha outra pasta.")
    }

    val ultima: Long? get() = a.ajuste("last_zip_backup")?.let { diasDesde(it, Agora.hoje()) }

    // ---------- Restaurar ----------
    private fun conferirBanco(f: File): Int {
        val comeco = f.inputStream().use { i -> ByteArray(16).also { i.read(it) } }
        if (String(comeco, Charsets.ISO_8859_1) != "SQLite format 3\u0000") throw Aviso("Esse arquivo não é um banco do Masterizando Games.")
        try {
            a.abre.abrir(f, soLer = true).use { b ->
                if (b.valor("PRAGMA quick_check") != "ok") throw Aviso("O banco dessa cópia está corrompido.")
                if (!b.existe("SELECT 1 FROM sqlite_master WHERE type='table' AND name='games'")) throw Aviso("Esse banco não tem jogos do Masterizando Games.")
                if (Dados.versao(b) > VERSAO_DOS_DADOS) throw Aviso("Essa cópia foi feita numa versão mais nova do Masterizando Games. Atualize este aplicativo para abrir.")
                return b.numero("SELECT COUNT(*) FROM games").toInt()
            }
        } catch (e: Aviso) { throw e } catch (e: Exception) { throw Aviso("Não consegui abrir esse banco de dados.") }
    }

    private fun tipo(nome: String): Pair<String, String>? {
        val p = nome.replace('\\', '/').split("/").filter { it.isNotEmpty() && it != "." }
        if (p.isEmpty() || ".." in p) return null
        val fim = p.last()
        if (fim == BANCO && p.size <= 3) return "banco" to fim
        return if (p.size >= 2 && p[p.size - 2] in setOf("capas", "covers") && CAPA.matches(fim)) "capa" to fim else null
    }

    private fun temSenha(f: File): Boolean = java.io.RandomAccessFile(f, "r").use { r ->
        val c = ByteArray(8)
        r.length() >= 8 && r.read(c) == 8 && c[0] == 'P'.code.toByte() && c[1] == 'K'.code.toByte() && c[2] == 3.toByte() && (c[6].toInt() and 1) == 1
    }

    private fun abrirZip(f: File, obra: File, mais: Long): Pair<File, File> {
        if (temSenha(f)) throw Aviso("Esse .zip tem senha, e o aplicativo não abre cópias com senha. Descompacte com a senha e restaure o arquivo backlog.db ou um .zip sem senha.")
        try {
            ZipFile(f).use { z ->
                if (z.size() > MAXIMO_DE_ARQUIVOS) throw Aviso("Esse .zip tem arquivos demais para ser uma cópia do aplicativo.")
                val itens = z.entries().asSequence().filter { !it.isDirectory }.mapNotNull { e -> tipo(e.name)?.let { e to it } }.toList()
                val banco = itens.filter { it.second.first == "banco" }.minByOrNull { (e, _) -> e.name.count { it == '/' } }?.first
                    ?: throw Aviso("Não encontrei o arquivo backlog.db dentro desse .zip.")
                val capas = itens.filter { it.second.first == "capa" && it.first.size <= MAXIMO_DA_CAPA }
                if (banco.size > MAXIMO_DO_BANCO) throw Aviso("O banco dessa cópia é grande demais.")
                val falta = maxOf(0, banco.size) * 2 + capas.sumOf { maxOf(0, it.first.size) } + mais + FOLGA - obra.usableSpace
                if (falta > 0) throw Aviso("Não há espaço para restaurar: faltam cerca de ${maxOf(1, arredondar(falta / 1048576.0))} MB. A cópia não está danificada, e a sua biblioteca continua como estava.")
                val arquivo = File(obra, BANCO)
                z.getInputStream(banco).use { i -> arquivo.outputStream().use { o -> copiarAte(i, o, MAXIMO_DO_BANCO) } }
                val pasta = File(obra, "capas").apply { mkdirs() }
                for ((e, t) in capas) {
                    val dados = z.getInputStream(e).use { i -> java.io.ByteArrayOutputStream().also { copiarAte(i, it, MAXIMO_DA_CAPA + 1L) }.toByteArray() }
                    if (dados.size <= MAXIMO_DA_CAPA && imagem(dados) != null) File(pasta, t.second).writeBytes(dados)
                }
                return arquivo to pasta
            }
        } catch (e: ZipException) {
            throw Aviso("Esse arquivo .zip está danificado ou incompleto.")
        } catch (e: java.io.EOFException) {
            throw Aviso("Esse arquivo .zip está danificado ou incompleto.")
        }
    }

    private fun copiarAte(i: java.io.InputStream, o: java.io.OutputStream, limite: Long) {
        val p = ByteArray(65536)
        var total = 0L
        while (total < limite) {
            val n = i.read(p, 0, minOf(p.size.toLong(), limite - total).toInt())
            if (n < 0) break
            o.write(p, 0, n)
            total += n
        }
    }

    /** Troca a biblioteca pela da cópia. Antes, guarda a atual inteira para desfazer. Ou entra tudo, ou nada muda. */
    fun restaurar(origem: File, desfazendo: Boolean = false): Restaurada {
        if (!origem.isFile) throw Aviso("Não encontrei esse arquivo.")
        if (!desfazendo) a.cronometro.precisaConcluir()
        a.cronometro.guardar()
        val tinha = a.banco.existe("SELECT 1 FROM games")
        val obra = provisorio()
        var anterior: File? = null
        try {
            val comeco = origem.inputStream().use { i -> ByteArray(16).also { i.read(it) } }
            val (banco, capas) = if (comeco[0] == 'P'.code.toByte() && comeco[1] == 'K'.code.toByte()) {
                val atual = if (tinha) a.arquivo.length() * 2 + Dados.capasEmUso(a.banco).sumOf { File(a.capas, it).length() } else 0
                abrirZip(origem, obra, atual)
            } else if (String(comeco, Charsets.ISO_8859_1) == "SQLite format 3\u0000") origem.copyTo(File(obra, BANCO)) to null
            else throw Aviso("Escolha uma cópia .zip do Masterizando Games (ou um arquivo .db).")
            val jogos = conferirBanco(banco)
            if (tinha) anterior = File(a.copias, "$ANTES_DE_RESTAURAR${a.carimbo()}.zip").also { fazer(it, lembrar = false) }
            val (vieram, faltam) = trocar(banco, capas)
            a.cronometro.abrir()
            Ritmo.abrirOAno(a.banco)
            Dados.podarCopias(a.copias)
            return Restaurada("Cópia restaurada: ${plural(jogos, "jogo", "jogos")} e ${plural(vieram, "capa", "capas")}." +
                if (faltam > 0) " ${plural(faltam, "capa não veio", "capas não vieram")} junto." else "", anterior?.name.orEmpty(), jogos)
        } catch (e: IOException) {
            throw Aviso("Não consegui restaurar a cópia. A sua biblioteca continua como estava.")
        } finally {
            obra.deleteRecursively()
        }
    }

    /** O banco novo é preparado à parte; as capas entram primeiro, e a troca do banco, de uma vez só, é o último passo. */
    private fun trocar(banco: File, capas: File?): Pair<Int, Int> {
        val novo = File(a.pasta, ".restaurando-${UUID.randomUUID()}.db")
        val postas = ArrayList<File>()
        var vieram = 0
        try {
            banco.copyTo(novo, overwrite = true)
            val meus = a.banco.ler("SELECT key, value FROM settings").filter { it.texto("key") in DO_APARELHO || it.texto("key").startsWith("dir_") }
            val faltam = a.abre.abrir(novo).use { b ->
                Dados.preparar(b)
                b.junto {
                    if (meus.any { it["key"] == "auto_backup_dir" }) b.fazer("DELETE FROM settings WHERE key IN ('auto_backup_on', 'auto_backup_dir', 'auto_backup_last')")
                    for (m in meus) Dados.guardarAjuste(b, m.texto("key"), m["value"])
                }
                for (f in capas?.listFiles().orEmpty().sortedBy { it.name }) {
                    val destino = File(a.capas, f.name)
                    val existia = destino.exists()
                    val parte = File(a.capas, ".restaurando-${f.name}")
                    try { f.copyTo(parte, overwrite = true); if (!parte.renameTo(destino)) throw IOException(f.name) } finally { parte.delete() }
                    if (!existia) postas += destino
                    vieram++
                }
                b.ler("SELECT cover FROM games WHERE cover IS NOT NULL AND cover != ''").count { !File(a.capas, it.texto("cover")).isFile }
            }
            a.comBancoFechado { if (!novo.renameTo(a.arquivo)) throw IOException("não consegui trocar os dados") }
            return vieram to faltam
        } catch (e: Throwable) {
            postas.forEach { it.delete() }
            throw e
        } finally {
            novo.delete()
            File(novo.path + "-journal").delete()
        }
    }

    fun desfazerRestaurar(nome: String): Restaurada {
        val f = File(a.copias, nome)
        if ('/' in nome || !f.isFile || !(nome.startsWith(ANTES_DE_RESTAURAR) || nome.startsWith(ANTES_DE_LIMPAR))) throw Aviso("A biblioteca de antes não está mais guardada.")
        return restaurar(f, desfazendo = true)
    }

    // ---------- Começar do zero ----------
    val temOQueLimpar: Boolean get() = listOf("games", "trash", "activity", "achievements").any { a.banco.existe("SELECT 1 FROM $it LIMIT 1") } ||
        Dados.listas(a.banco) != listasPadrao() || a.banco.ler("SELECT key FROM settings").any { l ->
            l.texto("key").let { it in setOf("journey_start", "note", "profile_name", "profile_avatar", "profile_banner") || it.startsWith("goal_") }
        }

    /** (nome, quando) da cópia guardada na última limpeza. */
    val guardadaAoLimpar: Pair<String, String>? get() = a.copias.listFiles { f -> f.name.startsWith(ANTES_DE_LIMPAR) && f.name.endsWith(".zip") }.orEmpty().maxByOrNull { it.name }
        ?.let { it.name to local("dd/MM/uuuu 'às' HH:mm", it.lastModified()) }

    fun limpar(palavra: String?): Limpeza {
        if (palavra.orEmpty().trim().uppercase() != PALAVRA) throw Aviso("Para limpar tudo, escreva $PALAVRA.")
        if (!temOQueLimpar) throw Aviso("O Masterizando Games já está vazio.")
        val copia = File(a.copias, "$ANTES_DE_LIMPAR${a.carimbo()}.zip")
        val vazio = File(provisorio(), "vazio.db")
        try {
            val jogos = fazer(copia, lembrar = false).jogos
            val capas = ZipFile(copia).use { z -> z.entries().asSequence().filter { it.name.startsWith("capas/") }.map { it.name.substringAfterLast('/') }.toList() }
            val aparencia = a.banco.ler("SELECT key, value FROM settings").filter { it.texto("key").startsWith("ui_") }
            a.abre.abrir(vazio).use { b -> Dados.preparar(b); b.junto { for (l in aparencia) Dados.guardarAjuste(b, l.texto("key"), l["value"]) } }
            trocar(vazio, null)
            a.cronometro.abrir()
            Ritmo.abrirOAno(a.banco)
            for (c in capas) File(a.capas, c).delete()
            Dados.podarCopias(a.copias)
            return Limpeza(jogos, copia.name)
        } catch (e: IOException) {
            copia.delete()
            throw Aviso("Não consegui limpar. Nada foi apagado.")
        } finally {
            vazio.parentFile!!.deleteRecursively()
        }
    }

    // ---------- Para a tela de Ajustes ----------
    data class Guardadas(val quantas: Int, val ultimas: List<Pair<String, String>>)
    fun guardadas() = a.copias.listFiles { f -> f.isFile }.orEmpty().sortedByDescending { it.lastModified() }.let { l -> Guardadas(l.size, l.take(4).map { it.name to local("dd/MM/uuuu HH:mm", it.lastModified()) }) }
}
