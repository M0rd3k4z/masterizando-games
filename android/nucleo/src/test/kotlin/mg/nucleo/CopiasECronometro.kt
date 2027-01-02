package mg.nucleo

import java.io.File
import java.nio.file.Files
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream
import kotlin.test.AfterTest
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class CopiasECronometro {
    private val casa: File = Files.createTempDirectory("mg").toFile()
    private val png = byteArrayOf(0x89.toByte(), 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 1, 2, 3)
    private var ligado = 1000.0
    private var parede = 1_800_000_000.0
    private fun abrir(nome: String = "a") = Acervo(File(casa, nome), AbreDeTeste)
    private fun Acervo.novo(nome: String, situacao: String = "playing", capa: Boolean = false) =
        adicionar(mapOf("name" to nome, "status" to situacao), if (capa) guardarCapa(png + nome.toByteArray()) else null, true).jogo
    private fun andar(s: Double) { ligado += s; parede += s }

    init { Cronometro.relogio = { ligado }; Cronometro.parede = { parede } }
    @AfterTest fun arrumar() { casa.deleteRecursively() }

    @Test fun cronometroContinuaComOAplicativoFechado() {
        var a = abrir()
        val j = a.novo("Alvo")
        a.cronometro.comecar(j); andar(30.0); a.cronometro.guardar(); andar(3600.0); a.close()
        a = abrir()
        assertTrue(a.cronometro.agora!!.contando); assertFalse(a.cronometro.agora!!.voltou)
        assertEquals(3630, a.cronometro.segundos)
        a.cronometro.pausar(); andar(500.0); a.close()
        a = abrir()
        assertTrue(a.cronometro.agora!!.voltou); assertEquals(3630, a.cronometro.segundos)
        a.cronometro.concluir("1", "0", "30", "hoje")
        assertEquals(3630, a.jogo(j).segundos); assertEquals(1, a.tudo().jogatinas.size); assertEquals(null, a.ajuste("stopwatch"))
        a.close()
    }

    @Test fun depoisDeReiniciarOTempoVoltaPausado() {
        for ((l, p) in listOf(5.0 to 1_800_000_600.0, 99_000.0 to 1_800_000_600.0, 1600.0 to 1_800_090_000.0)) {
            ligado = 1000.0; parede = 1_800_000_000.0
            val nome = "r$l$p"
            var a = abrir(nome)
            a.cronometro.comecar(a.novo("Alvo")); andar(45.0); a.cronometro.guardar(); a.close()
            ligado = l; parede = p
            a = abrir(nome)
            assertFalse(a.cronometro.agora!!.contando); assertTrue(a.cronometro.agora!!.voltou); assertEquals(45, a.cronometro.segundos)
            a.close()
        }
    }

    @Test fun removerOJogoLevaOTempoEVoltaComEle() {
        val a = abrir()
        val j = a.novo("Alvo")
        a.cronometro.comecar(j); andar(60.0)
        val r = a.remover(j)
        assertEquals(null, a.cronometro.agora)
        assertEquals(60, a.trazerDeVolta(r.lixo).segundos); assertEquals(1, a.tudo().jogatinas.size)
        assertEquals("O cronômetro é para os jogos que você está jogando, já zerou ou são infinitos.", assertFailsWith<Aviso> { a.cronometro.comecar(a.novo("Outro", "backlog")) }.message)
        a.close()
    }

    @Test fun copiaRestaurarDesfazerELimpar() {
        val a = abrir()
        a.novo("Um", capa = true); a.novo("Dois", "backlog", capa = true)
        val copia = File(casa, "copia.zip")
        assertEquals(Copias.Feita(2, 2, 0), a.seguranca.fazer(copia))
        a.novo("Três", capa = true)
        val r = a.seguranca.restaurar(copia)
        assertEquals("Cópia restaurada: 2 jogos e 2 capas.", r.mensagem)
        assertEquals(setOf("Um", "Dois"), a.tudo().jogos.map { it.nome }.toSet())
        a.seguranca.desfazerRestaurar(r.desfazer)
        assertEquals(3, a.tudo().jogos.size)
        assertTrue(a.tudo().jogos.all { a.arquivoDaCapa(it.capa)!!.isFile })
        assertFailsWith<Aviso> { a.seguranca.limpar("apagar") }
        a.mudarOpcao("coverSize", "g")
        val l = a.seguranca.limpar(" limpar ")
        assertEquals(0, a.tudo().jogos.size); assertEquals("g", a.opcao("coverSize")); assertEquals(0, a.capas.listFiles()!!.size)
        a.seguranca.desfazerRestaurar(l.desfazer)
        assertEquals(3, a.tudo().jogos.size); assertTrue(a.tudo().jogos.all { a.arquivoDaCapa(it.capa)!!.isFile })
        a.close()
    }

    @Test fun arquivoErradoNaoMudaNada() {
        val a = abrir()
        a.novo("Um", capa = true)
        val boa = File(casa, "boa.zip").also { a.seguranca.fazer(it) }
        fun zip(nome: String, vararg itens: Pair<String, ByteArray>) = File(casa, nome).also { f -> ZipOutputStream(f.outputStream()).use { z -> for ((n, d) in itens) { z.putNextEntry(ZipEntry(n)); z.write(d); z.closeEntry() } } }
        val ruins = listOf(
            File(casa, "texto.zip").apply { writeText("oi, isto não é uma cópia") } to "Escolha uma cópia .zip do Masterizando Games (ou um arquivo .db).",
            zip("outro.zip", "a.txt" to byteArrayOf(1)) to "Não encontrei o arquivo backlog.db dentro desse .zip.",
            zip("falso.zip", "backlog.db" to "nada".toByteArray()) to "Esse arquivo não é um banco do Masterizando Games.",
            File(casa, "cortada.zip").apply { writeBytes(boa.readBytes().let { it.copyOf(it.size / 2) }) } to "Esse arquivo .zip está danificado ou incompleto.",
            File(casa, "sumiu.zip") to "Não encontrei esse arquivo.")
        for ((f, m) in ruins) assertEquals(m, assertFailsWith<Aviso>(f.name) { a.seguranca.restaurar(f) }.message, f.name)
        assertEquals(listOf("Um"), a.tudo().jogos.map { it.nome }); assertTrue(a.arquivoDaCapa(a.tudo().jogos[0].capa)!!.isFile)
        // caminho malicioso não escapa da pasta
        val esperta = zip("esperta.zip", "backlog.db" to java.util.zip.ZipFile(boa).use { z -> z.getInputStream(z.getEntry("backlog.db")).readBytes() }, "../capas/fora.png" to png, "capas/../../fora.png" to png, "capas/dentro.png" to png)
        a.seguranca.restaurar(esperta)
        assertFalse(File(casa, "fora.png").exists()); assertFalse(File(a.pasta, "fora.png").exists()); assertTrue(File(a.capas, "dentro.png").exists())
        assertEquals(emptyList(), a.provisorios.listFiles()!!.toList())
        a.close()
    }

    @Test fun capasEmLotePeloNomeDoArquivo() {
        val a = abrir()
        val j = a.novo("Maré: Edição Única", "backlog"); a.novo("Com Capa", "backlog", capa = true)
        val r = a.capasEmLote(listOf("mare edicao unica.png" to { png }, "com capa.png" to { png }, "Jogo Novo.png" to { png }, "jogo novo.png" to { png }, "ruim.png" to { byteArrayOf(1) }), false)
        assertEquals(listOf("Maré: Edição Única"), r.trocadas); assertEquals(listOf("Jogo Novo"), r.novos)
        assertEquals(listOf("com capa.png"), r.jaTinham); assertEquals(listOf("jogo novo.png"), r.repetidas); assertEquals(listOf("ruim.png"), r.invalidas)
        assertTrue(a.arquivoDaCapa(a.jogo(j).capa)!!.isFile)
        a.close()
    }

    @Test fun dadosDeVersaoMaisNovaNaoSaoTocados() {
        abrir().close()
        AbreDeTeste.abrir(File(casa, "a/backlog.db")).use { it.fazer("PRAGMA user_version = 99") }
        assertFailsWith<Aviso> { abrir() }
        AbreDeTeste.abrir(File(casa, "a/backlog.db"), true).use { assertEquals(99, Dados.versao(it)) }
    }
}
