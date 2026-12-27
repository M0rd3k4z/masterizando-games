package mg

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.composed
import androidx.compose.ui.draw.drawWithCache
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.dp
import java.time.LocalDate
import kotlin.math.cos
import kotlin.math.sin
import mg.nucleo.*

fun Modifier.rolar(): Modifier = composed { verticalScroll(rememberScrollState()) }

// ---------- A história: uma frase com a conclusão e o que a mostra ----------
private val NUMERO_COM_UNIDADE = Regex("\\d+(?:[.,/]\\d+)*(?:[ \u00a0](?:jogos?|horas?|minutos?|anos?|meses|mês))?")

/** A frase grande de uma tela. Os números ficam acesos; o resto, um tom abaixo. */
@Composable
fun Abertura(frase: String, n: Int = 34) {
    val c = cara
    val texto = remember(frase) { NUMERO_COM_UNIDADE.replace(frase) { it.value.replace(' ', '\u00a0') } }      // o número não se separa do que ele conta
    val t = remember(texto) { buildAnnotatedString { append(texto); for (x in NUMERO_COM_UNIDADE.findAll(texto)) addStyle(SpanStyle(color = c.texto), x.range.first, x.range.last + 1) } }
    BasicText(t, style = c.letra(n, cor = c.fraco, titulo = true, linha = 1.15f))
}

/** Um trecho: o risco, a conclusão, a explicação e, embaixo, o desenho. */
@Composable
fun TrechoDaTela(titulo: String, texto: String = "", conteudo: @Composable ColumnScope.() -> Unit = {}) = Column(Modifier.fillMaxWidth(), Arrangement.spacedBy(16.dp)) {
    Risco()
    Column(Modifier.padding(top = 10.dp), Arrangement.spacedBy(6.dp)) {
        Rotulo(titulo, n = 22, linhas = 6, linha = 1.2f)
        if (texto.isNotEmpty()) Paragrafo(texto, cor = cara.fraco)
    }
    conteudo()
}

/** Barra de um valor, com o número logo depois da ponta. */
@Composable
fun BarraFina(parte: Float, valor: String, destaque: Boolean, m: Modifier = Modifier) {
    val c = cara
    Row(m.fillMaxWidth(), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
        if (parte > 0f) Canvas(Modifier.weight(parte.coerceIn(.01f, 1f)).height(10.dp)) { drawRoundRect(if (destaque) c.texto else c.contexto, cornerRadius = CornerRadius(3.dp.toPx())) }
        Rotulo(valor, Modifier.widthIn(min = 72.dp), 14, if (destaque) Peso.MEIO else Peso.NORMAL, if (destaque) c.texto else c.fraco)
        if (parte < 1f) Spacer(Modifier.weight((1f - parte).coerceIn(.01f, 1f)))
    }
}

@Composable
fun BarrasDosFatos(l: List<Fato>) = Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
    for (f in l) Column(verticalArrangement = Arrangement.spacedBy(4.dp)) { Rotulo(f.nome, n = 14, cor = if (f.destaque) cara.texto else cara.texto2); BarraFina(f.parte, f.valor, f.destaque) }
}

/** Colunas com o número em cima e o nome embaixo. */
@Composable
fun Colunas(l: List<Fato>, algumDestaque: Boolean = l.any { it.destaque }) {
    val c = cara
    Row(Modifier.fillMaxWidth().height(170.dp), Arrangement.spacedBy(4.dp), Alignment.Bottom) {
        for (f in l) Column(Modifier.weight(1f).fillMaxHeight().semantics(true) { contentDescription = "${f.nome}: ${f.valor}" }, Arrangement.spacedBy(5.dp, Alignment.Bottom), Alignment.CenterHorizontally) {
            val aceso = f.destaque || !algumDestaque
            if (f.parte > 0) Rotulo(f.valor, n = 13, cor = if (aceso) c.texto else c.fraco)
            Canvas(Modifier.widthIn(max = 22.dp).fillMaxWidth(.7f).height(if (f.parte > 0) (4 + 112 * f.parte).dp else 2.dp)) { drawRoundRect(if (f.parte <= 0) c.superficie3 else if (aceso) c.texto else c.contexto, cornerRadius = CornerRadius(3.dp.toPx())) }
            Rotulo(f.nome, n = 12, cor = if (f.parte > 0) c.texto2 else c.apagado)
        }
    }
}

fun colunasDasNotas(jogos: List<Jogo>, comuns: List<Int>): List<Fato> {
    val n = Resumos.contar(jogos.mapNotNull { it.nota })
    val maior = maxOf(1, n.values.maxOrNull() ?: 1)
    return (1..11).map { Fato("$it", "${n[it] ?: 0}", (n[it] ?: 0) / maior.toFloat(), it in comuns) }
}

// ---------- A onda ----------
/** As horas de jogo, semana a semana, medidas do zero. Tocar (ou arrastar o dedo) mostra a semana e os jogos dela; a bolinha coral é a semana de hoje. */
@Composable
fun Onda(r: Ritmo.Ano) {
    if (r.titulo.isEmpty()) return
    val c = cara
    var apontada by remember(r) { mutableIntStateOf(-1) }
    val ultima = r.semanas.size - 1
    val s = r.semanas.getOrNull(apontada)
    Column(Modifier.fillMaxWidth(), Arrangement.spacedBy(6.dp)) {
        Column(Modifier.heightIn(min = 92.dp), Arrangement.spacedBy(6.dp)) {
            Rotulo(if (s == null) r.titulo else (if (apontada == ultima) "Esta semana: " else "Semana de ${s.faixa}: ") + (if (s.decimos >= 10) (if (r.estimado) "cerca de " else "") + "${arredondar(s.decimos / 10.0)}h." else if (s.decimos > 0) "menos de 1h." else "nada."), n = 21, linhas = 3, linha = 1.2f)
            Paragrafo(if (s == null) r.texto else if (s.quem.isNotEmpty()) "Com ${s.quem}." else "", cor = c.fraco)
        }
        val decimos = remember(r) { r.semanas.map { it.decimos } }
        Box(Modifier.fillMaxWidth().height(150.dp).semantics { contentDescription = r.titulo + " " + r.texto }.pointerInput(r) {
            fun semana(x: Float) = Math.round((x - 6.dp.toPx()) / (size.width - 12.dp.toPx()) * (r.todas - 1)).coerceIn(0, ultima)
            awaitEachGesture {
                val d = awaitFirstDown(requireUnconsumed = false)
                apontada = semana(d.position.x)
                while (true) { val e = awaitPointerEvent(); val p = e.changes.firstOrNull { it.id == d.id } ?: break; if (!p.pressed) break; apontada = semana(p.position.x) }
            }
        }.drawWithCache {
            val borda = 6.dp.toPx()
            val cheia = size.width - 2 * borda
            val alto = size.height - 8.dp.toPx()
            fun x(n: Double) = borda + (cheia * n / (r.todas - 1)).toFloat()
            fun y(altura: Double) = 7.dp.toPx() + ((alto - 7.dp.toPx()) * (1 - altura)).toFloat()
            val poucas = ultima < 4      // no começo do ano, uma haste por semana; a linha vem depois
            val pico = decimos.indices.maxOfOrNull { Ritmo.suave(decimos, it.toDouble()) }?.takeIf { it > 0 } ?: 1.0
            val passos = maxOf(2, ((x(ultima.toDouble()) - borda) / 3.dp.toPx()).toInt())
            val linhas = if (poucas) emptyList() else (0 until 13).map { k ->
                val t = k / 12.0
                Path().apply { for (i in 0..passos) { val lugar = ultima * i / passos.toDouble(); val a = (Ritmo.suave(decimos, lugar, .8 + .8 * t) / pico).coerceAtMost(1.0) * (1 - t); if (i == 0) moveTo(x(lugar), y(a)) else lineTo(x(lugar), y(a)) } }
            }
            onDrawBehind {
                drawLine(c.linha2, Offset(0f, y(0.0)), Offset(size.width, y(0.0)), 1.dp.toPx())
                linhas.forEachIndexed { k, p -> val forca = if (k == 0) 1f else .6f - .4f * k / 12; drawPath(p, Brush.horizontalGradient(listOf(c.texto.copy(alpha = .35f * forca), c.texto.copy(alpha = forca), c.texto.copy(alpha = forca)), 0f, size.width), style = Stroke((if (k == 0) 1.8.dp else 1.dp).toPx())) }
                if (poucas) for ((n, w) in r.semanas.withIndex()) drawLine(if (n == ultima) c.agora else c.texto, Offset(x(n.toDouble()), y(0.0)), Offset(x(n.toDouble()), y(w.altura)), 2.dp.toPx())
                fun bola(n: Int, cor: Color, raio: Float) { val o = Offset(x(n.toDouble()), y(r.semanas[n].altura)); drawCircle(c.fundo, raio + 2.dp.toPx(), o); drawCircle(cor, raio, o) }
                if (s != null) { drawLine(c.texto, Offset(x(apontada.toDouble()), y(0.0)), Offset(x(apontada.toDouble()), y(s.altura)), 1.dp.toPx()); if (apontada != ultima) bola(apontada, c.texto, 4.dp.toPx()) }
                if (r.hoje >= 0) bola(ultima, c.agora, 5.dp.toPx())
            }
        })
        Row(Modifier.fillMaxWidth().padding(horizontal = 6.dp)) { for ((n, m) in MESES_CURTOS.withIndex()) Rotulo(m, Modifier.weight(1f), 11, cor = if (r.hoje < 0 || LocalDate.of(r.ano, n + 1, 1).dayOfYear - 1 <= r.hoje) c.fraco else c.apagado) }
    }
}

/** O ano numa roda: um traço por dia, mais comprido quanto mais se jogou. Tocar num traço mostra o dia. */
@Composable
fun Roda(r: Ritmo.Ano) {
    val c = cara
    var dia by remember(r) { mutableIntStateOf(-1) }
    val pico = maxOf(1, r.dias.maxOrNull() ?: 1)
    val medidor = rememberTextMeasurer()
    val letra = c.letra(11, cor = c.fraco)
    Box(Modifier.fillMaxWidth().aspectRatio(1f), Alignment.Center) {
        Canvas(Modifier.fillMaxSize().pointerInput(r) { detectTapGestures { o ->
            val dx = o.x - size.width / 2; val dy = o.y - size.height / 2
            dia = if (kotlin.math.hypot(dx, dy) < size.width * .25f) -1 else (((Math.atan2(dy.toDouble(), dx.toDouble()) + Math.PI / 2 + Math.PI * 2) % (Math.PI * 2)) / (Math.PI * 2) * r.dias.size + .5).toInt() % r.dias.size
        } }) {
            val lado = size.width
            val dentro = lado * .27f
            r.dias.forEachIndexed { n, v ->
                val a = Math.PI * 2 * n / r.dias.size - Math.PI / 2
                val ate = dentro + lado * if (v > 0) .03f + .19f * Math.pow(v / pico.toDouble(), .55).toFloat() else .008f
                val hoje = n == r.hoje
                val (co, se) = cos(a).toFloat() to sin(a).toFloat()
                drawLine(if (hoje) c.agora else if (n == dia) Color.White else c.texto.copy(alpha = if (v > 0) .8f else .28f), Offset(center.x + dentro * co, center.y + dentro * se), Offset(center.x + (if (hoje) maxOf(ate, dentro + lado * .05f) else ate) * co, center.y + (if (hoje) maxOf(ate, dentro + lado * .05f) else ate) * se), lado * if (hoje || n == dia) .006f else .0019f, StrokeCap.Round)
            }
            MESES_CURTOS.forEachIndexed { n, m ->
                val a = Math.PI * 2 * (n + .5) / 12 - Math.PI / 2
                val t = medidor.measure(m, letra)
                drawText(t, topLeft = Offset(center.x + (cos(a) * lado * .222).toFloat() - t.size.width / 2, center.y + (sin(a) * lado * .222).toFloat() - t.size.height / 2))
            }
        }
        if (dia >= 0) Column(horizontalAlignment = Alignment.CenterHorizontally) {
            val d = LocalDate.ofYearDay(r.ano, dia + 1)
            Rotulo("${d.dayOfMonth} de ${MESES_CURTOS[d.monthValue - 1]}", n = 16)
            Rotulo(r.dias[dia].let { if (it >= 10) "cerca de ${arredondar(it / 10.0)}h" else if (it > 0) "menos de 1h" else "nada" }, n = 13, cor = c.fraco)
        }
    }
}

// ---------- Mapa de atividade ----------
@Composable
fun MapaDeAtividade(t: Tudo, cb: Cerebro) {
    val m = remember(t, cb.hoje) { Resumos.mapa(t, cb.hoje) }
    val c = cara
    var dia by remember { mutableStateOf<Resumos.Dia?>(null) }
    val passo = 17.dp
    val rolagem: ScrollState = rememberScrollState(Int.MAX_VALUE)
    Column(Modifier.horizontalScroll(rolagem), Arrangement.spacedBy(5.dp)) {
        Box(Modifier.width(passo * m.semanas.size).height(16.dp)) { for ((s, nome) in m.meses) if (s < m.semanas.size - 1) Rotulo(nome, Modifier.offset(x = passo * s), 11, cor = c.fraco) }
        Canvas(Modifier.size(passo * m.semanas.size, passo * 7).pointerInput(m) { detectTapGestures { o -> dia = m.semanas.getOrNull((o.x / passo.toPx()).toInt())?.getOrNull((o.y / passo.toPx()).toInt())?.takeIf { !it.futuro } } }) {
            val p = passo.toPx()
            m.semanas.forEachIndexed { s, dias -> dias.forEachIndexed { d, x -> if (!x.futuro) drawRoundRect(c.atividade(x.nivel), Offset(s * p, d * p), Size(p - 3.dp.toPx(), p - 3.dp.toPx()), CornerRadius(3.dp.toPx())) } }
        }
    }
    val d = dia
    Paragrafo(if (d != null) d.dia + ": " + (if (d.quantos == 0) "nada registrado" else plural(d.quantos, "jogo", "jogos")) + "."
        else if (m.diasAtivos > 0) "${plural(m.diasAtivos, "dia com registro", "dias com registro")} nos últimos seis meses." else "Cada jogo começado, zerado ou adicionado acende um quadradinho.", n = 13, cor = c.fraco)
}

// ---------- O ano do Diário ----------
val NOMES_DAS_MARCAS = linkedMapOf("finished" to "zerou", "started" to "começou", "dropped" to "abandonou", "session" to "jogou", "hundred" to "fez 100%", "replay" to "rejogou")

/** Cheia: zerou; vazada: começou; apagada: abandonou; losango: fez 100%; pequena: jogou ou rejogou. */
@Composable
fun Marca(tipo: String) {
    val c = cara
    Canvas(Modifier.size(7.dp)) {
        when (tipo) {
            "finished" -> drawCircle(c.texto)
            "started" -> drawCircle(c.fraco, size.minDimension / 2 - .75.dp.toPx(), style = Stroke(1.5.dp.toPx()))
            "dropped" -> drawCircle(c.linha2)
            "hundred" -> drawPath(Path().apply { moveTo(size.width / 2, 0f); lineTo(size.width, size.height / 2); lineTo(size.width / 2, size.height); lineTo(0f, size.height / 2); close() }, c.texto)
            else -> drawCircle(c.texto, 1.75.dp.toPx())
        }
    }
}

/** Doze colunas de marcas, uma por acontecimento. Tocar num mês leva a lista até ele. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun AnoDoDiario(h: DiarioDaHistoria, ir: (Int) -> Unit) = Column(Modifier.fillMaxWidth(), Arrangement.spacedBy(12.dp)) {
    val c = cara
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) { Rotulo(h.titulo, n = 21, linhas = 3, linha = 1.2f); if (h.texto.isNotEmpty()) Paragrafo(h.texto, cor = c.fraco) }
    val meses = h.meses.reversed()
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.Bottom) {
        for (m in meses) Column((if (m.lugar >= 0) Modifier.toque("Ir para ${m.completo}") { ir(m.lugar) } else Modifier).weight(1f).heightIn(min = 44.dp), Arrangement.spacedBy(6.dp, Alignment.Bottom), Alignment.CenterHorizontally) {
            for (fila in m.marcas.chunked(2).reversed()) Row(horizontalArrangement = Arrangement.spacedBy(3.dp)) { for (x in fila) Marca(x) }
            Rotulo(m.nome, n = 11, cor = if (m.lugar >= 0) c.texto2 else c.apagado)
        }
        repeat(12 - meses.size) { Spacer(Modifier.weight(1f)) }
    }
    val usadas = h.meses.flatMap { it.marcas }.toSet()
    FlowRow(horizontalArrangement = Arrangement.spacedBy(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        for ((k, nome) in NOMES_DAS_MARCAS) if (k in usadas) Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) { Marca(k); Rotulo(nome, n = 12, cor = c.fraco) }
    }
}

// ---------- A biblioteca numa barra ----------
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun BarraDaBiblioteca(partes: List<Fato>, abrir: (String) -> Unit) = Column(Modifier.fillMaxWidth(), Arrangement.spacedBy(16.dp)) {
    val c = cara
    Row(Modifier.fillMaxWidth().height(26.dp), Arrangement.spacedBy(2.dp)) { for (p in partes) Spacer(Modifier.weight(maxOf(.02f, p.parte)).fillMaxHeight().caixa(c, c.situacao(p.extra), raio = 4.dp).toque("${p.nome}: ${p.valor}") { abrir(p.extra) }) }
    FlowRow(horizontalArrangement = Arrangement.spacedBy(22.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        for (p in partes) Row(Modifier.toque("Ver na Biblioteca: ${p.nome}") { abrir(p.extra) }, Arrangement.spacedBy(8.dp)) {
            Box(Modifier.padding(top = 6.dp).size(9.dp).background(c.situacao(p.extra), androidx.compose.foundation.shape.CircleShape))
            Column { Rotulo(p.valor, n = 19); Rotulo(p.nome, n = 13, cor = c.fraco) }
        }
    }
}
