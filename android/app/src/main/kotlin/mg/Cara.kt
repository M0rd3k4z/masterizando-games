package mg

import android.content.res.AssetManager
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawWithCache
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.RoundRect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.compositeOver
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.ExperimentalTextApi
import androidx.compose.ui.text.PlatformTextStyle
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.LineHeightStyle
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp

private fun c(hex: Long) = Color(0xFF000000 or hex)
fun corDe(texto: String?): Color = texto?.takeIf { it.length == 7 }?.let { c(it.substring(1).toLong(16)) } ?: Color.Unspecified

@OptIn(ExperimentalTextApi::class)
class Fontes(a: AssetManager) {
    /** Uma letra só, com a grossura escolhida na hora. */
    val sans = FontFamily(Peso.entries.map { Font("AdwaitaSans-Regular.ttf", a, it.w, variationSettings = FontVariation.Settings(FontVariation.weight(it.w.weight))) })
}

enum class Peso(val w: FontWeight) { FINO(FontWeight.Light), NORMAL(FontWeight.Normal), MEIO(FontWeight.Medium), FORTE(FontWeight.SemiBold) }

/** O visual do aplicativo, um só: fundo preto, texto creme, e o coral só para o que está acontecendo agora. Os mesmos valores do Tema.qml. */
@Immutable
class Cara(private val fontes: Fontes) {
    val fundo = c(0x000000)
    val superficie = c(0x070706)
    val superficie2 = c(0x121110)
    val superficie3 = c(0x2b2926)
    val linha = c(0x2b2926)
    val linha2 = c(0x5a5650)
    val texto = c(0xf4efe4)
    val texto2 = c(0xe2dccf)
    val fraco = c(0xb8b2a6)
    val apagado = c(0x6e6960)
    val acento = c(0xf4efe4)
    val sobreAcento = c(0x000000)
    val acentoSuave = acento.copy(alpha = .12f)
    val agora = c(0xff7a66)
    val sobreAgora = c(0x1c0805)
    val contexto = c(0x7d776c)          // num gráfico, o que só acompanha o que está em destaque
    val perigo = c(0xe5677a)
    val alerta = c(0xe3bd76)

    fun situacao(s: String?) = when (s) { "played" -> texto; "playing" -> agora; "dropped" -> linha2; "backlog" -> c(0xa8a296); "wishlist" -> contexto; "endless" -> c(0xcfc8b8); else -> fraco }
    fun atividade(nivel: Int) = if (nivel <= 0) superficie2 else acento.copy(alpha = floatArrayOf(0f, .28f, .5f, .75f, 1f)[nivel.coerceAtMost(4)]).compositeOver(superficie)

    private val estilos = HashMap<Any, TextStyle>()
    /** Título grande é fino; pequeno, um pouco mais forte que o texto. */
    fun letra(n: Int, peso: Peso = Peso.NORMAL, cor: Color = texto, titulo: Boolean = false, linha: Float = 1.2f): TextStyle = estilos.getOrPut(listOf(n, peso, cor, titulo, linha)) {
        TextStyle(color = cor, fontSize = n.sp, lineHeight = linha.em, fontFamily = fontes.sans, fontWeight = (if (titulo) (if (n >= 24) Peso.FINO else Peso.MEIO) else peso).w, letterSpacing = if (n >= 24) (-.01).em else 0.em,
            platformStyle = PlatformTextStyle(includeFontPadding = false), fontFeatureSettings = "tnum", lineHeightStyle = LineHeightStyle(LineHeightStyle.Alignment.Center, LineHeightStyle.Trim.None))
    }

    fun raio(pedido: Dp, menor: Dp): Dp = minOf(pedido, 10.dp, menor / 2)
    fun contorno(raio: Float, x: Float, y: Float, w: Float, h: Float) = Path().apply { addRoundRect(RoundRect(x, y, x + w, y + h, CornerRadius(raio))) }
    fun forma(raio: Dp): Shape = androidx.compose.foundation.shape.RoundedCornerShape(minOf(raio, 10.dp))
}

val LocalCara = staticCompositionLocalOf<Cara> { error("sem cara") }

/** Fundo e borda fina. É uma pintura só, sem camadas: não pesa na rolagem. */
fun Modifier.caixa(cara: Cara, cor: Color, borda: Color = Color.Transparent, espessura: Dp = 1.dp, raio: Dp = 10.dp): Modifier = drawWithCache {
    val r = CornerRadius(cara.raio(raio, minOf(size.width, size.height).toDp()).toPx())
    val e = espessura.toPx()
    onDrawBehind {
        if (cor.alpha > 0f) drawRoundRect(cor, cornerRadius = r)
        if (borda.alpha > 0f && e > 0f) drawRoundRect(borda, Offset(e / 2, e / 2), Size(size.width - e, size.height - e), r, Stroke(e))
    }
}
