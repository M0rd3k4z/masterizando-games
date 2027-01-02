package mg

import android.graphics.Bitmap
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.graphics.layer.drawLayer
import androidx.compose.ui.graphics.rememberGraphicsLayer
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch
import mg.nucleo.*

/** Nome, jogos zerados, tempo e nota média na mesma linha, para comparar um com o outro. */
@Composable
fun TabelaDeBarras(l: List<LinhaDaTabela>, abrir: ((String) -> Unit)? = null) = Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
    val c = cara
    for (x in l) Column((if (abrir != null) Modifier.toque("Ver na Biblioteca: ${x.nome}") { abrir(x.nome) } else Modifier).fillMaxWidth(), Arrangement.spacedBy(3.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Rotulo(x.nome, Modifier.weight(1f), 16, cor = if (x.topJogos || x.topTempo) c.texto else c.texto2)
            if (x.media.isNotEmpty()) Rotulo("média ${x.media}", n = 13, peso = if (x.topMedia) Peso.FORTE else Peso.NORMAL, cor = if (x.topMedia) c.texto else c.fraco)
        }
        BarraFina(x.parteJogos, plural(x.jogos, "jogo", "jogos"), x.topJogos)
        if (x.tempo.isNotEmpty()) BarraFina(x.parteTempo, x.tempo, x.topTempo)
    }
}

/** Cada mês com as capas dos jogos que terminaram nele. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun MesesComCapas(cb: Cerebro, meses: List<MesDaHistoria>) = Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
    for (m in meses) Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(10.dp)) {
        Rotulo(m.nome, Modifier.width(30.dp).padding(top = if (m.jogos.isEmpty()) 0.dp else 12.dp), 14, cor = if (m.top) cara.texto else if (m.jogos.isEmpty()) cara.apagado else cara.texto2)
        FlowRow(Modifier.weight(1f), Arrangement.spacedBy(4.dp), Arrangement.spacedBy(4.dp)) { for (j in m.jogos) Capa(j, Modifier.size(28.dp, 42.dp).toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }, 28.dp, 3.dp) }
        if (m.jogos.isNotEmpty()) Rotulo("${m.jogos.size}", Modifier.padding(top = 10.dp), if (m.top) 20 else 15, if (m.top) Peso.MEIO else Peso.NORMAL, if (m.top) cara.texto else cara.fraco)
    }
}

@Composable
private fun LinhaComCapa(cb: Cerebro, j: Jogo, direita: String, texto: String = "") = Row(Modifier.fillMaxWidth().toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }, Arrangement.spacedBy(14.dp)) {
    Capa(j, Modifier.size(42.dp, 63.dp), 42.dp, 4.dp)
    Column(Modifier.weight(1f), Arrangement.spacedBy(3.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) { Rotulo(j.nome, Modifier.weight(1f), 16, linhas = 2); Rotulo(direita, n = 14, cor = cara.fraco) }
        if (texto.isNotEmpty()) Rotulo(texto, n = 14, cor = cara.fraco, linhas = 3, linha = 1.25f)
    }
}

@Composable
fun TelaEstatisticas(cb: Cerebro, t: Tudo) {
    var aba by rememberSaveable { mutableStateOf("geral") }
    var pedido by rememberSaveable { mutableStateOf("") }      // vazio: o ano de agora
    val este = t.hoje.year.toString()
    val ano = pedido.ifEmpty { este }
    val l = remember(t, ano) { Historia.livro(t, ano) }
    fun ver(vararg f: Pair<String, String>) = cb.abrirBiblioteca(*f, ano = if (l.este) "" else ano)
    Rolagem(aba + ano, 26.dp) {
        Rotulo("Estatísticas", n = 32, titulo = true)
        if (t.jogos.isEmpty()) return@Rolagem Paragrafo("As suas estatísticas aparecem quando você adicionar o primeiro jogo.", n = 15)
        if (aba != "perpetuas") EscolhaDoAno(l.anos, ano) { pedido = if (it == este) "" else it; if (it != este && aba == "fila") aba = "geral" }      // os recordes não dependem do ano
        Abas(listOf(Escolha("geral", "Visão geral"), Escolha("jeito", "Seu jeito"), Escolha("generos", "Gêneros"), Escolha("consoles", "Consoles")) + (if (l.este) listOf(Escolha("fila", "Fila")) else emptyList()) + Escolha("infinitos", "Infinitos") + Escolha("perpetuas", "Perpétuas"), aba) { aba = it }
        when (aba) {
            "geral" -> {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) { Abertura(l.abertura?.titulo ?: "Nada anotado em $ano."); l.abertura?.texto?.let { if (it.isNotEmpty()) Paragrafo(it, n = 16) } }
                if (t.hoje.monthValue == 12 || !l.este) Botao("Retrospectiva $ano", "sparkles", Tipo.CONTORNO) { cb.ir(Pagina.RETROSPECTIVA, valor = ano) }
                l.passagem?.let { p -> TrechoDaTela(p.titulo, p.texto) { Fileira(borda = 0.dp) { for ((j, antes) in p.jogos) CapaDoJogo(j, 96.dp, antes, nome = false) } } }
                l.meses?.let { m -> TrechoDaTela(m.titulo, m.texto) { MesesComCapas(cb, m.meses) } }
                l.tempo?.let { x -> TrechoDaTela(x.titulo, x.texto) { TempoDosJogos(cb, x.linhas) } }
                l.posZeramento?.let { x -> TrechoDaTela(x.titulo, x.texto) { TempoDosJogos(cb, x.linhas) } }
                l.notas?.let { n -> TrechoDaTela(n.titulo, n.texto) {
                    Colunas(colunasDasNotas(l.jogos, n.comuns))
                    Rotulo("As suas maiores notas", Modifier.padding(top = 6.dp), 15, cor = cara.fraco)
                    Fileira(borda = 0.dp) { for (j in n.melhores) CapaDoJogo(j, 96.dp, "${j.nota} · ${nomeDaNota(j.nota)}", nome = false) }
                    Botao("Os seus favoritos", "heart", Tipo.FANTASMA, compacto = true) { cb.ir(Pagina.FAVORITOS) }
                } }
                l.adiante?.let { x -> TrechoDaTela(x.titulo, x.texto) { BarraDaBiblioteca(x.linhas) { ver("status" to it) }; if (l.fila.titulo.isNotEmpty()) Botao("Entender a fila", "arrow-right", Tipo.FANTASMA, compacto = true) { aba = "fila" } } }
            }
            "jeito" -> {
                val partes = listOfNotNull(l.duracaoNota, l.comecoAoFim, l.diaSemana, l.abandono)
                if (partes.isEmpty()) Paragrafo("$ano ainda tem poucos jogos zerados para mostrar o seu jeito de jogar.", n = 15)
                l.duracaoNota?.let { x -> TrechoDaTela(x.titulo, x.texto) { BarrasDosFatos(x.linhas) } }
                l.comecoAoFim?.let { x -> TrechoDaTela(x.titulo, x.texto) { BarrasDosFatos(x.linhas) } }
                l.diaSemana?.let { x -> TrechoDaTela(x.titulo, x.texto) { Colunas(x.linhas) } }
                l.abandono?.let { x -> TrechoDaTela(x.titulo, x.texto) { for (f in x.linhas) LinhaComCapa(cb, f.jogo!!, f.valor, if (f.extra.isNotEmpty()) "“${f.extra}”" else "") } }
            }
            "generos" -> {
                val g = l.generos ?: return@Rolagem Paragrafo("Nenhum jogo zerado com gênero em $ano.", n = 15)
                TrechoDaTela(g.titulo, g.texto) { TabelaDeBarras(g.linhas) { ver("status" to "played", "genre" to it) } }
                if (l.subgeneros.isNotEmpty()) TrechoDaTela("Por dentro de cada gênero", "Os subgêneros dos jogos que você zerou.") { for ((nome, s) in l.subgeneros) Column(verticalArrangement = Arrangement.spacedBy(8.dp)) { Rotulo(nome, n = 17, peso = Peso.MEIO); BarrasDosFatos(s) } }
            }
            "consoles" -> {
                l.consoles?.let { x -> TrechoDaTela(x.titulo, x.texto) { TabelaDeBarras(x.linhas) { ver("status" to "played", "console" to it) } } } ?: Paragrafo("Nenhum jogo zerado com console em $ano.", n = 15)
                l.dificuldade?.let { x -> TrechoDaTela(x.titulo, x.texto) { BarrasDosFatos(x.linhas) } }
            }
            "fila" -> Fila(cb, t.comFim, l)
            "infinitos" -> AbaInfinitos(cb, l)
            else -> AbaPerpetuas(cb, t.comFim)
        }
    }
}

/** Quanto tempo cada jogo tomou, com a capa. */
@Composable
private fun TempoDosJogos(cb: Cerebro, linhas: List<Fato>) {
    for (f in linhas) Row(if (f.jogo != null) Modifier.toque("Abrir ${f.nome}") { cb.abrirJogo(f.jogo!!.id) } else Modifier, Arrangement.spacedBy(14.dp), Alignment.CenterVertically) {
        if (f.jogo != null) Capa(f.jogo!!, Modifier.size(36.dp, 54.dp), 36.dp, 4.dp) else Spacer(Modifier.width(36.dp))
        Column(Modifier.weight(1f), Arrangement.spacedBy(4.dp)) {
            Rotulo(f.nome, n = 15, cor = if (f.destaque) cara.texto else cara.fraco)
            BarraFina(f.parte, f.valor, f.destaque)
            if (f.extra.isNotEmpty()) Rotulo(f.extra, n = 12, cor = cara.fraco)
        }
    }
}

/** Futebol, basquete e outros que não se zeram: os números são só deles. */
@Composable
private fun AbaInfinitos(cb: Cerebro, l: Livro) {
    val x = l.infinitos
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Abertura(x?.titulo ?: "Um lugar só para os jogos sem fim.", 30)
        Paragrafo(x?.texto ?: "Futebol, basquete e outros que não dá para zerar. Abra a página do jogo, toque em Editar e escolha a situação Infinito: ele sai das contas dos zerados e ganha os números dele aqui.", n = 15)
        if (x == null) Botao("Escolher na Biblioteca", "library-big", Tipo.CONTORNO) { cb.abrirBiblioteca() }
    }
    if (x == null) return
    TrechoDaTela(x.tempo.titulo, x.tempo.texto) { TempoDosJogos(cb, x.tempo.linhas) }
    x.meses?.let { m -> TrechoDaTela(m.titulo, m.texto) { Colunas(m.linhas.map { it.copy(valor = it.valor.ifEmpty { "0" }) }) } }
    x.jogatinas?.let { j -> TrechoDaTela(j.titulo, j.texto) { for (f in j.linhas) Column(verticalArrangement = Arrangement.spacedBy(2.dp)) { Rotulo(f.nome, n = 13, cor = cara.fraco); Rotulo(f.valor, n = 24, titulo = true); Rotulo(f.extra, n = 13, cor = cara.fraco, linhas = 2) } } }
}

@Composable
private fun Fila(cb: Cerebro, t: Tudo, l: Livro) {
    val c = cara
    val q = remember(t) { Resumos.numerosDaFila(t.jogos, t.hoje) }
    val s = remember(t) { Resumos.saldo(t, t.hoje) }
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Abertura(l.fila.titulo, 30)
        if (l.fila.texto.isNotEmpty()) Paragrafo(l.fila.texto, n = 15)
        if (q.fila > 0) Botao("Ver a fila na Biblioteca", "list", Tipo.FANTASMA, compacto = true) { cb.abrirBiblioteca("status" to "backlog") }
    }
    l.saldo?.let { x -> TrechoDaTela(x.titulo, x.texto) {
        Row(Modifier.fillMaxWidth().height(150.dp), Arrangement.spacedBy(8.dp), Alignment.Bottom) {
            for (m in s.meses) Column(Modifier.weight(1f), Arrangement.spacedBy(5.dp), Alignment.CenterHorizontally) {
                Row(horizontalArrangement = Arrangement.spacedBy(3.dp), verticalAlignment = Alignment.Bottom) {
                    for ((n, cor) in listOf(m.entrou to c.contexto, m.saiu to c.texto)) Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(3.dp)) { if (n > 0) Rotulo("$n", n = 12, cor = c.texto2); Spacer(Modifier.width(16.dp).height(if (n > 0) (4 + 92f * n / s.pico).dp else 2.dp).caixa(c, if (n > 0) cor else c.superficie3, raio = 3.dp)) }
                }
                Rotulo(m.nome, n = 12, cor = if (m.entrou + m.saiu > 0) c.texto2 else c.apagado)
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(18.dp)) { for ((nome, cor) in listOf("Entraram" to c.contexto, "Saíram" to c.texto)) Row(horizontalArrangement = Arrangement.spacedBy(7.dp), verticalAlignment = Alignment.CenterVertically) { Spacer(Modifier.size(9.dp).caixa(c, cor, raio = 3.dp)); Rotulo(nome, n = 13, cor = c.fraco) } }
    } }
    l.duracao?.let { x -> TrechoDaTela(x.titulo, x.texto) { BarrasDosFatos(x.linhas) } }
    if (q.maisAntigos.isNotEmpty()) TrechoDaTela("Quem espera há mais tempo", "Que tal dar uma chance a um deles?") { for (j in q.maisAntigos) LinhaComCapa(cb, j, haQuantoTempo(diasDesde(diaLocal(j.criado), cb.hoje)), j.console.orEmpty()) }
    if (q.consoles.size > 1) TrechoDaTela("Onde estão os jogos que esperam", "Contam os da fila e os desejados que têm console anotado.") { BarrasDosFatos(q.consoles.map { (nome, n) -> Fato(nome, "$n", n / q.consoles[0].second.toFloat(), n == q.consoles[0].second) }) }
}

/** Os recordes de todos os anos. Quem empata aparece junto; acima de cinco, o resto vem no "Ver todos". */
@Composable
private fun AbaPerpetuas(cb: Cerebro, t: Tudo) {
    val p = remember(t) { Historia.perpetuas(t) } ?: return
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) { Rotulo("Estatísticas Perpétuas", n = 16, cor = cara.fraco); Abertura(p.titulo, 30); Paragrafo(p.texto, n = 15) }
    for ((nome, l) in p.grupos) Column(verticalArrangement = Arrangement.spacedBy(26.dp)) {
        Column(verticalArrangement = Arrangement.spacedBy(18.dp)) { Risco(); Rotulo(nome, n = 22) }
        for (r in l) UmRecorde(cb, r)
    }
    remember(t) { Historia.anos(t.jogos) }?.let { x -> TrechoDaTela(x.titulo, x.texto) { TabelaDeBarras(x.linhas) } }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun UmRecorde(cb: Cerebro, r: Recorde) {
    var todos by remember(r) { mutableStateOf(false) }
    val escondidos = r.partes.sumOf { maxOf(0, it.jogos.size - 5) }
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Rotulo(r.nome, n = 14, cor = cara.fraco, linhas = 2)
        Rotulo(r.valor, n = 30, titulo = true)
        for (p in r.partes) Column(Modifier.padding(top = 6.dp), Arrangement.spacedBy(8.dp)) {
            if (p.nome.isNotEmpty()) Rotulo(p.nome, n = 15, cor = cara.texto2)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) { for (j in if (todos) p.jogos else p.jogos.take(5)) Capa(j, Modifier.size(62.dp, 93.dp).toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }, 62.dp, 4.dp, comNome = true) }
        }
        if (r.partes.size == 1 && r.texto != r.valor) Rotulo(r.texto, Modifier.padding(top = 4.dp), 15, cor = cara.texto2, linhas = 4)
        if (escondidos > 0) Botao(if (todos) "Mostrar menos" else "Ver todos (mais $escondidos)", if (todos) "chevron-up" else "chevron-down", Tipo.FANTASMA, compacto = true) { todos = !todos }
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
fun TelaRetrospectiva(cb: Cerebro, todos: Tudo, lugar: Lugar) {
    val t = todos.comFim
    val c = cara
    val ano = lugar.valor.ifEmpty { cb.hoje.year.toString() }
    val anterior = (ano.toInt() - 1).toString()
    val a = remember(t, ano) { Resumos.ano(t.jogos, t.rejogadas, ano) }
    val antes = remember(t, ano) { Resumos.ano(t.jogos, t.rejogadas, anterior).zerados.size }
    val tem = a.zerados.isNotEmpty() || a.comecados.isNotEmpty() || a.rejogadas.isNotEmpty() || a.abandonados.isNotEmpty() || a.cem.isNotEmpty()
    val h = remember(t, ano) { Historia.retrospectiva(ano, a.zerados.size, Ritmo.horasDoAno(t, ano).values.sum(), t.metas[ano.toInt()] ?: 0, antes) }
    val roda = remember(t, ano) { Ritmo.ano(t, ano.toInt()) }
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
        Column(Modifier.fillMaxWidth().drawWithContent { camada.record { drawRect(c.fundo); this@drawWithContent.drawContent() }; drawLayer(camada) }.padding(vertical = 8.dp), Arrangement.spacedBy(24.dp)) {
            Rotulo("Retrospectiva $ano", n = 20, cor = c.fraco)
            if (!tem) return@Column Painel { Paragrafo("Ainda não há jogos registrados em $ano. Quando você começar, zerar, abandonar ou rejogar um jogo, ele aparece aqui.") }
            val n = a.zerados.size
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) { Abertura(h.titulo); if (h.texto.isNotEmpty()) Paragrafo(h.texto, n = 16) }
            for (par in listOf(listOf((a.media?.let { numeroComVirgula(it) } ?: "–") to (a.media?.let { "nota média, ${nomeDaNota(arredondar(it).toInt()).lowercase()}" } ?: "sem notas ainda"), "${a.comecados.size}" to (if (a.comecados.size == 1) "jogo começado" else "jogos começados")),
                listOf("${a.abandonados.size}" to (if (a.abandonados.size == 1) "jogo abandonado" else "jogos abandonados"), "${a.cem.size}" to (if (a.cem.size == 1) "jogo com 100%" else "jogos com 100%"))))
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) { for ((valor, nome) in par) Column(Modifier.weight(1f)) { Rotulo(valor, n = 26, titulo = true); Rotulo(nome, n = 14, cor = c.fraco) } }
            val pico = a.meses.max()
            val fortes = a.meses.indices.filter { pico > 0 && a.meses[it] == pico }
            val nomes = fortes.map { MESES[it] }
            TrechoDaTela(if (fortes.isEmpty()) "Nenhum jogo zerado neste ano ainda." else if (fortes.size > 1) "Seus meses mais intensos foram ${juntarPalavras(nomes)}, com ${plural(pico, "jogo zerado", "jogos zerados")} em cada." else "Seu mês mais intenso foi ${nomes[0]}, com ${plural(pico, "jogo zerado", "jogos zerados")}.") {
                Colunas(a.meses.mapIndexed { i, q -> Fato(MESES_CURTOS[i], "$q", if (pico > 0) q / pico.toFloat() else 0f, i in fortes) })
            }
            if (roda.titulo.isNotEmpty()) TrechoDaTela(roda.titulo, "Cada traço é um dia de $ano: quanto mais comprido, mais horas." + if (roda.hoje >= 0) " Hoje está em coral." else "") { Roda(roda) }
            melhores.firstOrNull()?.let { j ->
                Painel("Melhor do ano", "star") {
                    Row(horizontalArrangement = Arrangement.spacedBy(14.dp)) {
                        Capa(j, Modifier.size(100.dp, 150.dp), 100.dp, comNome = true)
                        Column(Modifier.weight(1f), Arrangement.spacedBy(8.dp)) { Rotulo(j.nome, n = 21, titulo = true, linhas = 4); Nota(j.nota, comNome = true); Paragrafo("zerado em ${dataParaLer(j.terminou)}" + if (j.tempo.isNotEmpty()) " · ${j.tempo}" else "", cor = c.fraco) }
                    }
                }
                Painel("Top 5 do ano", "trophy") {
                    melhores.take(5).forEachIndexed { i, x -> Row(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.CenterVertically) { Rotulo("${i + 1}.", n = 17, peso = Peso.FORTE, cor = c.fraco); Capa(x, Modifier.size(30.dp, 45.dp), 30.dp, 5.dp); Rotulo(x.nome, Modifier.weight(1f), peso = Peso.MEIO, linhas = 2); Nota(x.nota) } }
                }
            }
            if (n > 0) Painel("Momentos", "flag") {
                val semana = Resumos.maisComuns(a.zerados.mapNotNull { lerDia(it.terminou)?.dayOfWeek?.value }, 1).firstOrNull()
                val frases = listOfNotNull(a.primeiro?.let { "Primeiro zerado: ${it.nome} (${dataParaLer(it.terminou)})" }, a.ultimo?.let { "Último zerado: ${it.nome} (${dataParaLer(it.terminou)})" },
                    a.maisLongo?.let { "O mais longo: ${it.nome} (${it.tempo})" }, a.maisCurto?.let { "O mais curto: ${it.nome} (${it.tempo})" },
                    semana?.let { "Você zerou mais jogos ${DIAS_DA_SEMANA[it.first - 1]} (${plural(it.second, "jogo", "jogos")})." }, a.consoles.firstOrNull()?.let { "Console dos zerados: ${it.first}." }, a.generos.firstOrNull()?.let { "Gênero que mais zerou: ${it.first}." })
                for (f in frases) Paragrafo(f)
            }
            if (a.generos.isNotEmpty()) Painel("Gêneros do ano", "tags") { BarrasDosFatos(a.generos.map { (g, q) -> Fato(g, "$q", q.toFloat() / a.generos[0].second, q == a.generos[0].second) }) }
            if (a.consoles.isNotEmpty()) Painel("Onde você jogou", "gamepad-2") { BarrasDosFatos(a.consoles.map { (g, q) -> Fato(g, "$q", q.toFloat() / a.consoles[0].second, q == a.consoles[0].second) }) }
            val capas = a.zerados.reversed().take(18)
            if (capas.isNotEmpty()) Painel(if (n > capas.size) "Os últimos ${capas.size} que você zerou" else "Tudo o que você zerou", "circle-check") {
                FlowRow(horizontalArrangement = Arrangement.spacedBy(7.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) { for (j in capas) Capa(j, Modifier.size(48.dp, 72.dp), 48.dp, 6.dp, comNome = true) }
            }
            Row(Modifier.align(Alignment.End), Arrangement.spacedBy(7.dp), Alignment.CenterVertically) { Rotulo("Masterizando Games", n = 13, cor = c.fraco) }
        }
        val memorias = a.zerados.filter { !it.opiniao.isNullOrBlank() }.sortedByDescending { it.opiniao!!.length }.take(4)
        if (memorias.isNotEmpty()) Painel("Memórias", "pen-line") {
            Paragrafo("Trechos das suas opiniões sobre os jogos que você zerou neste ano. Não entram na imagem.", n = 13, cor = c.fraco)
            for (j in memorias) Column(Modifier.toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }, Arrangement.spacedBy(3.dp)) { val x = limpo(j.opiniao); Paragrafo("“${x.take(320)}${if (x.length > 320) "…" else ""}”", n = 15, cor = c.texto); Rotulo("— ${j.nome}" + if (j.nota != null) " · ${j.nota}" else "", n = 13, cor = c.fraco) }
        }
    }
}
