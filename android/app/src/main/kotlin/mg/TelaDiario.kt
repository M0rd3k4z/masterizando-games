package mg

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch
import mg.nucleo.*

private val ICONES = mapOf("finished" to "circle-check", "started" to "circle-play", "dropped" to "circle-x", "hundred" to "trophy", "replay" to "repeat", "session" to "timer")

@Composable
private fun corDoTipo(k: String): Color = when (k) { "finished" -> cara.situacao("played"); "started" -> cara.situacao("playing"); "dropped" -> cara.situacao("dropped"); else -> cara.texto }

private sealed interface Item { data class Mes(val nome: String, val resumo: String) : Item; data class Entrada(val e: Resumos.Evento, val novoDia: Boolean) : Item }

@Composable
fun TelaDiario(cb: Cerebro, t: Tudo) {
    var ano by rememberSaveable { mutableStateOf("") }
    var tipo by rememberSaveable { mutableStateOf("") }
    val d = remember(t, ano, tipo, cb.hoje) { Resumos.diario(t, ano, tipo, cb.hoje, esteAno = true) }
    val historia = remember(d) { if (d.anos.isEmpty()) null else Historia.diario(d, cb.hoje) }
    val itens = remember(d) {
        buildList<Item> {
            var antes = ""
            for (e in d.entradas) {
                if (antes.take(7) != e.dia.take(7)) add(Item.Mes("${MESES[e.dia.substring(5, 7).toInt() - 1].replaceFirstChar { it.uppercase() }} de ${e.dia.take(4)}", d.meses.getValue(e.dia.take(7)).resumo))
                add(Item.Entrada(e, antes != e.dia))
                antes = e.dia
            }
        }
    }
    val lista = rememberLazyListState()
    val escopo = rememberCoroutineScope()
    LaunchedEffect(d.ano, d.tipo) { lista.scrollToItem(0) }
    Column(Modifier.fillMaxSize()) {
        Column(Modifier.padding(start = 16.dp, end = 16.dp, top = 14.dp, bottom = 10.dp)) {
            Rotulo("Diário", n = 32, titulo = true)
        }
        if (d.anos.isNotEmpty()) Fileira(Modifier.padding(bottom = 8.dp), borda = 16.dp) {
            if (d.anos.size in 2..4) Segmentos(d.anos.map { Escolha(it, it) }, d.ano, rola = false) { ano = it } else if (d.anos.size > 4) Lista(d.anos.map { Escolha(it, it) }, d.ano, dica = "Ano") { ano = it }
            for ((k, nome) in Resumos.TIPOS) { val n = if (k.isEmpty()) d.contagem.values.sum() else d.contagem[k] ?: 0; if (k.isEmpty() || n > 0 || k == d.tipo) Ficha(nome, d.tipo == k, quantos = n) { tipo = k } }
        }
        if (d.entradas.isEmpty()) Column(Modifier.fillMaxSize().padding(26.dp), Arrangement.spacedBy(12.dp), Alignment.CenterHorizontally) {
            Icone("notebook-text", cara.fraco, 34.dp)
            Rotulo(if (d.anos.isEmpty()) "O diário ainda está em branco. Ele se enche sozinho com as datas de início e término dos seus jogos." else if (d.tipo.isEmpty()) "O diário de ${d.ano} ainda está em branco. O próximo jogo que você começar, zerar ou jogar aparece aqui." else "Nada deste tipo em ${d.ano}.", n = 15, cor = cara.fraco, linhas = 5, meio = true, linha = 1.15f)
        } else LazyColumn(Modifier.fillMaxSize(), lista, PaddingValues(start = 16.dp, end = 16.dp, bottom = 30.dp)) {
            if (historia != null) item(contentType = "ano") { Column(Modifier.padding(top = 12.dp, bottom = 6.dp)) { AnoDoDiario(historia) { lugar ->
                // o lugar é contado em acontecimentos; na lista há também os nomes dos meses e este ano no alto
                var vistos = -1
                val i = itens.indexOfFirst { x -> if (x is Item.Entrada) vistos++; x is Item.Entrada && vistos == lugar }
                escopo.launch { lista.animateScrollToItem(maxOf(0, i)) }
            } } }
            items(itens, contentType = { it is Item.Mes }) { i ->
                when (i) {
                    is Item.Mes -> Column(Modifier.padding(top = 18.dp, bottom = 8.dp), Arrangement.spacedBy(3.dp)) { Rotulo(i.nome, n = 17, peso = Peso.MEIO); if (i.resumo.isNotEmpty()) Paragrafo(i.resumo, n = 13, cor = cara.fraco); Risco() }
                    is Item.Entrada -> Entrada(cb, i.e, i.novoDia)
                }
            }
        }
    }
}

@Composable
private fun Entrada(cb: Cerebro, e: Resumos.Evento, novoDia: Boolean) = Row(Modifier.fillMaxWidth().toque("Abrir ${e.jogo.nome}") { cb.abrirJogo(e.jogo.id) }.padding(vertical = 6.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
    Column(Modifier.width(36.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        if (novoDia) { Rotulo(e.dia.substring(8, 10), n = 20, titulo = true); Rotulo(DIAS_CURTOS[lerDia(e.dia)!!.dayOfWeek.value - 1], n = 12, cor = cara.fraco) }
    }
    Capa(e.jogo, Modifier.size(38.dp, 57.dp), 38.dp, 6.dp)
    Column(Modifier.weight(1f), Arrangement.spacedBy(4.dp)) {
        Rotulo(e.jogo.nome, n = 16, peso = Peso.FORTE)
        Row(horizontalArrangement = Arrangement.spacedBy(7.dp), verticalAlignment = Alignment.CenterVertically) {
            Icone(ICONES.getValue(e.tipo), corDoTipo(e.tipo), 14.dp)
            Rotulo(Resumos.NOMES.getValue(e.tipo), n = 14, cor = cara.texto2)
            val tempo = when (e.tipo) { "session" -> horasExatas(e.segundos); "replay" -> duracao(e.rejogada?.segundos); "finished", "dropped" -> e.jogo.tempo; else -> "" }
            if (tempo.isNotEmpty()) Rotulo(tempo, n = 13, cor = cara.fraco)
            EtiquetaDoConsole(e.jogo)
            if (e.tipo == "finished" || e.tipo == "dropped") Nota(e.jogo.nota)
        }
    }
}
