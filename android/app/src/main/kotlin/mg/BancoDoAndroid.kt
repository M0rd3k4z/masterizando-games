package mg

import android.database.Cursor
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteProgram
import java.io.File
import mg.nucleo.AbreBanco
import mg.nucleo.Banco
import mg.nucleo.Linha

/** O SQLite do próprio Android. Sem WAL: o arquivo fica sempre inteiro, pronto para copiar. */
object AbreNoAndroid : AbreBanco {
    override fun abrir(arquivo: File, soLer: Boolean): Banco {
        val p = SQLiteDatabase.OpenParams.Builder().setJournalMode("DELETE").setSynchronousMode("FULL")
            .setErrorHandler { /* o padrão apagaria o arquivo com defeito; aqui ele fica, e quem chamou recebe o erro */ }
        if (soLer) p.addOpenFlags(SQLiteDatabase.OPEN_READONLY) else p.addOpenFlags(SQLiteDatabase.CREATE_IF_NECESSARY)
        return BancoDoAndroid(SQLiteDatabase.openDatabase(arquivo, p.build()), soLer)
    }
}

private class BancoDoAndroid(private val db: SQLiteDatabase, soLer: Boolean) : Banco {
    init { if (!soLer) db.setForeignKeyConstraintsEnabled(true) }

    private fun por(p: SQLiteProgram, valores: Array<out Any?>) = valores.forEachIndexed { i, v ->
        when (v) {
            null -> p.bindNull(i + 1)
            is Boolean -> p.bindLong(i + 1, if (v) 1 else 0)
            is Double, is Float -> p.bindDouble(i + 1, (v as Number).toDouble())
            is Number -> p.bindLong(i + 1, v.toLong())
            else -> p.bindString(i + 1, v.toString())
        }
    }

    override fun ler(sql: String, vararg valores: Any?): List<Linha> {
        // o Cursor só aceita textos como parâmetro, e "1" não é igual a 1 em toda comparação: por isso a fábrica
        val c = db.rawQueryWithFactory({ _, dono, tabela, consulta -> por(consulta, valores); android.database.sqlite.SQLiteCursor(dono, tabela, consulta) }, sql, null, "")
        return c.use {
            val nomes = it.columnNames
            buildList(it.count) {
                while (it.moveToNext()) add(LinkedHashMap<String, Any?>(nomes.size * 2).apply {
                    for (i in nomes.indices) put(nomes[i], when (it.getType(i)) {
                        Cursor.FIELD_TYPE_INTEGER -> it.getLong(i); Cursor.FIELD_TYPE_FLOAT -> it.getDouble(i); Cursor.FIELD_TYPE_NULL -> null; else -> it.getString(i)
                    })
                })
            }
        }
    }

    override fun fazer(sql: String, vararg valores: Any?) {
        if (sql.startsWith("PRAGMA")) { db.rawQuery(sql, null).use { it.moveToFirst() }; return }
        db.compileStatement(sql).use { por(it, valores); it.execute() }
    }

    override fun inserir(sql: String, vararg valores: Any?): Long = db.compileStatement(sql).use { por(it, valores); it.executeInsert() }

    override fun <T> junto(fazer: () -> T): T {
        if (db.inTransaction()) return fazer()
        db.beginTransaction()
        try { return fazer().also { db.setTransactionSuccessful() } } finally { db.endTransaction() }
    }

    override fun close() = db.close()
}
