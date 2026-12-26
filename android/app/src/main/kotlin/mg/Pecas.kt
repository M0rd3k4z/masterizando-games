package mg

import android.graphics.BitmapShader
import android.graphics.Matrix
import android.graphics.Shader
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsFocusedAsState
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.draw.drawWithCache
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ColorFilter
import androidx.compose.ui.graphics.ShaderBrush
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.compositeOver
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.vector.PathParser
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import kotlin.math.max
import mg.nucleo.*

val LocalCerebro = staticCompositionLocalOf<Cerebro> { error("sem cérebro") }
val cara: Cara @Composable @ReadOnlyComposable get() = LocalCara.current
val cerebro: Cerebro @Composable @ReadOnlyComposable get() = LocalCerebro.current

// ---------- Texto e ícone ----------
@Composable
fun Rotulo(texto: String, m: Modifier = Modifier, n: Int = 15, peso: Peso = Peso.NORMAL, cor: Color = cara.texto, titulo: Boolean = false, linhas: Int = 1, meio: Boolean = false, linha: Float? = null) {
    val e = if (linha != null) cara.letra(n, peso, cor, titulo, linha) else cara.letra(n, peso, cor, titulo)
    BasicText(texto, m, if (meio) e.copy(textAlign = TextAlign.Center) else e, overflow = TextOverflow.Ellipsis, maxLines = linhas)
}

@Composable
fun Paragrafo(texto: String, m: Modifier = Modifier, n: Int = 14, cor: Color = cara.texto2, peso: Peso = Peso.NORMAL) = Rotulo(texto, m, n, peso, cor, linhas = Int.MAX_VALUE, linha = if (cara.retro) .95f else 1.2f)

private val caminhos = HashMap<String, androidx.compose.ui.graphics.Path>()

@Composable
fun Icone(nome: String, cor: Color = cara.texto, tamanho: Dp = 18.dp, m: Modifier = Modifier, cheio: Boolean = false) {
    val desenho = remember(nome) { caminhos.getOrPut(nome) { PathParser().parsePathString(DESENHOS[nome] ?: DESENHOS.getValue("info")).toPath() } }
    Spacer(m.size(tamanho).drawBehind {
        scale(size.width / 24f, size.height / 24f, Offset.Zero) {
            if (cheio) drawPath(desenho, cor)
            drawPath(desenho, cor, style = Stroke(2f, cap = StrokeCap.Round, join = StrokeJoin.Round))
        }
    })
}

// ---------- Botões ----------
enum class Tipo { SECUNDARIO, PRIMARIO, DESTAQUE, FANTASMA, CONTORNO, PERIGO, ATIVO, SOBRE_AMARELO }

fun Modifier.toque(nome: String? = null, papel: Role = Role.Button, ligado: Boolean = true, fazer: () -> Unit) =
    this.clickable(enabled = ligado, onClickLabel = nome, role = papel, onClick = fazer)

@Composable
fun Botao(texto: String = "", icone: String = "", tipo: Tipo = Tipo.SECUNDARIO, m: Modifier = Modifier, dica: String = "", compacto: Boolean = false, ligado: Boolean = true, meio: Boolean = false, aoTocar: () -> Unit) {
    val c = cara
    val fonte = remember { MutableInteractionSource() }
    val apertado by fonte.collectIsPressedAsState()
    val (fundo, tinta, borda) = when (tipo) {
        Tipo.PRIMARIO -> Triple(c.principal, c.sobrePrincipal, Color.Transparent)
        Tipo.DESTAQUE -> Triple(c.acento, c.sobreAcento, Color.Transparent)
        Tipo.FANTASMA -> Triple(if (apertado) c.superficie3 else Color.Transparent, c.texto2, Color.Transparent)
        Tipo.CONTORNO -> Triple(if (apertado) c.acento.copy(alpha = .2f) else Color.Transparent, if (c.retro) c.acento else c.texto, c.acento)
        Tipo.PERIGO -> Triple(if (apertado) c.perigo.copy(alpha = .2f) else Color.Transparent, c.perigo, c.perigo.copy(alpha = .5f))
        Tipo.ATIVO -> Triple(c.superficie3, c.texto, c.linha2)
        Tipo.SOBRE_AMARELO -> Triple(c.fundo, c.texto, Color.Transparent)
        else -> Triple(if (apertado) c.superficie3 else c.superficie2, c.texto, c.linha)
    }
    val altura = if (compacto) 38.dp else 46.dp
    Row(m.heightIn(min = altura).then(if (texto.isEmpty()) Modifier.widthIn(min = altura) else Modifier).alpha(if (ligado) 1f else .45f).caixa(c, if (apertado && (tipo == Tipo.PRIMARIO || tipo == Tipo.DESTAQUE)) androidx.compose.ui.graphics.lerp(fundo, Color.White, .2f) else fundo, borda, raio = 10.dp)
        .clip(c.forma(10.dp)).clickable(fonte, null, ligado, null, Role.Button, aoTocar).then(if (dica.isNotEmpty() || texto.isEmpty()) Modifier.semantics { contentDescription = dica.ifEmpty { texto } } else Modifier)
        .padding(horizontal = if (texto.isEmpty()) 8.dp else if (compacto) 11.dp else 15.dp, vertical = 6.dp), Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally), Alignment.CenterVertically) {
        if (icone.isNotEmpty()) Icone(icone, tinta, if (compacto) 16.dp else 18.dp)
        if (texto.isNotEmpty()) Rotulo(texto, n = if (compacto) 14 else 15, peso = Peso.MEIO, cor = tinta, linhas = if (meio) 2 else 1, meio = meio)
    }
}

data class Escolha(val chave: String, val nome: String, val icone: String = "")

/** Opções lado a lado, uma escolhida. Dentro de uma Fileira, que já rola, use `rola = false`: uma rolagem dentro da outra fecha o aplicativo. */
@Composable
fun Segmentos(opcoes: List<Escolha>, atual: String, m: Modifier = Modifier, rola: Boolean = true, aoEscolher: (String) -> Unit) {
    val c = cara
    Row(m.then(if (rola) Modifier.horizontalScroll(rememberScrollState()) else Modifier).caixa(c, c.superficie, c.linha, raio = 10.dp).padding(3.dp), Arrangement.spacedBy(3.dp), Alignment.CenterVertically) {
        for (o in opcoes) {
            val sim = o.chave == atual
            Row(Modifier.heightIn(min = 38.dp).caixa(c, if (sim) c.superficie3 else Color.Transparent, if (sim) c.linha2 else Color.Transparent, raio = 8.dp).toque(papel = Role.RadioButton) { aoEscolher(o.chave) }.semantics { if (o.nome.isEmpty()) contentDescription = o.chave }
                .padding(horizontal = 11.dp), Arrangement.spacedBy(6.dp), Alignment.CenterVertically) {
                if (o.icone.isNotEmpty()) Icone(o.icone, if (sim) c.acento else c.fraco, 16.dp)
                if (o.nome.isNotEmpty()) Rotulo(o.nome, n = 14, peso = if (sim) Peso.FORTE else Peso.NORMAL, cor = if (sim) c.texto else c.texto2)
            }
        }
    }
}

/** Uma etiqueta que se toca para filtrar. */
@Composable
fun Ficha(texto: String, escolhida: Boolean, m: Modifier = Modifier, quantos: Int? = null, icone: String = "", cor: Color? = null, corDoIcone: Color? = null, aoTocar: () -> Unit) {
    val c = cara
    Row(m.height(40.dp).caixa(c, if (escolhida) (if (cor != null && quantos == null) cor.copy(alpha = .18f) else c.superficie3) else c.superficie, if (escolhida) (if (cor != null && quantos == null) cor else c.linha2) else c.linha, raio = 10.dp).toque(papel = Role.RadioButton, fazer = aoTocar)
        .padding(horizontal = 12.dp), Arrangement.spacedBy(7.dp), Alignment.CenterVertically) {
        if (cor != null) Box(Modifier.size(8.dp).background(cor))
        if (icone.isNotEmpty()) Icone(icone, corDoIcone ?: c.fraco, 15.dp)
        Rotulo(texto, n = 14, peso = if (escolhida) Peso.FORTE else Peso.NORMAL)
        if (quantos != null) Rotulo("$quantos", n = 13, cor = c.fraco)
    }
}

@Composable
fun Fileira(m: Modifier = Modifier, borda: Dp = 16.dp, conteudo: @Composable RowScope.() -> Unit) =
    Row(m.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = borda), Arrangement.spacedBy(8.dp), Alignment.CenterVertically, conteudo)

@Composable
fun Interruptor(texto: String, ligado: Boolean, m: Modifier = Modifier, dourado: Boolean = false, aoMudar: (Boolean) -> Unit) {
    val c = cara
    val cor = if (dourado) c.ouro else c.acento
    val x by animateDpAsState(if (ligado) 20.dp else 0.dp, label = "chave")
    Row(m.heightIn(min = 44.dp).toque(papel = Role.Switch) { aoMudar(!ligado) }, Arrangement.spacedBy(11.dp), Alignment.CenterVertically) {
        Box(Modifier.size(46.dp, 26.dp).caixa(c, if (ligado) cor else c.superficie3, if (ligado) cor else c.linha2, raio = 8.dp).padding(4.dp)) {
            Box(Modifier.offset { androidx.compose.ui.unit.IntOffset(x.roundToPx(), 0) }.size(18.dp).background(if (ligado) (if (dourado) c.sobreOuro else c.sobreAcento) else c.fraco))
        }
        Paragrafo(texto, Modifier.weight(1f, fill = false), 15, c.texto)
    }
}

// ---------- Campos ----------
/** `valor` é o que está guardado; o que a pessoa digita só sai em `aoMudar` (a cada letra) e `aoSair` (terminou). */
@Composable
fun Campo(valor: String, aoMudar: (String) -> Unit, m: Modifier = Modifier, dica: String = "", nome: String = dica, icone: String = "", limite: Int = 200, teclado: KeyboardType = KeyboardType.Text, linhas: Int = 1, errado: Boolean = false,
          ligado: Boolean = true, meio: Boolean = false, acao: ImeAction = if (linhas > 1) ImeAction.Default else ImeAction.Done, aoFocar: (Boolean) -> Unit = {}, aoConfirmar: (() -> Unit)? = null, noFim: (@Composable () -> Unit)? = null) {
    val c = cara
    val fonte = remember { MutableInteractionSource() }
    val focado by fonte.collectIsFocusedAsState()
    var estado by remember { mutableStateOf(TextFieldValue(valor, TextRange(valor.length))) }
    if (estado.text != valor) estado = TextFieldValue(valor, TextRange(valor.length))      // mudou por fora: o teclado recomeça junto
    val foco = androidx.compose.ui.platform.LocalFocusManager.current
    BasicTextField(estado, { v ->
        val certo = if (linhas == 1) v.copy(text = v.text.replace('\n', ' ')) else v
        if (certo.text.length <= limite) { estado = certo; if (certo.text != valor) aoMudar(certo.text) }
    }, m.semantics { contentDescription = nome }.onFocusChanged { aoFocar(it.isFocused) }.alpha(if (ligado) 1f else .5f), ligado, textStyle = cara.letra(15).let { if (meio) it.copy(textAlign = TextAlign.Center) else it }, singleLine = linhas == 1, minLines = if (linhas > 1) linhas else 1,
        cursorBrush = SolidColor(c.acento), interactionSource = fonte, keyboardOptions = KeyboardOptions(imeAction = acao, keyboardType = teclado, capitalization = if (teclado == KeyboardType.Text) androidx.compose.ui.text.input.KeyboardCapitalization.Sentences else androidx.compose.ui.text.input.KeyboardCapitalization.None),
        keyboardActions = KeyboardActions(onDone = { foco.clearFocus(); aoConfirmar?.invoke() }, onSearch = { foco.clearFocus(); aoConfirmar?.invoke() }), decorationBox = { dentro ->
            Row(Modifier.heightIn(min = 46.dp).caixa(c, c.superficie2, if (errado) c.perigo else if (focado) c.acento else c.linha, raio = 10.dp).padding(horizontal = if (meio) 4.dp else 13.dp, vertical = 9.dp), Arrangement.spacedBy(9.dp), if (linhas > 1) Alignment.Top else Alignment.CenterVertically) {
                if (icone.isNotEmpty()) Icone(icone, c.fraco, 17.dp)
                Box(Modifier.weight(1f), if (meio) Alignment.Center else if (linhas > 1) Alignment.TopStart else Alignment.CenterStart) {
                    if (estado.text.isEmpty()) Rotulo(dica, n = 15, cor = c.apagado, meio = meio, linhas = if (linhas > 1) 3 else 1)
                    dentro()
                }
                noFim?.invoke()
            }
        })
}

@Composable
fun ComNome(nome: String, m: Modifier = Modifier, conteudo: @Composable ColumnScope.() -> Unit) = Column(m, Arrangement.spacedBy(6.dp)) { Rotulo(nome, n = 13, peso = Peso.MEIO, cor = cara.fraco, linhas = 2); conteudo() }

/** Escreve ou escolhe da lista. As sugestões aparecem embaixo enquanto se escreve. */
@Composable
fun CampoLista(valor: String, opcoes: List<String>, aoMudar: (String) -> Unit, m: Modifier = Modifier, dica: String = "Escolha ou escreva", nome: String = dica, ligado: Boolean = true, aoConfirmar: (String) -> Unit = {}) {
    val c = cara
    var focado by remember { mutableStateOf(false) }
    var todas by remember { mutableStateOf(false) }
    val foco = androidx.compose.ui.platform.LocalFocusManager.current
    val certas = remember(valor, opcoes, todas) { val k = chave(valor); if (todas || k.isEmpty()) opcoes else opcoes.filter { k in chave(it) && it != valor }.sortedBy { !chave(it).startsWith(k) } }
    Column(m, Arrangement.spacedBy(4.dp)) {
        Campo(valor, { todas = false; aoMudar(it) }, Modifier.fillMaxWidth(), dica, nome, limite = 200, ligado = ligado, aoFocar = { f -> if (focado && !f) { aoConfirmar(valor); todas = false }; focado = f }) {
            Icone("chevron-down", c.fraco, 17.dp, Modifier.toque("Ver todas as opções", ligado = ligado) { todas = !todas })
        }
        if ((focado || todas) && certas.isNotEmpty()) Column(Modifier.fillMaxWidth().heightIn(max = 220.dp).caixa(c, c.superficie, c.linha2, raio = 10.dp).padding(4.dp).verticalScroll(rememberScrollState())) {
            for (o in certas.take(60)) Rotulo(o, Modifier.fillMaxWidth().toque { todas = false; aoMudar(o); aoConfirmar(o); focado = false; foco.clearFocus() }.padding(horizontal = 10.dp, vertical = 11.dp))
        }
    }
}

/** Uma lista que abre: mostra o escolhido e, ao tocar, as opções. */
@Composable
fun Lista(opcoes: List<Escolha>, atual: String?, m: Modifier = Modifier, dica: String = "", destaque: Boolean = false, aoEscolher: (String) -> Unit) {
    val c = cara
    var aberta by remember { mutableStateOf(false) }
    Row(m.heightIn(min = 44.dp).caixa(c, c.superficie2, if (destaque) c.acento else c.linha, raio = 10.dp).toque(dica) { aberta = true }.padding(horizontal = 12.dp), Arrangement.SpaceBetween, Alignment.CenterVertically) {
        Rotulo(opcoes.firstOrNull { it.chave == atual }?.nome ?: dica, Modifier.weight(1f, fill = false), 15)
        Icone("chevron-down", c.fraco, 16.dp, Modifier.padding(start = 8.dp).size(16.dp))
    }
    if (aberta) Folha(dica, { aberta = false }) {
        for (o in opcoes) Row(Modifier.fillMaxWidth().heightIn(min = 46.dp).toque(papel = Role.RadioButton) { aberta = false; aoEscolher(o.chave) }, Arrangement.spacedBy(10.dp), Alignment.CenterVertically) {
            Icone(if (o.chave == atual) "check" else "chevron-right", if (o.chave == atual) c.acento else c.linha2, 17.dp)
            Rotulo(o.nome, Modifier.weight(1f), 16, if (o.chave == atual) Peso.FORTE else Peso.NORMAL, linhas = 2)
        }
    }
}

// ---------- Molduras ----------
@Composable
fun Painel(titulo: String = "", icone: String = "", m: Modifier = Modifier, conteudo: @Composable ColumnScope.() -> Unit) {
    val c = cara
    Column(m.fillMaxWidth().caixa(c, c.superficie, c.linha, raio = 18.dp).padding(16.dp), Arrangement.spacedBy(12.dp)) {
        if (titulo.isNotEmpty()) Row(horizontalArrangement = Arrangement.spacedBy(9.dp), verticalAlignment = Alignment.CenterVertically) {
            if (icone.isNotEmpty()) Icone(icone, c.acento, 18.dp)
            Rotulo(titulo, n = 17, peso = Peso.FORTE, cor = c.titulo, linhas = 2)
        }
        conteudo()
    }
}

@Composable
fun Secao(titulo: String, detalhe: String = "", acao: String = "", icone: String = "", aoTocar: () -> Unit = {}) = Column(Modifier.fillMaxWidth()) {
    Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(10.dp), Alignment.CenterVertically) {
        Rotulo(titulo, Modifier.weight(1f), 20, titulo = true, cor = cara.titulo)
        if (acao.isNotEmpty()) Botao(acao, icone, Tipo.FANTASMA, compacto = true, aoTocar = aoTocar)
    }
    if (detalhe.isNotEmpty()) Paragrafo(detalhe, n = 13, cor = cara.fraco)
}

@Composable
fun Risco() = Spacer(Modifier.fillMaxWidth().height(1.dp).background(cara.linha))

@Composable
fun Barra(nome: String, parte: Float, valor: String, extra: String = "", cor: Color = cara.acento) = Column(Modifier.fillMaxWidth(), Arrangement.spacedBy(4.dp)) {
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        Rotulo(nome, Modifier.weight(1f), 14)
        if (extra.isNotEmpty()) Rotulo(extra, n = 13, cor = cara.fraco)
        Rotulo(valor, n = 14, peso = Peso.FORTE)
    }
    Progresso(parte, cor = cor)
}

@Composable
fun Progresso(parte: Float, m: Modifier = Modifier, altura: Dp = 7.dp, cor: Color = cara.acento, vazio: Color = cara.superficie3) =
    Spacer(m.fillMaxWidth().height(altura).drawBehind { drawRect(vazio); drawRect(cor, size = size.copy(width = size.width * parte.coerceIn(0f, 1f))) })

@Composable
fun Abas(lista: List<Escolha>, atual: String, aoEscolher: (String) -> Unit) {
    val c = cara
    Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), Arrangement.spacedBy(4.dp)) {
        for (a in lista) Column(Modifier.width(IntrinsicSize.Max).toque(papel = Role.Tab) { aoEscolher(a.chave) }) {
            Rotulo(a.nome, Modifier.padding(horizontal = 10.dp, vertical = 11.dp), 15, if (a.chave == atual) Peso.FORTE else Peso.NORMAL, if (a.chave == atual) c.texto else c.fraco)
            Spacer(Modifier.fillMaxWidth().height(3.dp).background(if (a.chave == atual) c.acento else Color.Transparent))
        }
    }
}

/** A coluna de uma tela inteira, com rolagem. */
@Composable
fun Rolagem(chave: Any? = Unit, espaco: Dp = 20.dp, estado: androidx.compose.foundation.ScrollState = key(chave) { rememberScrollState() }, conteudo: @Composable ColumnScope.() -> Unit) =
    Column(Modifier.fillMaxSize().verticalScroll(estado).padding(horizontal = 16.dp).padding(top = 18.dp, bottom = 34.dp), Arrangement.spacedBy(espaco), content = conteudo)

// ---------- Jogo ----------
@Composable
fun Etiqueta(texto: String, fundo: Color, m: Modifier = Modifier, tinta: Color = if ((fundo.luminance1() + .05) / .05 >= 1.05 / (fundo.luminance1() + .05)) Color.Black else Color.White, n: Int = 12) {
    if (texto.isNotEmpty()) Rotulo(texto, m.caixa(cara, fundo, raio = 6.dp).padding(horizontal = 8.dp, vertical = 2.dp), n, Peso.FORTE, tinta)
}
private fun Color.luminance1(): Double {
    fun l(v: Float): Double = if (v <= 0.04045f) v / 12.92 else Math.pow((v + 0.055) / 1.055, 2.4)
    return 0.2126 * l(red) + 0.7152 * l(green) + 0.0722 * l(blue)
}

@Composable
fun EtiquetaDoConsole(j: Jogo) { if (j.console != null) Etiqueta(j.console!!, corDe(corDoConsole(j.console))) }

@Composable
fun Nota(nota: Int?, comNome: Boolean = false) {
    if (nota == null) return
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
        Etiqueta("$nota", corDe(corDaNota(nota)), n = if (comNome) 16 else 13)
        if (comNome) Rotulo(nomeDaNota(nota), n = 14, cor = cara.texto2)
    }
}

/** A capa: a placa de vídeo estica, recorta no meio e corta o canto de uma vez, numa pintura só. */
@Composable
fun Capa(j: Jogo?, m: Modifier, largura: Dp, raio: Dp = 12.dp, comNome: Boolean = false, selo: Boolean = false, foco: Float = .5f, arquivo: String? = j?.capa, brilho: Float = 1f) {
    val c = cara
    val cb = cerebro
    val px = with(LocalDensity.current) { largura.roundToPx() }
    val imagem by produceState(cb.capaPronta(arquivo, px), arquivo, px) { value = if (arquivo == null) null else cb.capaPronta(arquivo, px) ?: cb.capa(arquivo, px) }
    val figura = imagem
    val base = if (j?.console != null) corDe(corDoConsole(j.console)) else c.superficie3
    Box(m.drawWithCache {
        val corte = c.corte(raio, minOf(size.width, size.height).toDp()).toPx()
        val forma = c.contorno(corte, 0f, 0f, size.width, size.height)
        val tinta: Brush = if (figura != null) {
            val e = max(size.width / figura.width, size.height / figura.height)
            ShaderBrush(BitmapShader(figura, Shader.TileMode.CLAMP, Shader.TileMode.CLAMP).apply { setLocalMatrix(Matrix().apply { setScale(e, e); postTranslate((size.width - figura.width * e) / 2, (size.height - figura.height * e) * foco) }) })
        } else Brush.verticalGradient(listOf(androidx.compose.ui.graphics.lerp(base, Color.Black, .2f), c.superficie))
        val moldura = Stroke((if (c.retro) 3.dp else 2.dp).toPx())
        onDrawBehind { drawPath(forma, tinta, alpha = brilho); drawPath(forma, if (c.retro) c.superficie3 else c.linha2.copy(alpha = .9f), style = moldura) }
    }, Alignment.Center) {
        if (comNome && figura == null && (arquivo == null || j?.capa == null)) Column(Modifier.padding(8.dp), Arrangement.spacedBy(4.dp), Alignment.CenterHorizontally) {
            Rotulo(j?.nome.orEmpty(), n = if (largura > 90.dp) 14 else 11, peso = Peso.FORTE, cor = Color.White, linhas = 4, meio = true)
            if (largura > 110.dp && j?.console != null) Rotulo(j.console!!, n = 12, cor = Color.White.copy(alpha = .8f), meio = true)
        }
        if (selo && j?.cem == true) Selo(Modifier.align(Alignment.TopEnd).padding(6.dp))
    }
}

@Composable
fun Selo(m: Modifier = Modifier) = Row(m.caixa(cara, cara.ouro, raio = 6.dp).padding(horizontal = 6.dp, vertical = 2.dp).semantics { contentDescription = "Fez 100%" }, Arrangement.spacedBy(3.dp), Alignment.CenterVertically) {
    Icone("trophy", cara.sobreOuro, 11.dp)
    Rotulo("100%", n = 11, peso = Peso.FORTE, cor = cara.sobreOuro)
}

/** Capa que se toca para abrir o jogo, com o que mais se quiser embaixo. */
@Composable
fun CapaDoJogo(j: Jogo, largura: Dp, legenda: String = "", nota: Boolean = false, nome: Boolean = true, canto: (@Composable BoxScope.() -> Unit)? = null) {
    val cb = cerebro
    Column(Modifier.width(largura).toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }, Arrangement.spacedBy(3.dp)) {
        Box {
            Capa(j, Modifier.fillMaxWidth().aspectRatio(2f / 3f), largura, 8.dp, comNome = true)
            if (nota && j.nota != null) Box(Modifier.align(Alignment.BottomStart).padding(5.dp)) { Nota(j.nota) }
            canto?.invoke(this)
        }
        if (nome) Rotulo(j.nome, Modifier.padding(top = 3.dp), 13, Peso.FORTE)
        if (legenda.isNotEmpty()) Rotulo(legenda, n = 12, cor = cara.fraco)
    }
}

/** A nota de 1 a 11, tocando na casa. Tocar na mesma tira. */
@Composable
fun Notas(nota: Int?, aoEscolher: (Int?) -> Unit) = Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
    val c = cara
    Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(3.dp)) {
        for (n in 1..11) {
            val cor = corDe(corDaNota(n))
            Box(Modifier.weight(1f).height(42.dp).caixa(c, if (nota == n) cor else cor.copy(alpha = if (nota == null) .45f else .22f).compositeOver(c.superficie), raio = 6.dp).toque("Nota $n, ${nomeDaNota(n)}", Role.RadioButton) { aoEscolher(if (nota == n) null else n) }
                .semantics { contentDescription = "Nota $n" }, Alignment.Center) {
                Rotulo("$n", n = 15, peso = Peso.FORTE, cor = if (nota == n) corDe(letraSobre(corDaNota(n))) else c.texto)
            }
        }
    }
    Rotulo(if (nota == null) "Sem nota" else "$nota · ${nomeDaNota(nota)}", n = 14, peso = if (nota == null) Peso.NORMAL else Peso.FORTE, cor = if (nota == null) c.fraco else c.texto)
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun Situacoes(atual: String?, aoEscolher: (String) -> Unit) = FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
    for ((k, nome) in SITUACOES) Ficha(nome, k == atual, cor = cara.situacao(k)) { aoEscolher(k) }
}

val VONTADES_COM_ICONE = listOf(Escolha("high", "Quero muito", "flame"), Escolha("", "Quero jogar"), Escolha("someday", "Talvez um dia", "snowflake"))

fun horaExata(s: Long) = "${s / 3600}:${(s % 3600 / 60).toString().padStart(2, '0')}:${(s % 60).toString().padStart(2, '0')}"

/** Iniciar, pausar e concluir. */
@Composable
fun BotoesDoCronometro(jogo: Long, destaque: Boolean = false, anotar: Boolean = false, compacto: Boolean = true) {
    val cb = cerebro
    val meu = cb.contagem?.jogo == jogo
    val contando = meu && cb.contagem?.contando == true
    Botao(if (contando) "Pausar" else if (meu) "Continuar" else "Iniciar", if (contando) "pause" else "play", if (meu) Tipo.SECUNDARIO else if (destaque) Tipo.DESTAQUE else Tipo.CONTORNO, compacto = compacto) { if (contando) cb.pausar() else cb.iniciar(jogo) }
    if (meu) Botao("Concluir", "check", if (destaque) Tipo.DESTAQUE else Tipo.CONTORNO, compacto = compacto) { cb.concluirCronometro() }
    if (!meu && anotar) Botao("Anotar tempo", "clock", compacto = compacto) { cb.janela = Janela.Anotar(jogo) }
}
