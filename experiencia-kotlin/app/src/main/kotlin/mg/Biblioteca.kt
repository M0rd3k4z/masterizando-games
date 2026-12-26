package mg

import android.content.Context
import android.database.Cursor
import android.database.sqlite.SQLiteDatabase
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import android.util.LruCache
import androidx.compose.runtime.Immutable
import java.io.File
import java.io.InputStream
import java.util.zip.ZipInputStream
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

@Immutable
data class Jogo(
    val id: Long, val nome: String, val capa: String, val situacao: String, val console: String, val genero: String,
    val nota: Int, val cem: Boolean, val tempo: Long, val estimativa: Long, val vontade: String, val opiniao: String, val lugarNaFila: Int,
)

class ErroDaCopia(mensagem: String) : Exception(mensagem)

/** Lê uma cópia de segurança (.zip) do Masterizando Games. Tudo fica na área particular deste aplicativo; a cópia não é alterada. */
class Biblioteca(private val contexto: Context) {
    private val pasta = File(contexto.filesDir, "biblioteca")
    private val capaSegura = Regex("^[A-Za-z0-9][A-Za-z0-9._-]{0,120}\\.(?:jpe?g|png|webp|gif)$", RegexOption.IGNORE_CASE)
    private val leitura = Dispatchers.IO.limitedParallelism(3)
    private val memoria = object : LruCache<String, Bitmap>((Runtime.getRuntime().maxMemory() / 4).toInt()) {
        override fun sizeOf(key: String, value: Bitmap) = value.allocationByteCount
    }

    val temJogos get() = File(pasta, "backlog.db").isFile

    suspend fun trazer(endereco: Uri): List<Jogo> = withContext(Dispatchers.IO) {
        val nova = File(contexto.filesDir, "chegando").apply { deleteRecursively(); File(this, "capas").mkdirs() }
        try {
            val entrada = contexto.contentResolver.openInputStream(endereco) ?: throw ErroDaCopia("Não consegui abrir o arquivo.")
            ZipInputStream(entrada.buffered()).use { zip ->
                while (true) {
                    val item = zip.nextEntry ?: break
                    val nome = item.name
                    if (nome == "backlog.db") guardar(zip, File(nova, nome), 2_000_000_000)
                    else if (nome.startsWith("capas/") && capaSegura.matches(nome.substring(6))) guardar(zip, File(nova, nome), 20_000_000)
                }
            }
            if (!File(nova, "backlog.db").isFile) throw ErroDaCopia("Este arquivo não é uma cópia de segurança do Masterizando Games.")
            val jogos = ler(nova)
            pasta.deleteRecursively()
            if (!nova.renameTo(pasta)) throw ErroDaCopia("Não consegui guardar a cópia.")
            memoria.evictAll()
            jogos
        } finally {
            nova.deleteRecursively()
        }
    }

    suspend fun abrir(): List<Jogo> = withContext(Dispatchers.IO) { ler(pasta) }

    private fun guardar(de: InputStream, para: File, limite: Long) {
        para.outputStream().use { saida ->
            val pedaco = ByteArray(65536)
            var total = 0L
            while (true) {
                val n = de.read(pedaco)
                if (n < 0) break
                total += n
                if (total > limite) throw ErroDaCopia("A cópia tem um arquivo grande demais.")
                saida.write(pedaco, 0, n)
            }
        }
    }

    private fun ler(pasta: File): List<Jogo> {
        val banco = SQLiteDatabase.openDatabase(File(pasta, "backlog.db").path, null, SQLiteDatabase.OPEN_READONLY)
        banco.use { db ->
            val consulta = """SELECT g.id, g.name, g.cover, g.status, g.console, g.genre, g.score, g.hundred, g.playtime_seconds, g.estimate_seconds,
                g.interest, g.review, u.position FROM games g LEFT JOIN up_next u ON u.game_id = g.id ORDER BY g.updated_at DESC, g.name"""
            db.rawQuery(consulta, null).use { c ->
                val jogos = ArrayList<Jogo>(c.count)
                while (c.moveToNext()) jogos += Jogo(
                    c.getLong(0), c.texto(1), c.texto(2), c.texto(3), c.texto(4), c.texto(5), c.getInt(6), c.getInt(7) != 0,
                    c.getLong(8), c.getLong(9), c.texto(10), c.texto(11), 0)
                // o lugar na fila é a ordem, e não o número guardado
                c.moveToPosition(-1)
                val fila = ArrayList<Pair<Int, Long>>()
                while (c.moveToNext()) if (!c.isNull(12)) fila += c.getInt(12) to c.getLong(0)
                val lugar = fila.sortedBy { it.first }.withIndex().associate { it.value.second to it.index + 1 }
                return jogos.map { if (it.id in lugar) it.copy(lugarNaFila = lugar.getValue(it.id)) else it }
            }
        }
    }

    private fun Cursor.texto(coluna: Int): String = if (isNull(coluna)) "" else getString(coluna)

    fun capaPronta(nome: String, largura: Int): Bitmap? = memoria.get("$nome/$largura")

    /** A capa já no tamanho de uso, lida fora da linha que desenha a tela. Nunca é esticada aqui. */
    suspend fun capa(nome: String, largura: Int): Bitmap? = withContext(leitura) {
        val chave = "$nome/$largura"
        memoria.get(chave) ?: run {
            val arquivo = File(pasta, "capas/$nome").path
            val medidas = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            BitmapFactory.decodeFile(arquivo, medidas)
            var reduzir = 1
            while (medidas.outWidth / (reduzir * 2) >= largura) reduzir *= 2
            val opcoes = BitmapFactory.Options().apply { inSampleSize = reduzir; inPreferredConfig = Bitmap.Config.HARDWARE }
            BitmapFactory.decodeFile(arquivo, opcoes)?.also { memoria.put(chave, it) }
        }
    }
}
