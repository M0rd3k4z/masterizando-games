package mg

import android.graphics.BitmapFactory
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.FilterQuality
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import java.time.LocalTime
import mg.nucleo.*

private val figuras = HashMap<String, ImageBitmap>()

/** Os desenhos das caras, que vêm dentro do aplicativo. */
@Composable
fun figura(nome: String): ImageBitmap {
    val a = LocalContext.current.assets
    return remember(nome) { figuras.getOrPut(nome) { a.open("$nome.png").use { BitmapFactory.decodeStream(it, null, BitmapFactory.Options().apply { inScaled = false })!!.asImageBitmap() } } }
}

@Composable
fun TelaInicio(cb: Cerebro, t: Tudo) {
    if (t.jogos.isEmpty()) return Vazio(cb)
    val g = cb.gostos
    fun mostra(s: String) = s !in g.escondidas
    val parados = remember(t, cb.hoje) { Resumos.parados(t.jogos, cb.hoje) }
    val jogando = remember(t, parados) { val fora = parados.mapTo(HashSet()) { it.first.id }; t.jogos.filter { it.situacao == "playing" && it.id !in fora }.sortedWith(compareByDescending<Jogo> { it.mudado }.thenByDescending { it.id }) }
    val doTopo = jogando.firstOrNull { it.id == cb.contagem?.jogo } ?: jogando.firstOrNull()
    val ano = remember(t, cb.hoje) { Resumos.ano(t.jogos, t.rejogadas, cb.hoje.year.toString()) }
    Column(Modifier.fillMaxSize().rolar()) {
        if (mostra("playing")) Destaque(cb, doTopo)
        Column(Modifier.padding(horizontal = 16.dp).padding(top = 24.dp, bottom = 34.dp), Arrangement.spacedBy(32.dp)) {
            if (mostra("year")) MetaAno(cb, ano)
            val outros = jogando.filter { it !== doTopo }
            if (mostra("playing") && outros.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Secao("Também jogando", if (outros.size > 1) "${outros.size} jogos" else "")
                for (j in outros) key(j.id) { CartaoJogando(cb, j) }
            }
            if (mostra("queue")) Proximos(cb, t)
            if (mostra("stalled") && parados.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Secao("Parados", "Em “Jogando” há mais de dois meses sem novidade. Ainda vale?")
                for ((j, dias) in parados) Parado(cb, j, dias)
            }
            if (mostra("favorites")) Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                val f = t.favoritos.entries.sortedBy { it.key }.mapNotNull { (p, id) -> t.porId[id]?.let { p to it } }
                Secao("Favoritos", if (f.isEmpty()) "Os jogos da sua vida, em ordem" else "", if (f.isEmpty()) "Escolher favoritos" else "Organizar", "heart") { cb.ir(Pagina.FAVORITOS) }
                if (f.isNotEmpty()) Fileira(borda = 0.dp) { for ((p, j) in f) CapaDoJogo(j, if (p == 1) 118.dp else 96.dp, nome = false) { LugarNoTop(p) } }
            }
            val cem = remember(t) { t.jogos.filter { it.cem }.sortedWith(compareByDescending<Jogo> { it.cemEm.orEmpty() }.thenByDescending { it.nome }) }
            if (mostra("hundred") && cem.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Secao("Vitrine do 100%", plural(cem.size, "jogo completo", "jogos completos"), "Ver todos", "list") { cb.abrirBiblioteca("hundred" to "sim") }
                Fileira(borda = 0.dp) { for (j in cem.take(8)) CapaDoJogo(j, 96.dp, nome = false) }
            }
            val zerados = remember(t) { t.jogos.filter { it.situacao == "played" && it.terminou != null }.sortedWith(compareByDescending<Jogo> { it.terminou }.thenByDescending { it.mudado }).take(8) }
            if (mostra("recent") && zerados.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Secao("Últimos zerados", acao = "Ver todos", icone = "list") { cb.abrirBiblioteca("status" to "played", "sort" to "finished") }
                Fileira(borda = 0.dp) { for (j in zerados) CapaDoJogo(j, 100.dp, dataParaLer(j.terminou), nota = true) }
            }
            val opinioes = remember(t) { t.jogos.filter { it.opiniao != null && it.situacao in DATA_AUTOMATICA }.sortedWith(compareByDescending<Jogo> { it.terminou ?: it.comecou ?: "" }.thenByDescending { it.mudado }).take(3) }
            if (mostra("reviews") && opinioes.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Secao("Últimas opiniões")
                for (j in opinioes) Row(Modifier.fillMaxWidth().caixa(cara, cara.superficie, cara.linha).toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }.padding(12.dp), Arrangement.spacedBy(12.dp)) {
                    Capa(j, Modifier.size(44.dp, 66.dp), 44.dp, 6.dp)
                    Column(Modifier.weight(1f), Arrangement.spacedBy(5.dp)) {
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) { Rotulo(j.nome, Modifier.weight(1f), peso = Peso.FORTE); Nota(j.nota) }
                        Rotulo(limpo(j.opiniao).take(320), n = 14, cor = cara.texto2, linhas = 3, linha = 1.1f)
                    }
                }
            }
            if (mostra("scores")) Painel("Suas notas", "star") { Histograma(t.jogos) }
            val eixos = remember(t) { eixosDoRadar(t.jogos) }
            if (mostra("genres") && eixos.size >= 3) Painel("O que você mais zera", "radar") { Radar(eixos) }
            if (mostra("activity")) Painel("Atividade", "activity") { MapaDeAtividade(t, cb) }
            Numeros(cb, t, cem.size)
        }
    }
}

@Composable
private fun Vazio(cb: Cerebro) = Column(Modifier.fillMaxSize().rolar().padding(24.dp), Arrangement.spacedBy(14.dp, Alignment.CenterVertically), Alignment.CenterHorizontally) {
    Box(Modifier.size(76.dp).caixa(cara, cara.acentoSuave), Alignment.Center) { Icone("gamepad-2", cara.acento, 34.dp) }
    Rotulo("Comece o seu backlog", n = 26, titulo = true, linhas = 2, meio = true)
    Rotulo("Adicione os jogos que você zerou, está jogando ou ainda quer jogar. Tudo fica guardado só neste aparelho, sem internet.", n = 15, cor = cara.fraco, linhas = 9, meio = true, linha = 1.15f)
    Botao("Adicionar o primeiro jogo", "plus", Tipo.PRIMARIO, Modifier.fillMaxWidth()) { cb.ir(Pagina.ADICIONAR) }
    Botao("Restaurar cópia de segurança", "archive", m = Modifier.fillMaxWidth()) { cb.ir(Pagina.AJUSTES, valor = "dados") }
    Botao("Importar planilha", "file-spreadsheet", m = Modifier.fillMaxWidth()) { cb.ir(Pagina.AJUSTES, valor = "avancado") }
}

// ---------- O jogo do momento ----------
@Composable
private fun Destaque(cb: Cerebro, j: Jogo?) {
    val c = cara
    val meu = j != null && cb.contagem?.jogo == j.id
    val contando = meu && cb.contagem?.contando == true
    if (c.retro) {
        Column {
            CenaRetro(cb, j, contando, meu)
            Column(Modifier.padding(horizontal = 16.dp).fillMaxWidth().caixa(c, c.fundo, c.texto, 2.dp, 18.dp).padding(18.dp), Arrangement.spacedBy(8.dp)) { TextoDoDestaque(cb, j, meu, contando) }
        }
    } else Box(Modifier.padding(start = 16.dp, end = 16.dp, top = 16.dp).fillMaxWidth().height(IntrinsicSize.Min).caixa(c, c.superficie, Color(0xffff2a4d), 2.dp, 34.dp)) {
        if (j?.capa != null) {
            Capa(j, Modifier.align(Alignment.CenterEnd).fillMaxHeight().fillMaxWidth(.62f), 230.dp, 34.dp, foco = .2f)
            Spacer(Modifier.matchParentSize().padding(2.dp).drawBehind {      // falhas de sinal e o escuro para o texto aparecer
                for ((y, h, cor) in listOf(Triple(.24f, 14f, Color(0x613df2e4)), Triple(.62f, 20f, Color(0x61ff2a4d)), Triple(.70f, 5f, Color(0x613df2e4)))) drawRect(cor, Offset(size.width * .4f, size.height * y), Size(size.width * .6f - 34.dp.toPx(), h.dp.toPx()))
                drawRect(Brush.horizontalGradient(0f to c.superficie, .38f to c.superficie, .62f to c.superficie.copy(alpha = .72f), 1f to c.superficie.copy(alpha = .05f)), size = Size(size.width - 30.dp.toPx(), size.height))
            })
        }
        Column(Modifier.fillMaxWidth().padding(18.dp), Arrangement.spacedBy(9.dp)) { TextoDoDestaque(cb, j, meu, contando) }
    }
}

@Composable
private fun TextoDoDestaque(cb: Cerebro, j: Jogo?, meu: Boolean, contando: Boolean) {
    val c = cara
    if (j == null) {
        Rotulo("Nada em andamento", n = 27, titulo = true, linhas = 2)
        Paragrafo("Comece um jogo dos próximos ou deixe o sorteio escolher.")
        Botao("O que jogar agora", "dices", Tipo.PRIMARIO) { cb.janela = Janela.Sugerir }
        return
    }
    val onde = "Jogando agora" + (j.console?.let { ", $it" } ?: "")
    if (c.retro) Rotulo(onde, n = 14, cor = c.fraco) else Rotulo(onde, Modifier.background(Color(0xffff2a4d)).padding(horizontal = 10.dp, vertical = 4.dp), 14, Peso.FORTE, c.fundo)
    Rotulo(j.nome, Modifier.toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }, 27, Peso.FORTE, titulo = c.retro, linhas = 2)
    Rotulo(if (meu) horaExata(cb.segundos) else j.tempo.ifEmpty { "0h" }, n = 42, titulo = true, cor = if (meu && !contando) c.fraco else c.acento)
    if (j.progresso >= 0) Progresso(j.progresso / 100f, cor = c.dado)
    val desde = diasDesde(j.comecou, cb.hoje)
    val linha = if (j.progresso >= 0) (if (meu) "${j.tempo} de " else "de ") + j.duracaoEstimada.removePrefix("≈ ") + ", " + j.falta
        else if (meu && j.tempo.isNotEmpty()) "Já tinha ${j.tempo} de jogo" else if (desde != null && desde >= 0) "começou ${haQuantoTempo(desde)}" else j.falta
    if (linha.isNotEmpty()) Rotulo(linha, n = 14, cor = if (c.retro) c.fraco else c.dado, linhas = 2)
    Row(Modifier.padding(top = 4.dp), Arrangement.spacedBy(8.dp)) {
        BotoesDoCronometro(j.id, destaque = true, compacto = false)
        if (!meu) Botao("Zerei!", "flag") { cb.zerei(j.id) }
        Botao(icone = "ellipsis", dica = "Ações rápidas") { cb.janela = Janela.Acoes(j.id) }
    }
}

/** A TV da cara Retrô: de dia é fim de tarde, das 19h às 6h é noite, e o gato só acorda com o cronômetro contando. */
@Composable
private fun CenaRetro(cb: Cerebro, j: Jogo?, contando: Boolean, meu: Boolean) {
    val hora = remember(cb.hoje, cb.contagem, cb.lugar) { LocalTime.now().hour }
    val noite = hora >= 19 || hora < 6
    val fundo = figura(if (noite) "retro-noite" else "retro-tarde")
    val astro = figura(if (noite) "retro-lua" else "retro-sol")
    val predios = figura("retro-tarde-predios")
    val brilho = figura("retro-brilho")
    val tv = figura("retro-tv")
    val gato = figura(if (contando) "retro-gato-acordado" else "retro-gato-dormindo")
    val console = figura("retro-console")
    val u = 3.dp
    Box(Modifier.fillMaxWidth().height(u * 104).clipToBounds()) {
        BoxWithConstraints(Modifier.fillMaxSize()) {
            val xTv = maxWidth / 2 - u * 30
            Canvas(Modifier.fillMaxSize()) {
                val p = u.toPx()
                fun por(f: ImageBitmap, x: Float, y: Float) = drawImage(f, IntOffset.Zero, IntSize(f.width, f.height), IntOffset(x.toInt(), y.toInt()), IntSize((f.width * p).toInt(), (f.height * p).toInt()), filterQuality = FilterQuality.None)
                var x = 0f
                while (x < size.width) { por(fundo, x, 0f); x += fundo.width * p }
                por(astro, 24.dp.toPx(), 14 * p)
                x = 0f
                if (!noite) while (x < size.width) { por(predios, x, 0f); x += predios.width * p }
                if (j != null) por(brilho, xTv.toPx() - 32.5f * p, 88 * p)
                drawRect(Color(0xff0c0712), Offset(xTv.toPx() + 5 * p, 43 * p), Size(43 * p, 35 * p))
            }
            if (j?.capa != null) TelaDaTv(j, Modifier.offset(xTv + u * 5, u * 43).size(u * 43, u * 35), u * 43, if (meu && !contando) .45f else 1f)
            Canvas(Modifier.fillMaxSize()) {
                val p = u.toPx()
                fun por(f: ImageBitmap, x: Float, y: Float) = drawImage(f, IntOffset.Zero, IntSize(f.width, f.height), IntOffset(x.toInt(), y.toInt()), IntSize((f.width * p).toInt(), (f.height * p).toInt()), filterQuality = FilterQuality.None)
                por(tv, xTv.toPx(), 24 * p); por(gato, xTv.toPx() + 43 * p, 28 * p); por(console, xTv.toPx() - 22 * p, 86 * p)
            }
        }
    }
}

@Composable
private fun TelaDaTv(j: Jogo, m: Modifier, largura: Dp, brilho: Float) {
    val cb = cerebro
    val px = with(androidx.compose.ui.platform.LocalDensity.current) { largura.roundToPx() }
    val imagem by produceState(cb.capaPronta(j.capa, px), j.capa) { value = j.capa?.let { cb.capaPronta(it, px) ?: cb.capa(it, px) } }
    Canvas(m) {
        val f = imagem?.asImageBitmap() ?: return@Canvas
        val alto = (f.width * size.height / size.width).toInt().coerceAtMost(f.height)
        drawImage(f, IntOffset(0, ((f.height - alto) * .08f).toInt()), IntSize(f.width, alto), IntOffset.Zero, IntSize(size.width.toInt(), size.height.toInt()), alpha = brilho)
        val u = size.height / 35
        for (i in 0 until 35) drawRect(Color(0x470c0712), Offset(0f, i * u + u / 2), Size(size.width, u / 2))
    }
}

// ---------- A meta ----------
@Composable
private fun MetaAno(cb: Cerebro, a: Resumos.Ano) {
    val c = cara
    val meta = cb.gostos.meta
    val n = a.zerados.size
    val faltam = if (meta <= 0) "Sem meta definida" else if (n >= meta) "Meta de $meta batida!" else if (meta - n == 1) "Falta 1 para a meta" else "Faltam ${meta - n} para a meta"
    val mais = buildList {
        if (a.segundos > 0) add("${horas(a.segundos)} de jogo")
        if (a.cem.isNotEmpty()) add("${a.cem.size} com 100%")
        if (a.rejogadas.isNotEmpty()) add(plural(a.rejogadas.size, "rejogada", "rejogadas"))
        if (a.abandonados.isNotEmpty()) add(plural(a.abandonados.size, "abandonado", "abandonados"))
    }
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Rotulo("Zerados em ${a.ano}", Modifier.weight(1f), 20, titulo = true, cor = c.titulo)
            Rotulo(if (meta > 0) "$n de $meta" else "$n", n = 20, titulo = true)
        }
        if (meta > 0) Row(Modifier.fillMaxWidth().height(30.dp).caixa(c, c.superficie, c.texto, 2.dp, 6.dp).padding(5.dp), Arrangement.spacedBy(3.dp)) {
            if (meta <= 24) for (i in 0 until meta) Spacer(Modifier.weight(1f).fillMaxHeight().background(if (i < n) c.principal else c.superficie2))
            else Progresso(n / meta.toFloat(), altura = 20.dp, cor = c.principal, vazio = c.superficie2)
        }
        Paragrafo(faltam.trimEnd('!') + (if (faltam.endsWith("!")) "!" else ".") + if (mais.isNotEmpty()) " " + mais.joinToString() + "." else "", cor = c.fraco)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            if (cb.hoje.monthValue == 12) Botao("Ver a retrospectiva", "calendar-days", compacto = true) { cb.ir(Pagina.RETROSPECTIVA) }
            Botao(if (meta > 0) "Mudar a meta" else "Definir meta", "target", compacto = true) { cb.janela = Janela.Meta }
        }
    }
}

@Composable
private fun CartaoJogando(cb: Cerebro, j: Jogo) {
    val meu = cb.contagem?.jogo == j.id
    val contando = meu && cb.contagem?.contando == true
    Row(Modifier.fillMaxWidth().caixa(cara, cara.superficie, cara.linha, raio = 18.dp).toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }.padding(12.dp), Arrangement.spacedBy(14.dp), Alignment.CenterVertically) {
        Capa(j, Modifier.size(80.dp, 120.dp), 80.dp, 8.dp, comNome = true)
        Column(Modifier.weight(1f), Arrangement.spacedBy(6.dp)) {
            Rotulo(j.nome, n = 16, peso = Peso.FORTE)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                EtiquetaDoConsole(j)
                val desde = diasDesde(j.comecou, cb.hoje)
                if (desde != null && desde >= 0) Rotulo("começou ${haQuantoTempo(desde)}", Modifier.weight(1f), 13, cor = cara.fraco)
            }
            if (meu) Rotulo(horaExata(cb.segundos), n = 22, titulo = true, cor = if (contando) cara.acento else cara.texto2)
            else {
                if (j.progresso >= 0) Progresso(j.progresso / 100f, altura = 6.dp)
                Rotulo(if (j.progresso >= 0) "${j.tempo} de ${j.duracaoEstimada.removePrefix("≈ ")}, ${j.falta}" else if (j.tempo.isNotEmpty()) "${j.tempo} de jogo" else j.falta.ifEmpty { "Sem tempo anotado" }, n = 13, cor = cara.fraco)
            }
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                BotoesDoCronometro(j.id)
                if (!meu) Botao(icone = "flag", dica = "Zerei este jogo", compacto = true) { cb.zerei(j.id) }
                Botao(icone = "ellipsis", dica = "Ações rápidas", compacto = true) { cb.janela = Janela.Acoes(j.id) }
            }
        }
    }
}

// ---------- Próximos ----------
fun Modifier.tracejado(c: Cara, cor: Color) = drawBehind { drawPath(c.contorno(c.corte(10.dp, 80.dp).toPx(), 1f, 1f, size.width - 2, size.height - 2), cor, style = Stroke(2.dp.toPx(), pathEffect = PathEffect.dashPathEffect(floatArrayOf(7.dp.toPx(), 5.dp.toPx())))) }

fun Cerebro.escolherProximo() { janela = Janela.Escolher("Qual jogo vem a seguir?", "Jogos da fila e da lista de desejos que ainda não estão nos próximos.", "fila", "Nenhum jogo da fila com esse nome.") { entrarNaFila(it.id) } }

@Composable
private fun Proximos(cb: Cerebro, t: Tudo) = Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
    val c = cara
    val fila = t.proximos
    val podem = t.jogos.count { it.naFila && it.vontade != "someday" } - fila.size
    val tempo = estimativa(fila.sumOf { it.estimados ?: 0 })
    Secao("Próximos", if (fila.isEmpty()) "Até $MAXIMO_NA_FILA jogos, na ordem em que você quer jogar" else if (tempo.isNotEmpty()) "$tempo pela frente" else "", "Ver a fila", "list") { cb.abrirBiblioteca("status" to "backlog") }
    for (linha in (0 until MAXIMO_NA_FILA).chunked(3)) Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(12.dp)) {
        for (i in linha) Column(Modifier.weight(1f), Arrangement.spacedBy(3.dp)) {
            val j = fila.getOrNull(i)
            Box(Modifier.fillMaxWidth().aspectRatio(2f / 3f)) {
                if (j != null) {
                    Capa(j, Modifier.fillMaxSize().toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }, 110.dp, 10.dp, comNome = true)
                    Rotulo("${i + 1}", Modifier.align(Alignment.TopStart).caixa(c, c.acento, raio = 6.dp).padding(horizontal = 9.dp, vertical = 2.dp), 16, Peso.FORTE, c.sobreAcento, titulo = true)
                    Botao(icone = "ellipsis", dica = "Ações rápidas de ${j.nome}", compacto = true, m = Modifier.align(Alignment.BottomEnd).padding(5.dp)) { cb.janela = Janela.Acoes(j.id) }
                } else Column(Modifier.fillMaxSize().tracejado(c, c.linha2).toque("Escolher um jogo para os próximos") { if (podem > 0) cb.escolherProximo() else cb.ir(Pagina.ADICIONAR, valor = "backlog") }, Arrangement.spacedBy(6.dp, Alignment.CenterVertically), Alignment.CenterHorizontally) {
                    Rotulo("${i + 1}", n = 26, titulo = true, cor = c.apagado)
                    Icone("plus", c.fraco, 20.dp)
                    if (i == fila.size) Rotulo("Escolher", n = 12, peso = Peso.MEIO, cor = c.fraco)
                }
            }
            if (j != null) {
                Rotulo(j.nome, Modifier.padding(top = 3.dp), 13, Peso.FORTE)
                Row(horizontalArrangement = Arrangement.spacedBy(4.dp), verticalAlignment = Alignment.CenterVertically) {
                    if (j.vontade == "high") Icone("flame", c.alerta, 12.dp)
                    Rotulo(j.duracaoEstimada.ifEmpty { j.console.orEmpty() }, n = 12, cor = c.fraco)
                }
            }
        }
        repeat(3 - linha.size) { Spacer(Modifier.weight(1f)) }
    }
    if (fila.isEmpty()) Paragrafo(if (podem > 0) "Você tem ${plural(podem, "jogo esperando", "jogos esperando")}. Escolha os que vêm primeiro: assim, quando terminar um, o próximo já está decidido."
        else "Quando você tiver jogos na fila ou na lista de desejos, escolha aqui os que vêm primeiro.", cor = c.fraco)
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Parado(cb: Cerebro, j: Jogo, dias: Int) = Column(Modifier.fillMaxWidth().caixa(cara, cara.superficie, cara.linha).padding(12.dp), Arrangement.spacedBy(10.dp)) {
    Row(Modifier.fillMaxWidth().toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }, Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
        Capa(j, Modifier.size(40.dp, 60.dp), 40.dp, 6.dp)
        Column(Modifier.weight(1f)) { Rotulo(j.nome, peso = Peso.FORTE); Rotulo("parado ${haQuantoTempo(dias.toLong())}", n = 13, cor = cara.fraco) }
    }
    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Botao("Ainda estou jogando", compacto = true) { cb.fazer<Unit> { it.marcarHoje(j.id) } }
        Botao("Voltar para a fila", tipo = Tipo.FANTASMA, compacto = true) { cb.mudarSituacao(j.id, "backlog") }
        Botao("Abandonar", tipo = Tipo.FANTASMA, compacto = true) { cb.mudarSituacao(j.id, "dropped") }
    }
}

@Composable
fun BoxScope.LugarNoTop(p: Int) = Box(Modifier.align(Alignment.TopStart).padding(5.dp).caixa(cara, if (p == 1) cara.ouro else cara.fundoEscuro.copy(alpha = .85f), raio = 6.dp).padding(horizontal = 7.dp, vertical = 3.dp)) {
    if (p == 1) Icone("crown", cara.sobreOuro, 14.dp) else Rotulo("$p", n = 13, peso = Peso.FORTE, cor = Color.White)
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Numeros(cb: Cerebro, t: Tudo, cem: Int) = FlowRow(Modifier.fillMaxWidth(), Arrangement.spacedBy(24.dp), Arrangement.spacedBy(14.dp)) {
    fun n(s: String) = t.jogos.count { it.situacao == s }
    val fila = t.jogos.count { it.situacao == "backlog" && it.vontade != "someday" }
    for ((valor, nome, filtro) in listOf(Triple("${n("played")}", "zerados", arrayOf("status" to "played", "sort" to "finished")), Triple("${n("playing")}", "jogando", arrayOf("status" to "playing")),
        Triple("$fila", "na fila", arrayOf("status" to "backlog")), Triple(horas(Resumos.somar(t.jogos, t.rejogadas)), "jogadas", null), Triple("$cem", "com 100%", arrayOf("hundred" to "sim"))))
        Column(if (filtro != null) Modifier.toque("$valor $nome, ver na Biblioteca") { cb.abrirBiblioteca(*filtro) } else Modifier) {
            Rotulo(valor, n = 24, titulo = true, cor = if (nome == "com 100%") cara.ouro else cara.dado)
            Rotulo(nome, n = 13, cor = cara.fraco)
        }
}
