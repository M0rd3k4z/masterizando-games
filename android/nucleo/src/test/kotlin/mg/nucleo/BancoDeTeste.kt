package mg.nucleo

import java.io.File
import java.sql.Connection
import java.sql.DriverManager
import java.sql.PreparedStatement

object AbreDeTeste : AbreBanco {
    override fun abrir(arquivo: File, soLer: Boolean): Banco = BancoDeTeste(DriverManager.getConnection("jdbc:sqlite:" + arquivo.path + if (soLer) "?open_mode=1" else ""), soLer)
}

class BancoDeTeste(private val c: Connection, soLer: Boolean) : Banco {
    private var fundo = 0
    init { if (!soLer) fazer("PRAGMA foreign_keys = ON") }

    private fun preparar(sql: String, v: Array<out Any?>): PreparedStatement = c.prepareStatement(sql).also { p -> v.forEachIndexed { i, x -> p.setObject(i + 1, x) } }

    override fun ler(sql: String, vararg valores: Any?): List<Linha> = preparar(sql, valores).use { p ->
        val r = p.executeQuery()
        val nomes = (1..r.metaData.columnCount).map { r.metaData.getColumnLabel(it) }
        buildList { while (r.next()) add(nomes.withIndex().associate { (i, n) -> n to r.getObject(i + 1).let { if (it is Int) it.toLong() else if (it is Float) it.toDouble() else it } }) }
    }

    override fun fazer(sql: String, vararg valores: Any?) { preparar(sql, valores).use { it.execute() } }
    override fun inserir(sql: String, vararg valores: Any?): Long { fazer(sql, *valores); return ler("SELECT last_insert_rowid() AS n").first().numero("n")!! }

    override fun <T> junto(fazer: () -> T): T {
        if (fundo > 0) { fundo++; try { return fazer() } finally { fundo-- } }
        fazer("BEGIN IMMEDIATE"); fundo = 1
        try { return fazer().also { fazer("COMMIT") } } catch (e: Throwable) { fazer("ROLLBACK"); throw e } finally { fundo = 0 }
    }

    override fun close() = c.close()
}
