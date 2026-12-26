package mg.nucleo

import java.io.File

/** Uma linha do banco: nome da coluna -> texto, número inteiro (Long), número quebrado (Double) ou null. */
typealias Linha = Map<String, Any?>

fun Linha.texto(coluna: String): String = this[coluna]?.toString().orEmpty()
fun Linha.numero(coluna: String): Long? = when (val v = this[coluna]) { is Number -> v.toLong(); is String -> v.trim().toLongOrNull(); else -> null }
val Linha.id: Long get() = numero("id") ?: 0

/** O SQLite de quem está usando o núcleo: o do Android no aplicativo, outro nos testes. */
interface Banco : AutoCloseable {
    fun ler(sql: String, vararg valores: Any?): List<Linha>
    fun fazer(sql: String, vararg valores: Any?)

    /** Como `fazer`, para INSERT: devolve o número da linha nova. */
    fun inserir(sql: String, vararg valores: Any?): Long

    /** Tudo ou nada: se algo falhar no meio, os dados ficam como estavam. Pode ser chamada dentro de outra. */
    fun <T> junto(fazer: () -> T): T
}

interface AbreBanco {
    fun abrir(arquivo: File, soLer: Boolean = false): Banco
}

fun Banco.valor(sql: String, vararg valores: Any?): Any? = ler(sql, *valores).firstOrNull()?.values?.firstOrNull()
fun Banco.numero(sql: String, vararg valores: Any?): Long = (valor(sql, *valores) as? Number)?.toLong() ?: 0
fun Banco.existe(sql: String, vararg valores: Any?): Boolean = ler(sql, *valores).isNotEmpty()
