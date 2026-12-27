package mg

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyGridState
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.items
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import mg.nucleo.*

/** O filtro da Biblioteca, com o pedido por nome: os mesmos nomes do núcleo. */
fun Cerebro.filtrar(vararg f: Pair<String, String?>) { filtros = LinkedHashMap(filtros).apply { for ((k, v) in f) if (v.isNullOrEmpty()) remove(k) else put(k, v) } }

@Composable
fun rememberResultado(cb: Cerebro, t: Tudo): Filtros.Resultado = remember(t, cb.filtros, cb.anoDaBiblioteca) {
    Filtros.aplicar(Filtros.doAno(t.jogos, cb.anoDaBiblioteca.ifEmpty { t.hoje.year.toString() }, cb.filtros, t.hoje), cb.filtros, t.listas)
}

@Composable
fun TelaBiblioteca(cb: Cerebro, t: Tudo, grade: LazyGridState) {
    val c = cara
    val r = rememberResultado(cb, t)
    var painel by rememberSaveable { mutableStateOf(false) }
    var escolhendo by remember { mutableStateOf(false) }
    var escolhidos by remember { mutableStateOf(emptySet<Long>()) }
    val parar = { escolhendo = false; escolhidos = emptySet() }
    BackHandler(escolhendo) { parar() }
    val largura = LocalConfiguration.current.screenWidthDp
    val porLinha = maxOf(2, (largura - 18) / when (cb.gostos.capas) { "p" -> 80; "g" -> 150; else -> 106 })
    val cadaCapa = ((largura - 32 - 14 * (porLinha - 1)) / porLinha).dp
    val pedido = remember { mutableStateOf(cb.filtros) }
    LaunchedEffect(cb.filtros) { if (pedido.value != cb.filtros) { pedido.value = cb.filtros; grade.scrollToItem(0) } }
    val tocar: (Jogo) -> Unit = remember(escolhendo) { { j -> if (escolhendo) escolhidos = if (j.id in escolhidos) escolhidos - j.id else escolhidos + j.id else cb.abrirJogo(j.id) } }

    Column(Modifier.fillMaxSize()) {
        Row(Modifier.fillMaxWidth().padding(start = 16.dp, end = 16.dp, top = 14.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Rotulo("Biblioteca", n = 28, titulo = true)
                // sem filtro, a frase da aba; com filtro, "34 de 52 jogos"
                val frase = remember(t, cb.filtros, cb.anoDaBiblioteca) { if (r.filtrado) "" else Historia.biblioteca(Filtros.doAno(t.jogos, cb.anoDaBiblioteca.ifEmpty { t.hoje.year.toString() }, cb.filtros, t.hoje), r.filtros["status"].orEmpty(), Resumos.numerosDaFila(t.jogos, t.hoje), t.hoje) }
                Paragrafo(frase.ifEmpty { if (r.jogos.size == r.total) plural(r.total, "jogo", "jogos") else "${r.jogos.size} de ${plural(r.total, "jogo", "jogos")}" }, cor = c.fraco)
            }
            Botao(icone = "list-checks", tipo = if (escolhendo) Tipo.ATIVO else Tipo.FANTASMA, dica = "Escolher vários jogos", compacto = true) { if (escolhendo) parar() else escolhendo = true }
            val tabela = cb.gostos.vista == "table"
            Botao(icone = if (tabela) "layout-grid" else "table-2", tipo = Tipo.FANTASMA, dica = if (tabela) "Ver as capas" else "Ver em lista", compacto = true) { cb.mudarGosto("view", if (tabela) "grid" else "table") }
        }
        EscolhaDoAno(remember(t) { Filtros.anos(t.jogos, t.hoje) }, cb.anoDaBiblioteca.ifEmpty { t.hoje.year.toString() }, Modifier.padding(start = 16.dp, top = 10.dp), comTodos = true) { cb.anoDaBiblioteca = if (it == t.hoje.year.toString()) "" else it }
        Fileira(Modifier.padding(top = 6.dp), borda = 6.dp) {
            val aba = r.filtros["status"]
            Ficha("Todos", aba == null, quantos = r.todos) { cb.filtrar("status" to null, "sort" to null, "dir" to null, "est" to null, "interest" to null) }
            for ((k, nome) in SITUACOES) Ficha(nome, aba == k, quantos = r.porSituacao[k] ?: 0, cor = c.situacao(k)) {
                cb.filtrar("status" to k, "sort" to null, "dir" to null, *(Filtros.SO_NESTAS_ABAS.filter { k !in it.value }.map { it.key to null }.toTypedArray()))
            }
        }
        Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
            Botao("Filtros" + if (r.noPainel > 0) " (${r.noPainel})" else "", "sliders-horizontal", if (painel || r.noPainel > 0) Tipo.ATIVO else Tipo.SECUNDARIO, compacto = true) { painel = true }
            Spacer(Modifier.weight(1f))
            Lista(Filtros.ORDENS.filter { it.key != "priority" || r.filtros["status"] in SITUACOES_DA_FILA }.map { Escolha(it.key, it.value.nome) }, r.ordem, Modifier.widthIn(max = 190.dp), "Ordenar por") { cb.filtrar("sort" to it, "dir" to null) }
            Botao(icone = if (r.decrescente) "arrow-down-wide-narrow" else "arrow-up-narrow-wide", dica = if (r.decrescente) "Do maior para o menor. Tocar inverte" else "Do menor para o maior. Tocar inverte", compacto = true) { cb.filtrar("sort" to r.ordem, "dir" to if (r.decrescente) "asc" else "desc") }
        }
        if (r.etiquetas.isNotEmpty()) Fileira(Modifier.padding(bottom = 10.dp)) {
            for (e in r.etiquetas) Row(Modifier.height(36.dp).caixa(c, c.acentoSuave, c.acento.copy(alpha = .5f), raio = 10.dp).toque { cb.filtrar(*e.tirar.map { it to null }.toTypedArray()) }.semantics { contentDescription = "Tirar o filtro ${e.texto}" }.padding(horizontal = 11.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
                Rotulo(e.texto, n = 14, peso = Peso.MEIO); Icone("x", c.fraco, 13.dp)
            }
            if (r.etiquetas.size > 1) Botao("Limpar", tipo = Tipo.FANTASMA, compacto = true) { cb.filtros = cb.filtros.filterKeys { it == "status" || it == "sort" || it == "dir" } }
        }
        if (escolhendo) Column(Modifier.padding(horizontal = 16.dp).padding(bottom = 10.dp).fillMaxWidth().caixa(c, c.superficie, c.acento).padding(10.dp), Arrangement.spacedBy(6.dp)) {
            Rotulo(if (escolhidos.isEmpty()) "Toque nos jogos que quer mudar" else plural(escolhidos.size, "jogo escolhido", "jogos escolhidos"), peso = Peso.MEIO)
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                Botao("Mudar…", "pencil", Tipo.PRIMARIO, ligado = escolhidos.isNotEmpty(), compacto = true) { cb.janela = Janela.MudarVarios(escolhidos.toList(), parar) }
                if (escolhidos.size < r.jogos.size) Botao("Todos (${r.jogos.size})", tipo = Tipo.FANTASMA, compacto = true) { escolhidos = r.jogos.mapTo(HashSet()) { it.id } }
                if (escolhidos.isNotEmpty()) Botao("Nenhum", tipo = Tipo.FANTASMA, compacto = true) { escolhidos = emptySet() }
                Botao(icone = "x", tipo = Tipo.FANTASMA, dica = "Parar de escolher", compacto = true, aoTocar = parar)
            }
        }
        if (r.jogos.isEmpty()) Column(Modifier.fillMaxSize().padding(26.dp), Arrangement.spacedBy(12.dp), Alignment.CenterHorizontally) {
            Icone("library-big", c.fraco, 34.dp)
            Rotulo(if (r.total == 0) "A biblioteca está vazia" else if (r.filtrado) "Nenhum jogo com esses filtros" else "Nenhum jogo em ${SITUACOES[r.filtros["status"]]}", n = 18, peso = Peso.FORTE, linhas = 2, meio = true)
            if (r.filtrado) Botao("Tirar os filtros", "x") { cb.filtros = cb.filtros.filterKeys { it == "status" } }
            Botao("Adicionar jogo", "plus", Tipo.PRIMARIO) { cb.ir(Pagina.ADICIONAR, valor = r.filtros["status"].orEmpty()) }
        } else if (cb.gostos.vista == "table") LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(horizontal = 16.dp, vertical = 4.dp)) {
            items(r.jogos, { it.id }, { 0 }) { j -> LinhaDoJogo(cb, j, escolhendo, j.id in escolhidos, tocar) }
        } else LazyVerticalGrid(GridCells.Fixed(porLinha), Modifier.fillMaxSize(), grade, PaddingValues(start = 16.dp, end = 16.dp, top = 6.dp, bottom = 24.dp), horizontalArrangement = Arrangement.spacedBy(14.dp), verticalArrangement = Arrangement.spacedBy(20.dp)) {
            items(r.jogos, { it.id }, contentType = { 0 }) { j -> Cartao(cb, j, cadaCapa, r.filtros["status"] != null, escolhendo, j.id in escolhidos, tocar) }
        }
    }
    if (painel) PainelDeFiltros(cb, r) { painel = false }
}

@OptIn(ExperimentalFoundationApi::class)
private fun Modifier.doJogo(cb: Cerebro, j: Jogo, escolhendo: Boolean, marcado: Boolean, tocar: (Jogo) -> Unit) = combinedClickable(onClickLabel = if (escolhendo) "Escolher ${j.nome}" else "Abrir ${j.nome}", onLongClickLabel = "Ações rápidas", onLongClick = { if (!escolhendo) cb.janela = Janela.Acoes(j.id) }) { tocar(j) }
    .semantics { if (escolhendo) selected = marcado }

@Composable
private fun Cartao(cb: Cerebro, j: Jogo, largura: Dp, naAba: Boolean, escolhendo: Boolean, marcado: Boolean, tocar: (Jogo) -> Unit) {
    val c = cara
    val estreito = largura <= 130.dp
    Column(Modifier.doJogo(cb, j, escolhendo, marcado, tocar)) {
        Box {
            Capa(j, Modifier.fillMaxWidth().aspectRatio(2f / 3f), largura, comNome = true, selo = !estreito || j.cem)
            if (j.fila > 0) Rotulo("${j.fila}º", Modifier.align(Alignment.BottomStart).padding(6.dp).caixa(c, c.acento, raio = 6.dp).padding(horizontal = 8.dp, vertical = 2.dp), 13, Peso.FORTE, c.sobreAcento)
            if (escolhendo) Marca(marcado, Modifier.align(Alignment.TopStart).padding(6.dp))
            else if (!estreito) Botao(icone = "ellipsis", dica = "Ações rápidas de ${j.nome}", compacto = true, m = Modifier.align(Alignment.BottomEnd).padding(6.dp)) { cb.janela = Janela.Acoes(j.id) }
        }
        Rotulo(j.nome, Modifier.padding(top = 7.dp), 15, Peso.FORTE)
        Row(Modifier.fillMaxWidth().padding(top = 3.dp).height(22.dp), Arrangement.spacedBy(5.dp), Alignment.CenterVertically) {
            Box(Modifier.size(7.dp).background(c.situacao(j.situacao), androidx.compose.foundation.shape.CircleShape))
            val nota = j.nota
            Rotulo(if (naAba) (j.console ?: j.genero.orEmpty()) else j.nomeDaSituacao, if (estreito) Modifier.weight(1f) else Modifier, 13, cor = c.texto2)
            if (!estreito) Rotulo(if (naAba) (if (j.console != null) j.genero.orEmpty() else "") else j.console.orEmpty(), Modifier.weight(1f), 13, cor = c.fraco)
            if (j.naFila && j.vontade == "high") Icone("flame", c.alerta, 13.dp)
            if (j.naFila && j.vontade == "someday") Icone("snowflake", c.fraco, 13.dp)
            if (nota != null) Nota(nota) else if (!estreito && j.estimados != null) Rotulo(j.duracaoEstimada, n = 12, peso = Peso.MEIO, cor = c.texto2)
        }
    }
}

@Composable
private fun Marca(marcado: Boolean, m: Modifier = Modifier) = Box(m.size(28.dp).caixa(cara, if (marcado) cara.acento else cara.fundo.copy(alpha = .75f), if (marcado) cara.acento else cara.texto2, 2.dp, 7.dp), Alignment.Center) { if (marcado) Icone("check", cara.sobreAcento, 17.dp) }

@Composable
private fun LinhaDoJogo(cb: Cerebro, j: Jogo, escolhendo: Boolean, marcado: Boolean, tocar: (Jogo) -> Unit) {
    val c = cara
    Column(Modifier.doJogo(cb, j, escolhendo, marcado, tocar)) {
        Row(Modifier.fillMaxWidth().padding(vertical = 8.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
            if (escolhendo) Marca(marcado)
            Capa(j, Modifier.size(38.dp, 57.dp), 38.dp, 6.dp)
            Column(Modifier.weight(1f), Arrangement.spacedBy(2.dp)) {
                Rotulo(j.nome, n = 16, peso = Peso.FORTE)
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.size(7.dp).background(c.situacao(j.situacao), androidx.compose.foundation.shape.CircleShape))
                    Rotulo(listOfNotNull(j.nomeDaSituacao, j.console, j.genero).joinToString(", "), Modifier.weight(1f), 13, cor = c.fraco)
                }
                val mais = listOfNotNull(j.fila.takeIf { it > 0 }?.let { "${it}º dos próximos" }, j.tempo.ifEmpty { null }, if (j.naFila) j.duracaoEstimada.ifEmpty { null } else null, dataParaLer(j.terminou).ifEmpty { null }).joinToString(" · ")
                if (mais.isNotEmpty()) Rotulo(mais, n = 13, cor = c.texto2)
            }
            if (j.cem) Icone("trophy", c.texto, 15.dp)
            Nota(j.nota)
            if (!escolhendo) Botao(icone = "ellipsis", tipo = Tipo.FANTASMA, dica = "Ações rápidas de ${j.nome}", compacto = true) { cb.janela = Janela.Acoes(j.id) }
        }
        Risco()
    }
}

@Composable
private fun PainelDeFiltros(cb: Cerebro, r: Filtros.Resultado, fechar: () -> Unit) {
    val aba = r.filtros["status"]
    Folha("Filtros", fechar, if (r.jogos.size == 1) "1 jogo aparece." else "${r.jogos.size} jogos aparecem.", rodape = {
        Botao("Ver " + plural(r.jogos.size, "jogo", "jogos"), "check", Tipo.PRIMARIO, Modifier.fillMaxWidth(), aoTocar = fechar)
        if (r.noPainel > 0) Botao("Tirar os filtros", "x", Tipo.FANTASMA, Modifier.fillMaxWidth()) { cb.filtrar(*Filtros.DO_PAINEL.map { it to null }.toTypedArray()) }
    }) {
        for (nome in Filtros.DO_PAINEL) {
            val abas = Filtros.SO_NESTAS_ABAS[nome]
            if (abas != null && aba != null && aba !in abas) continue
            if (nome == "sub" && "genre" !in r.filtros) continue
            val o = r.opcoes[nome].orEmpty()
            if (o.isEmpty()) continue
            ComNome(Filtros.TITULOS.getValue(nome)) {
                Lista(listOf(Escolha("", "Qualquer um")) + o.map { Escolha(it.valor, "${it.nome} (${it.quantos})") }, r.filtros[nome].orEmpty(), Modifier.fillMaxWidth(), Filtros.TITULOS.getValue(nome), nome in r.filtros) { v -> if (nome == "genre") cb.filtrar("genre" to v, "sub" to null) else cb.filtrar(nome to v) }
            }
        }
    }
}
