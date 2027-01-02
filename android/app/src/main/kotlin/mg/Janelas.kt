package mg

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import java.time.LocalDate
import mg.nucleo.*

/** As janelas que se abrem por cima de qualquer tela. */
sealed interface Janela {
    data class Acoes(val jogo: Long) : Janela
    data class Zerar(val jogo: Long) : Janela
    data class Anotar(val jogo: Long) : Janela
    data class Abandonar(val jogo: Long) : Janela
    data class Finalizar(val jogo: Long) : Janela
    data class Concluir(val depois: Janela? = null) : Janela
    data class Corrigir(val jogatina: Jogatina) : Janela
    data class Rejogar(val jogo: Long, val rejogada: Rejogada? = null) : Janela
    data class MudarVarios(val jogos: List<Long>, val depois: () -> Unit) : Janela
    data class Escolher(val titulo: String, val subtitulo: String, val onde: String, val vazio: String, val escolhido: (Jogo) -> Unit) : Janela
    data class Confirmar(val titulo: String, val texto: String, val sim: String, val perigo: Boolean = false, val fazer: () -> Unit) : Janela
    data class PreviaDaPlanilha(val previa: Cerebro.Previa) : Janela
    data object Sobrou : Janela
    data object Sugerir : Janela
    data object Meta : Janela
    data object Limpar : Janela
}

/** Zerar ou abandonar com o cronômetro ligado neste jogo: primeiro o tempo é guardado, para entrar no total. */
fun Cerebro.zerei(jogo: Long) = terminou(jogo, Janela.Zerar(jogo))
fun Cerebro.abandonei(jogo: Long) = terminou(jogo, Janela.Abandonar(jogo))
fun Cerebro.finalizei(jogo: Long) = terminou(jogo, Janela.Finalizar(jogo))
private fun Cerebro.terminou(jogo: Long, seguinte: Janela) { if (contagem?.jogo == jogo) pausar { janela = Janela.Concluir(seguinte) } else janela = seguinte }
fun Cerebro.concluirCronometro() = pausar { janela = Janela.Concluir() }

/** Uma janela por cima da tela, com rolagem quando não cabe. */
@Composable
fun Folha(titulo: String, fechar: () -> Unit, subtitulo: String = "", fechaFora: Boolean = true, rola: Boolean = true, rodape: (@Composable ColumnScope.() -> Unit)? = null, conteudo: @Composable ColumnScope.() -> Unit) {
    Dialog(fechar, DialogProperties(dismissOnClickOutside = false, usePlatformDefaultWidth = false, decorFitsSystemWindows = false)) {
        val c = cara
        Box(Modifier.fillMaxSize().clickable(null, null) { if (fechaFora) fechar() }.systemBarsPadding().imePadding().padding(14.dp), Alignment.Center) {
            Column(Modifier.widthIn(max = 560.dp).fillMaxWidth().caixa(c, c.superficie, c.linha2, raio = 18.dp).clickable(null, null) {}.padding(18.dp), Arrangement.spacedBy(14.dp)) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Column(Modifier.weight(1f), Arrangement.spacedBy(5.dp)) {
                        Rotulo(titulo, n = 21, titulo = true, linhas = 3)
                        if (subtitulo.isNotEmpty()) Paragrafo(subtitulo, cor = c.fraco)
                    }
                    Botao(icone = "x", tipo = Tipo.FANTASMA, dica = "Fechar", compacto = true, aoTocar = fechar)
                }
                Column(Modifier.weight(1f, fill = false).then(if (rola) Modifier.verticalScroll(rememberScrollState()) else Modifier), Arrangement.spacedBy(14.dp), content = conteudo)
                rodape?.invoke(this)
            }
        }
    }
}

@Composable
fun ColumnScope.Rodape(sim: String, icone: String = "check", tipo: Tipo = Tipo.PRIMARIO, ligado: Boolean = true, nao: String = "Cancelar", fechar: () -> Unit, antes: (@Composable RowScope.() -> Unit)? = null, fazer: () -> Unit) {
    Botao(sim, icone, tipo, Modifier.fillMaxWidth(), ligado = ligado, aoTocar = fazer)
    Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(8.dp)) { antes?.invoke(this); Botao(nao, tipo = Tipo.FANTASMA, m = Modifier.weight(1f), aoTocar = fechar) }
}

@Composable
fun MostrarJanela(cb: Cerebro) {
    val j = cb.janela ?: return
    val t = cb.tudo ?: return
    val fechar = { if (cb.janela === j) cb.janela = null }
    fun jogo(id: Long) = t.porId[id].also { if (it == null) fechar() }
    when (j) {
        is Janela.Acoes -> jogo(j.jogo)?.let { Acoes(cb, it, fechar) }
        is Janela.Zerar -> jogo(j.jogo)?.let { Zerar(cb, t, it, fechar) }
        is Janela.Finalizar -> jogo(j.jogo)?.let { Finalizar(cb, t, it, fechar) }
        is Janela.Abandonar -> jogo(j.jogo)?.let { Abandonar(cb, it, fechar) }
        is Janela.Anotar -> jogo(j.jogo)?.let { Anotar(cb, it, fechar) }
        is Janela.Concluir -> Concluir(cb, j.depois, fechar)
        is Janela.Corrigir -> Corrigir(cb, j.jogatina, fechar)
        is Janela.Rejogar -> jogo(j.jogo)?.let { Rejogar(cb, it, j.rejogada, fechar) }
        is Janela.MudarVarios -> MudarVarios(cb, j, fechar)
        is Janela.Escolher -> Escolher(cb, j, fechar)
        is Janela.Confirmar -> Folha(j.titulo, fechar, rodape = { Rodape(j.sim, if (j.perigo) "trash-2" else "check", if (j.perigo) Tipo.PERIGO else Tipo.PRIMARIO, fechar = fechar) { fechar(); j.fazer() } }) { Paragrafo(j.texto, n = 15) }
        is Janela.PreviaDaPlanilha -> PreviaDaPlanilha(cb, j.previa, fechar)
        Janela.Sobrou -> Sobrou(cb, fechar)
        Janela.Sugerir -> Sugerir(cb, t, fechar)
        Janela.Meta -> MetaDoAno(cb, fechar)
        Janela.Limpar -> Limpar(cb, fechar)
    }
}

@Composable
private fun Acoes(cb: Cerebro, j: Jogo, fechar: () -> Unit) = Folha(j.nome, fechar) {
    ComNome("Situação") { Situacoes(j.situacao) { if (it != j.situacao) cb.salvar(j.id, "status" to it) } }
    if (j.situacao == "played" || j.situacao == "dropped" || j.infinito || j.nota != null) ComNome("Nota") { Notas(j.nota) { cb.salvar(j.id, "score" to it?.toString()) } }
    if (j.situacao == "played" || j.cem) Interruptor("Fiz 100%", j.cem, dourado = true) { cb.salvar(j.id, "hundred" to if (it) "1" else "0") }
    if (j.naFila) {
        ComNome("Vontade de jogar") { Segmentos(VONTADES_COM_ICONE, j.vontade.orEmpty()) { cb.salvar(j.id, "interest" to it) } }
        if (j.fila > 0) Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Botao("Jogar antes", "arrow-left", m = Modifier.weight(1f), ligado = j.fila > 1) { cb.moverNaFila(j.id, -1) }
            Botao("Jogar depois", "arrow-right", m = Modifier.weight(1f)) { cb.moverNaFila(j.id, 1) }
        }
        Botao(if (j.fila > 0) "Tirar dos próximos (${j.fila}º)" else "Colocar nos próximos", if (j.fila > 0) "list-x" else "list-plus", m = Modifier.fillMaxWidth()) { if (j.fila > 0) cb.sairDaFila(j.id) else cb.entrarNaFila(j.id) }
        Botao("Começar a jogar", "play", Tipo.PRIMARIO, Modifier.fillMaxWidth()) { fechar(); cb.mudarSituacao(j.id, "playing") }
    }
    if (j.situacao == "played") Botao("Anotar pós-zeramento", "clock", m = Modifier.fillMaxWidth()) { cb.janela = Janela.Anotar(j.id) }
    if (j.infinito && !j.finalizado) Botao("Finalizar", "circle-check", m = Modifier.fillMaxWidth()) { cb.finalizei(j.id) }
    if (j.situacao == "playing" || (j.infinito && !j.finalizado)) Botao("Anotar tempo", "clock", m = Modifier.fillMaxWidth()) { cb.janela = Janela.Anotar(j.id) }
    if (j.situacao == "playing") {
        Botao("Zerei este jogo", "circle-check", Tipo.PRIMARIO, Modifier.fillMaxWidth()) { cb.zerei(j.id) }
    }
    Botao("Abrir a página do jogo", "external-link", m = Modifier.fillMaxWidth()) { fechar(); cb.abrirJogo(j.id) }
}

// ---------- Tempo e data ----------
class PartesDoTempo(segundos: Long? = null) {
    var h by mutableStateOf(""); var m by mutableStateOf(""); var s by mutableStateOf("")
    init { por(segundos) }
    fun por(x: Long?) { if (x == null || x == 0L) { h = ""; m = ""; s = "" } else { h = "${x / 3600}"; m = "${x % 3600 / 60}".padStart(2, '0'); s = "${x % 60}".padStart(2, '0') } }
    val vazio get() = listOf(h, m, s).all { (it.toLongOrNull() ?: 0) == 0L }
    /** Como o texto que as regras entendem: 12:34:56, ou vazio. */
    val texto get() = if (vazio) "" else "${h.ifEmpty { "0" }}:${m.ifEmpty { "0" }}:${s.ifEmpty { "0" }}"
}

@Composable
fun CampoTempo(p: PartesDoTempo, nome: String, aoSair: () -> Unit = {}) = Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(6.dp), Alignment.CenterVertically) {
    val focados = remember { mutableSetOf<Int>() }
    fun so(t: String, n: Int) = t.filter { it in '0'..'9' }.take(n)
    @Composable fun RowScope.parte(i: Int, valor: String, dica: String, n: Int, por: (String) -> Unit) =
        Campo(valor, { por(so(it, n)) }, Modifier.weight(1f), dica, "$nome, $dica", teclado = KeyboardType.Number, meio = true, errado = n == 2 && (valor.toIntOrNull() ?: 0) > 59, aoFocar = { f -> if (f) focados += i else if (focados.remove(i)) aoSair() })
    parte(0, p.h, "horas", 5) { p.h = it }
    Rotulo(":", n = 18, cor = cara.fraco)
    parte(1, p.m, "min", 2) { p.m = it }
    Rotulo(":", n = 18, cor = cara.fraco)
    parte(2, p.s, "seg", 2) { p.s = it }
}

@Composable
fun CampoData(valor: String, aoMudar: (String) -> Unit, nome: String, m: Modifier = Modifier, comHoje: Boolean = true, aoConfirmar: (String) -> Unit = {}) {
    var calendario by remember { mutableStateOf(false) }
    var focado by remember { mutableStateOf(false) }
    val hoje = cerebro.hoje
    fun arrumar(t: String) = try { dataParaLer(lerData(t, hoje)) } catch (e: Invalido) { t }
    fun por(d: LocalDate) { val t = dataParaLer(d.toString()); aoMudar(t); aoConfirmar(t) }
    Row(m.fillMaxWidth(), Arrangement.spacedBy(6.dp), Alignment.CenterVertically) {
        Campo(valor, aoMudar, Modifier.weight(1f), "dd/mm/aaaa", "$nome, dia, mês e ano", limite = 12, teclado = KeyboardType.Number, aoFocar = { f -> if (focado && !f) { val t = arrumar(valor); if (t != valor) aoMudar(t); aoConfirmar(t) }; focado = f })
        Botao(icone = "calendar", dica = "Escolher no calendário") { calendario = true }
        if (comHoje) Botao("Hoje", tipo = Tipo.FANTASMA) { por(hoje) }
    }
    if (calendario) Calendario(try { lerDia(lerData(valor, hoje)) } catch (e: Invalido) { null } ?: hoje, hoje, nome, { calendario = false }) { calendario = false; por(it) }
}

@Composable
private fun Calendario(inicio: LocalDate, hoje: LocalDate, titulo: String, fechar: () -> Unit, escolher: (LocalDate) -> Unit) {
    var mes by remember { mutableStateOf(inicio.withDayOfMonth(1)) }
    val c = cara
    Folha(titulo, fechar) {
        Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(2.dp), Alignment.CenterVertically) {
            Botao(icone = "chevrons-left", tipo = Tipo.FANTASMA, dica = "Ano anterior", compacto = true) { mes = mes.minusYears(1) }
            Botao(icone = "chevron-left", tipo = Tipo.FANTASMA, dica = "Mês anterior", compacto = true) { mes = mes.minusMonths(1) }
            Rotulo("${MESES[mes.monthValue - 1].replaceFirstChar { it.uppercase() }} de ${mes.year}", Modifier.weight(1f), 15, Peso.FORTE, meio = true)
            Botao(icone = "chevron-right", tipo = Tipo.FANTASMA, dica = "Mês seguinte", compacto = true) { mes = mes.plusMonths(1) }
            Botao(icone = "chevrons-right", tipo = Tipo.FANTASMA, dica = "Ano seguinte", compacto = true) { mes = mes.plusYears(1) }
        }
        Row(Modifier.fillMaxWidth()) { for (d in listOf("dom", "seg", "ter", "qua", "qui", "sex", "sáb")) Rotulo(d, Modifier.weight(1f), 12, cor = c.fraco, meio = true) }
        val primeiro = mes.minusDays((mes.dayOfWeek.value % 7).toLong())
        Column { for (s in 0 until 6) Row(Modifier.fillMaxWidth()) { for (d in 0 until 7) {
            val dia = primeiro.plusDays(s * 7L + d)
            Box(Modifier.weight(1f).height(40.dp).padding(2.dp).caixa(c, if (dia == inicio) c.superficie3 else if (dia == hoje) c.acentoSuave else Color.Transparent, raio = 6.dp).toque(dataParaLer(dia.toString())) { escolher(dia) }, Alignment.Center) {
                Rotulo("${dia.dayOfMonth}", n = 14, cor = if (dia.monthValue == mes.monthValue) c.texto else c.apagado)
            }
        } } }
    }
}

@Composable
private fun Zerar(cb: Cerebro, t: Tudo, j: Jogo, fechar: () -> Unit) {
    var fim by remember { mutableStateOf(dataParaLer(j.terminou ?: cb.hoje.toString())) }
    val tempo = remember { PartesDoTempo(j.segundos) }
    var nota by remember { mutableStateOf(j.nota) }
    var cem by remember { mutableStateOf(j.cem) }
    var condicao by remember { mutableStateOf(j.conclusao.orEmpty()) }
    var opiniao by remember { mutableStateOf(j.opiniao.orEmpty()) }
    Folha("Você zerou ${j.nome}?", fechar, "Confira os dados e salve. Dá para mudar tudo depois, na página do jogo.", fechaFora = false, rodape = {
        Rodape("Marcar como zerado", "circle-check", fechar = fechar) {
            cb.fazer<Salvo>(depois = { fechar(); cb.aviso("ok", "“${j.nome}” zerado. É o seu ${cb.tudo?.jogos?.count { x -> x.situacao == "played" }}º jogo zerado!", "Abrir") { cb.abrirJogo(j.id) } }) { it.salvar(j.id, mapOf("status" to "played", "finished_on" to fim, "playtime" to tempo.texto, "score" to nota?.toString(), "completion" to condicao.trim(), "hundred" to if (cem) "1" else "0", "review" to opiniao)) }
        }
    }) {
        ComNome("Finalizado em") { CampoData(fim, { fim = it }, "Finalizado em") }
        ComNome("Tempo jogado (horas : minutos : segundos)") { CampoTempo(tempo, "Tempo jogado") }
        ComNome("Nota") { Notas(nota) { nota = it } }
        ComNome("Condição de zeramento") { CampoCondicao(t, condicao, { condicao = it }) }
        Interruptor("Fiz 100%", cem, dourado = true) { cem = it }
        Campo(opiniao, { opiniao = it }, Modifier.fillMaxWidth(), "O que você achou? (opcional)", "Sua opinião", linhas = 3, limite = 10000)
    }
}

@Composable
private fun Abandonar(cb: Cerebro, j: Jogo, fechar: () -> Unit) {
    var fim by remember { mutableStateOf(dataParaLer(j.terminou ?: cb.hoje.toString())) }
    val tempo = remember { PartesDoTempo(j.segundos) }
    var nota by remember { mutableStateOf(j.nota) }
    var motivo by remember { mutableStateOf(j.motivo.orEmpty()) }
    Folha("Você abandonou ${j.nome}?", fechar, "Confira os dados e salve. Dá para mudar tudo depois, na página do jogo.", fechaFora = false, rodape = {
        Rodape("Marcar como abandonado", "circle-x", fechar = fechar) {
            cb.mudarSituacao(j.id, "dropped", mapOf("finished_on" to fim, "playtime" to tempo.texto, "score" to nota?.toString(), "drop_reason" to motivo)) { fechar() }
        }
    }) {
        ComNome("Por que abandonou") { Campo(motivo, { motivo = it }, Modifier.fillMaxWidth(), "O que fez você largar o jogo? (opcional)", "Por que abandonou", linhas = 3, limite = 2000) }
        ComNome("Abandonado em") { CampoData(fim, { fim = it }, "Abandonado em") }
        ComNome("Tempo jogado (horas : minutos : segundos)") { CampoTempo(tempo, "Tempo jogado") }
        ComNome("Nota") { Notas(nota) { nota = it } }
    }
}

/** Um infinito que se parou de jogar. A data sugerida é a da última jogatina, para ele ficar no ano certo. */
@Composable
private fun Finalizar(cb: Cerebro, t: Tudo, j: Jogo, fechar: () -> Unit) {
    val ultima = remember { t.jogatinas.filter { it.jogo == j.id }.maxOfOrNull { it.dia } }
    var fim by remember { mutableStateOf(dataParaLer(j.terminou ?: ultima ?: cb.hoje.toString())) }
    val tempo = remember { PartesDoTempo(j.segundos) }
    var nota by remember { mutableStateOf(j.nota) }
    var opiniao by remember { mutableStateOf(j.opiniao.orEmpty()) }
    val passado = cb.hoje.year - 1
    Folha("Você finalizou ${j.nome}?", fechar, "Ele sai do Início e fica guardado no ano em que você parou de jogar. Não conta como zerado.", fechaFora = false, rodape = {
        Rodape("Marcar como finalizado", "circle-check", fechar = fechar) { cb.finalizar(j.id, mapOf("finished_on" to fim, "playtime" to tempo.texto, "score" to nota?.toString(), "review" to opiniao)) { fechar() } }
    }) {
        ComNome("Parou de jogar em") { CampoData(fim, { fim = it }, "Parou de jogar em") }
        Botao("Foi no fim de $passado", "calendar", Tipo.FANTASMA, compacto = true) { fim = "31/12/$passado" }
        ComNome("Tempo jogado (horas : minutos : segundos)") { CampoTempo(tempo, "Tempo jogado") }
        ComNome("Nota") { Notas(nota) { nota = it } }
        Campo(opiniao, { opiniao = it }, Modifier.fillMaxWidth(), "O que você achou? (opcional)", "Sua opinião", linhas = 3, limite = 10000)
    }
}

@Composable
private fun Anotar(cb: Cerebro, j: Jogo, fechar: () -> Unit) {
    val p = remember { PartesDoTempo() }
    var total by remember { mutableStateOf(false) }
    val zerado = j.situacao == "played"      // aí o tempo é de depois de zerar (pós-zeramento) ou de antes
    var depois by remember { mutableStateOf(zerado) }
    var dia by remember { mutableStateOf(dataParaLer(cb.hoje.toString())) }
    Folha("Quanto você jogou?", fechar, j.nome + if (j.segundos == null) ". Ainda sem tempo anotado." else if (zerado) ". Zerado em ${horasExatas(j.segundos)}" + (if (j.depois > 0) ", e mais ${horasExatas(j.depois)} depois." else ".") else ". Total até agora: ${horasExatas(j.segundos)}.", fechaFora = false, rodape = {
        Rodape("Guardar", fechar = fechar) { cb.fazer<Unit>(depois = { fechar() }) { it.cronometro.anotar(j.id, p.h, p.m, p.s, dia, total, depois && !total) } }
    }) {
        CampoTempo(p, "Tempo jogado")
        if (zerado) {
            DeQueLado(if (total) "total" else if (depois) "depois" else "antes", comTotal = true) { depois = it == "depois"; total = it == "total"; if (total && p.vazio) p.por(j.segundos) }
        } else Segmentos(listOf(Escolha("somar", "Somar ao total"), Escolha("total", "Este é o total certo")), if (total) "total" else "somar") { total = it == "total"; if (total && p.vazio) p.por(j.segundos) }
        if (total) Paragrafo((if (zerado) "Troca o tempo que você levou para zerar por este." else "Troca o total do jogo por este tempo.") + " As jogatinas já guardadas continuam no histórico e no diário.", cor = cara.fraco)
        else ComNome("Dia em que jogou") { CampoData(dia, { dia = it }, "Dia em que jogou") }
    }
}

/** Num jogo zerado, a jogatina foi depois de zerar (pós-zeramento) ou antes. */
@Composable
private fun DeQueLado(atual: String, comTotal: Boolean = false, mudar: (String) -> Unit) {
    Segmentos(listOf(Escolha("depois", "Depois de zerar"), Escolha("antes", "Antes")) + if (comTotal) listOf(Escolha("total", "Total certo")) else emptyList(), atual) { mudar(it) }
    if (atual != "total") Paragrafo(if (atual == "depois") "É o pós-zeramento: conta nas suas horas, sem mexer no tempo que você levou para zerar." else "Soma no tempo que você levou para zerar.", n = 13, cor = cara.fraco)
}

@Composable
private fun Concluir(cb: Cerebro, seguinte: Janela?, fechar: () -> Unit) {
    val c = remember { cb.contagem } ?: return fechar()
    val nome = cb.tudo?.porId?.get(c.jogo)?.nome.orEmpty()
    val p = remember { PartesDoTempo(cb.segundos) }
    var dia by remember { mutableStateOf(dataParaLer(c.dia)) }
    Folha("Concluir a jogatina", fechar, "$nome. Confira o tempo que o cronômetro contou e corrija se precisar." + if (c.depois) " Entra como pós-zeramento." else "", fechaFora = false, rodape = {
        Rodape("Guardar no histórico", nao = "Agora não", fechar = fechar, antes = {
            Botao("Descartar", "trash-2", Tipo.PERIGO, Modifier.weight(1f)) {
                cb.janela = Janela.Confirmar("Descartar este tempo?", "O cronômetro volta para zero e este tempo não é somado ao jogo. Não dá para desfazer.", "Descartar", true) { cb.fazer<Unit> { it.cronometro.descartar() } }
            }
        }) { cb.fazer<Unit>(depois = { fechar(); if (seguinte != null) cb.janela = seguinte else cb.aviso("ok", "Jogatina guardada em “$nome”.") }) { it.cronometro.concluir(p.h, p.m, p.s, dia) } }
    }) {
        CampoTempo(p, "Tempo jogado")
        ComNome("Dia em que jogou") { CampoData(dia, { dia = it }, "Dia em que jogou") }
    }
}

@Composable
private fun Corrigir(cb: Cerebro, s: Jogatina, fechar: () -> Unit) {
    val p = remember { PartesDoTempo(s.segundos) }
    var dia by remember { mutableStateOf(dataParaLer(s.dia)) }
    val zerado = cb.tudo?.porId?.get(s.jogo)?.situacao == "played"
    var depois by remember { mutableStateOf(s.depois) }
    Folha("Corrigir a jogatina", fechar, "${cb.tudo?.porId?.get(s.jogo)?.nome.orEmpty()}. O total do jogo acompanha a correção.", fechaFora = false, rodape = {
        Rodape("Guardar", fechar = fechar) { cb.fazer<Unit>(depois = { fechar() }) { it.cronometro.salvarJogatina(s.id, p.h, p.m, p.s, dia, if (zerado) depois else null) } }
    }) { CampoTempo(p, "Tempo jogado"); if (zerado) DeQueLado(if (depois) "depois" else "antes") { depois = it == "depois" }; ComNome("Dia em que jogou") { CampoData(dia, { dia = it }, "Dia em que jogou") } }
}

@Composable
private fun Rejogar(cb: Cerebro, j: Jogo, r: Rejogada?, fechar: () -> Unit) {
    var comecou by remember { mutableStateOf(dataParaLer(r?.comecou)) }
    var fim by remember { mutableStateOf(if (r != null) dataParaLer(r.terminou) else dataParaLer(cb.hoje.toString())) }
    val tempo = remember { PartesDoTempo(r?.segundos) }
    var console by remember { mutableStateOf(if (r != null) r.console.orEmpty() else j.console.orEmpty()) }
    var nota by remember { mutableStateOf(r?.nota.orEmpty()) }
    Folha(if (r != null) "Corrigir a rejogada" else "Registrar rejogada", fechar, "De ${j.nome}. Preencha o que você lembrar.", fechaFora = false, rodape = {
        Rodape("Salvar", fechar = fechar) {
            val d = mapOf("started_on" to comecou, "finished_on" to fim, "playtime" to tempo.texto, "console" to console.trim(), "note" to nota)
            cb.fazer<Unit>(depois = { fechar() }) { if (r != null) it.salvarRejogada(r.id, d) else it.adicionarRejogada(j.id, d) }
        }
    }) {
        ComNome("Começou em") { CampoData(comecou, { comecou = it }, "Começou em", comHoje = false) }
        ComNome("Terminou em") { CampoData(fim, { fim = it }, "Terminou em", comHoje = false) }
        ComNome("Tempo desta vez (h : min : s)") { CampoTempo(tempo, "Tempo desta vez") }
        ComNome("Onde jogou") { CampoLista(console, cb.tudo?.listas?.consoles.orEmpty(), { console = it }, nome = "Onde jogou", dica = "Console") }
        Campo(nota, { nota = it }, Modifier.fillMaxWidth(), "Uma anotação (opcional)", "Anotação", linhas = 3, limite = 2000)
    }
}

@Composable
private fun MudarVarios(cb: Cerebro, v: Janela.MudarVarios, fechar: () -> Unit) {
    var situacao by remember { mutableStateOf("") }
    var console by remember { mutableStateOf("") }
    var genero by remember { mutableStateOf("") }
    var sub by remember { mutableStateOf("") }
    var hoje by remember { mutableStateOf(false) }
    val l = cb.tudo!!.listas
    val temData = situacao in DATA_AUTOMATICA
    Folha("Mudar ${plural(v.jogos.size, "jogo", "jogos")}", fechar, "Preencha só o que quer mudar. O que ficar vazio continua como está em cada jogo.", fechaFora = false, rodape = {
        Rodape("Mudar ${plural(v.jogos.size, "jogo", "jogos")}", ligado = situacao.isNotEmpty() || console.isNotBlank() || genero.isNotBlank(), fechar = fechar) {
            cb.mudarVarios(v.jogos, mapOf("status" to situacao, "console" to console.trim(), "genre" to genero.trim(), "subgenre" to if (genero.isBlank()) "" else sub.trim()), temData && hoje) { fechar(); v.depois() }
        }
    }) {
        ComNome("Situação") { Situacoes(situacao) { situacao = if (situacao == it) "" else it } }
        if (temData) Interruptor("Anotar hoje nas datas vazias", hoje) { hoje = it }
        ComNome("Console") { CampoLista(console, l.consoles, { console = it }, dica = "Não mudar", nome = "Console") }
        ComNome("Gênero") { CampoLista(genero, l.generos, { genero = it; sub = "" }, dica = "Não mudar", nome = "Gênero") }
        ComNome("Subgênero") { CampoLista(sub, l.tipos[genero.trim()].orEmpty(), { sub = it }, dica = if (genero.isBlank()) "Escolha o gênero antes" else "Não mudar", nome = "Subgênero", ligado = genero.isNotBlank()) }
    }
}

@Composable
private fun Escolher(cb: Cerebro, e: Janela.Escolher, fechar: () -> Unit) {
    var busca by remember { mutableStateOf("") }
    val t = cb.tudo!!
    val achados = remember(busca, t) { escolherJogos(t, busca, e.onde) }
    Folha(e.titulo, fechar, e.subtitulo, rola = false) {
        Campo(busca, { busca = it }, Modifier.fillMaxWidth(), "Procurar jogo", icone = "search")
        if (achados.isEmpty()) Paragrafo(e.vazio, cor = cara.fraco)
        LazyColumn(Modifier.weight(1f, fill = false)) {
            items(achados, key = { it.id }) { j ->
                Row(Modifier.fillMaxWidth().toque("Escolher ${j.nome}") { fechar(); e.escolhido(j) }.padding(vertical = 6.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
                    Capa(j, Modifier.size(34.dp, 51.dp), 34.dp, 5.dp)
                    Column(Modifier.weight(1f)) { Rotulo(j.nome, peso = Peso.FORTE); Rotulo(listOfNotNull(j.nomeDaSituacao, j.console).joinToString(", "), n = 13, cor = cara.fraco) }
                    Nota(j.nota)
                }
            }
        }
    }
}

/** A mesma lista do núcleo, sem passar pelo banco: já está tudo na memória. */
fun escolherJogos(t: Tudo, busca: String, onde: String): List<Jogo> {
    val k = chaveDaBusca(busca)
    val ja = t.favoritos.values.toSet()
    return t.jogos.filter { j -> (onde != "fila" || (j.naFila && j.fila == 0)) && (onde != "favoritos" || j.id !in ja) && k in chaveDaBusca(j.nome) }
        .sortedWith(compareBy({ if (k.isNotEmpty() && chaveDaBusca(it.nome).startsWith(k)) 0 else 1 }, { if (onde == "fila") Filtros.pesoDaVontade(it) else if (onde == "favoritos") -(it.nota ?: 0) else 0 }, { chave(it.nome) })).take(60)
}

@Composable
private fun Sobrou(cb: Cerebro, fechar: () -> Unit) {
    val c = cb.contagem ?: return fechar()
    val nome = cb.tudo?.porId?.get(c.jogo)?.nome.orEmpty()
    Folha("Sobrou um tempo no cronômetro", fechar, "Você estava jogando $nome em ${dataParaLer(c.dia)}. O que faço com o tempo que já estava contado?", fechaFora = false, rodape = {
        Botao("Guardar", "check", Tipo.PRIMARIO, Modifier.fillMaxWidth()) { cb.concluirCronometro() }
        Botao("Continuar contando", "play", m = Modifier.fillMaxWidth()) { fechar(); cb.iniciar(c.jogo) }
        Botao("Decidir depois", tipo = Tipo.FANTASMA, m = Modifier.fillMaxWidth(), aoTocar = fechar)
    }) { Rotulo(horaExata(cb.segundos), Modifier.fillMaxWidth(), 38, titulo = true, meio = true) }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Sugerir(cb: Cerebro, t: Tudo, fechar: () -> Unit) {
    var faixa by remember { mutableStateOf("") }
    var genero by remember { mutableStateOf("") }
    var fontes by remember { mutableStateOf(listOf("backlog", "playing")) }
    var vistos by remember { mutableStateOf(emptySet<Long>()) }
    var s by remember { mutableStateOf<Resumos.Sugestao?>(null) }
    fun sortear(ja: Set<Long>) {
        val novo = Resumos.sugerir(t.jogos, fontes, faixa, genero, ja)
        s = novo ?: Resumos.sugerir(t.jogos, fontes, faixa, genero)
        vistos = (if (novo == null) emptySet() else ja) + setOfNotNull(s?.jogo?.id)
    }
    LaunchedEffect(faixa, genero, fontes) { sortear(emptySet()) }
    val quantos = remember(t) { Resumos.contar(t.jogos.filter { !(it.naFila && it.vontade == "someday") }.map { it.situacao }) }
    val generos = remember(t) { t.jogos.filter { it.naFila || it.situacao == "playing" }.mapNotNull { it.genero }.distinct().sortedBy { chave(it) } }
    Folha("O que jogar agora", fechar, "Um sorteio entre os seus jogos. Os Próximos e os que você quer muito têm mais chance.") {
        Segmentos(listOf(Escolha("", "Qualquer duração"), Escolha("curto", "Curto"), Escolha("medio", "Médio"), Escolha("longo", "Longo")), faixa) { faixa = it }
        Lista(listOf(Escolha("", "Qualquer gênero")) + generos.map { Escolha(it, it) }, genero, Modifier.fillMaxWidth(), "Gênero") { genero = it }
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            for (f in listOf("backlog", "playing", "wishlist")) Ficha(SITUACOES.getValue(f), f in fontes, quantos = quantos[f] ?: 0, icone = if (f in fontes) "check" else "plus", corDoIcone = if (f in fontes) cara.acento else null) {
                fontes = if (f !in fontes) fontes + f else if (fontes.size > 1) fontes - f else fontes
            }
        }
        Risco()
        val x = s
        if (x == null) {
            Rotulo("Nenhum jogo combina com essas escolhas", n = 17, peso = Peso.FORTE, linhas = 2)
            Paragrafo(if (faixa.isNotEmpty()) "O filtro de duração só encontra jogos que têm duração estimada. Tire o filtro ou anote a estimativa nos jogos da fila." else "Coloque jogos na fila (situação “Na fila”) para ter o que sortear.", cor = cara.fraco)
        } else {
            val j = x.jogo
            Row(horizontalArrangement = Arrangement.spacedBy(14.dp)) {
                Capa(j, Modifier.size(110.dp, 165.dp), 110.dp, comNome = true)
                Column(Modifier.weight(1f), Arrangement.spacedBy(7.dp)) {
                    Rotulo(j.nome, n = 21, titulo = true, linhas = 3)
                    EtiquetaDoConsole(j)
                    val sobre = listOfNotNull(j.genero, j.subgenero).joinToString(" › ")
                    if (sobre.isNotEmpty()) Rotulo(sobre, n = 14, cor = cara.texto2, linhas = 2)
                    (if (j.situacao == "playing" && j.falta.isNotEmpty()) j.falta else j.duracaoEstimada).let { if (it.isNotEmpty()) Rotulo(it, n = 14, cor = cara.texto2) }
                    Paragrafo(x.porque)
                }
            }
            Rotulo(if (x.concorriam == 1) "É o único que combina com essas escolhas." else "${x.concorriam} jogos combinam com essas escolhas.", n = 13, cor = cara.fraco, linhas = 2)
            if (j.situacao != "playing") Botao("Começar a jogar", "play", Tipo.PRIMARIO, Modifier.fillMaxWidth()) { fechar(); cb.mudarSituacao(j.id, "playing") { cb.abrirJogo(j.id) } }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Botao("Abrir o jogo", "external-link", if (j.situacao == "playing") Tipo.PRIMARIO else Tipo.SECUNDARIO, Modifier.weight(1f), compacto = true) { fechar(); cb.abrirJogo(j.id) }
                if (x.concorriam > 1) Botao("Sortear outro", "shuffle", m = Modifier.weight(1f), compacto = true) { sortear(vistos) }
            }
        }
    }
}

@Composable
private fun MetaDoAno(cb: Cerebro, fechar: () -> Unit) {
    val atual = cb.gostos.meta
    var texto by remember { mutableStateOf(if (atual > 0) "$atual" else "") }
    fun salvar(t: String) = cb.fazer(depois = { _: Int -> fechar() }) { it.mudarMeta(t) }
    Folha("Meta de ${cb.hoje.year}", fechar, "Quantos jogos você quer zerar este ano? A meta é só um norte: dá para mudar ou tirar quando quiser.", rodape = {
        Rodape("Salvar meta", "target", fechar = fechar, antes = { if (atual > 0) Botao("Ficar sem meta", tipo = Tipo.FANTASMA, m = Modifier.weight(1f)) { salvar("") } }) { salvar(texto) }
    }) {
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
            Campo(texto, { texto = it.filter { x -> x in '0'..'9' }.take(3) }, Modifier.width(110.dp), "Ex.: 12", "Meta de jogos zerados", teclado = KeyboardType.Number, aoConfirmar = { salvar(texto) })
            Rotulo("jogos zerados no ano", Modifier.weight(1f), cor = cara.texto2, linhas = 2)
        }
    }
}

@Composable
private fun Limpar(cb: Cerebro, fechar: () -> Unit) {
    var palavra by remember { mutableStateOf("") }
    val n = cb.tudo?.jogos?.size ?: 0
    @Composable fun frase(icone: String, cor: Color, texto: String) = Row(horizontalArrangement = Arrangement.spacedBy(11.dp)) { Icone(icone, cor, 19.dp); Paragrafo(texto, Modifier.weight(1f)) }
    Folha("Limpar tudo e começar do zero?", fechar, fechaFora = false, rodape = {
        Rodape("Limpar tudo", "trash-2", Tipo.PERIGO, palavra.trim().uppercase() == Copias.PALAVRA, fechar = fechar) { cb.limpar(palavra, fechar) }
    }) {
        frase("trash-2", cara.perigo, "Sai tudo o que você catalogou: ${plural(n, "jogo", "jogos")}, com capas, notas, opiniões, tempos e histórico, além dos favoritos, dos próximos, da meta, dos removidos recentemente e das suas listas de sugestões.")
        frase("archive", cara.texto, "Antes de limpar, o Masterizando Games guarda uma cópia de tudo neste aparelho. Se mudar de ideia, dá para trazer de volta em Ajustes › Seus dados.")
        frase("palette", cara.fraco, "O tamanho das capas e o que aparece no Início continuam como estão.")
        ComNome("Para confirmar, escreva ${Copias.PALAVRA}") { Campo(palavra, { palavra = it }, Modifier.fillMaxWidth(), nome = "Para confirmar, escreva ${Copias.PALAVRA}", limite = 20) }
    }
}

@Composable
private fun PreviaDaPlanilha(cb: Cerebro, p: Cerebro.Previa, fechar: () -> Unit) {
    val r = p.relatorio
    val tipos = mapOf("zerados" to "zerados e em andamento", "dropped" to "abandonados", "status" to "com coluna de situação")
    Folha("Prévia da importação", fechar, p.arquivo + (if (p.substituir) ", com a planilha substituindo os valores do aplicativo" else "") + ". Nada foi gravado ainda.", fechaFora = false, rodape = {
        Rotulo(if (r.temMudanca) "Uma cópia dos dados é guardada antes." else "Não há nada novo para importar.", n = 13, cor = cara.fraco, linhas = 2)
        Rodape("Confirmar importação", ligado = r.temMudanca, fechar = fechar) { fechar(); cb.importar(p) }
    }) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            for ((n, nome) in listOf(r.novos.size to "novos", r.mudados.size to "atualizados", r.iguais.size to "já iguais")) Column(Modifier.weight(1f).caixa(cara, cara.superficie2, cara.linha).padding(10.dp)) { Rotulo("$n", n = 24, titulo = true); Rotulo(nome, n = 13, cor = cara.fraco) }
        }
        for ((n, k, q) in r.abas) Paragrafo("• Aba “$n”: ${plural(q, "jogo", "jogos")} (${tipos[k] ?: k})")
        for (e in r.extras) Paragrafo("• $e")
        if (r.novos.isNotEmpty()) { Rotulo("Jogos novos", peso = Peso.FORTE); Paragrafo(r.novos.joinToString()) }
        if (r.mudados.isNotEmpty()) { Rotulo("Jogos atualizados", peso = Peso.FORTE); for ((n, c) in r.mudados) Paragrafo("$n (${c.joinToString()})") }
        if (r.avisos.isNotEmpty()) { Rotulo("Avisos", peso = Peso.FORTE, cor = cara.alerta); for (a in r.avisos) Paragrafo(a, cor = cara.alerta) }
    }
}
