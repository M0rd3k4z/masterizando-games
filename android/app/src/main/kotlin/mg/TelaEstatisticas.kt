package mg

import android.graphics.Bitmap
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.graphics.layer.drawLayer
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.graphics.rememberGraphicsLayer
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch
import mg.nucleo.*

@Composable
private fun RowScope.Numero(nome: String, valor: String, detalhe: String = "", icone: String = "", cor: Color = cara.acento, dourado: Boolean = false) =
    Column(Modifier.weight(1f).fillMaxHeight().caixa(cara, if (dourado) cara.ouro.copy(alpha = .14f) else cara.superficie, if (dourado) cara.ouro.copy(alpha = .5f) else cara.linha).padding(13.dp), Arrangement.spacedBy(5.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(7.dp), verticalAlignment = Alignment.CenterVertically) { if (icone.isNotEmpty()) Icone(icone, if (dourado) cara.ouro else cor, 15.dp); Rotulo(nome, n = 13, cor = cara.fraco, linhas = 2) }
        Rotulo(valor, n = if (valor.length > 8) 20 else 25, titulo = true, cor = if (dourado) cara.ouro else cara.texto, linhas = 2)
        if (detalhe.isNotEmpty()) Paragrafo(detalhe, n = 12, cor = cara.fraco)
    }

@Composable
private fun Par(conteudo: @Composable RowScope.() -> Unit) = Row(Modifier.fillMaxWidth().height(IntrinsicSize.Max), Arrangement.spacedBy(10.dp), content = conteudo)

class Grupo(val nome: String, val jogos: Int, val segundos: Long, val notas: List<Int>) { val media get() = if (notas.isEmpty()) 0.0 else notas.average() }

/** Jogos agrupados por um texto, sem diferenciar acentos e maiúsculas, dos maiores para os menores. */
fun grupos(jogos: List<Jogo>, por: (Jogo) -> String?): List<Grupo> {
    val m = LinkedHashMap<String, MutableList<Jogo>>()
    val nomes = HashMap<String, String>()
    for (j in jogos) { val n = por(j) ?: continue; if (n.isEmpty()) continue; val k = chave(n); nomes.putIfAbsent(k, n); m.getOrPut(k) { ArrayList() } += j }
    return m.map { (k, l) -> Grupo(nomes.getValue(k), l.size, Resumos.somar(l), l.mapNotNull { it.nota }) }.sortedWith(compareBy({ -it.jogos }, { -it.segundos }, { chave(it.nome) }))
}

private fun favoritos(g: List<Grupo>, n: Int) = g.filter { it.notas.size >= 2 }.sortedWith(compareBy({ -it.media }, { -it.jogos }, { chave(it.nome) })).take(n)

@Composable
private fun Barras(g: List<Grupo>, vazio: String, cor: @Composable (Grupo) -> Color = { cara.acento }) {
    if (g.isEmpty()) return Paragrafo(vazio, cor = cara.fraco)
    val maior = g.maxOf { it.jogos }
    for (x in g) Barra(x.nome, x.jogos.toFloat() / maior, "${x.jogos}", duracao(x.segundos), cor(x))
}

@Composable
private fun corDoGrupo(nome: String) = cara.destacar(corDe(corDoConsole(nome)))

@Composable
fun TelaEstatisticas(cb: Cerebro, t: Tudo) {
    var aba by rememberSaveable { mutableStateOf("geral") }
    val c = cara
    val zerados = remember(t) { t.jogos.filter { it.situacao == "played" } }
    val ano = cb.hoje.year.toString()
    Rolagem(aba, 16.dp) {
        Column { Rotulo("Estatísticas", n = 28, titulo = true); Rotulo(plural(t.jogos.size, "jogo na biblioteca", "jogos na biblioteca"), n = 14, cor = c.fraco) }
        if (cb.hoje.monthValue == 12 && t.jogos.isNotEmpty()) Botao("Retrospectiva $ano", "sparkles", Tipo.CONTORNO) { cb.ir(Pagina.RETROSPECTIVA) }
        Abas(listOf(Escolha("geral", "Visão geral"), Escolha("generos", "Gêneros"), Escolha("consoles", "Consoles e anos"), Escolha("fila", "Fila")), aba) { aba = it }
        when (aba) {
            "geral" -> Geral(cb, t, zerados, ano)
            "generos" -> {
                val g = remember(zerados) { grupos(zerados) { it.genero } }
                Rotulo("Contam só os jogos zerados.", n = 13, cor = c.fraco)
                Painel("Gêneros mais jogados", "chart-column") { Barras(g, "Nenhum jogo zerado com gênero ainda.") }
                val eixos = remember(t) { eixosDoRadar(t.jogos) }
                if (eixos.size >= 3) Painel("O que você mais zera", "radar") { Radar(eixos) }
                Painel("Gêneros favoritos", "heart") {
                    Paragrafo("Maior nota média entre os gêneros com pelo menos 2 jogos com nota.", n = 13, cor = c.fraco)
                    favoritos(g, 5).forEachIndexed { i, x -> Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) { Rotulo("${i + 1}º", cor = c.fraco); Rotulo(x.nome, Modifier.weight(1f), peso = Peso.MEIO); Rotulo("média ${numeroComVirgula(x.media)} em ${x.jogos} jogos", n = 13, cor = c.fraco) } }
                    val s = remember(zerados) { favoritos(grupos(zerados) { if (it.genero != null && it.subgenero != null) "${it.subgenero} (${it.genero})" else null }, 10) }
                    if (s.isNotEmpty()) Rotulo("Subgêneros favoritos", peso = Peso.FORTE)
                    s.forEachIndexed { i, x -> Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) { Rotulo("${i + 1}º", cor = c.fraco); Rotulo(x.nome, Modifier.weight(1f)); Rotulo(numeroComVirgula(x.media), n = 13, cor = c.fraco) } }
                }
                for (x in g) Painel("${x.nome} (${plural(x.jogos, "jogo", "jogos")})") { Barras(grupos(zerados.filter { chave(it.genero) == chave(x.nome) }) { it.subgenero ?: "Sem subgênero" }, "") }
            }
            "consoles" -> {
                Painel("Consoles (zerados)", "gamepad-2") { Barras(remember(zerados) { grupos(zerados) { it.console } }, "Nenhum jogo zerado com console ainda.") { corDoGrupo(it.nome) } }
                Painel("Zerados por ano", "calendar") { Barras(remember(zerados) { grupos(zerados) { it.terminou?.take(4) }.sortedByDescending { it.nome } }, "Nenhum jogo com data de término ainda.") }
                Painel("Dificuldade", "triangle-alert") {
                    val n = Resumos.contar(t.jogos.mapNotNull { it.dificuldade })
                    val maior = maxOf(1, n.values.maxOrNull() ?: 1)
                    for ((k, v) in DIFICULDADES) Barra("$k ${v.first}", (n[k] ?: 0).toFloat() / maior, "${n[k] ?: 0}", cor = corDe(v.second))
                }
            }
            else -> Fila(cb, t)
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Geral(cb: Cerebro, t: Tudo, zerados: List<Jogo>, ano: String) {
    val c = cara
    fun n(s: String) = t.jogos.count { it.situacao == s }
    val notas = t.jogos.mapNotNull { it.nota }
    val rejogado = t.rejogadas.sumOf { it.segundos ?: 0 }
    val cem = t.jogos.filter { it.cem }
    Par {
        Numero("Zerados", "${zerados.size}", "${zerados.count { it.terminou?.take(4) == ano }} em $ano", "circle-check", c.situacao("played"))
        Numero("Jogando agora", "${n("playing")}", "", "circle-play", c.situacao("playing"))
    }
    Par {
        Numero("Na fila e desejados", "${n("backlog") + n("wishlist")}", "${n("backlog")} na fila, ${n("wishlist")} desejados", "bookmark", c.situacao("backlog"))
        Numero("Abandonados", "${n("dropped")}", "Tempo: " + duracao(Resumos.somar(t.jogos.filter { it.situacao == "dropped" })).ifEmpty { "0h" }, "circle-x", c.situacao("dropped"))
    }
    Par {
        Numero("Nota média", if (notas.isEmpty()) "—" else numeroComVirgula(notas.average()), if (notas.isEmpty()) "" else "${nomeDaNota(arredondar(notas.average()).toInt())}, em ${plural(notas.size, "jogo", "jogos")}", "star", c.estrela)
        Numero("Tempo jogado", duracao(Resumos.somar(t.jogos) + rejogado).ifEmpty { "0h" }, if (t.rejogadas.isNotEmpty()) "Inclui ${duracao(rejogado).ifEmpty { "0h" }} de rejogadas" else "Zerados e jogando: ${duracao(Resumos.somar(t.jogos.filter { it.situacao == "played" || it.situacao == "playing" })).ifEmpty { "0h" }}", "clock")
    }
    val marcada by produceState<String?>(null, t) { cb.fazer(reler = false, depois = { x: String? -> value = x }) { it.ajuste("journey_start") } }
    val inicio = marcada ?: remember(t) { t.jogos.flatMap { listOfNotNull(diaLocal(it.criado), it.comecou, it.terminou) }.minOrNull() }
    val dias = diasDesde(inicio, cb.hoje)
    Par {
        Numero("Jogos com 100%", "${cem.size}", "${cem.count { it.cemEm?.take(4) == ano }} em $ano", "trophy", dourado = true)
        Numero("Dias de jornada", if (dias != null && dias >= 0) "$dias" else "—", if (inicio != null) "Desde ${dataParaLer(inicio)}" + if (marcada == null) " (primeiro jogo)" else "" else "Defina em Ajustes", "calendar")
    }
    Painel("Notas que você deu", "star") {
        Histograma(t.jogos)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(7.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
            for (x in notas.distinct().sortedDescending()) Row(Modifier.caixa(c, c.superficie2, raio = 6.dp).padding(horizontal = 9.dp, vertical = 5.dp), Arrangement.spacedBy(7.dp), Alignment.CenterVertically) { Box(Modifier.size(9.dp).background(corDe(corDaNota(x)))); Rotulo("$x ${nomeDaNota(x)}", n = 13, cor = c.texto2) }
        }
    }
    Painel("Destaques", "sparkles") {
        val comTempo = zerados.filter { it.segundos != null }
        val ultimo = zerados.filter { it.terminou != null }.maxByOrNull { it.terminou!! }
        val longo = comTempo.maxByOrNull { it.segundos!! }
        val curto = comTempo.minByOrNull { it.segundos!! }
        for ((nome, j, extra) in listOf(Triple("Último zerado", ultimo, dataParaLer(ultimo?.terminou)), Triple("Mais longo", longo, longo?.tempo.orEmpty()), Triple("Mais curto", curto, curto?.tempo.orEmpty())))
            Row(if (j != null) Modifier.toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }.padding(vertical = 5.dp) else Modifier.padding(vertical = 5.dp), Arrangement.spacedBy(10.dp)) { Rotulo(nome, Modifier.width(96.dp), 14, cor = c.fraco); Rotulo(j?.nome ?: "—", Modifier.weight(1f), peso = Peso.MEIO); Rotulo(extra, n = 13, cor = c.fraco) }
        Botao("Favoritos", "heart", compacto = true) { cb.ir(Pagina.FAVORITOS) }
    }
}

@Composable
private fun Fila(cb: Cerebro, t: Tudo) {
    val c = cara
    val q = remember(t, cb.hoje) { Resumos.numerosDaFila(t.jogos, cb.hoje) }
    val s = remember(t, cb.hoje) { Resumos.saldo(t, cb.hoje) }
    Par {
        Numero("Na fila", "${q.fila}", "${t.proximos.size} de $MAXIMO_NA_FILA nos próximos", "bookmark", c.situacao("backlog"))
        Numero("Lista de desejos", "${q.desejos}", if (q.quero > 0) plural(q.quero, "jogo que você quer muito", "jogos que você quer muito") else "", "heart", c.situacao("wishlist"))
    }
    Par {
        val sem = q.fila - q.comEstimativa
        Numero("Tempo estimado da fila", estimativa(q.segundos).ifEmpty { "—" }, if (sem > 0) plural(sem, "jogo sem estimativa", "jogos sem estimativa") else "Todos com estimativa", "hourglass")
        Numero("No seu ritmo", if (q.mesesNoRitmo <= 0) "—" else if (q.mesesNoRitmo >= 24) "${Math.round(q.mesesNoRitmo / 12.0)} anos" else plural(q.mesesNoRitmo, "mês", "meses"), if (q.ritmo > 0) "Você zerou ${q.ritmo} nos últimos 12 meses" else "Sem jogos zerados no último ano", "activity")
    }
    if (q.talvez > 0) Paragrafo("${plural(q.talvez, "jogo marcado", "jogos marcados")} como “talvez um dia” ${if (q.talvez == 1) "fica" else "ficam"} fora destes números.", n = 13, cor = c.fraco)
    Painel("Entradas e saídas", "refresh-cw") {
        Paragrafo("Quantos jogos entraram na fila e quantos saíram dela (começados, zerados ou abandonados) em cada mês.", n = 13, cor = c.fraco)
        Row(Modifier.fillMaxWidth().height(130.dp), Arrangement.spacedBy(8.dp), Alignment.Bottom) {
            for (m in s.meses) Column(Modifier.weight(1f), Arrangement.spacedBy(4.dp), Alignment.CenterHorizontally) {
                Row(horizontalArrangement = Arrangement.spacedBy(4.dp), verticalAlignment = Alignment.Bottom) {
                    for ((n, cor) in listOf(m.entrou to c.situacao("backlog"), m.saiu to c.bom)) Column(horizontalAlignment = Alignment.CenterHorizontally) { if (n > 0) Rotulo("$n", n = 11, cor = c.texto2); Spacer(Modifier.width(14.dp).height(if (n > 0) (5 + 75f * n / s.pico).dp else 3.dp).background(if (n > 0) cor else c.superficie3)) }
                }
                Rotulo(m.nome, n = 12, cor = c.fraco)
            }
        }
        for ((nome, n, cor) in listOf(Triple("Entraram", s.entrou, c.situacao("backlog")), Triple("Saíram", s.saiu, c.bom))) Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) { Box(Modifier.size(9.dp).background(cor)); Rotulo("$nome: $n", n = 14, cor = c.texto2) }
    }
    Painel("Há mais tempo esperando", "hourglass") {
        if (q.maisAntigos.isEmpty()) Paragrafo("A fila está vazia.", cor = c.fraco)
        for (j in q.maisAntigos) Row(Modifier.fillMaxWidth().toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }, Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
            Capa(j, Modifier.size(30.dp, 45.dp), 30.dp, 5.dp)
            Column(Modifier.weight(1f)) { Rotulo(j.nome, peso = Peso.MEIO); Rotulo(listOfNotNull(j.nomeDaSituacao, j.console).joinToString(), n = 13, cor = c.fraco) }
            Rotulo(haQuantoTempo(diasDesde(diaLocal(j.criado), cb.hoje)), n = 13, cor = c.fraco)
        }
        Botao("Ver a fila na Biblioteca", "list", compacto = true) { cb.abrirBiblioteca("status" to "backlog") }
    }
    Painel("Por duração estimada", "timer") { val maior = maxOf(1, q.faixas.values.max()); for ((k, n) in q.faixas) Barra(Filtros.DURACAO.getValue(k).nome, n.toFloat() / maior, "$n", cor = if (k == Filtros.SEM) c.fraco else c.acento) }
    Painel("Onde estão os jogos da fila", "gamepad-2") {
        if (q.consoles.isEmpty()) Paragrafo("Nenhum jogo da fila com console anotado.", cor = c.fraco)
        for ((nome, n) in q.consoles) Barra(nome, n.toFloat() / q.consoles[0].second, "$n", cor = corDoGrupo(nome))
    }
}

// ---------- Retrospectiva ----------
/** A imagem salva não encosta na borda. */
private fun comMargem(imagem: Bitmap, fundo: Int): Bitmap {
    val m = imagem.width / 24
    val parada = imagem.copy(Bitmap.Config.ARGB_8888, false)
    return Bitmap.createBitmap(imagem.width + 2 * m, imagem.height + 2 * m, Bitmap.Config.ARGB_8888).also { b -> android.graphics.Canvas(b).run { drawColor(fundo); drawBitmap(parada, m.toFloat(), m.toFloat(), null) } }
}

private val DIAS_DA_SEMANA = listOf("numa segunda-feira", "numa terça-feira", "numa quarta-feira", "numa quinta-feira", "numa sexta-feira", "num sábado", "num domingo")

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun TelaRetrospectiva(cb: Cerebro, t: Tudo, lugar: Lugar) {
    val c = cara
    val ano = lugar.valor.ifEmpty { cb.hoje.year.toString() }
    val anterior = (ano.toInt() - 1).toString()
    val a = remember(t, ano) { Resumos.ano(t.jogos, t.rejogadas, ano) }
    val antes = remember(t, ano) { Resumos.ano(t.jogos, t.rejogadas, anterior).zerados.size }
    val tem = a.zerados.isNotEmpty() || a.comecados.isNotEmpty() || a.rejogadas.isNotEmpty() || a.abandonados.isNotEmpty() || a.cem.isNotEmpty()
    val primeiro = remember(t, ano) { a.zerados.isNotEmpty() && Resumos.anosComResumo(t).none { it < ano } }
    val meta = if (ano == cb.hoje.year.toString()) cb.gostos.meta else 0
    val camada = rememberGraphicsLayer()
    val escopo = rememberCoroutineScope()
    val salvar = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("image/png")) { u -> if (u != null) escopo.launch { cb.guardarImagem(comMargem(camada.toImageBitmap().asAndroidBitmap(), c.fundo.toArgb()), u) } }
    val melhores = remember(a) { a.zerados.filter { it.nota != null }.sortedWith(compareByDescending<Jogo> { it.nota }.thenByDescending { it.segundos ?: 0 }) }
    fun ir(passo: Int) = cb.trocar(Lugar(Pagina.RETROSPECTIVA, valor = (ano.toInt() + passo).toString()))
    Rolagem(ano) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Botao(anterior, "arrow-left", Tipo.FANTASMA, compacto = true) { ir(-1) }
            if (ano.toInt() < cb.hoje.year) Botao("${ano.toInt() + 1}", "arrow-right", Tipo.FANTASMA, compacto = true) { ir(1) }
            Spacer(Modifier.weight(1f))
            if (tem) Botao("Salvar imagem", "file-image", compacto = true) { salvar.launch("meu-$ano-nos-jogos.png") }
        }
        Column(Modifier.fillMaxWidth().drawWithContent { camada.record { drawRect(c.fundo); this@drawWithContent.drawContent() }; drawLayer(camada) }.padding(vertical = 8.dp), Arrangement.spacedBy(16.dp)) {
            Column { Rotulo("Retrospectiva $ano", n = 28, titulo = true, linhas = 2); Rotulo("O seu ano de jogos", n = 15, cor = c.fraco) }
            if (!tem) return@Column Painel { Paragrafo("Ainda não há jogos registrados em $ano. Quando você começar, zerar, abandonar ou rejogar um jogo, ele aparece aqui.") }
            val n = a.zerados.size
            Par {
                Numero("jogos zerados", "$n", if (primeiro) "Primeiro ano com registro" else if (n == antes) "Igual a $anterior" else "${if (n > antes) "+" else ""}${n - antes} que em $anterior", "circle-check")
                Numero("jogados no ano", horas(a.segundos), if (a.rejogadas.isNotEmpty()) "inclui ${plural(a.rejogadas.size, "rejogada", "rejogadas")}" else "em jogos zerados e abandonados", "clock")
            }
            Par {
                Numero("nota média", a.media?.let { numeroComVirgula(it) } ?: "–", a.media?.let { "${plural(melhores.size, "jogo avaliado", "jogos avaliados")} · ${nomeDaNota(arredondar(it).toInt())}" } ?: "Ainda sem notas", "star", c.estrela)
                Numero("com 100%", "${a.cem.size}", "${plural(a.comecados.size, "jogo começado", "jogos começados")} no ano", "trophy", dourado = true)
            }
            val tambem = listOfNotNull(a.abandonados.size.takeIf { it > 0 }?.let { plural(it, "abandonado", "abandonados") }, a.rejogadas.size.takeIf { it > 0 }?.let { plural(it, "rejogada", "rejogadas") })
            val frase = listOfNotNull(if (tambem.isNotEmpty()) "Também: ${tambem.joinToString()}." else null, if (meta > 0) (if (n >= meta) "Meta de $meta jogos batida." else "Meta do ano: $n de $meta.") else null).joinToString(" ")
            if (frase.isNotEmpty()) Paragrafo(frase, n = 15)
            Painel("Zerados por mês", "chart-column") {
                val pico = a.meses.max()
                val fortes = a.meses.indices.filter { pico > 0 && a.meses[it] == pico }.map { MESES[it] }
                Paragrafo(if (fortes.isEmpty()) "Nenhum jogo zerado neste ano ainda." else if (fortes.size > 1) "Seus meses mais intensos foram ${juntarPalavras(fortes)}, com ${plural(pico, "jogo zerado", "jogos zerados")} em cada." else "Seu mês mais intenso foi ${fortes[0]}, com ${plural(pico, "jogo zerado", "jogos zerados")}.", cor = c.fraco)
                Row(Modifier.fillMaxWidth().height(120.dp), Arrangement.spacedBy(4.dp), Alignment.Bottom) {
                    a.meses.forEachIndexed { i, q -> Column(Modifier.weight(1f), Arrangement.spacedBy(3.dp), Alignment.CenterHorizontally) {
                        if (q > 0) Rotulo("$q", n = 12, cor = if (q == pico) c.acento else c.texto2)
                        Spacer(Modifier.fillMaxWidth().height(if (q == 0) 3.dp else (6 + 70f * q / pico).dp).background(if (q == 0) c.superficie3 else c.acento.copy(alpha = if (q == pico) 1f else .5f)))
                        Rotulo(MESES_CURTOS[i], n = 11, cor = c.fraco)
                    } }
                }
            }
            melhores.firstOrNull()?.let { j ->
                Painel("Melhor do ano", "star") {
                    Row(horizontalArrangement = Arrangement.spacedBy(14.dp)) {
                        Capa(j, Modifier.size(100.dp, 150.dp), 100.dp, comNome = true)
                        Column(Modifier.weight(1f), Arrangement.spacedBy(8.dp)) { Rotulo(j.nome, n = 21, titulo = true, linhas = 4); Nota(j.nota, comNome = true); Paragrafo("zerado em ${dataParaLer(j.terminou)}" + if (j.tempo.isNotEmpty()) " · ${j.tempo}" else "", cor = c.fraco) }
                    }
                }
                Painel("Top 5 do ano", "trophy") {
                    melhores.take(5).forEachIndexed { i, x -> Row(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.CenterVertically) { Rotulo("${i + 1}.", n = 17, peso = Peso.FORTE, cor = c.acento); Capa(x, Modifier.size(30.dp, 45.dp), 30.dp, 5.dp); Rotulo(x.nome, Modifier.weight(1f), peso = Peso.MEIO, linhas = 2); Nota(x.nota) } }
                }
            }
            if (n > 0) Painel("Momentos", "flag") {
                val semana = Resumos.maisComuns(a.zerados.mapNotNull { lerDia(it.terminou)?.dayOfWeek?.value }, 1).firstOrNull()
                val frases = listOfNotNull(a.primeiro?.let { "Primeiro zerado: ${it.nome} (${dataParaLer(it.terminou)})" }, a.ultimo?.let { "Último zerado: ${it.nome} (${dataParaLer(it.terminou)})" },
                    a.maisLongo?.let { "O mais longo: ${it.nome} (${it.tempo})" }, a.maisCurto?.let { "O mais curto: ${it.nome} (${it.tempo})" },
                    semana?.let { "Você zerou mais jogos ${DIAS_DA_SEMANA[it.first - 1]} (${plural(it.second, "jogo", "jogos")})." }, a.consoles.firstOrNull()?.let { "Console dos zerados: ${it.first}." }, a.generos.firstOrNull()?.let { "Gênero que mais zerou: ${it.first}." })
                for (f in frases) Paragrafo(f)
            }
            if (a.generos.isNotEmpty()) Painel("Gêneros do ano", "tags") { for ((g, q) in a.generos) Barra(g, q.toFloat() / a.generos[0].second, "$q") }
            if (a.consoles.isNotEmpty()) Painel("Onde você jogou", "gamepad-2") { for ((g, q) in a.consoles) Barra(g, q.toFloat() / a.consoles[0].second, "$q", cor = corDoGrupo(g)) }
            val capas = a.zerados.reversed().take(18)
            if (capas.isNotEmpty()) Painel(if (n > capas.size) "Os últimos ${capas.size} que você zerou" else "Tudo o que você zerou", "circle-check") {
                FlowRow(horizontalArrangement = Arrangement.spacedBy(7.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) { for (j in capas) Capa(j, Modifier.size(48.dp, 72.dp), 48.dp, 6.dp, comNome = true) }
            }
            Row(Modifier.align(Alignment.End), Arrangement.spacedBy(7.dp), Alignment.CenterVertically) { Icone("gamepad-2", c.fraco, 14.dp); Rotulo("Masterizando Games", n = 13, cor = c.fraco) }
        }
        val memorias = a.zerados.filter { !it.opiniao.isNullOrBlank() }.sortedByDescending { it.opiniao!!.length }.take(4)
        if (memorias.isNotEmpty()) Painel("Memórias", "pen-line") {
            Paragrafo("Trechos das suas opiniões sobre os jogos que você zerou neste ano. Não entram na imagem.", n = 13, cor = c.fraco)
            for (j in memorias) Column(Modifier.toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }, Arrangement.spacedBy(3.dp)) { val x = limpo(j.opiniao); Paragrafo("“${x.take(320)}${if (x.length > 320) "…" else ""}”", n = 15, cor = c.texto); Rotulo("— ${j.nome}" + if (j.nota != null) " · ${j.nota}" else "", n = 13, cor = c.fraco) }
        }
    }
}
