package mg.nucleo

import java.io.ByteArrayInputStream
import java.io.InputStream
import java.io.OutputStream
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.temporal.ChronoUnit
import java.util.zip.ZipEntry
import java.util.zip.ZipInputStream
import java.util.zip.ZipOutputStream
import javax.xml.parsers.SAXParserFactory
import org.xml.sax.Attributes
import org.xml.sax.InputSource
import org.xml.sax.helpers.DefaultHandler

/** O valor de uma célula: String, Double, Boolean, LocalDateTime (data) ou Tempo (duração). */
data class Tempo(val segundos: Double)

class Aba(val nome: String, val celulas: Map<Int, Map<Int, Any?>>) {
    val linhas: Int = celulas.keys.maxOrNull() ?: 0
    val colunas: Int = celulas.values.maxOfOrNull { it.keys.maxOrNull() ?: 0 } ?: 0
    operator fun get(linha: Int, coluna: Int): Any? = celulas[linha]?.get(coluna)
}

/** Lê e escreve planilhas .xlsx, só com o que a nossa planilha usa. */
object Xlsx {
    private val INICIO: LocalDateTime = LocalDateTime.of(1899, 12, 30, 0, 0)
    private const val MAXIMO = 200L * 1024 * 1024

    // ---------- Ler ----------
    private fun percorrer(dados: ByteArray, abre: (String, Attributes) -> Unit = { _, _ -> }, fecha: (String, String) -> Unit = { _, _ -> }) {
        val f = SAXParserFactory.newInstance().apply { isNamespaceAware = false }
        for (r in listOf("http://xml.org/sax/features/external-general-entities", "http://xml.org/sax/features/external-parameter-entities")) try { f.setFeature(r, false) } catch (e: Exception) { }
        val texto = StringBuilder()
        f.newSAXParser().parse(InputSource(ByteArrayInputStream(dados)), object : DefaultHandler() {
            override fun resolveEntity(publicId: String?, systemId: String?) = InputSource(ByteArrayInputStream(ByteArray(0)))
            override fun startElement(uri: String?, local: String?, nome: String, a: Attributes) { texto.setLength(0); abre(nome.substringAfter(':'), a) }
            override fun characters(c: CharArray, i: Int, n: Int) { texto.append(c, i, n) }
            override fun endElement(uri: String?, local: String?, nome: String) { fecha(nome.substringAfter(':'), texto.toString()); texto.setLength(0) }
        })
    }

    private val ESCAPE = Regex("_x([0-9A-Fa-f]{4})_")
    private fun desescapar(t: String) = ESCAPE.replace(t) { it.groupValues[1].toInt(16).toChar().toString() }

    fun ler(origem: InputStream): List<Aba> {
        val partes = HashMap<String, ByteArray>()
        var total = 0L
        ZipInputStream(origem).use { z ->
            while (true) {
                val e = z.nextEntry ?: break
                if (e.name.startsWith("xl/media") || !(e.name.endsWith(".xml") || e.name.endsWith(".rels"))) continue
                val b = java.io.ByteArrayOutputStream()
                val p = ByteArray(65536)
                while (true) { val n = z.read(p); if (n < 0) break; total += n; if (total > MAXIMO) throw Aviso("Essa planilha é grande demais."); b.write(p, 0, n) }
                partes[e.name] = b.toByteArray()
            }
        }
        val livro = partes["xl/workbook.xml"] ?: throw IllegalArgumentException("sem livro")
        val textos = ArrayList<String>()
        partes["xl/sharedStrings.xml"]?.let { x ->
            val s = StringBuilder()
            var fonetica = false
            percorrer(x, { n, _ -> if (n == "si") s.setLength(0); if (n == "rPh") fonetica = true }, { n, t -> if (n == "t" && !fonetica) s.append(t); if (n == "rPh") fonetica = false; if (n == "si") textos += desescapar(s.toString()) })
        }
        val formatos = HashMap<Int, String>()
        val estilos = ArrayList<Int>()
        partes["xl/styles.xml"]?.let { x ->
            var dentro = false
            percorrer(x, { n, a ->
                if (n == "numFmt") formatos[a.getValue("numFmtId").toInt()] = a.getValue("formatCode").orEmpty()
                if (n == "cellXfs") dentro = true
                if (n == "xf" && dentro) estilos += a.getValue("numFmtId")?.toInt() ?: 0
            }, { n, _ -> if (n == "cellXfs") dentro = false })
        }
        val destinos = HashMap<String, String>()
        partes["xl/_rels/workbook.xml.rels"]?.let { x -> percorrer(x, { n, a -> if (n == "Relationship") destinos[a.getValue("Id")] = a.getValue("Target").let { if (it.startsWith("/")) it.drop(1) else "xl/$it" } }) }
        val abas = ArrayList<Pair<String, String>>()
        var de1904 = false
        percorrer(livro, { n, a ->
            if (n == "sheet") a.getValue("r:id")?.let { destinos[it] }?.let { abas += a.getValue("name") to it }
            if (n == "workbookPr") de1904 = a.getValue("date1904") in setOf("1", "true")
        })
        return abas.mapNotNull { (nome, parte) -> partes[parte]?.let { Aba(nome, celulas(it, textos, estilos, formatos, de1904)) } }
    }

    private val COLCHETES = Regex("\\[(?!h|hh|m|mm|s|ss)[^\\]]*]|\"[^\"]*\"|\\\\.|_.", RegexOption.IGNORE_CASE)
    private fun tipoDoFormato(numero: Int, codigo: String?): Char = when {
        numero in 14..17 || numero == 22 || numero in 27..36 || numero in 50..58 -> 'd'
        numero in 18..21 || numero == 45 || numero == 47 -> 't'
        numero == 46 -> 'i'
        codigo == null -> 'n'
        else -> COLCHETES.replace(codigo.substringBefore(';'), "").lowercase().let { c ->
            if (Regex("\\[(h+|m+|s+)]").containsMatchIn(c)) 'i' else if (c.any { it in "yd" }) 'd' else if (c.any { it in "hs" }) 't' else if ('m' in c) 'd' else 'n'
        }
    }

    fun data(n: Double, de1904: Boolean = false): LocalDateTime {
        val dia = if (de1904) n + 1462 else if (n > 0 && n < 60) n + 1 else n
        return INICIO.plus(Math.round(dia * 86_400_000), ChronoUnit.MILLIS)
    }

    private fun celulas(x: ByteArray, textos: List<String>, estilos: List<Int>, formatos: Map<Int, String>, de1904: Boolean): Map<Int, Map<Int, Any?>> {
        val tudo = LinkedHashMap<Int, LinkedHashMap<Int, Any?>>()
        var linha = 0
        var coluna = 0
        var tipo = ""
        var estilo = 0
        val embutido = StringBuilder()
        fun por(v: Any?) { tudo.getOrPut(linha) { LinkedHashMap() }[coluna] = v }
        percorrer(x, { n, a ->
            when (n) {
                "row" -> { linha = a.getValue("r")?.toInt() ?: (linha + 1); coluna = 0 }
                "c" -> {
                    coluna = a.getValue("r")?.let { r -> r.takeWhile { it.isLetter() }.uppercase().fold(0) { s, c -> s * 26 + (c - 'A' + 1) } } ?: (coluna + 1)
                    tipo = a.getValue("t").orEmpty(); estilo = a.getValue("s")?.toInt() ?: 0; embutido.setLength(0)
                }
            }
        }, { n, t ->
            when (n) {
                "t" -> embutido.append(t)
                "is" -> por(desescapar(embutido.toString()))
                "v" -> por(when (tipo) {
                    "s" -> textos.getOrNull(t.trim().toInt())
                    "str" -> desescapar(t)
                    "b" -> t.trim() == "1"
                    "e" -> null
                    "d" -> try { LocalDateTime.parse(t) } catch (e: Exception) { lerDia(t)?.atStartOfDay() }
                    else -> t.trim().toDoubleOrNull()?.let { v ->
                        val f = estilos.getOrNull(estilo) ?: 0
                        when (tipoDoFormato(f, formatos[f])) { 'd' -> if (v in 0.0..2958465.99) data(v, de1904) else v; 't', 'i' -> Tempo(v * 86400); else -> v }
                    }
                })
            }
        })
        return tudo
    }

    // ---------- Escrever ----------
    /** `cor`: fundo da célula (#RRGGBB), com letra que dá para ler em cima; `forte`: negrito. */
    data class Celula(val valor: Any?, val cor: String? = null, val forte: Boolean = false)
    data class Folha(val nome: String, val linhas: List<List<Celula>>, val larguras: List<Int> = emptyList(), val filtro: Boolean = false)

    private fun escapar(t: String) = buildString {
        for (c in t) when {
            c == '&' -> append("&amp;"); c == '<' -> append("&lt;"); c == '>' -> append("&gt;"); c == '"' -> append("&quot;")
            c == '\n' || c == '\t' -> append(c)
            c < ' ' || c == '\uFFFE' || c == '\uFFFF' -> {}
            else -> append(c)
        }
    }

    private fun coluna(n: Int): String { var i = n; val s = StringBuilder(); while (i > 0) { i--; s.insert(0, 'A' + i % 26); i /= 26 }; return s.toString() }

    fun escrever(saida: OutputStream, folhas: List<Folha>) {
        val cores = folhas.flatMap { f -> f.linhas.flatten().mapNotNull { it.cor } }.distinct()
        // estilo = formato (0 comum, 1 data, 2 tempo) + 3 × (0 comum, 1 negrito, 2+ cor)
        fun estilo(c: Celula) = (if (c.valor is LocalDate) 1 else if (c.valor is Tempo) 2 else 0) + 3 * (if (c.cor != null) 2 + cores.indexOf(c.cor) else if (c.forte) 1 else 0)
        val zip = ZipOutputStream(saida)
        fun parte(nome: String, corpo: String) { zip.putNextEntry(ZipEntry(nome)); zip.write(("<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>\n$corpo").toByteArray()); zip.closeEntry() }
        val m = "http://schemas.openxmlformats.org"
        parte("[Content_Types].xml", "<Types xmlns=\"$m/package/2006/content-types\"><Default Extension=\"rels\" ContentType=\"application/vnd.openxmlformats-package.relationships+xml\"/>" +
            "<Default Extension=\"xml\" ContentType=\"application/xml\"/><Override PartName=\"/xl/workbook.xml\" ContentType=\"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml\"/>" +
            "<Override PartName=\"/xl/styles.xml\" ContentType=\"application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml\"/>" +
            folhas.indices.joinToString("") { "<Override PartName=\"/xl/worksheets/sheet${it + 1}.xml\" ContentType=\"application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml\"/>" } + "</Types>")
        parte("_rels/.rels", "<Relationships xmlns=\"$m/package/2006/relationships\"><Relationship Id=\"rId1\" Type=\"$m/officeDocument/2006/relationships/officeDocument\" Target=\"xl/workbook.xml\"/></Relationships>")
        parte("xl/workbook.xml", "<workbook xmlns=\"$m/spreadsheetml/2006/main\" xmlns:r=\"$m/officeDocument/2006/relationships\"><sheets>" +
            folhas.withIndex().joinToString("") { (i, f) -> "<sheet name=\"${escapar(f.nome)}\" sheetId=\"${i + 1}\" r:id=\"rId${i + 1}\"/>" } + "</sheets></workbook>")
        parte("xl/_rels/workbook.xml.rels", "<Relationships xmlns=\"$m/package/2006/relationships\">" +
            folhas.indices.joinToString("") { "<Relationship Id=\"rId${it + 1}\" Type=\"$m/officeDocument/2006/relationships/worksheet\" Target=\"worksheets/sheet${it + 1}.xml\"/>" } +
            "<Relationship Id=\"rId${folhas.size + 1}\" Type=\"$m/officeDocument/2006/relationships/styles\" Target=\"styles.xml\"/></Relationships>")
        fun rgb(c: String) = "FF" + c.removePrefix("#").uppercase()
        parte("xl/styles.xml", "<styleSheet xmlns=\"$m/spreadsheetml/2006/main\"><numFmts count=\"2\"><numFmt numFmtId=\"164\" formatCode=\"DD/MM/YYYY\"/><numFmt numFmtId=\"165\" formatCode=\"[h]:mm:ss\"/></numFmts>" +
            "<fonts count=\"${cores.size + 2}\"><font><sz val=\"11\"/><name val=\"Calibri\"/></font><font><b/><sz val=\"11\"/><name val=\"Calibri\"/></font>" +
            cores.joinToString("") { "<font><b/><sz val=\"11\"/><color rgb=\"${rgb(letraSobre(it))}\"/><name val=\"Calibri\"/></font>" } + "</fonts>" +
            "<fills count=\"${cores.size + 2}\"><fill><patternFill patternType=\"none\"/></fill><fill><patternFill patternType=\"gray125\"/></fill>" +
            cores.joinToString("") { "<fill><patternFill patternType=\"solid\"><fgColor rgb=\"${rgb(it)}\"/></patternFill></fill>" } + "</fills>" +
            "<borders count=\"1\"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count=\"1\"><xf numFmtId=\"0\" fontId=\"0\" fillId=\"0\" borderId=\"0\"/></cellStyleXfs>" +
            "<cellXfs count=\"${3 * (cores.size + 2)}\">" + (0 until cores.size + 2).joinToString("") { e -> listOf(0, 164, 165).joinToString("") { f ->
                "<xf numFmtId=\"$f\" fontId=\"$e\" fillId=\"${if (e < 2) 0 else e}\" borderId=\"0\" xfId=\"0\" applyNumberFormat=\"1\" applyFont=\"1\" applyFill=\"1\"/>" } } + "</cellXfs></styleSheet>")
        folhas.forEachIndexed { i, f ->
            val s = StringBuilder("<worksheet xmlns=\"$m/spreadsheetml/2006/main\">")
            if (f.filtro) s.append("<sheetViews><sheetView workbookViewId=\"0\"><pane xSplit=\"1\" ySplit=\"1\" topLeftCell=\"B2\" activePane=\"bottomRight\" state=\"frozen\"/></sheetView></sheetViews>")
            if (f.larguras.isNotEmpty()) s.append(f.larguras.withIndex().joinToString("", "<cols>", "</cols>") { (n, l) -> "<col min=\"${n + 1}\" max=\"${n + 1}\" width=\"$l\" customWidth=\"1\"/>" })
            s.append("<sheetData>")
            f.linhas.forEachIndexed { l, linha ->
                if (linha.isEmpty()) return@forEachIndexed
                s.append("<row r=\"${l + 1}\">")
                linha.forEachIndexed { c, cel ->
                    val onde = "r=\"${coluna(c + 1)}${l + 1}\" s=\"${estilo(cel)}\""
                    when (val v = cel.valor) {
                        null -> if (cel.cor != null) s.append("<c $onde/>")
                        is Number -> s.append("<c $onde><v>$v</v></c>")
                        is LocalDate -> s.append("<c $onde><v>${ChronoUnit.DAYS.between(INICIO.toLocalDate(), v)}</v></c>")
                        is Tempo -> s.append("<c $onde><v>${v.segundos / 86400}</v></c>")
                        else -> s.append("<c $onde t=\"inlineStr\"><is><t xml:space=\"preserve\">${escapar(v.toString())}</t></is></c>")
                    }
                }
                s.append("</row>")
            }
            s.append("</sheetData>")
            if (f.filtro && f.linhas.size > 1) s.append("<autoFilter ref=\"A1:${coluna(f.linhas[0].size)}${f.linhas.size}\"/>")
            parte("xl/worksheets/sheet${i + 1}.xml", s.append("</worksheet>").toString())
        }
        zip.finish()
        zip.flush()
    }
}
