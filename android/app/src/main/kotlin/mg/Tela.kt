package mg

import android.graphics.BitmapShader
import android.graphics.Matrix
import android.graphics.Shader
import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.systemBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyGridState
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.grid.rememberLazyGridState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CutCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawWithCache
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.ShaderBrush
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.ExperimentalTextApi
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import java.text.Normalizer
import kotlin.math.max
import kotlin.math.roundToInt
import kotlinx.coroutines.launch

private val Fundo = Color(0xFF0B0A0D)
private val Superficie = Color(0xFF160E13)
private val Superficie2 = Color(0xFF23131B)
private val Superficie3 = Color(0xFF3B1B26)
private val Linha = Color(0xFF4D2230)
private val Linha2 = Color(0xFFA0324A)
private val Texto = Color(0xFFF6F2E4)
private val Texto2 = Color(0xFFDFD0CC)
private val Fraco = Color(0xFFE08F9B)
private val Amarelo = Color(0xFFFCEE0A)
private val Alerta = Color(0xFFFFB02E)

private val Situacoes = listOf("played" to "Zerado", "playing" to "Jogando", "dropped" to "Abandonado", "backlog" to "Na fila", "wishlist" to "Lista de desejos")
private val NomeDaSituacao = Situacoes.toMap()
private val CorDaSituacao = mapOf("played" to Color(0xFF3DF2E4), "playing" to Amarelo, "dropped" to Color(0xFFFF5C75), "backlog" to Color(0xFFC9B2B8), "wishlist" to Color(0xFFFF8CF0))
private val CorDaNota = mapOf(
    11 to 0xFF00B0F0, 10 to 0xFF14804A, 9 to 0xFF4DB04F, 8 to 0xFF8CC63F, 7 to 0xFFC3D233, 6 to 0xFFEFD02B, 5 to 0xFFF5AE1F, 4 to 0xFFF08A24,
    3 to 0xFFE8622C, 2 to 0xFFCC3322, 1 to 0xFFA61B1B).mapValues { Color(it.value) }
private val NotaEmBranco = setOf(1, 2, 10)

private fun tempo(segundos: Long): String {
    if (segundos <= 0) return ""
    val minutos = (segundos / 60.0).roundToInt()
    val h = minutos / 60
    val m = minutos % 60
    return if (h > 0 && m > 0) "${h}h ${m.toString().padStart(2, '0')}min" else if (h > 0) "${h}h" else "${m}min"
}

private fun estimativa(segundos: Long) = if (segundos <= 0) "" else if (segundos >= 36000) "≈ ${(segundos / 3600.0).roundToInt()}h" else "≈ " + tempo(segundos)

private val Acentos = Regex("\\p{Mn}+")
private fun simples(t: String) = Normalizer.normalize(t, Normalizer.Form.NFD).replace(Acentos, "").lowercase()

class Tela : ComponentActivity() {
    @OptIn(ExperimentalTextApi::class)
    override fun onCreate(estado: Bundle?) {
        super.onCreate(estado)
        enableEdgeToEdge(SystemBarStyle.dark(0), SystemBarStyle.dark(0))
        val biblioteca = Biblioteca(applicationContext)
        val letras = Letras(
            FontFamily(Font("Rajdhani-Medium.ttf", assets, FontWeight.Medium), Font("Rajdhani-SemiBold.ttf", assets, FontWeight.SemiBold),
                Font("Rajdhani-Bold.ttf", assets, FontWeight.Bold)),
            FontFamily(Font("Oxanium-wght.ttf", assets, FontWeight.ExtraBold, variationSettings = FontVariation.Settings(FontVariation.weight(800)))))
        setContent { Aplicativo(biblioteca, letras) }
    }
}

class Letras(texto: FontFamily, titulo: FontFamily) {
    val titulo = TextStyle(color = Texto, fontFamily = titulo, fontWeight = FontWeight.ExtraBold, fontSize = 30.sp)
    val marca = this.titulo.copy(color = Amarelo, fontSize = 22.sp)
    val nome = TextStyle(color = Texto, fontFamily = texto, fontWeight = FontWeight.Bold, fontSize = 17.sp)
    val normal = TextStyle(color = Texto2, fontFamily = texto, fontWeight = FontWeight.Medium, fontSize = 17.sp)
    val pequena = normal.copy(fontSize = 15.sp)
    val fraca = pequena.copy(color = Fraco)
    val escura = nome.copy(color = Fundo)
}

private val Cortada = CutCornerShape(bottomEnd = 12.dp)

@Composable
private fun Aplicativo(biblioteca: Biblioteca, letras: Letras) {
    var jogos by remember { mutableStateOf<List<Jogo>?>(null) }
    var trazendo by remember { mutableStateOf(false) }
    var erro by remember { mutableStateOf("") }
    var aberto by remember { mutableStateOf<Jogo?>(null) }
    val escopo = rememberCoroutineScope()
    val escolher = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { endereco: Uri? ->
        if (endereco != null) escopo.launch {
            trazendo = true
            erro = ""
            try {
                jogos = biblioteca.trazer(endereco)
            } catch (e: Exception) {
                erro = if (e is ErroDaCopia) e.message.orEmpty() else "Não consegui ler esta cópia."
            }
            trazendo = false
        }
    }
    LaunchedEffect(Unit) {
        try {
            jogos = if (biblioteca.temJogos) biblioteca.abrir() else emptyList()
        } catch (e: Exception) {
            jogos = emptyList()
            erro = "Não consegui abrir os jogos. Escolha a cópia outra vez."
        }
    }
    val pedir = { escolher.launch(arrayOf("application/zip", "application/octet-stream", "application/x-zip-compressed")) }
    val grade = rememberLazyGridState()
    Box(Modifier.fillMaxSize().background(Fundo).systemBarsPadding()) {
        val lista = jogos
        if (lista == null) return@Box
        if (lista.isEmpty()) Boas(letras, trazendo, erro, pedir)
        else Lista(biblioteca, letras, lista, grade, { aberto = it }, pedir, if (trazendo) "Abrindo a cópia…" else erro)
        aberto?.let { jogo ->
            BackHandler { aberto = null }
            Detalhe(biblioteca, letras, jogo) { aberto = null }
        }
    }
}

@Composable
private fun Boas(letras: Letras, trazendo: Boolean, erro: String, pedir: () -> Unit) {
    Column(Modifier.fillMaxSize().padding(24.dp), verticalArrangement = Arrangement.spacedBy(16.dp, Alignment.CenterVertically)) {
        BasicText("MG", style = letras.marca)
        BasicText("Teste em Kotlin", style = letras.titulo)
        BasicText("Só a Biblioteca, para você sentir a rolagem. Escolha a sua cópia de segurança (.zip). Ela é só lida: nada muda na cópia nem no " +
            "Masterizando Games.", style = letras.normal)
        Botao(if (trazendo) "Abrindo a cópia…" else "Escolher a cópia (.zip)", letras.escura, Amarelo, pedir)
        if (erro.isNotEmpty()) BasicText(erro, style = letras.normal.copy(color = Alerta))
    }
}

@Composable
private fun Botao(texto: String, letra: TextStyle, cor: Color, aoTocar: () -> Unit) {
    Box(Modifier.background(cor, Cortada).border(1.dp, if (cor == Amarelo) Amarelo else Linha, Cortada).clickable(onClick = aoTocar)
        .padding(horizontal = 16.dp, vertical = 12.dp)) { BasicText(texto, style = letra, maxLines = 1) }
}

@Composable
private fun Lista(biblioteca: Biblioteca, letras: Letras, jogos: List<Jogo>, grade: LazyGridState,
                  abrir: (Jogo) -> Unit, pedir: () -> Unit, recado: String) {
    var busca by remember { mutableStateOf("") }
    var situacao by remember { mutableStateOf("") }
    val guardados = LocalContext.current.getSharedPreferences("ajustes", 0)
    var porLinha by remember { mutableIntStateOf(guardados.getInt("porLinha", 2)) }
    val larguraDaCapa = with(LocalDensity.current) { ((LocalConfiguration.current.screenWidthDp - 32 - 14 * (porLinha - 1)) / porLinha).dp.roundToPx() }
    val quantos = remember(jogos) { jogos.groupingBy { it.situacao }.eachCount() }
    val visiveis = remember(jogos, busca, situacao) {
        val palavras = simples(busca).split(" ").filter { it.isNotEmpty() }
        jogos.filter { j -> (situacao.isEmpty() || j.situacao == situacao) && palavras.all { it in simples(j.nome) } }
    }
    LaunchedEffect(busca, situacao) { if (grade.firstVisibleItemIndex > 0) grade.scrollToItem(0) }
    Column(Modifier.fillMaxSize().imePadding()) {
        Column(Modifier.padding(horizontal = 16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Row(Modifier.padding(top = 10.dp).fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    BasicText("Biblioteca", style = letras.titulo)
                    BasicText(recado.ifEmpty { if (visiveis.size == jogos.size) "${jogos.size} jogos" else "${visiveis.size} de ${jogos.size} jogos" }, style = letras.fraca)
                }
                Botao("Trocar cópia", letras.pequena, Superficie2, pedir)
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                BasicTextField(busca, { busca = it }, Modifier.weight(1f).semantics { contentDescription = "Procurar jogo" }, singleLine = true,
                    textStyle = letras.normal.copy(color = Texto), cursorBrush = SolidColor(Amarelo),
                    decorationBox = { campo ->
                        Box(Modifier.background(Superficie, Cortada).border(1.dp, Linha, Cortada).padding(horizontal = 14.dp, vertical = 12.dp)) {
                            if (busca.isEmpty()) BasicText("Procurar jogo", style = letras.normal.copy(color = Fraco))
                            campo()
                        }
                    })
                for (n in 2..4) Ficha("$n", n == porLinha, letras, null) { porLinha = n; guardados.edit().putInt("porLinha", n).apply() }
            }
        }
        Row(Modifier.horizontalScroll(rememberScrollState()).padding(horizontal = 16.dp, vertical = 10.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Ficha("Todos ${jogos.size}", situacao.isEmpty(), letras, null) { situacao = "" }
            for ((chave, nome) in Situacoes) Ficha("$nome ${quantos[chave] ?: 0}", situacao == chave, letras, CorDaSituacao[chave]) { situacao = chave }
        }
        LazyVerticalGrid(GridCells.Fixed(porLinha), Modifier.fillMaxSize(), grade, PaddingValues(start = 16.dp, end = 16.dp, top = 6.dp, bottom = 24.dp),
            horizontalArrangement = Arrangement.spacedBy(14.dp), verticalArrangement = Arrangement.spacedBy(22.dp)) {
            items(visiveis, key = { it.id }, contentType = { 0 }) { jogo -> Cartao(biblioteca, letras, jogo, porLinha, larguraDaCapa, abrir) }
        }
    }
}

@Composable
private fun Ficha(texto: String, escolhida: Boolean, letras: Letras, cor: Color?, aoTocar: () -> Unit) {
    Row(Modifier.background(if (escolhida) Superficie3 else Superficie, Cortada).border(1.dp, if (escolhida) Linha2 else Linha, Cortada)
        .clickable(onClick = aoTocar).padding(horizontal = 14.dp, vertical = 10.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
        if (cor != null) Box(Modifier.size(8.dp).background(cor))
        BasicText(texto, style = if (escolhida) letras.nome else letras.normal, maxLines = 1)
    }
}

@Composable
private fun Cartao(biblioteca: Biblioteca, letras: Letras, jogo: Jogo, porLinha: Int, larguraDaCapa: Int, abrir: (Jogo) -> Unit) {
    Column(Modifier.clickable { abrir(jogo) }) {
        Box {
            Capa(biblioteca, letras, jogo, larguraDaCapa, Modifier.fillMaxWidth().aspectRatio(2f / 3f))
            if (jogo.lugarNaFila > 0) Box(Modifier.align(Alignment.BottomStart).padding(8.dp).background(Amarelo, CutCornerShape(bottomEnd = 6.dp))
                .padding(horizontal = 8.dp, vertical = 2.dp)) { BasicText("${jogo.lugarNaFila}º", style = letras.escura) }
        }
        BasicText(jogo.nome, Modifier.padding(top = 8.dp), letras.nome, overflow = TextOverflow.Ellipsis, maxLines = 1)
        Row(Modifier.fillMaxWidth().height(24.dp), Arrangement.spacedBy(6.dp), Alignment.CenterVertically) {
            Box(Modifier.size(8.dp).background(CorDaSituacao[jogo.situacao] ?: Fraco))
            BasicText(NomeDaSituacao[jogo.situacao].orEmpty(), style = letras.pequena, overflow = TextOverflow.Ellipsis, maxLines = 1)
            if (porLinha == 2) BasicText(jogo.console, Modifier.weight(1f), letras.fraca, overflow = TextOverflow.Ellipsis, maxLines = 1)
            else Spacer(Modifier.weight(1f))
            if (jogo.nota > 0) Nota(jogo.nota, letras)
            else if (porLinha == 2 && jogo.estimativa > 0) BasicText(estimativa(jogo.estimativa), style = letras.pequena, maxLines = 1)
        }
    }
}

@Composable
private fun Nota(nota: Int, letras: Letras) {
    Box(Modifier.background(CorDaNota[nota] ?: Superficie3, CutCornerShape(bottomEnd = 6.dp)).padding(horizontal = 7.dp)) {
        BasicText("$nota", style = letras.nome.copy(color = if (nota in NotaEmBranco) Color.White else Color.Black), maxLines = 1)
    }
}

/** Uma pintura só por capa: a placa de vídeo estica, recorta e corta o canto de uma vez. */
@Composable
private fun Capa(biblioteca: Biblioteca, letras: Letras, jogo: Jogo, largura: Int, modificador: Modifier) {
    val imagem by produceState(biblioteca.capaPronta(jogo.capa, largura), jogo.capa, largura) {
        value = if (jogo.capa.isEmpty()) null else biblioteca.capaPronta(jogo.capa, largura) ?: biblioteca.capa(jogo.capa, largura)
    }
    val figura = imagem
    Box(modificador.drawWithCache {
        val corte = minOf(15.dp.toPx(), size.width * .3f)
        val forma = Path().apply {
            moveTo(0f, 0f); lineTo(size.width, 0f); lineTo(size.width, size.height - corte); lineTo(size.width - corte, size.height); lineTo(0f, size.height); close()
        }
        val tinta = figura?.let {
            val escala = max(size.width / it.width, size.height / it.height)
            val desenho = BitmapShader(it, Shader.TileMode.CLAMP, Shader.TileMode.CLAMP)
            desenho.setLocalMatrix(Matrix().apply { setScale(escala, escala); postTranslate((size.width - it.width * escala) / 2, (size.height - it.height * escala) / 2) })
            ShaderBrush(desenho)
        }
        val moldura = Stroke(2.dp.toPx())
        onDrawBehind {
            if (tinta != null) drawPath(forma, tinta) else drawPath(forma, Superficie3)
            drawPath(forma, Linha2, style = moldura)
            if (jogo.cem) drawCircle(Color(0xFFF2C14E), 7.dp.toPx(), Offset(size.width - 14.dp.toPx(), 14.dp.toPx()))
        }
    }, Alignment.Center) {
        if (jogo.capa.isEmpty()) BasicText(jogo.nome, Modifier.padding(10.dp), letras.nome, maxLines = 4, overflow = TextOverflow.Ellipsis)
    }
}

@Composable
private fun Detalhe(biblioteca: Biblioteca, letras: Letras, jogo: Jogo, voltar: () -> Unit) {
    Column(Modifier.fillMaxSize().background(Fundo).clickable(interactionSource = null, indication = null) {}.verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)) {
        Botao("Voltar", letras.normal, Superficie2, voltar)
        Row(horizontalArrangement = Arrangement.spacedBy(16.dp)) {
            Capa(biblioteca, letras, jogo, with(LocalDensity.current) { 150.dp.roundToPx() }, Modifier.width(150.dp).aspectRatio(2f / 3f))
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                BasicText(jogo.nome, style = letras.titulo.copy(fontSize = 22.sp))
                BasicText(NomeDaSituacao[jogo.situacao].orEmpty(), style = letras.normal.copy(color = CorDaSituacao[jogo.situacao] ?: Fraco))
                val linha = listOf(jogo.console, jogo.genero).filter { it.isNotEmpty() }.joinToString(" · ")
                if (linha.isNotEmpty()) BasicText(linha, style = letras.normal)
                if (jogo.tempo > 0) BasicText(tempo(jogo.tempo) + " de jogo", style = letras.normal)
                if (jogo.nota > 0) Nota(jogo.nota, letras)
            }
        }
        if (jogo.opiniao.isNotEmpty()) BasicText(jogo.opiniao, style = letras.normal)
    }
}
