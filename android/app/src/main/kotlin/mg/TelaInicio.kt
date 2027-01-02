package mg

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import mg.nucleo.*

@Composable
fun TelaInicio(cb: Cerebro, todos: Tudo) {
    if (todos.jogos.isEmpty()) return Vazio(cb)
    val t = todos.comFim      // os infinitos têm a seção deles, e não entram em mais nada daqui
    val infinitos = remember(todos) { Infinitos.doInicio(todos) }
    val g = cb.gostos
    fun mostra(s: String) = s !in g.escondidas
    val parados = remember(t, cb.hoje) { Resumos.parados(t.jogos, cb.hoje) }
    val jogando = remember(t, parados) { val fora = parados.mapTo(HashSet()) { it.first.id }; t.jogos.filter { it.situacao == "playing" && it.id !in fora }.sortedWith(compareByDescending<Jogo> { it.mudado }.thenByDescending { it.id }) }
    val doTopo = jogando.firstOrNull { it.id == cb.contagem?.jogo } ?: jogando.firstOrNull()
    val este = t.hoje.year.toString()
    val ano = remember(t) { Resumos.ano(t.jogos, t.rejogadas, este) }
    val onda = remember(t) { Ritmo.ano(t, t.hoje.year) }
    Column(Modifier.fillMaxSize().rolar()) {
        if (mostra("playing")) Destaque(cb, doTopo)
        Column(Modifier.padding(horizontal = 16.dp).padding(top = 28.dp, bottom = 34.dp), Arrangement.spacedBy(36.dp)) {
            val outros = jogando.filter { it !== doTopo }
            if (mostra("playing") && outros.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
                Secao("Também jogando", if (outros.size > 1) "${outros.size} jogos" else "")
                for (j in outros) key(j.id) { OutroJogo(cb, j) }
            }
            if (mostra("endless") && infinitos.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
                Secao("Infinitos", if (infinitos.size > 1) "${infinitos.size} jogos" else "", if (infinitos.size > 4) "Ver todos" else "", "list") { cb.abrirBiblioteca("status" to INFINITO) }
                for (x in infinitos.take(4)) key(x.jogo.id) { UmInfinito(cb, x, este) }
            }
            if (mostra("year")) { Onda(onda); MetaAno(cb, ano) }
            if (mostra("queue")) Proximos(cb, t)
            if (mostra("stalled") && parados.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Secao("Parados", "Em “Jogando” há mais de dois meses sem novidade. Ainda vale?")
                for ((j, dias) in parados) Parado(cb, j, dias)
            }
            if (mostra("favorites")) Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                val f = t.favoritos.entries.sortedBy { it.key }.mapNotNull { (p, id) -> todos.porId[id]?.let { p to it } }
                Secao("Favoritos", if (f.isEmpty()) "Os jogos da sua vida, em ordem" else "", if (f.isEmpty()) "Escolher favoritos" else "Organizar", "heart") { cb.ir(Pagina.FAVORITOS) }
                if (f.isNotEmpty()) Fileira(borda = 0.dp) { for ((p, j) in f) CapaDoJogo(j, if (p == 1) 118.dp else 96.dp, nome = false) { LugarNoTop(p) } }
            }
            val cem = remember(t) { t.jogos.filter { it.cem && (it.cemEm?.take(4) ?: este) == este }.sortedWith(compareByDescending<Jogo> { it.cemEm.orEmpty() }.thenByDescending { it.nome }) }
            if (mostra("hundred") && cem.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Secao("Vitrine do 100%", plural(cem.size, "jogo completo", "jogos completos"), "Ver todos", "list") { cb.abrirBiblioteca("hundred" to "sim") }
                Fileira(borda = 0.dp) { for (j in cem.take(8)) CapaDoJogo(j, 96.dp, nome = false) }
            }
            val zerados = remember(t) { t.jogos.filter { it.situacao == "played" && it.terminou?.take(4) == este }.sortedWith(compareByDescending<Jogo> { it.terminou }.thenByDescending { it.mudado }).take(8) }
            if (mostra("recent") && zerados.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Secao("Últimos zerados", remember(t) { Historia.ultimoZerado(t.jogos.filter { it.terminou?.take(4) == este }, t.hoje) }, "Ver todos", "list") { cb.abrirBiblioteca("status" to "played", "sort" to "finished") }
                Fileira(borda = 0.dp) { for (j in zerados) CapaDoJogo(j, 100.dp, dataParaLer(j.terminou), nota = true) }
            }
            val opinioes = remember(t) { t.jogos.filter { it.opiniao != null && (it.situacao == "playing" || (it.situacao in DATA_AUTOMATICA && it.terminou?.take(4) == este)) }.sortedWith(compareByDescending<Jogo> { it.terminou ?: it.comecou ?: "" }.thenByDescending { it.mudado }).take(3) }
            if (mostra("reviews") && opinioes.isNotEmpty()) Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Secao("Últimas opiniões")
                for (j in opinioes) Row(Modifier.fillMaxWidth().toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }.padding(vertical = 4.dp), Arrangement.spacedBy(12.dp)) {
                    Capa(j, Modifier.size(44.dp, 66.dp), 44.dp, 6.dp)
                    Column(Modifier.weight(1f), Arrangement.spacedBy(5.dp)) {
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) { Rotulo(j.nome, Modifier.weight(1f), peso = Peso.FORTE); Nota(j.nota) }
                        Rotulo(limpo(j.opiniao).take(320), n = 14, cor = cara.texto2, linhas = 3, linha = 1.1f)
                    }
                }
            }
            val doAno = remember(todos) { Historia.livro(todos, este) }
            if (mostra("scores")) doAno.notas?.let { n -> TrechoDaTela(n.titulo, n.texto) { Colunas(colunasDasNotas(doAno.jogos, n.comuns)) } }
            if (mostra("genres")) doAno.generos?.let { g -> TrechoDaTela(g.titulo, g.texto) { TabelaDeBarras(g.linhas.take(6)) { cb.abrirBiblioteca("status" to "played", "genre" to it) } } }
            if (mostra("activity")) Painel("Atividade", "activity") { MapaDeAtividade(t, cb) }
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
private fun Destaque(cb: Cerebro, j: Jogo?) = Column(Modifier.padding(horizontal = 16.dp).padding(top = 20.dp).fillMaxWidth(), Arrangement.spacedBy(16.dp)) {
    val c = cara
    if (j == null) {
        Rotulo("Nada em andamento", n = 30, titulo = true, linhas = 2)
        Paragrafo("Comece um jogo dos próximos ou deixe o sorteio escolher.", n = 15)
        Botao("O que jogar agora", "dices", Tipo.PRIMARIO) { cb.janela = Janela.Sugerir }
        return@Column
    }
    val meu = cb.contagem?.jogo == j.id
    val contando = meu && cb.contagem?.contando == true
    Row(Modifier.toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }, Arrangement.spacedBy(18.dp)) {
        Capa(j, Modifier.size(124.dp, 186.dp), 124.dp, comNome = true)
        Column(Modifier.weight(1f), Arrangement.spacedBy(6.dp)) {
            Rotulo("Em andamento" + (j.console?.let { ", $it" } ?: ""), n = 13, cor = c.fraco)
            Rotulo(j.nome, n = if (j.nome.length > 26) 22 else 27, peso = Peso.FINO, linhas = 4, linha = 1.15f)
            Rotulo(if (meu) horaExata(cb.segundos) else j.tempo.ifEmpty { "0h" }, n = 36, titulo = true, cor = if (contando) c.agora else c.texto)
            if (j.progresso >= 0) Progresso(j.progresso / 100f, Modifier.padding(vertical = 4.dp))
            val desde = diasDesde(j.comecou, cb.hoje)
            val linha = if (j.progresso >= 0) "${j.progresso}% de " + j.duracaoEstimada.removePrefix("≈ ") else if (meu && j.tempo.isNotEmpty()) "Já tinha ${j.tempo} de jogo" else if (desde != null && desde >= 0) "começou ${haQuantoTempo(desde)}" else ""
            if (linha.isNotEmpty()) Rotulo(linha, n = 13, cor = c.fraco, linhas = 2)
        }
    }
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        BotoesDoCronometro(j.id, destaque = true, compacto = false)
        if (!meu) Botao("Zerei!", "flag") { cb.zerei(j.id) }
        Botao(icone = "ellipsis", tipo = Tipo.FANTASMA, dica = "Ações rápidas") { cb.janela = Janela.Acoes(j.id) }
    }
}

// ---------- A meta ----------
/** A frase, e uma bolinha por jogo zerado, com a meta marcada. */
@Composable
private fun MetaAno(cb: Cerebro, a: Resumos.Ano) {
    val c = cara
    val meta = cb.gostos.meta
    val n = a.zerados.size
    val frase = Historia.metaDoAno(n, meta, cb.hoje).ifEmpty { "${plural(n, "jogo zerado", "jogos zerados")} em ${a.ano}." }
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Rotulo(frase, n = 21, linhas = 4, linha = 1.2f)
        val pontos = maxOf(meta, n)
        if (meta > 0) Canvas(Modifier.fillMaxWidth().height(24.dp).semantics { contentDescription = "$n de $meta" }) {
            val raio = 4.dp.toPx()
            val passo = if (pontos > 1) (size.width - 2 * raio) / (pontos - 1) else 0f
            val y = 6.dp.toPx()
            drawLine(c.linha, Offset(raio, y), Offset(size.width - raio, y), 1.dp.toPx())
            if (n > 0) drawLine(c.texto, Offset(raio, y), Offset(raio + passo * (n - 1), y), 1.5.dp.toPx())
            if (pontos <= 60) for (i in 0 until pontos) { val r = minOf(raio, passo.let { if (it > 0) it * .42f else raio }); val o = Offset(raio + i * passo, y); drawCircle(if (i < n) c.texto else c.fundo, r, o); if (i >= n) drawCircle(c.apagado, r, o, style = Stroke(1.dp.toPx())) }
            if (n > meta) { val x = raio + (meta - 1) * passo; drawLine(c.fraco, Offset(x, y + 7.dp.toPx()), Offset(x, y + 16.dp.toPx()), 1.dp.toPx()) }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            if (meta > 0) Rotulo("$n de $meta", Modifier.padding(end = 4.dp), 17, Peso.MEIO)
            Botao(if (meta > 0) "Mudar a meta" else "Definir meta", "target", Tipo.FANTASMA, compacto = true) { cb.janela = Janela.Meta }
            if (cb.hoje.monthValue == 12) Botao("Retrospectiva", "calendar-days", Tipo.FANTASMA, compacto = true) { cb.ir(Pagina.RETROSPECTIVA) }
        }
    }
}

/** Os outros jogos em andamento: capa, nome, tempo e o botão de iniciar. Quem inicia vai para o alto. */
@Composable
private fun OutroJogo(cb: Cerebro, j: Jogo) = Row(Modifier.fillMaxWidth().toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }, Arrangement.spacedBy(16.dp)) {
    Capa(j, Modifier.size(70.dp, 105.dp), 70.dp, comNome = true)
    Column(Modifier.weight(1f).heightIn(min = 105.dp), Arrangement.spacedBy(3.dp)) {
        Rotulo(j.nome, n = 16, cor = cara.texto2)
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Rotulo(j.tempo.ifEmpty { "0h" }, Modifier.alignByBaseline(), 24, titulo = true)
            val desde = diasDesde(j.comecou, cb.hoje)
            Rotulo(if (j.progresso >= 0) "${j.progresso}% de ${j.duracaoEstimada.removePrefix("≈ ")}" else if (desde != null && desde >= 0) "começou ${haQuantoTempo(desde)}" else "", Modifier.alignByBaseline(), 13, cor = cara.fraco)
        }
        Spacer(Modifier.weight(1f))
        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
            BotoesDoCronometro(j.id)
            Botao(icone = "ellipsis", tipo = Tipo.FANTASMA, dica = "Ações rápidas de ${j.nome}", compacto = true) { cb.janela = Janela.Acoes(j.id) }
        }
    }
}

/** Um jogo sem fim: o tempo deste ano e quando foi a última vez. Com o cronômetro ligado nele, a contagem. */
@Composable
private fun UmInfinito(cb: Cerebro, x: Infinitos.NoInicio, ano: String) = Row(Modifier.fillMaxWidth().toque("Abrir ${x.jogo.nome}") { cb.abrirJogo(x.jogo.id) }, Arrangement.spacedBy(16.dp)) {
    val j = x.jogo
    val meu = cb.contagem?.jogo == j.id
    Capa(j, Modifier.size(70.dp, 105.dp), 70.dp, comNome = true)
    Column(Modifier.weight(1f).heightIn(min = 105.dp), Arrangement.spacedBy(3.dp)) {
        Rotulo(j.nome, n = 16, cor = cara.texto2)
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Rotulo(if (meu) horaExata(cb.segundos) else x.esteAno, Modifier.alignByBaseline(), 24, titulo = true, cor = if (meu && cb.contagem?.contando == true) cara.agora else cara.texto)
            Rotulo(if (meu) "nesta jogatina" else "em $ano" + if (x.quando.isNotEmpty()) ", ${x.quando}" else "", Modifier.alignByBaseline(), 13, cor = cara.fraco)
        }
        Spacer(Modifier.weight(1f))
        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
            BotoesDoCronometro(j.id)
            Botao(icone = "ellipsis", tipo = Tipo.FANTASMA, dica = "Ações rápidas de ${j.nome}", compacto = true) { cb.janela = Janela.Acoes(j.id) }
        }
    }
}

// ---------- Próximos ----------
fun Modifier.tracejado(c: Cara, cor: Color) = drawBehind { drawPath(c.contorno(5.dp.toPx(), 1f, 1f, size.width - 2, size.height - 2), cor, style = Stroke(1.dp.toPx(), pathEffect = PathEffect.dashPathEffect(floatArrayOf(7.dp.toPx(), 5.dp.toPx())))) }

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
                    Rotulo("${i + 1}", Modifier.align(Alignment.TopStart).padding(5.dp).caixa(c, Color(0xd9000000), raio = 6.dp).padding(horizontal = 8.dp, vertical = 3.dp), 13, Peso.FORTE)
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
private fun Parado(cb: Cerebro, j: Jogo, dias: Int) = Column(Modifier.fillMaxWidth().padding(vertical = 4.dp), Arrangement.spacedBy(10.dp)) {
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
fun BoxScope.LugarNoTop(p: Int) = Box(Modifier.align(Alignment.TopStart).padding(5.dp).caixa(cara, Color(0xd9000000), raio = 6.dp).padding(horizontal = 7.dp, vertical = 3.dp)) {
    if (p == 1) Icone("crown", cara.texto, 14.dp) else Rotulo("$p", n = 13, peso = Peso.FORTE, cor = Color.White)
}
