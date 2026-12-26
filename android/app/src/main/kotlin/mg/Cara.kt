package mg

import android.content.res.AssetManager
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawWithCache
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Outline
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathOperation
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.compositeOver
import androidx.compose.ui.graphics.lerp
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.text.ExperimentalTextApi
import androidx.compose.ui.text.PlatformTextStyle
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.LineHeightStyle
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp

private fun c(hex: Long) = Color(0xFF000000 or hex)
fun corDe(texto: String?): Color = texto?.takeIf { it.length == 7 }?.let { c(it.substring(1).toLong(16)) } ?: Color.Unspecified

class Fontes(a: AssetManager) {
    val pixel = FontFamily(Font("Jersey10-Regular.ttf", a))
    val rajdhani = FontFamily(Font("Rajdhani-Medium.ttf", a, FontWeight.Medium), Font("Rajdhani-SemiBold.ttf", a, FontWeight.SemiBold), Font("Rajdhani-Bold.ttf", a, FontWeight.Bold))
    @OptIn(ExperimentalTextApi::class)
    val oxanium = FontFamily(Font("Oxanium-wght.ttf", a, FontWeight.ExtraBold, variationSettings = FontVariation.Settings(FontVariation.weight(800))))
}

enum class Peso(val w: FontWeight) { NORMAL(FontWeight.Medium), MEIO(FontWeight.SemiBold), FORTE(FontWeight.Bold) }

/** As cores, letras e formas de cada cara: Retrô (pixel art) ou Futurista. Os mesmos valores do Tema.qml. */
@Immutable
class Cara(val retro: Boolean, private val fontes: Fontes) {
    val fundo = if (retro) c(0x1a1024) else c(0x0b0a0d)
    val fundoEscuro = if (retro) c(0x120a1a) else c(0x060508)
    val superficie = if (retro) c(0x24172f) else c(0x160e13)
    val superficie2 = if (retro) c(0x30203f) else c(0x23131b)
    val superficie3 = if (retro) c(0x45305a) else c(0x3b1b26)
    val linha = if (retro) c(0x3d2a4f) else c(0x4d2230)
    val linha2 = if (retro) c(0x7a5790) else c(0xa0324a)
    val texto = if (retro) c(0xffeed6) else c(0xf6f2e4)
    val texto2 = if (retro) c(0xecd0c6) else c(0xdfd0cc)
    val fraco = if (retro) c(0xc9a6b8) else c(0xe08f9b)
    val apagado = if (retro) c(0x80658c) else c(0x7c4c57)
    val acento = if (retro) c(0x6ff0b5) else c(0xfcee0a)
    val sobreAcento = if (retro) c(0x12301f) else c(0x0b0a0d)
    val acentoSuave = acento.copy(alpha = .14f)
    val titulo = if (retro) c(0xffc857) else c(0xff4a66)
    val principal = if (retro) c(0xff7d5c) else c(0xfcee0a)
    val sobrePrincipal = if (retro) c(0x1a1024) else c(0x0b0a0d)
    val dado = if (retro) c(0xffc857) else c(0x3df2e4)
    val perigo = if (retro) c(0xff8a80) else c(0xff5c75)
    val bom = if (retro) c(0x6ff0b5) else c(0x3df2e4)
    val alerta = if (retro) c(0xffc857) else c(0xffb02e)
    val ouro = c(0xf2c14e)
    val sobreOuro = c(0x3a2604)
    val estrela = c(0xffc247)

    fun situacao(s: String?) = when (s) {
        "played" -> if (retro) c(0x6ff0b5) else c(0x3df2e4)
        "playing" -> if (retro) c(0xffc857) else c(0xfcee0a)
        "dropped" -> if (retro) c(0xff8a80) else c(0xff5c75)
        "backlog" -> if (retro) c(0xc3a8e0) else c(0xc9b2b8)
        "wishlist" -> if (retro) c(0xff9ad5) else c(0xff8cf0)
        else -> fraco
    }

    /** Garante que uma cor (de console, por exemplo) apareça sobre o fundo dos painéis. */
    fun destacar(cor: Color) = if (kotlin.math.abs(cor.luminance() - superficie.luminance()) >= .1f) cor else lerp(cor, Color.White, .34f)
    fun atividade(nivel: Int) = if (nivel <= 0) superficie2 else acento.copy(alpha = floatArrayOf(0f, .28f, .5f, .75f, 1f)[nivel.coerceAtMost(4)]).compositeOver(superficie)

    // As letras das duas caras são menores que o normal: os tamanhos são corrigidos aqui.
    private val estilos = HashMap<Any, TextStyle>()
    fun letra(n: Int, peso: Peso = Peso.NORMAL, cor: Color = texto, titulo: Boolean = false, linha: Float = if (retro) .86f else 1.12f): TextStyle = estilos.getOrPut(listOf(n, peso, cor, titulo, linha)) {
        val tamanho = if (retro) n * (if (n >= 20) 1.34f else 1.48f) else n * (if (n >= 20) 1f else 1.16f)
        TextStyle(color = cor, fontSize = tamanho.sp, lineHeight = linha.em, fontFamily = if (retro) fontes.pixel else if (titulo) fontes.oxanium else fontes.rajdhani,
            fontWeight = if (retro) FontWeight.Normal else if (titulo) FontWeight.ExtraBold else peso.w, platformStyle = PlatformTextStyle(includeFontPadding = false), fontFeatureSettings = "tnum",
            lineHeightStyle = LineHeightStyle(LineHeightStyle.Alignment.Center, LineHeightStyle.Trim.None))
    }

    /** O recorte dos cantos: degrau de pixel no retrô, canto de baixo à direita cortado no futurista. */
    fun corte(raio: Dp, menor: Dp): Dp = if (retro) (if (menor < 14.dp) 2.dp else if (raio >= 12.dp && menor > 60.dp) 4.dp else 3.dp) else minOf(menor * .42f, if (raio >= 12.dp) raio * 1.25f else raio)

    fun contorno(corte: Float, x: Float, y: Float, w: Float, h: Float) = Path().apply {
        val k = corte.coerceIn(0f, minOf(w, h) / 2)
        val r = x + w
        val b = y + h
        if (retro) {
            moveTo(x + k, y); lineTo(r - k, y); lineTo(r - k, y + k); lineTo(r, y + k); lineTo(r, b - k); lineTo(r - k, b - k); lineTo(r - k, b); lineTo(x + k, b); lineTo(x + k, b - k)
            lineTo(x, b - k); lineTo(x, y + k); lineTo(x + k, y + k)
        } else { moveTo(x, y); lineTo(r, y); lineTo(r, b - k); lineTo(r - k, b); lineTo(x, b) }
        close()
    }

    private val formas = HashMap<Dp, Shape>()
    fun forma(raio: Dp): Shape = formas.getOrPut(raio) {
        object : Shape {
            override fun createOutline(size: Size, layoutDirection: LayoutDirection, density: Density) = with(density) { Outline.Generic(contorno(corte(raio, minOf(size.width, size.height).toDp()).toPx(), 0f, 0f, size.width, size.height)) }
        }
    }
}

val LocalCara = staticCompositionLocalOf<Cara> { error("sem cara") }

/** Fundo e borda no formato da cara. É uma pintura só, sem camadas: não pesa na rolagem. */
fun Modifier.caixa(cara: Cara, cor: Color, borda: Color = Color.Transparent, espessura: Dp = 1.dp, raio: Dp = 12.dp): Modifier = drawWithCache {
    val menor = minOf(size.width, size.height)
    val k = cara.corte(raio, menor.toDp()).toPx().let { if (cara.retro) kotlin.math.round(it) else it }
    val fora = cara.contorno(k, 0f, 0f, size.width, size.height)
    if (borda.alpha == 0f || espessura == 0.dp) return@drawWithCache onDrawBehind { if (cor.alpha > 0f) drawPath(fora, cor) }
    val e = (if (cara.retro) (if (espessura > 1.dp || (raio >= 12.dp && menor.toDp() > 60.dp)) 3.dp else 2.dp) else espessura).toPx().let { if (cara.retro) kotlin.math.round(it) else it }
    val dentro = cara.contorno(if (cara.retro) k else maxOf(0f, k - e * .586f), e, e, maxOf(1f, size.width - 2 * e), maxOf(1f, size.height - 2 * e))
    val aro = Path.combine(PathOperation.Difference, fora, dentro)
    onDrawBehind { drawPath(aro, borda); if (cor.alpha > 0f) drawPath(dentro, cor) }
}
