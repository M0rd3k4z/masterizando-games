package mg

import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import mg.nucleo.*

/** O que está escrito nos campos de um jogo, ainda por guardar. As chaves são as do núcleo. */
class Formulario(j: Jogo? = null) {
    val v = mutableStateMapOf<String, String>()
    val tempo = PartesDoTempo(j?.segundos)
    init { if (j != null) v.putAll(guardados(j)) }
    operator fun get(k: String) = if (k == "playtime") tempo.texto else v[k].orEmpty()
    operator fun set(k: String, x: String) { v[k] = x }

    companion object {
        fun guardados(j: Jogo) = mapOf("name" to j.nome, "console" to j.console.orEmpty(), "genre" to j.genero.orEmpty(), "subgenre" to j.subgenero.orEmpty(), "started_on" to dataParaLer(j.comecou), "finished_on" to dataParaLer(j.terminou),
            "playtime" to PartesDoTempo(j.segundos).texto, "estimate" to duracao(j.estimados), "difficulty" to j.dificuldade.orEmpty(), "completion" to j.conclusao.orEmpty(), "drop_reason" to j.motivo.orEmpty(),
            "review" to j.opiniao.orEmpty(), "hundred_on" to dataParaLer(j.cemEm))
        val ESCRITOS = listOf("name", "console", "genre", "subgenre", "started_on", "finished_on", "playtime", "estimate", "difficulty", "completion", "drop_reason", "review", "hundred_on")
    }

    /** O jogo mudou: os campos em que a pessoa não mexeu acompanham. */
    fun acompanhar(antes: Jogo, agora: Jogo) {
        val a = guardados(antes)
        for ((k, novo) in guardados(agora)) if (this[k] == a[k] && novo != a[k]) if (k == "playtime") tempo.por(agora.segundos) else v[k] = novo
    }

    fun pendentes(j: Jogo): Map<String, String> { val g = guardados(j); return ESCRITOS.filter { this[it].trim() != g[it].orEmpty().trim() && !(it == "name" && this[it].isBlank()) && !(it == "hundred_on" && !j.cem) }.associateWith { this[it].trim() } }
}

fun aparece(campo: String, situacao: String, valor: String = "") = situacao in CAMPOS_POR_SITUACAO.getValue(campo) || valor.isNotEmpty()

/** Os campos de um jogo: os mesmos no cadastro e na edição. `confirmar` é chamado quando a pessoa sai de cada campo. */
@Composable
fun CamposDoJogo(f: Formulario, situacao: String, t: Tudo, vontade: String, mudarVontade: (String) -> Unit, confirmar: (String) -> Unit = {}) {
    val fila = situacao in SITUACOES_DA_FILA
    val l = t.listas
    Painel("Sobre o jogo", "gamepad-2") {
        ComNome("Console") { CampoLista(f["console"], l.consoles, { f["console"] = it }, nome = "Console") { f["console"] = it; confirmar("console") } }
        ComNome("Gênero") {
            CampoLista(f["genre"], l.generos, { novo -> if (chave(novo) != chave(f["genre"]) && f["subgenre"].isNotEmpty() && subgeneroEm(novo, f["subgenre"], l.tipos) == null && novo in l.generos) f["subgenre"] = ""; f["genre"] = novo }, nome = "Gênero") { f["genre"] = it; confirmar("genre") }
        }
        val genero = f["genre"].trim()
        ComNome("Subgênero") { CampoLista(f["subgenre"], l.tipos[genero].orEmpty(), { f["subgenre"] = it }, dica = if (genero.isEmpty()) "Escolha o gênero antes" else "Escolha ou escreva", nome = "Subgênero", ligado = genero.isNotEmpty()) { f["subgenre"] = it; confirmar("subgenre") } }
    }
    Painel(if (fila) "Para quando for jogar" else "Jogatina", if (fila) "hourglass" else "clock") {
        if (aparece("started_on", situacao, f["started_on"])) ComNome("Iniciado em") { CampoData(f["started_on"], { f["started_on"] = it }, "Iniciado em") { f["started_on"] = it; confirmar("started_on") } }
        if (aparece("finished_on", situacao, f["finished_on"])) (if (situacao == "dropped") "Abandonado em" else "Finalizado em").let { n -> ComNome(n) { CampoData(f["finished_on"], { f["finished_on"] = it }, n) { f["finished_on"] = it; confirmar("finished_on") } } }
        if (aparece("playtime", situacao, f["playtime"])) ComNome("Tempo jogado (horas : minutos : segundos)") { CampoTempo(f.tempo, "Tempo jogado") { confirmar("playtime") } }
        if (aparece("difficulty", situacao, f["difficulty"])) ComNome("Dificuldade") { Lista(listOf(Escolha("", "—")) + DIFICULDADES.map { Escolha(it.key, "${it.key} · ${it.value.first}") }, f["difficulty"], Modifier.fillMaxWidth(), "Dificuldade") { f["difficulty"] = it; confirmar("difficulty") } }
        if (aparece("estimate", situacao, f["estimate"])) ComNome("Duração estimada") {
            var focado by remember { mutableStateOf(false) }
            Campo(f["estimate"], { f["estimate"] = it }, Modifier.fillMaxWidth(), "Ex.: 12h ou 1h 30min", "Duração estimada", limite = 20, aoFocar = { if (focado && !it) confirmar("estimate"); focado = it })
            if (fila) Paragrafo("Quanto tempo o jogo deve levar. Ajuda a escolher o que jogar quando o tempo é curto.", n = 13, cor = cara.fraco)
        }
        if (fila) ComNome("Vontade de jogar") {
            Segmentos(VONTADES_COM_ICONE, vontade, aoEscolher = mudarVontade)
            if (vontade.isNotEmpty()) Paragrafo(if (vontade == "someday") "Fica guardado, fora dos sorteios e dos totais da fila." else "Tem mais chance em “O que jogar agora”.", n = 13, cor = cara.fraco)
        }
        if (aparece("completion", situacao, f["completion"])) ComNome("Condição de zeramento") {
            CampoCondicao(t, f["completion"], { f["completion"] = it }) { f["completion"] = it; confirmar("completion") }
        }
        if (aparece("drop_reason", situacao, f["drop_reason"])) ComNome("Por que abandonou") { CampoComprido(f["drop_reason"], { f["drop_reason"] = it }, "O que fez você largar o jogo?", "Por que abandonou", 2000) { confirmar("drop_reason") } }
    }
}

/** O que valeu como zerar, com as condições já usadas como sugestão. */
@Composable
fun CampoCondicao(t: Tudo, valor: String, aoMudar: (String) -> Unit, aoConfirmar: (String) -> Unit = {}) {
    val usadas = remember(t) { Resumos.maisComuns(t.jogos.mapNotNull { it.conclusao }, 60).map { it.first } }
    CampoLista(valor, usadas, aoMudar, dica = "Ex.: Terminar a história, todas as fases…", nome = "Condição de zeramento", aoConfirmar = aoConfirmar)
}

@Composable
fun CampoComprido(valor: String, aoMudar: (String) -> Unit, dica: String, nome: String, limite: Int, linhas: Int = 3, aoSair: () -> Unit = {}) {
    var focado by remember { mutableStateOf(false) }
    Campo(valor, aoMudar, Modifier.fillMaxWidth(), dica, nome, linhas = linhas, limite = limite, aoFocar = { if (focado && !it) aoSair(); focado = it })
}
