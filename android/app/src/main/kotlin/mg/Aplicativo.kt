package mg

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.grid.rememberLazyGridState
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.delay

class Tela : ComponentActivity() {
    private val cb by viewModels<Cerebro>()
    override fun onCreate(estado: Bundle?) {
        super.onCreate(estado)
        enableEdgeToEdge(SystemBarStyle.dark(0), SystemBarStyle.dark(0))
        val fontes = Fontes(assets)
        val cara = Cara(fontes)
        setContent {
            CompositionLocalProvider(LocalCara provides cara, LocalCerebro provides cb) { Aplicativo(cb) }
        }
    }
    override fun onStop() { super.onStop(); cb.saindo() }
}

private class Aba(val pagina: Pagina, val nome: String, val icone: String)
private val MENU = listOf(Aba(Pagina.INICIO, "Início", "house"), Aba(Pagina.BIBLIOTECA, "Biblioteca", "library-big"), Aba(Pagina.DIARIO, "Diário", "notebook-text"), Aba(Pagina.ESTATISTICAS, "Estatísticas", "chart-column"), Aba(Pagina.AJUSTES, "Ajustes", "settings"))
private val DONOS = mapOf(Pagina.JOGO to Pagina.BIBLIOTECA, Pagina.ADICIONAR to Pagina.BIBLIOTECA, Pagina.FAVORITOS to Pagina.INICIO, Pagina.RETROSPECTIVA to Pagina.ESTATISTICAS)

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Aplicativo(cb: Cerebro) {
    val c = cara
    val lugar = cb.lugar
    val t = cb.tudo
    var buscando by remember { mutableStateOf(false) }
    val grade = rememberLazyGridState()
    LaunchedEffect(lugar.pagina) { if (lugar.pagina != Pagina.BIBLIOTECA) buscando = false }
    Box(Modifier.fillMaxSize().background(c.fundo)) {
        Column(Modifier.fillMaxSize().statusBarsPadding().windowInsetsPadding(WindowInsets.navigationBars.only(WindowInsetsSides.Horizontal))) {
            if (t == null) return@Column Box(Modifier.fillMaxSize(), Alignment.Center) {
                val problema = cb.naoAbriu
                if (problema != null) Paragrafo(problema, Modifier.padding(30.dp), 17, c.texto) else Nome()
            }
            BackHandler(cb.temVolta) { cb.voltar() }
            BackHandler(buscando) { buscando = false; cb.filtrar("q" to null) }
            Topo(cb, lugar, buscando) { buscando = it }
            Box(Modifier.weight(1f).fillMaxWidth().imePadding()) {
                when (lugar.pagina) {
                    Pagina.INICIO -> TelaInicio(cb, t)
                    Pagina.BIBLIOTECA -> TelaBiblioteca(cb, t, grade)
                    Pagina.DIARIO -> TelaDiario(cb, t)
                    Pagina.ESTATISTICAS -> TelaEstatisticas(cb, t)
                    Pagina.AJUSTES -> TelaAjustes(cb, t, lugar)
                    Pagina.JOGO -> key(lugar.jogo) { TelaJogo(cb, t, lugar) }
                    Pagina.ADICIONAR -> key(lugar) { TelaAdicionar(cb, t, lugar) }
                    Pagina.FAVORITOS -> TelaFavoritos(cb, t)
                    Pagina.RETROSPECTIVA -> TelaRetrospectiva(cb, t, lugar)
                }
                Avisos(cb, Modifier.align(Alignment.BottomCenter))
            }
            if (!WindowInsets.isImeVisible) Rodape(cb, lugar)
        }
        cb.ocupado?.let { texto -> Box(Modifier.fillMaxSize().background(Color(0xaa000000)).toque(texto) {}, Alignment.Center) { Rotulo(texto, Modifier.caixa(c, c.superficie, c.acento).padding(horizontal = 24.dp, vertical = 18.dp).semantics { liveRegion = LiveRegionMode.Polite }, 17, Peso.FORTE) } }
    }
    MostrarJanela(cb)
}

/** O nome do aplicativo. */
@Composable
private fun Nome(m: Modifier = Modifier) = Rotulo("Masterizando\nGames", m, 16, Peso.FORTE, linhas = 2, linha = 1f)

@Composable
private fun Topo(cb: Cerebro, lugar: Lugar, buscando: Boolean, buscar: (Boolean) -> Unit) = Column {
    val c = cara
    Row(Modifier.fillMaxWidth().height(58.dp).padding(horizontal = 10.dp), Arrangement.spacedBy(4.dp), Alignment.CenterVertically) {
        if (buscando) { Busca(cb) { buscar(false) }; return@Row }
        if (lugar.pagina !in Cerebro.ABAS) Botao(icone = "arrow-left", tipo = Tipo.FANTASMA, dica = "Voltar") { cb.voltar() }
        Nome(Modifier.padding(start = 6.dp).toque("Ir para o Início") { cb.ir(Pagina.INICIO) })
        Spacer(Modifier.weight(1f))
        Botao(icone = "search", tipo = Tipo.FANTASMA, dica = "Procurar jogo") { cb.ir(Pagina.BIBLIOTECA); buscar(true) }
        Botao(icone = "dices", tipo = Tipo.FANTASMA, dica = "O que jogar agora") { cb.janela = Janela.Sugerir }
        Botao(icone = "plus", tipo = Tipo.FANTASMA, dica = "Adicionar jogo") { cb.ir(Pagina.ADICIONAR, valor = if (lugar.pagina == Pagina.BIBLIOTECA) cb.filtros["status"].orEmpty() else "") }
    }
    val k = cb.contagem
    if (k != null) Row(Modifier.align(Alignment.CenterHorizontally).padding(bottom = 8.dp).caixa(c, Color.Transparent, if (k.contando) c.agora else c.linha2, raio = 10.dp).toque("Abrir o jogo do cronômetro") { cb.abrirJogo(k.jogo) }.padding(start = 12.dp, end = 4.dp), Arrangement.spacedBy(6.dp), Alignment.CenterVertically) {
        Icone("timer", if (k.contando) c.agora else c.fraco, 16.dp)
        Rotulo(horaExata(cb.segundos), n = 16, peso = Peso.FORTE, cor = if (k.contando) c.texto else c.texto2)
        Botao(icone = if (k.contando) "pause" else "play", tipo = Tipo.FANTASMA, dica = if (k.contando) "Pausar o cronômetro" else "Continuar o cronômetro", compacto = true) { if (k.contando) cb.pausar() else cb.iniciar(k.jogo) }
        Botao(icone = "check", tipo = Tipo.FANTASMA, dica = "Concluir a jogatina", compacto = true) { cb.concluirCronometro() }
    }
    Risco()
}

@Composable
private fun RowScope.Busca(cb: Cerebro, fechar: () -> Unit) {
    val foco = remember { FocusRequester() }
    var texto by remember { mutableStateOf(cb.filtros["q"].orEmpty()) }
    val q = cb.filtros["q"].orEmpty()
    // Só acompanha o filtro quando ele muda por fora (tirar a etiqueta "Busca"). O que saiu daqui pode voltar atrasado: se valesse, apagaria as
    // letras de quem escreve rápido.
    var mandado by remember { mutableStateOf(q) }
    LaunchedEffect(q) { if (q != mandado) { mandado = q; texto = q } }
    LaunchedEffect(texto) { delay(160); if (texto.trim() != mandado) { mandado = texto.trim(); cb.filtrar("q" to mandado) } }
    LaunchedEffect(Unit) { foco.requestFocus() }
    Botao(icone = "arrow-left", tipo = Tipo.FANTASMA, dica = "Voltar") { cb.filtrar("q" to null); fechar() }
    Campo(texto, { texto = it }, Modifier.weight(1f).focusRequester(foco), "Procurar jogo", icone = "search", limite = 100, acao = ImeAction.Search) {
        if (texto.isNotEmpty()) Icone("x", cara.fraco, 17.dp, Modifier.toque("Limpar a busca") { texto = ""; cb.filtrar("q" to null) })
    }
}

@Composable
private fun Rodape(cb: Cerebro, lugar: Lugar) = Column(Modifier.background(cara.fundo).navigationBarsPadding()) {
    val c = cara
    val aqui = DONOS[lugar.pagina] ?: lugar.pagina
    Risco()
    Row(Modifier.fillMaxWidth().height(60.dp)) {
        for (a in MENU) Column(Modifier.weight(1f).fillMaxHeight().toque(papel = androidx.compose.ui.semantics.Role.Tab) { cb.ir(a.pagina) }.semantics { selected = a.pagina == aqui }, Arrangement.spacedBy(3.dp), Alignment.CenterHorizontally) {
            Spacer(Modifier.width(38.dp).height(2.dp).background(if (a.pagina == aqui) c.acento else Color.Transparent))
            Spacer(Modifier.height(5.dp))
            Icone(a.icone, if (a.pagina == aqui) c.acento else c.fraco, 21.dp)
            Rotulo(a.nome, n = 11, cor = if (a.pagina == aqui) c.texto else c.fraco)
        }
    }
}

@Composable
private fun Avisos(cb: Cerebro, m: Modifier) = Column(m.padding(12.dp).fillMaxWidth(), Arrangement.spacedBy(8.dp)) {
    val c = cara
    for (r in cb.recados) key(r) {
        val cor = when (r.tipo) { "erro" -> c.perigo; else -> c.texto }
        Row(Modifier.fillMaxWidth().caixa(c, c.superficie, if (r.tipo == "info" || r.tipo == "desfazer") c.linha2 else cor).padding(start = 13.dp, top = 6.dp, bottom = 6.dp, end = 4.dp).semantics { liveRegion = LiveRegionMode.Polite }, Arrangement.spacedBy(9.dp), Alignment.CenterVertically) {
            Icone(when (r.tipo) { "erro" -> "triangle-alert"; "ok" -> "circle-check"; "desfazer" -> "undo-2"; else -> "info" }, cor)
            Paragrafo(r.texto, Modifier.weight(1f).padding(vertical = 6.dp), cor = c.texto)
            if (r.botao.isNotEmpty()) Botao(r.botao, compacto = true) { cb.recados.remove(r); r.acao?.invoke() }
            Botao(icone = "x", tipo = Tipo.FANTASMA, dica = "Fechar o aviso", compacto = true) { cb.recados.remove(r) }
        }
    }
}
