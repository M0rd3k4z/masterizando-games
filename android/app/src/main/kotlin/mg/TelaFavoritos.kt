package mg

import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import mg.nucleo.*

fun Cerebro.guardarFavoritos(f: Map<Int, Long>) = fazer<Unit> { it.guardarFavoritos(f) }

@Composable
fun TelaFavoritos(cb: Cerebro, t: Tudo) {
    var mexendo by remember { mutableIntStateOf(0) }
    val f = t.favoritos
    fun colocar(p: Int, id: Long) { val antes = f.entries.firstOrNull { it.value == id }?.key; cb.guardarFavoritos((f - setOfNotNull(antes)).toMutableMap().apply { f[p]?.let { if (antes != null) put(antes, it) }; put(p, id) }) }
    fun mover(p: Int, passo: Int) { val q = p + passo; if (q in 1..10) { mexendo = q; cb.guardarFavoritos((f - setOf(p, q)).toMutableMap().apply { f[p]?.let { put(q, it) }; f[q]?.let { put(p, it) } }) } }
    fun escolher(p: Int) { cb.janela = Janela.Escolher("Qual jogo vai no ${p}º lugar?", "", "favoritos", "Nenhum jogo com esse nome fora dos favoritos.") { colocar(p, it.id) } }
    Rolagem {
        Column { Rotulo("Favoritos", n = 28, titulo = true); Paragrafo("Os 10 jogos da sua vida, em ordem. Toque nos três pontos para mudar um lugar.", cor = cara.fraco) }
        val h = remember(t) { Historia.favoritos(f.entries.sortedBy { it.key }.mapNotNull { t.porId[it.value] }, t.jogos) }
        if (h != null) Column(verticalArrangement = Arrangement.spacedBy(8.dp)) { Rotulo(h.first, n = 22, linhas = 4, linha = 1.2f); for (x in h.second) Paragrafo(x, n = 15) }
        for (linha in (1..10).chunked(3)) Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(12.dp)) {
            for (p in linha) Column(Modifier.weight(1f), Arrangement.spacedBy(3.dp)) {
                val j = f[p]?.let { t.porId[it] }
                Box(Modifier.fillMaxWidth().aspectRatio(2f / 3f)) {
                    if (j != null) {
                        Capa(j, Modifier.fillMaxSize().toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }, 110.dp, comNome = true)
                        LugarNoTop(p)
                        Botao(icone = if (mexendo == p) "x" else "ellipsis", dica = "Mudar o ${p}º lugar", compacto = true, m = Modifier.align(Alignment.BottomEnd).padding(4.dp)) { mexendo = if (mexendo == p) 0 else p }
                    } else Column(Modifier.fillMaxSize().tracejado(cara, cara.linha2).toque("Escolher o ${p}º favorito") { escolher(p) }, Arrangement.spacedBy(6.dp, Alignment.CenterVertically), Alignment.CenterHorizontally) {
                        Rotulo("$p", n = 24, titulo = true, cor = cara.apagado); Icone("plus", cara.fraco, 20.dp); Rotulo("Escolher", n = 12, cor = cara.fraco)
                    }
                }
                if (j != null) { Rotulo(j.nome, Modifier.padding(top = 3.dp), 13, Peso.FORTE); Rotulo(listOfNotNull(j.console, j.nota?.let { "nota $it" }).joinToString(), n = 12, cor = cara.fraco) }
            }
            repeat(3 - linha.size) { Spacer(Modifier.weight(1f)) }
        }
        val j = f[mexendo]?.let { t.porId[it] }
        if (j != null) Folha("${mexendo}º lugar: ${j.nome}", { mexendo = 0 }) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Botao("Subir", "arrow-up", m = Modifier.weight(1f), ligado = mexendo > 1) { mover(mexendo, -1) }
                Botao("Descer", "arrow-down", m = Modifier.weight(1f), ligado = mexendo < 10) { mover(mexendo, 1) }
            }
            Botao("Trocar por outro jogo", "repeat", m = Modifier.fillMaxWidth()) { val p = mexendo; mexendo = 0; escolher(p) }
            Botao("Tirar dos favoritos", "x", Tipo.PERIGO, Modifier.fillMaxWidth()) { val p = mexendo; mexendo = 0; cb.guardarFavoritos(f - p) }
        }
        val sugestoes = remember(t) { t.jogos.filter { it.nota != null && it.id !in f.values }.sortedWith(compareByDescending<Jogo> { it.nota }.thenBy { chave(it.nome) }).take(6) }
        Painel("Sugestões", "sparkles") {
            Paragrafo(if (sugestoes.isNotEmpty()) "Os jogos de nota mais alta que ainda não estão na lista." else "Dê nota aos jogos para ver sugestões aqui.", cor = cara.fraco)
            for (s in sugestoes) Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
                Capa(s, Modifier.size(34.dp, 51.dp).toque("Abrir ${s.nome}") { cb.abrirJogo(s.id) }, 34.dp, 5.dp)
                Column(Modifier.weight(1f)) { Rotulo(s.nome, peso = Peso.FORTE); Rotulo("Nota ${s.nota} · ${nomeDaNota(s.nota)}", n = 13, cor = cara.fraco) }
                Botao(icone = "plus", dica = "Colocar ${s.nome} nos favoritos", compacto = true, ligado = f.size < 10) { (1..10).firstOrNull { it !in f }?.let { colocar(it, s.id) } }
            }
        }
    }
}
