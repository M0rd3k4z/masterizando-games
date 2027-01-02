package mg

import android.app.Application
import android.net.Uri
import android.os.SystemClock
import android.provider.OpenableColumns
import android.util.Log
import android.util.LruCache
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import java.io.File
import java.io.IOException
import java.util.concurrent.Executors
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.asCoroutineDispatcher
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import mg.nucleo.Acervo
import mg.nucleo.Agora
import mg.nucleo.Aviso
import mg.nucleo.Cronometro
import mg.nucleo.Ficha
import mg.nucleo.NOMES_DOS_CAMPOS
import mg.nucleo.Planilha
import mg.nucleo.Resumos
import mg.nucleo.SITUACOES
import mg.nucleo.Tudo
import mg.nucleo.juntarPalavras
import mg.nucleo.plural

enum class Pagina { INICIO, BIBLIOTECA, DIARIO, ESTATISTICAS, AJUSTES, JOGO, ADICIONAR, FAVORITOS, RETROSPECTIVA }
data class Lugar(val pagina: Pagina, val jogo: Long = 0, val valor: String = "", val editar: Boolean = false)
class Recado(val tipo: String, val texto: String, val botao: String = "", val acao: (() -> Unit)? = null) { val nascido = SystemClock.elapsedRealtime() }

/** Os ajustes que as telas leem o tempo todo. */
data class Gostos(val capas: String, val inicio: String, val vista: String, val escondidas: Set<String>, val meta: Int, val ultimaSituacao: String)

/** O que está acontecendo agora: os jogos, a tela aberta, os avisos e o cronômetro. As telas só leem daqui e pedem coisas aqui. */
class Cerebro(app: Application) : AndroidViewModel(app) {
    // Uma fila só para os dados: nunca duas gravações ao mesmo tempo, e nunca na linha que desenha a tela.
    private val nosDados = Executors.newSingleThreadExecutor().asCoroutineDispatcher()
    val pasta = File(app.filesDir, "dados")
    private var acervo: Acervo? = null

    var tudo by mutableStateOf<Tudo?>(null); private set
    var gostos by mutableStateOf(Gostos("m", "home", "grid", emptySet(), 0, "backlog")); private set
    var naoAbriu by mutableStateOf<String?>(null); private set
    var ocupado by mutableStateOf<String?>(null); private set
    var hoje by mutableStateOf(Agora.hoje()); private set
    val recados = mutableStateListOf<Recado>()

    // ---------- Onde a pessoa está ----------
    var lugar by mutableStateOf(Lugar(Pagina.INICIO)); private set
    private val caminho = ArrayList<Lugar>()
    var filtros by mutableStateOf<Map<String, String>>(emptyMap())
    var temVolta by mutableStateOf(false); private set
    var janela by mutableStateOf<Janela?>(null)
    val primeira get() = if (gostos.inicio == "library") Pagina.BIBLIOTECA else Pagina.INICIO

    fun ir(p: Pagina, jogo: Long = 0, valor: String = "") {
        val novo = Lugar(p, jogo, valor)
        if (novo == lugar) return
        if (p in ABAS) caminho.clear().also { if (p != primeira) caminho += Lugar(primeira) } else caminho += lugar
        lugar = novo
        temVolta = caminho.isNotEmpty()
    }
    fun trocar(novo: Lugar) { lugar = novo }
    fun abrirJogo(id: Long) = ir(Pagina.JOGO, id)
    /** O ano da Biblioteca: vazio é o de agora; "todos" não esconde nada. */
    var anoDaBiblioteca by mutableStateOf("")
    fun abrirBiblioteca(vararg f: Pair<String, String>, ano: String = "") { filtros = f.toMap(); anoDaBiblioteca = ano; ir(Pagina.BIBLIOTECA) }
    fun voltar() { lugar = caminho.removeLastOrNull() ?: Lugar(primeira); temVolta = caminho.isNotEmpty() }
    private fun esquecerJogo(id: Long) { caminho.removeAll { it.pagina == Pagina.JOGO && it.jogo == id }; temVolta = caminho.isNotEmpty() }

    // ---------- Avisos ----------
    fun aviso(tipo: String, texto: String, botao: String = "", acao: (() -> Unit)? = null) {
        val r = Recado(tipo, texto, botao, acao)
        while (recados.size >= 3) recados.removeAt(0)
        recados += r
        viewModelScope.launch { delay(if (botao.isNotEmpty()) 10_000 else if (tipo == "erro") 8_000 else 4_800); recados.remove(r) }
    }
    fun erro(texto: String) = aviso("erro", texto)

    /** Faz algo nos dados, relê tudo e só então chama `depois`, já na tela. O que não puder ser feito vira aviso, e nada muda. */
    fun <T> fazer(oQue: String? = null, reler: Boolean = true, falhou: () -> Unit = {}, depois: (T) -> Unit = {}, bloco: (Acervo) -> T) {
        val a = acervo ?: return
        viewModelScope.launch {
            if (oQue != null) ocupado = oQue
            try {
                val (r, novo) = withContext(nosDados) {
                    var saida: Result<T>
                    try { saida = Result.success(bloco(a)) } catch (e: Exception) { saida = Result.failure(e) }
                    saida to if (reler) a.tudo() to gostos(a) else null
                }
                if (novo != null) { tudo = novo.first; gostos = novo.second; contagem = a.cronometro.agora; marcarTempo() }
                r.onSuccess(depois).onFailure { e ->
                    erro(if (e is Aviso) e.message!! else { Log.e("MG", "falhou", e); if (e is IOException) "Não consegui ler ou gravar. Confira o espaço do aparelho e tente de novo." else "Algo deu errado, e nada foi mudado." })
                    falhou()
                }
            } finally { if (oQue != null) ocupado = null }
        }
    }

    private fun gostos(a: Acervo) = Gostos(a.opcao("coverSize"), a.opcao("start"), a.opcao("view"), a.secoesEscondidas, a.meta(), a.ajuste("last_status")?.takeIf { it in SITUACOES } ?: "backlog")
    fun mudarGosto(nome: String, valor: String) = fazer<Unit> { it.mudarOpcao(nome, valor) }

    // ---------- Cronômetro ----------
    var contagem by mutableStateOf<Cronometro.Contagem?>(null); private set
    var segundos by mutableLongStateOf(0); private set
    private fun marcarTempo() { segundos = acervo?.cronometro?.segundos ?: 0 }
    val sobrou get() = contagem?.voltou == true
    fun iniciar(jogo: Long) = fazer<Unit> { it.cronometro.comecar(jogo) }
    fun pausar(depois: () -> Unit = {}) = fazer<Unit>(depois = { depois() }) { it.cronometro.pausar() }

    /** O Android pode fechar o aplicativo a qualquer momento depois disto. */
    fun saindo() { val a = acervo ?: return; viewModelScope.launch(nosDados) { try { a.cronometro.guardar() } catch (e: Exception) { Log.e("MG", "cronômetro", e) } } }

    init {
        Cronometro.relogio = { SystemClock.elapsedRealtime() / 1000.0 }
        viewModelScope.launch {
            try {
                val (a, t, g) = withContext(nosDados) {
                    File(getApplication<Application>().filesDir, "app").deleteRecursively()      // o que a versão antiga (até a 1.6) deixou desempacotado
                    val a = Acervo(pasta, AbreNoAndroid)
                    Triple(a, a.tudo(), gostos(a))
                }
                acervo = a
                gostos = g
                lugar = Lugar(primeira)
                contagem = a.cronometro.agora
                marcarTempo()
                tudo = t
                if (sobrou) janela = Janela.Sobrou
                if (a.problemaNaCopiaDoDia) erro("Não consegui guardar a cópia de hoje. Confira o espaço do aparelho.")
            } catch (e: Exception) {
                Log.e("MG", "não abriu", e)
                naoAbriu = if (e is Aviso) e.message else "Não consegui abrir os seus jogos. Nada foi apagado. Confira o espaço do aparelho e abra de novo."
            }
        }
        viewModelScope.launch {
            var gravar = 0
            while (true) {
                delay(1000 - System.currentTimeMillis() % 1000 + 5)
                if (contagem?.contando == true) { marcarTempo(); if (++gravar >= 10) { gravar = 0; saindo() } }
                Agora.hoje().let { if (it != hoje) { hoje = it; if (acervo != null) fazer<Unit> { } } }      // virou o dia (ou o ano): as contas são refeitas
            }
        }
    }

    override fun onCleared() { acervo?.let { a -> nosDados.executor.execute { a.close() } } }

    // ---------- Ações com aviso e "Desfazer" ----------
    private fun criados(l: List<mg.nucleo.Criado>) { if (l.isNotEmpty()) aviso("info", "Novo nas listas: " + juntarPalavras(l.map { "${it.nome} “${it.valor}”" }) + ".") }

    fun salvar(jogo: Long, vararg campos: Pair<String, String?>, falhou: () -> Unit = {}, depois: () -> Unit = {}) = fazer(falhou = falhou, depois = { s ->
        if (s.datas.isNotEmpty()) aviso("info", "Data de ${s.datas.joinToString(" e ")} preenchida com hoje.")
        criados(s.criados)
        depois()
    }) { it.salvar(jogo, campos.toMap()) }

    fun mudarSituacao(jogo: Long, situacao: String, campos: Map<String, String?> = emptyMap(), depois: () -> Unit = {}) {
        val nome = tudo?.porId?.get(jogo)?.nome.orEmpty()
        fazer(depois = { (_, f) -> aviso("desfazer", "“$nome” passou para ${SITUACOES[situacao]}.", "Desfazer") { desfazer(f) }; depois() }) { it.mudarSituacao(jogo, situacao, campos) }
    }
    fun finalizar(jogo: Long, campos: Map<String, String?>, depois: () -> Unit = {}) =
        fazer(depois = { (_, f) -> val j = tudo?.porId?.get(jogo); aviso("desfazer", "“${j?.nome.orEmpty()}” finalizado. Ele fica em ${j?.terminou.orEmpty().take(4)}.", "Desfazer") { desfazer(f) }; depois() }) { it.finalizar(jogo, campos) }
    private fun desfazer(f: Ficha) = fazer<Unit> { it.desfazer(f) }

    fun remover(jogo: Long, depois: () -> Unit = {}) = fazer(depois = { r ->
        esquecerJogo(jogo)
        depois()
        aviso("desfazer", "“${r.nome}” saiu da biblioteca.", "Desfazer") { trazerDeVolta(r.lixo) }
    }) { it.remover(jogo) }
    fun trazerDeVolta(lixo: Long) = fazer(depois = { j -> aviso("ok", "“${j.nome}” voltou para a biblioteca.") }) { it.trazerDeVolta(lixo) }

    fun entrarNaFila(jogo: Long) = fazer(depois = { aviso("ok", it) }) { it.entrarNaFila(jogo) }
    fun sairDaFila(jogo: Long) = fazer<Unit> { it.sairDaFila(jogo) }
    fun moverNaFila(jogo: Long, passo: Int) = fazer<Unit> { it.moverNaFila(jogo, passo) }

    fun mudarVarios(ids: Collection<Long>, dados: Map<String, String?>, datas: Boolean, depois: () -> Unit) = fazer(depois = { m ->
        depois()
        if (m.quantos == 0) aviso("info", "Nada mudou: os jogos já estavam assim.")
        else aviso("desfazer", plural(m.quantos, "jogo mudou.", "jogos mudaram."), "Desfazer") { fazer(depois = { n -> aviso("ok", plural(n, "jogo voltou como estava.", "jogos voltaram como estavam.")) }) { it.desfazerVarios(m.fichas) } }
        criados(m.criados)
    }) { it.mudarVarios(ids, dados, datas) }

    fun renomear(campo: String, de: String, para: String, genero: String, depois: () -> Unit) = fazer(depois = { r ->
        depois()
        aviso("desfazer", "${NOMES_DOS_CAMPOS.getValue(campo).replaceFirstChar { it.uppercase() }} renomeado em ${plural(r.quantos, "jogo", "jogos")}.", "Desfazer") { fazer(depois = { _ -> aviso("ok", "O nome antigo voltou.") }) { it.desfazerRenomear(r) } }
    }) { it.renomear(campo, de, para, genero) }

    // ---------- Capas ----------
    private val memoria = object : LruCache<String, Bitmap>((Runtime.getRuntime().maxMemory() / 5).toInt().coerceAtMost(160 * 1024 * 1024)) { override fun sizeOf(k: String, v: Bitmap) = v.allocationByteCount }
    private val leitura = Dispatchers.IO.limitedParallelism(3)
    private fun chave(nome: String, largura: Int) = if (largura > 500) "$nome/g" else if (largura > 200) "$nome/m" else "$nome/p"
    fun capaPronta(nome: String?, largura: Int): Bitmap? = nome?.let { memoria.get(chave(it, largura)) }

    /** A capa no tamanho de uso, lida fora da linha que desenha a tela. Quem estica é a placa de vídeo. */
    suspend fun capa(nome: String, largura: Int): Bitmap? = memoria.get(chave(nome, largura)) ?: withContext(leitura) {
        val arquivo = File(pasta, "capas/$nome").path
        val o = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        BitmapFactory.decodeFile(arquivo, o)
        var n = 1
        while (o.outWidth / (n * 2) >= largura) n *= 2
        BitmapFactory.decodeFile(arquivo, BitmapFactory.Options().apply { inSampleSize = n; inPreferredConfig = Bitmap.Config.HARDWARE })?.also { memoria.put(chave(nome, largura), it) }
    }

    private val leitor get() = getApplication<Application>().contentResolver
    private fun ler(de: Uri, limite: Int): ByteArray = (leitor.openInputStream(de) ?: throw Aviso("Não consegui abrir o arquivo.")).use { i ->
        val o = java.io.ByteArrayOutputStream()
        val p = ByteArray(65536)
        while (true) { val n = i.read(p); if (n < 0) break; o.write(p, 0, n); if (o.size() > limite) break }
        o.toByteArray()
    }
    fun nomeDo(de: Uri): String = try {
        leitor.query(de, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { if (it.moveToFirst()) it.getString(0) else null }
    } catch (e: Exception) { null } ?: de.lastPathSegment.orEmpty().substringAfterLast('/')

    fun prepararCapa(de: Uri, depois: (String) -> Unit) = fazer(reler = false, depois = depois) { a -> a.guardarCapa(ler(de, mg.nucleo.MAXIMO_DA_CAPA)) }
    fun descartarCapa(nome: String) = fazer<Unit>(reler = false) { it.apagarCapas(listOf(nome)) }
    fun trocarCapa(jogo: Long, de: Uri) = fazer<Unit> { a -> a.trocarCapa(jogo, a.guardarCapa(ler(de, mg.nucleo.MAXIMO_DA_CAPA))) }
    fun tirarCapa(jogo: Long) = fazer<Unit> { it.trocarCapa(jogo, null) }
    fun capasEmLote(de: List<Uri>, substituir: Boolean) = fazer("Colocando as capas…", depois = { r ->
        fun l(x: List<String>) = x.take(8).joinToString() + if (x.size > 8) " e mais ${x.size - 8}" else ""
        if (r.trocadas.isNotEmpty()) aviso("ok", "${plural(r.trocadas.size, "capa aplicada", "capas aplicadas")}: ${l(r.trocadas)}.")
        if (r.novos.isNotEmpty()) aviso("ok", "${plural(r.novos.size, "jogo novo", "jogos novos")} na fila, com a capa: ${l(r.novos)}.")
        if (r.jaTinham.isNotEmpty()) aviso("info", "${plural(r.jaTinham.size, "imagem ignorada", "imagens ignoradas")} porque o jogo já tinha capa (ligue “Substituir” para trocar).")
        if (r.repetidas.isNotEmpty()) aviso("info", "Repetidas e ignoradas: ${l(r.repetidas)}.")
        if (r.grandes.isNotEmpty()) aviso("erro", "Passam do limite de 20 MB: ${l(r.grandes)}.")
        if (r.invalidas.isNotEmpty()) aviso("erro", "Não são imagens válidas: ${l(r.invalidas)}.")
    }) { a -> a.capasEmLote(de.map { nomeDo(it) to { ler(it, mg.nucleo.MAXIMO_DA_CAPA) } }, substituir) }

    // ---------- Arquivos que a pessoa escolhe ----------
    /** Escreve no lugar escolhido e lê de volta para conferir: o Android não avisa quando a gravação sai cortada. */
    private fun entregar(f: File, para: Uri) {
        fun soma(i: java.io.InputStream) = java.security.MessageDigest.getInstance("SHA-256").also { d -> i.use { val p = ByteArray(65536); while (true) { val n = it.read(p); if (n < 0) break; d.update(p, 0, n) } } }.digest()
        (leitor.openOutputStream(para, "wt") ?: throw IOException("sem saída")).use { o -> f.inputStream().use { it.copyTo(o) } }
        if (!soma(f.inputStream()).contentEquals(soma(leitor.openInputStream(para) ?: throw IOException("sem volta")))) throw Aviso("O arquivo não foi gravado direito nesse lugar. Tente de novo ou escolha outra pasta.")
    }
    private fun <T> comProvisorio(a: Acervo, nome: String, usar: (File) -> T): T { val f = File(a.provisorios, nome); try { return usar(f) } finally { f.delete() } }

    fun fazerCopia(para: Uri) = fazer("Fazendo a cópia…", depois = { r ->
        aviso("ok", "Cópia feita, com ${plural(r.jogos, "jogo", "jogos")} e ${plural(r.capas, "capa", "capas")}.")
        if (r.faltaram > 0) aviso("info", "Atenção: ${plural(r.faltaram, "imagem não foi encontrada e ficou", "imagens não foram encontradas e ficaram")} fora da cópia. Os jogos foram todos.")
    }) { a -> comProvisorio(a, "copia.zip") { f -> a.seguranca.fazer(f, lembrar = false).also { entregar(f, para); a.seguranca.lembrar() } } }

    fun restaurar(de: Uri) = fazer("Restaurando a cópia…", depois = { r -> restaurada(r) }) { a ->
        comProvisorio(a, "restaurar.zip") { f -> (leitor.openInputStream(de) ?: throw Aviso("Não consegui abrir o arquivo.")).use { i -> f.outputStream().use { i.copyTo(it) } }; a.seguranca.restaurar(f) }
    }
    fun trazerBiblioteca(nome: String) = fazer("Trazendo de volta…", depois = { r -> restaurada(r) }) { it.seguranca.desfazerRestaurar(nome) }
    private fun restaurada(r: mg.nucleo.Copias.Restaurada) {
        memoria.evictAll()
        filtros = emptyMap()
        caminho.clear()
        lugar = Lugar(primeira)
        temVolta = false
        if (r.desfazer.isEmpty()) aviso("ok", r.mensagem) else aviso("desfazer", r.mensagem, "Desfazer") { trazerBiblioteca(r.desfazer) }
        if (sobrou) janela = Janela.Sobrou
    }
    fun limpar(palavra: String, depois: () -> Unit) = fazer("Limpando…", depois = { r ->
        depois()
        restaurada(mg.nucleo.Copias.Restaurada("Tudo limpo. ${plural(r.jogos, "jogo foi guardado", "jogos foram guardados")} numa cópia.", r.desfazer, 0))
    }) { it.seguranca.limpar(palavra) }

    fun exportarPlanilha(para: Uri) = fazer("Escrevendo a planilha…", reler = false, depois = { _: Unit -> aviso("ok", "Planilha gravada.") }) { a ->
        comProvisorio(a, "planilha.xlsx") { f -> f.outputStream().use { Planilha(a).exportar(it) }; entregar(f, para) }
    }
    class Previa(val arquivo: String, val lida: Planilha.Lida, val substituir: Boolean, val relatorio: Planilha.Relatorio)
    fun previaDaPlanilha(de: Uri, substituir: Boolean) = fazer("Lendo a planilha…", depois = { p -> janela = Janela.PreviaDaPlanilha(p) }) { a ->
        val lida = (leitor.openInputStream(de) ?: throw Aviso("Não consegui abrir o arquivo.")).use { Planilha(a).ler(it) }
        Previa(nomeDo(de), lida, substituir, Planilha(a).previa(lida, substituir))
    }
    fun importar(p: Previa) = fazer("Importando…", depois = { r -> aviso("ok", r.resumo); ir(Pagina.BIBLIOTECA) }) { Planilha(it).importar(p.lida, p.substituir) }

    /** Uma imagem pronta (a Retrospectiva) no lugar escolhido. */
    fun guardarImagem(imagem: Bitmap, para: Uri) = fazer("Salvando a imagem…", reler = false, depois = { _: Unit -> aviso("ok", "Imagem salva.") }) { a ->
        comProvisorio(a, "imagem.png") { f -> f.outputStream().use { if (!imagem.compress(Bitmap.CompressFormat.PNG, 100, it)) throw IOException("imagem") }; entregar(f, para) }
    }

    val parados get() = tudo?.let { Resumos.parados(it.jogos) }.orEmpty()

    companion object { val ABAS = listOf(Pagina.INICIO, Pagina.BIBLIOTECA, Pagina.DIARIO, Pagina.ESTATISTICAS, Pagina.AJUSTES) }
}
