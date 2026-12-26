package mg

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.composed
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.dp
import androidx.compose.foundation.gestures.detectTapGestures
import kotlin.math.cos
import kotlin.math.sin
import mg.nucleo.*

fun Modifier.rolar(): Modifier = composed { verticalScroll(rememberScrollState()) }

/** Quantos jogos têm cada nota, de 1 a 11. */
@Composable
fun Histograma(jogos: List<Jogo>) {
    val n = remember(jogos) { Resumos.contar(jogos.mapNotNull { it.nota }) }
    if (n.isEmpty()) return Paragrafo("Nenhum jogo com nota ainda.", cor = cara.fraco)
    val maior = n.values.max()
    Row(Modifier.fillMaxWidth().height(150.dp), Arrangement.spacedBy(4.dp), Alignment.Bottom) {
        for (nota in 1..11) Column(Modifier.weight(1f).fillMaxHeight(), Arrangement.spacedBy(3.dp, Alignment.Bottom), Alignment.CenterHorizontally) {
            val q = n[nota] ?: 0
            if (q > 0) Rotulo("$q", n = 12, cor = cara.texto2)
            Spacer(Modifier.fillMaxWidth().height(if (q == 0) 2.dp else (6 + 96f * q / maior).dp).background(if (q == 0) cara.superficie3 else corDe(corDaNota(nota))))
            Rotulo("$nota", n = 12, cor = cara.fraco)
        }
    }
    Paragrafo(plural(n.values.sum(), "jogo com nota.", "jogos com nota."), n = 13, cor = cara.fraco)
}

fun eixosDoRadar(jogos: List<Jogo>): List<Pair<String, Int>> = Resumos.maisComuns(jogos.filter { it.situacao == "played" }.mapNotNull { it.genero }, 6)

@Composable
fun Radar(eixos: List<Pair<String, Int>>) {
    val c = cara
    val medidor = rememberTextMeasurer()
    val letra = c.letra(12, cor = c.texto2)
    Canvas(Modifier.fillMaxWidth().height(250.dp)) {
        val meio = Offset(size.width / 2, size.height / 2)
        val r = minOf(size.width / 2 - 70.dp.toPx(), size.height / 2 - 30.dp.toPx())
        fun ponto(i: Int, parte: Float): Offset { val a = Math.PI * 2 * i / eixos.size - Math.PI / 2; return Offset(meio.x + (cos(a) * r * parte).toFloat(), meio.y + (sin(a) * r * parte).toFloat()) }
        fun figura(parte: (Int) -> Float) = Path().apply { eixos.indices.forEach { i -> ponto(i, parte(i)).let { if (i == 0) moveTo(it.x, it.y) else lineTo(it.x, it.y) } }; close() }
        for (p in listOf(.33f, .66f, 1f)) drawPath(figura { p }, c.linha, style = Stroke(1.dp.toPx()))
        for (i in eixos.indices) drawLine(c.linha, meio, ponto(i, 1f), 1.dp.toPx())
        val dados = figura { (eixos[it].second.toFloat() / eixos[0].second).coerceAtLeast(.08f) }
        drawPath(dados, c.acento.copy(alpha = .25f)); drawPath(dados, c.acento, style = Stroke(2.dp.toPx()))
        eixos.forEachIndexed { i, (nome, n) ->
            val t = medidor.measure("$nome\n$n", letra.copy(textAlign = androidx.compose.ui.text.style.TextAlign.Center), maxLines = 3, constraints = androidx.compose.ui.unit.Constraints(maxWidth = 96.dp.roundToPx()))
            val p = ponto(i, 1f)
            val x = p.x + (p.x - meio.x) / r * (t.size.width / 2 + 6.dp.toPx()) - t.size.width / 2
            val y = p.y + (p.y - meio.y) / r * (t.size.height / 2 + 4.dp.toPx()) - t.size.height / 2
            drawText(t, topLeft = Offset(x.coerceIn(0f, maxOf(0f, size.width - t.size.width)), y.coerceIn(0f, maxOf(0f, size.height - t.size.height))))
        }
    }
}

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
            m.semanas.forEachIndexed { s, dias -> dias.forEachIndexed { d, x -> if (!x.futuro) drawRect(c.atividade(x.nivel), Offset(s * p, d * p), Size(p - 3.dp.toPx(), p - 3.dp.toPx())) } }
        }
    }
    val d = dia
    Paragrafo(if (d != null) d.dia + ": " + (if (d.quantos == 0) "nada registrado" else plural(d.quantos, "jogo", "jogos")) + "."
        else if (m.diasAtivos > 0) "${plural(m.diasAtivos, "dia com registro", "dias com registro")} nos últimos seis meses." else "Cada jogo começado, zerado ou adicionado acende um quadradinho.", n = 13, cor = c.fraco)
}
