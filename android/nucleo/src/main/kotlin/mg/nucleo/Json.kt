package mg.nucleo

/** JSON pequeno e previsível: o que o computador grava, lê e entende. Números inteiros viram Long; os outros, Double. */
object Json {
    fun escrever(v: Any?): String = StringBuilder().also { por(it, v) }.toString()

    private fun por(s: StringBuilder, v: Any?) {
        when (v) {
            null -> s.append("null")
            is Boolean, is Int, is Long -> s.append(v)
            is Number -> s.append(v.toDouble().let { if (it.isNaN() || it.isInfinite()) "null" else it.toString() })
            is Map<*, *> -> {
                s.append('{')
                v.entries.forEachIndexed { i, (k, x) -> if (i > 0) s.append(", "); texto(s, k.toString()); s.append(": "); por(s, x) }
                s.append('}')
            }
            is Iterable<*> -> {
                s.append('[')
                v.forEachIndexed { i, x -> if (i > 0) s.append(", "); por(s, x) }
                s.append(']')
            }
            else -> texto(s, v.toString())
        }
    }

    private fun texto(s: StringBuilder, t: String) {
        s.append('"')
        for (c in t) when {
            c == '"' -> s.append("\\\"")
            c == '\\' -> s.append("\\\\")
            c == '\n' -> s.append("\\n")
            c == '\r' -> s.append("\\r")
            c == '\t' -> s.append("\\t")
            c < ' ' -> s.append("\\u").append(c.code.toString(16).padStart(4, '0'))
            else -> s.append(c)
        }
        s.append('"')
    }

    /** Devolve null quando o texto não é JSON. */
    fun ler(t: String?): Any? = try { t?.let { Leitor(it).tudo() } } catch (e: IllegalArgumentException) { null } catch (e: IndexOutOfBoundsException) { null }

    private class Leitor(val t: String) {
        var i = 0
        fun tudo(): Any? = valor(0).also { espaco(); require(i == t.length) }
        fun espaco() { while (i < t.length && t[i] in " \t\r\n") i++ }
        fun passar(c: Char) { espaco(); require(t[i] == c); i++ }
        fun valor(fundo: Int): Any? {
            require(fundo < 100)
            espaco()
            when (t[i]) {
                '{' -> {
                    i++
                    val m = LinkedHashMap<String, Any?>()
                    espaco()
                    if (t[i] == '}') { i++; return m }
                    while (true) {
                        espaco()
                        val k = cadeia()
                        passar(':')
                        m[k] = valor(fundo + 1)
                        espaco()
                        if (t[i] == ',') { i++; continue }
                        passar('}')
                        return m
                    }
                }
                '[' -> {
                    i++
                    val l = ArrayList<Any?>()
                    espaco()
                    if (t[i] == ']') { i++; return l }
                    while (true) {
                        l += valor(fundo + 1)
                        espaco()
                        if (t[i] == ',') { i++; continue }
                        passar(']')
                        return l
                    }
                }
                '"' -> return cadeia()
            }
            for ((nome, v) in listOf("null" to null, "true" to true, "false" to false)) if (t.startsWith(nome, i)) { i += nome.length; return v }
            val ini = i
            while (i < t.length && t[i] in "+-.eE0123456789") i++
            val n = t.substring(ini, i)
            return n.toLongOrNull() ?: requireNotNull(n.toDoubleOrNull())
        }
        fun cadeia(): String {
            require(t[i] == '"'); i++
            val s = StringBuilder()
            while (t[i] != '"') {
                if (t[i] == '\\') {
                    i++
                    when (val c = t[i]) {
                        'n' -> s.append('\n'); 'r' -> s.append('\r'); 't' -> s.append('\t'); 'b' -> s.append('\b'); 'f' -> s.append('\u000c')
                        'u' -> { s.append(t.substring(i + 1, i + 5).toInt(16).toChar()); i += 4 }
                        else -> s.append(c)
                    }
                } else s.append(t[i])
                i++
            }
            i++
            return s.toString()
        }
    }
}
