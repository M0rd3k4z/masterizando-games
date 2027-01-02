package mg

import android.net.Uri
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.unit.dp
import mg.nucleo.*

/** Escolher uma imagem da galeria. O Android mostra a janela dele e entrega só a imagem escolhida, sem dar permissão nenhuma. */
@Composable
fun escolherImagem(escolhida: (Uri) -> Unit): () -> Unit {
    val l = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { if (it != null) escolhida(it) }
    return { l.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun TelaJogo(cb: Cerebro, t: Tudo, lugar: Lugar) {
    val j = t.porId[lugar.jogo]
    if (j == null) { LaunchedEffect(lugar) { cb.voltar() }; return }
    val c = cara
    var editando by remember(j.id) { mutableStateOf(lugar.editar) }
    val f = remember(j.id) { Formulario(j) }
    val antes = remember(j.id) { arrayOf(j) }
    if (antes[0] !== j) { f.acompanhar(antes[0], j); antes[0] = j }
    val rolagem = remember(j.id) { androidx.compose.foundation.ScrollState(0) }
    val foco = LocalFocusManager.current
    LaunchedEffect(editando) { rolagem.scrollTo(0) }

    fun confirmar(campo: String) { val p = f.pendentes(cb.tudo?.porId?.get(j.id) ?: return); if (campo in p) cb.salvar(j.id, campo to p[campo]) }
    /** Guarda o que ainda não foi confirmado, um campo por vez: um valor errado não segura os outros. */
    fun terminar(depois: () -> Unit = {}) {
        foco.clearFocus()
        val p = f.pendentes(cb.tudo?.porId?.get(j.id) ?: return depois())
        if (p.isEmpty()) return depois()
        cb.fazer<List<String>>(depois = { erros -> erros.forEach(cb::erro); depois() }) { a -> p.mapNotNull { (k, v) -> try { a.salvar(j.id, mapOf(k to v)); null } catch (e: Aviso) { e.message } } }
    }
    val sairDaEdicao = { terminar { editando = false } }
    BackHandler(editando) { sairDaEdicao() }
    val trocarCapa = escolherImagem { cb.trocarCapa(j.id, it) }
    val r = rememberResultado(cb, t)
    val onde = r.jogos.indexOfFirst { it.id == j.id }
    fun ir(i: Int) { val x = r.jogos.getOrNull(i) ?: return; if (editando) terminar { cb.trocar(Lugar(Pagina.JOGO, x.id, editar = true)) } else cb.trocar(Lugar(Pagina.JOGO, x.id)) }

    Box(Modifier.fillMaxSize()) {
        Column(Modifier.fillMaxSize().verticalScroll(rolagem).padding(horizontal = 16.dp).padding(top = 10.dp, bottom = 34.dp), Arrangement.spacedBy(18.dp)) {
            if (onde >= 0 && r.jogos.size > 1) Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
                Botao("Anterior", "chevron-left", Tipo.FANTASMA, compacto = true, ligado = onde > 0) { ir(onde - 1) }
                Rotulo("${onde + 1} de ${r.jogos.size}", Modifier.weight(1f), 13, cor = c.fraco, meio = true)
                Botao("Próximo", "chevron-right", Tipo.FANTASMA, compacto = true, ligado = onde < r.jogos.size - 1) { ir(onde + 1) }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                Column(Modifier.width(138.dp), Arrangement.spacedBy(8.dp)) {
                    Capa(j, Modifier.fillMaxWidth().aspectRatio(2f / 3f), 138.dp, comNome = true, selo = true)
                    if (editando || j.capa == null) Botao(if (j.capa != null) "Trocar" else "Pôr capa", "image-plus", compacto = true, m = Modifier.fillMaxWidth(), aoTocar = trocarCapa)
                    if (editando && j.capa != null) Botao("Tirar capa", "trash-2", Tipo.FANTASMA, compacto = true, m = Modifier.fillMaxWidth()) { cb.tirarCapa(j.id) }
                }
                Column(Modifier.weight(1f), Arrangement.spacedBy(9.dp)) {
                    if (!editando) Rotulo(j.nome, n = 25, titulo = true, linhas = 6)
                    else ComNome("Nome") { CampoComprido(f["name"], { f["name"] = it.replace('\n', ' ') }, "Nome do jogo", "Nome do jogo", 200, 2) { confirmar("name") } }
                    if (!editando) {
                        EtiquetaDoConsole(j)
                        if (j.genero != null) Rotulo(listOfNotNull(j.genero, j.subgenero).joinToString(" › "), n = 14, cor = c.texto2, linhas = 2)
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) { Box(Modifier.size(8.dp).background(c.situacao(j.situacao), androidx.compose.foundation.shape.CircleShape)); Rotulo(j.nomeDaSituacao, peso = Peso.FORTE) }
                        Nota(j.nota, comNome = true)
                        if (j.cem && j.cemEm != null) Rotulo("100% em ${dataParaLer(j.cemEm)}", n = 13, cor = c.texto2)
                        val top = t.favoritos.entries.firstOrNull { it.value == j.id }?.key
                        if (top != null) Rotulo("${top}º nos favoritos", Modifier.toque { cb.ir(Pagina.FAVORITOS) }, 14, cor = c.texto2)
                        if (j.fila > 0) Rotulo("${j.fila}º dos próximos", n = 14, peso = Peso.MEIO, cor = c.acento)
                        val parado = remember(j, cb.hoje) { Resumos.parados(listOf(j), cb.hoje).firstOrNull()?.second }
                        if (parado != null) Rotulo("parado ${haQuantoTempo(parado.toLong())}", n = 14, cor = c.alerta)
                    }
                }
            }
            val historiaDele = remember(t, j) { Historia.doJogo(j, t) }      // o lugar deste jogo na sua história
            if (!editando && historiaDele.isNotEmpty()) Rotulo(historiaDele, n = 20, linhas = 12, linha = 1.3f)
            if (editando) {
                Paragrafo("Cada mudança se salva sozinha.", cor = c.fraco)
                Botao("Pronto", "check", Tipo.PRIMARIO, Modifier.fillMaxWidth(), aoTocar = sairDaEdicao)
                ComNome("Situação") { Situacoes(j.situacao) { if (it != j.situacao) cb.salvar(j.id, "status" to it) } }
            } else Botao("Editar", "pencil", m = Modifier.fillMaxWidth()) { editando = true }

            val meu = cb.contagem?.jogo == j.id
            if (j.finalizado) Botao("Voltar a jogar", "rotate-ccw", m = Modifier.fillMaxWidth()) { terminar { cb.salvar(j.id, "finished_on" to "") } }
            val zerado = j.situacao == "played"
            if (j.situacao == "playing" || (zerado && !editando) || (j.infinito && !j.finalizado) || meu) Painel(if (meu) "Jogando agora" else if (zerado) "Pós-zeramento" else "Hora de jogar", "timer") {
                if (zerado && !meu) Paragrafo("Continua jogando? O tempo daqui fica à parte do que você levou para zerar.", cor = c.fraco)
                if (meu) Rotulo(horaExata(cb.segundos), n = 38, titulo = true, cor = if (cb.contagem?.contando == true) c.agora else c.fraco)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) { BotoesDoCronometro(j.id, anotar = true) }
                if (j.progresso >= 0) { Progresso(j.progresso / 100f); Rotulo("${j.progresso}% da estimativa, ${j.falta}", n = 13, cor = c.fraco) } else if (j.falta.isNotEmpty()) Rotulo(j.falta, n = 13, cor = c.fraco)
                if (j.infinito && !j.finalizado) Botao("Finalizar", "circle-check", Tipo.CONTORNO, Modifier.fillMaxWidth()) { terminar { cb.finalizei(j.id) } }
                if (j.situacao == "playing") {
                    Botao("Zerado", "flag", Tipo.CONTORNO, Modifier.fillMaxWidth()) { terminar { cb.zerei(j.id) } }
                    Botao("Dropar", "circle-x", m = Modifier.fillMaxWidth()) { terminar { cb.abandonei(j.id) } }
                }
            }
            if (j.naFila) Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Botao("Começar a jogar", "play", Tipo.PRIMARIO, Modifier.fillMaxWidth()) { cb.mudarSituacao(j.id, "playing") }
                val cheia = t.proximos.size >= MAXIMO_NA_FILA
                if (j.fila > 0 || !cheia) Botao(if (j.fila > 0) "Tirar dos próximos" else "Colocar nos próximos", if (j.fila > 0) "list-x" else "list-plus", m = Modifier.fillMaxWidth()) { if (j.fila > 0) cb.sairDaFila(j.id) else cb.entrarNaFila(j.id) }
                if (j.fila == 0) Paragrafo(if (cheia) "Os $MAXIMO_NA_FILA lugares dos próximos estão ocupados. Tire um jogo de lá para colocar este." else "Os próximos são os jogos que você decidiu jogar em seguida, em ordem.", n = 13, cor = c.fraco)
            }
            if (editando) {
                if (aparece("score", j.situacao) || j.nota != null) ComNome("Nota") { Notas(j.nota) { cb.salvar(j.id, "score" to it?.toString()) } }
                if (aparece("hundred", j.situacao) || j.cem) {
                    Interruptor(if (j.cem) "Fiz 100%" else "Marcar 100%", j.cem, dourado = true) { cb.salvar(j.id, "hundred" to if (it) "1" else "0") }
                    if (j.cem) ComNome("Fez 100% em") { CampoData(f["hundred_on"], { f["hundred_on"] = it }, "Fez 100% em") { f["hundred_on"] = it; confirmar("hundred_on") } }
                }
                CamposDoJogo(f, j.situacao, t, j.vontade.orEmpty(), { cb.salvar(j.id, "interest" to it) }, ::confirmar)
            } else Fatos(j)

            Painel(if (j.naFila) "Anotações" else "Sua opinião", "pen-line") {
                if (editando) { CampoComprido(f["review"], { f["review"] = it }, if (j.naFila) "Por que você quer jogar, quem indicou…" else "O que você achou do jogo?", if (j.naFila) "Anotações" else "Sua opinião", 10000, 6) { confirmar("review") } }
                else if (j.opiniao != null) SelectionContainer { Paragrafo(j.opiniao!!, n = 15, cor = c.texto) }
                else Botao(if (j.naFila) "Escrever uma anotação" else "Escrever a sua opinião", "pencil") { editando = true }
            }
            Jogatinas(cb, t, j, editando)
            Rejogadas(cb, t, j, editando)
            val top = t.favoritos.entries.firstOrNull { it.value == j.id }?.key
            val livre = (1..10).firstOrNull { it !in t.favoritos }
            Painel("Favoritos", "heart") {
                Paragrafo(if (top != null) "Está em ${top}º nos seus 10 favoritos." else if (livre == null) "Os 10 favoritos estão completos." else "Ainda não está nos seus 10 favoritos.", cor = c.fraco)
                if (top != null || livre == null) Botao("Organizar os favoritos", "heart") { cb.ir(Pagina.FAVORITOS) } else Botao("Colocar nos favoritos", "plus") { cb.guardarFavoritos(t.favoritos + (livre to j.id)) }
            }
            val historia = remember(t, j) { historico(j, t.rejogadas.filter { it.jogo == j.id }, t.registro.filter { it.jogo == j.id }) }
            if (historia.isNotEmpty()) Painel("Histórico", "history") {
                for ((dia, icone, texto) in historia) Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) { Icone(icone, c.fraco, 15.dp); Column { Paragrafo(texto, cor = c.texto); Rotulo(dataParaLer(dia), n = 13, cor = c.fraco) } }
            }
            if (editando) Painel("Remover", "trash-2") {
                Paragrafo("O jogo sai da biblioteca, mas fica $DIAS_NA_LIXEIRA dias em Ajustes › Removidos recentemente. Dá para desfazer.", cor = c.fraco)
                Botao("Remover da biblioteca", "trash-2", Tipo.PERIGO) { cb.remover(j.id) { if (cb.lugar.jogo == j.id) cb.voltar() } }
            }
        }
    }
}

/** A linha do tempo do jogo: (dia, ícone, texto), da data mais antiga para a mais nova. */
fun historico(j: Jogo, rejogadas: List<Rejogada>, registro: List<Registro>): List<Triple<String, String, String>> = buildList {
    diaLocal(j.criado)?.let { d -> val onde = SITUACOES[registro.firstOrNull { it.tipo == "added" }?.para]; add(Triple(d, "plus", "Adicionado à biblioteca" + if (onde != null) " ($onde)" else "")) }
    if (j.comecou != null) add(Triple(j.comecou!!, "circle-play", "Começou a jogar"))
    if (j.terminou != null && (j.situacao == "played" || j.situacao == "dropped")) add(Triple(j.terminou!!, if (j.situacao == "played") "circle-check" else "circle-x", if (j.situacao == "played") "Zerou" else "Abandonou"))
    if (j.finalizado) add(Triple(j.terminou!!, "circle-check", "Finalizou"))
    if (j.cem && j.cemEm != null) add(Triple(j.cemEm!!, "trophy", "Fez 100%"))
    for (r in rejogadas) (r.terminou ?: r.comecou)?.let { add(Triple(it, "repeat", "Rejogou" + if (r.segundos != null) " (${duracao(r.segundos)})" else "")) }
    val datas = mapOf("playing" to j.comecou, "played" to j.terminou, "dropped" to j.terminou)
    for (a in registro) if (a.tipo == "status" && a.para in SITUACOES && datas[a.para] != a.dia) add(Triple(a.dia, "history", "Passou para ${SITUACOES[a.para]}"))
}.sortedBy { it.first }

@Composable
private fun Fatos(j: Jogo) {
    val l = buildList {
        if (j.comecou != null) add((if (j.infinito && !j.finalizado) "Jogando desde" else "Iniciado em") to dataParaLer(j.comecou))
        if (j.terminou != null) add((if (j.situacao == "dropped") "Abandonado em" else "Finalizado em") to dataParaLer(j.terminou))
        val partido = j.depois > 0 && !j.infinito      // um infinito não se zera: é tudo um tempo só
        if (j.segundos != null || (j.infinito && j.depois > 0)) add((if (partido) "Para zerar" else "Tempo jogado") to horasExatas((j.segundos ?: 0) + if (partido) 0 else j.depois))
        if (partido) { add("Depois de zerar" to horasExatas(j.depois)); if (j.segundos != null) add("Ao todo" to horasExatas(j.segundos!! + j.depois)) }
        if (j.estimados != null && !j.infinito) add("Duração estimada" to j.duracaoEstimada)
        if (j.dificuldade != null) add("Dificuldade" to "${j.dificuldade} · ${DIFICULDADES[j.dificuldade]?.first.orEmpty()}")
        if (j.naFila) add("Vontade de jogar" to VONTADES[j.vontade.orEmpty()].orEmpty())
        if (j.conclusao != null) add("Condição de zeramento" to j.conclusao!!)
        if (j.motivo != null) add("Por que abandonou" to j.motivo!!)
    }
    if (l.isNotEmpty()) Painel { for ((nome, valor) in l) Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) { Paragrafo(nome, Modifier.width(118.dp), 14, cara.fraco); Paragrafo(valor, Modifier.weight(1f), 15, cara.texto) } }
}

@Composable
private fun Jogatinas(cb: Cerebro, t: Tudo, j: Jogo, editando: Boolean) {
    val l = remember(t, j.id) { t.jogatinas.filter { it.jogo == j.id } }
    if (j.naFila && l.isEmpty()) return
    var todas by remember(j.id) { mutableStateOf(false) }
    Painel("Histórico de jogatinas", "timer") {
        Paragrafo(if (l.isEmpty()) "Cada jogatina que você concluir no cronômetro ou anotar aparece aqui, com o dia e o tempo exato."
            else "${plural(l.size, "jogatina", "jogatinas")}, ${horasExatas(l.sumOf { it.segundos })} ao todo. " + if (j.depois > 0) "O que é de depois de zerar fica à parte do tempo que você levou para zerar." else "Já está somado no tempo jogado.", cor = cara.fraco)
        for (s in if (todas) l else l.take(6)) Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) { Rotulo(dataParaLer(s.dia), cor = cara.texto2); if (s.depois) Rotulo("depois de zerar", n = 12, cor = cara.fraco) }
            Rotulo(horasExatas(s.segundos), peso = Peso.FORTE)
            if (editando) {
                Botao(icone = "pencil", tipo = Tipo.FANTASMA, dica = "Corrigir a jogatina de ${dataParaLer(s.dia)}", compacto = true) { cb.janela = Janela.Corrigir(s) }
                Botao(icone = "trash-2", tipo = Tipo.FANTASMA, dica = "Apagar a jogatina de ${dataParaLer(s.dia)}", compacto = true) {
                    cb.janela = Janela.Confirmar("Apagar esta jogatina?", "O tempo dela (${horasExatas(s.segundos)}, em ${dataParaLer(s.dia)}) sai do total do jogo e do diário.", "Apagar", true) { cb.fazer<Unit> { it.cronometro.removerJogatina(s.id) } }
                }
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Botao("Anotar tempo", "plus", compacto = true) { cb.janela = Janela.Anotar(j.id) }
            if (l.size > 6) Botao(if (todas) "Mostrar menos" else "Ver todas", tipo = Tipo.FANTASMA, compacto = true) { todas = !todas }
        }
    }
}

@Composable
private fun Rejogadas(cb: Cerebro, t: Tudo, j: Jogo, editando: Boolean) {
    val l = remember(t, j.id) { t.rejogadas.filter { it.jogo == j.id } }
    if (j.situacao != "played" && j.situacao != "dropped" && l.isEmpty()) return
    Painel("Rejogadas", "repeat") {
        if (l.isEmpty()) Paragrafo("Jogou de novo? Registre aqui. A data e o tempo entram no diário e no total de horas, sem mexer na primeira vez.", cor = cara.fraco)
        for (r in l) Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                val datas = if (r.comecou != null && r.terminou != null && r.comecou != r.terminou) "${dataParaLer(r.comecou)} a ${dataParaLer(r.terminou)}" else dataParaLer(r.terminou ?: r.comecou).ifEmpty { "Sem data" }
                Paragrafo(listOfNotNull(datas, duracao(r.segundos).ifEmpty { null }, r.console).joinToString(), n = 15, cor = cara.texto)
                if (r.nota != null) Paragrafo(r.nota!!)
            }
            if (editando) {
                Botao(icone = "pencil", tipo = Tipo.FANTASMA, dica = "Corrigir esta rejogada", compacto = true) { cb.janela = Janela.Rejogar(j.id, r) }
                Botao(icone = "trash-2", tipo = Tipo.FANTASMA, dica = "Apagar esta rejogada", compacto = true) { cb.janela = Janela.Confirmar("Apagar esta rejogada?", "Ela sai do diário e do total de horas. O jogo não muda.", "Apagar", true) { cb.fazer<Unit> { it.removerRejogada(r.id) } } }
            }
        }
        Botao("Registrar rejogada", "plus", compacto = true) { cb.janela = Janela.Rejogar(j.id) }
    }
}

// ---------- Adicionar ----------
@Composable
fun TelaAdicionar(cb: Cerebro, t: Tudo, lugar: Lugar) {
    val c = cara
    val hoje = dataParaLer(cb.hoje.toString())
    var vez by remember { mutableIntStateOf(0) }
    var situacao by remember { mutableStateOf(lugar.valor.ifEmpty { cb.gostos.ultimaSituacao }) }
    val f = remember(vez) { Formulario() }
    var capa by remember(vez) { mutableStateOf<String?>(null) }
    var nota by remember(vez) { mutableStateOf<Int?>(null) }
    var cem by remember(vez) { mutableStateOf(false) }
    var vontade by remember(vez) { mutableStateOf("") }
    var proximos by remember(vez) { mutableStateOf(false) }
    var errado by remember(vez) { mutableStateOf(false) }
    var posta by remember(vez) { mutableStateOf<String?>(null) }      // a data que o aplicativo preencheu sozinho
    val rolagem = rememberScrollState()
    fun arrumarData() { posta?.let { if (it != DATA_AUTOMATICA[situacao] && f[it] == hoje) f[it] = "" }; posta = null; DATA_AUTOMATICA[situacao]?.let { if (f[it].isEmpty()) { f[it] = hoje; posta = it } } }
    LaunchedEffect(vez) { arrumarData(); rolagem.scrollTo(0) }
    val cancelar = { capa?.let(cb::descartarCapa); cb.voltar() }
    BackHandler { cancelar() }
    val escolher = escolherImagem { u -> cb.prepararCapa(u) { nova -> capa?.let(cb::descartarCapa); capa = nova } }
    val fila = situacao in SITUACOES_DA_FILA

    fun enviar(outro: Boolean, mesmoRepetido: Boolean = false) {
        if (f["name"].isBlank()) { errado = true; return cb.erro("Informe o nome do jogo.") }
        val d = LinkedHashMap<String, String?>().apply {
            put("name", f["name"]); put("status", situacao); for (k in listOf("console", "genre", "subgenre", "review")) put(k, f[k])
            for (k in listOf("started_on", "finished_on", "playtime", "difficulty", "completion", "drop_reason", "estimate")) if (situacao in CAMPOS_POR_SITUACAO.getValue(k)) put(k, f[k])
            if (situacao in CAMPOS_POR_SITUACAO.getValue("score")) put("score", nota?.toString())
            if (situacao == "played") put("hundred", if (cem) "1" else "0")
            if (fila) put("interest", vontade)
        }
        val quer = fila && proximos
        cb.fazer(depois = { (r, cheia) ->
            val repetido = r.repetido
            if (repetido != null) cb.janela = Janela.Confirmar("Cadastrar de novo?", "“${repetido.nome}” já está na biblioteca (${listOfNotNull(repetido.nomeDaSituacao, repetido.console).joinToString()}). Quer cadastrar de novo mesmo assim?", "Cadastrar") { enviar(outro, true) }
            else {
                if (cheia != null) cb.erro(cheia)
                capa = null
                cb.aviso("ok", "“${limpo(d["name"])}” adicionado em ${SITUACOES[situacao]}." + if (outro) " Pode cadastrar o próximo." else "")
                if (outro) { val console = f["console"]; vez++; f.v.clear(); guardarConsole = console } else cb.trocar(Lugar(Pagina.JOGO, r.jogo))
            }
        }) { a -> val r = a.adicionar(d, capa, mesmoRepetido); r to if (quer && r.repetido == null) try { a.entrarNaFila(r.jogo); null } catch (e: Aviso) { e.message } else null }
    }
    LaunchedEffect(f) { guardarConsole?.let { f["console"] = it }; guardarConsole = null }

    Column(Modifier.fillMaxSize().verticalScroll(rolagem).padding(horizontal = 16.dp).padding(top = 14.dp, bottom = 34.dp), Arrangement.spacedBy(18.dp)) {
        Rotulo("Adicionar jogo", n = 28, titulo = true)
        ComNome("Nome do jogo") {
            Campo(f["name"], { f["name"] = it; errado = false }, Modifier.fillMaxWidth(), "Ex.: Hollow Knight", "Nome do jogo", errado = errado)
            val parecidos = remember(f["name"], t) { parecidos(t, f["name"]) }
            if (parecidos.isNotEmpty()) Column(Modifier.fillMaxWidth().caixa(c, c.superficie, c.linha).padding(10.dp), Arrangement.spacedBy(6.dp)) {
                Rotulo("Já na biblioteca", n = 13, cor = c.fraco)
                for (j in parecidos) Row(Modifier.fillMaxWidth().toque("Abrir ${j.nome}") { cb.abrirJogo(j.id) }, Arrangement.spacedBy(10.dp), Alignment.CenterVertically) {
                    Capa(j, Modifier.size(26.dp, 39.dp), 26.dp, 5.dp)
                    Column(Modifier.weight(1f)) { Rotulo(j.nome, peso = Peso.MEIO); Rotulo(listOfNotNull(j.nomeDaSituacao, j.console).joinToString(), n = 13, cor = c.fraco) }
                }
            }
        }
        ComNome("Situação") { Situacoes(situacao) { situacao = it; arrumarData() }; Paragrafo(DICAS_DAS_SITUACOES[situacao].orEmpty(), n = 13, cor = c.fraco) }
        if (fila) Interruptor("Colocar nos próximos", proximos) { proximos = it }
        Row(horizontalArrangement = Arrangement.spacedBy(14.dp), verticalAlignment = Alignment.CenterVertically) {
            Capa(null, Modifier.size(90.dp, 135.dp), 90.dp, arquivo = capa)
            Column(Modifier.weight(1f), Arrangement.spacedBy(8.dp)) {
                Botao(if (capa != null) "Trocar a capa" else "Escolher a capa", "image-plus", aoTocar = escolher)
                if (capa != null) Botao("Tirar", "trash-2", Tipo.FANTASMA) { capa?.let(cb::descartarCapa); capa = null }
                else Paragrafo("Da galeria do aparelho. Pode ficar para depois.", n = 13, cor = c.fraco)
            }
        }
        if (situacao in CAMPOS_POR_SITUACAO.getValue("score")) ComNome("Nota") { Notas(nota) { nota = it } }
        if (situacao == "played") Interruptor("Fiz 100%", cem, dourado = true) { cem = it }
        CamposDoJogo(f, situacao, t, vontade, { vontade = it })
        Painel(if (fila) "Anotações" else "Sua opinião", "pen-line") { CampoComprido(f["review"], { f["review"] = it }, if (fila) "Por que você quer jogar, quem indicou…" else "O que você achou do jogo?", if (fila) "Anotações" else "Sua opinião", 10000, 4) }
        Botao("Adicionar à biblioteca", "check", Tipo.PRIMARIO, Modifier.fillMaxWidth()) { enviar(false) }
        Botao("Adicionar e cadastrar outro", "plus", m = Modifier.fillMaxWidth()) { enviar(true) }
        Botao("Cancelar", tipo = Tipo.FANTASMA, m = Modifier.fillMaxWidth(), aoTocar = cancelar)
    }
}

/** Quem cadastra vários em seguida costuma repetir o console. */
private var guardarConsole: String? = null

private fun parecidos(t: Tudo, nome: String): List<Jogo> {
    val p = chaveDaBusca(nome)
    if (p.length < 2) return emptyList()
    return t.jogos.mapNotNull { j -> val k = chaveDaBusca(j.nome); (if (k == p) 0 else if (k.startsWith(p) || (p.startsWith(k) && k.length >= 4)) 1 else if (p in k) 2 else null)?.let { it to j } }.sortedWith(compareBy({ it.first }, { chave(it.second.nome) })).take(4).map { it.second }
}
