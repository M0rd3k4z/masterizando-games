package mg

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.FilterQuality
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import mg.nucleo.*

private const val PLANILHA = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

/** O que os Ajustes mostram e não está na memória das outras telas. */
private class Situacao(val ultima: Long?, val guardadas: Copias.Guardadas, val lixeira: List<NaLixeira>, val limpavel: Boolean, val limpeza: Pair<String, String>?, val jornada: String, val listas: Listas, val nomeDaCopia: String, val nomeDaPlanilha: String)

@Composable
fun TelaAjustes(cb: Cerebro, t: Tudo, lugar: Lugar) {
    var aba by rememberSaveable { mutableStateOf("dados") }
    var s by remember { mutableStateOf<Situacao?>(null) }
    LaunchedEffect(t) {
        cb.fazer(reler = false, depois = { x: Situacao -> s = x }) { a ->
            Situacao(a.seguranca.ultima, a.seguranca.guardadas(), a.lixeira(), a.seguranca.temOQueLimpar, a.seguranca.guardadaAoLimpar, dataParaLer(a.ajuste("journey_start")), Dados.listas(a.banco), a.seguranca.nome(), Planilha(a).nome())
        }
    }
    Rolagem(aba, 16.dp) {
        Rotulo("Ajustes", n = 28, titulo = true)
        Abas(listOf(Escolha("dados", "Seus dados"), Escolha("personalizar", "Personalizar"), Escolha("app", "O aplicativo")), aba) { aba = it }
        val x = s ?: return@Rolagem
        when (aba) { "dados" -> SeusDados(cb, t, x, lugar.valor == "avancado"); "personalizar" -> Personalizar(cb, x); else -> Sobre() }
    }
}

@Composable
private fun SeusDados(cb: Cerebro, t: Tudo, s: Situacao, jaAberto: Boolean) {
    val c = cara
    var avancado by rememberSaveable { mutableStateOf(jaAberto) }
    val guardar = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/zip")) { if (it != null) cb.fazerCopia(it) }
    val abrir = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { u ->
        if (u != null) cb.janela = Janela.Confirmar("Restaurar esta cópia?", "Arquivo: ${cb.nomeDo(u)}\n\n" + (if (t.jogos.isEmpty()) "Os jogos da cópia entram no aplicativo." else "A biblioteca atual (${plural(t.jogos.size, "jogo", "jogos")}) vai ser trocada pela da cópia. Antes disso, o aplicativo guarda a biblioteca atual inteira, com as capas, e você pode desfazer."), "Restaurar") { cb.restaurar(u) }
    }
    val exportar = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument(PLANILHA)) { if (it != null) cb.exportarPlanilha(it) }
    Painel("Cópia de segurança", "archive") {
        Paragrafo("Guarda num arquivo .zip tudo o que é seu: jogos, notas, opiniões, favoritos, próximos, rejogadas, jogatinas, selos de 100% e capas. O aplicativo restaura cópias feitas em qualquer versão, inclusive as antigas e as do computador.")
        Paragrafo("Desinstalar o aplicativo apaga tudo o que está nele. A cópia .zip fica fora dele, no lugar que você escolher, e também abre no computador.", cor = c.alerta)
        val velha = t.jogos.isNotEmpty() && (s.ultima == null || s.ultima > 30)
        Row(horizontalArrangement = Arrangement.spacedBy(9.dp)) { Icone(if (velha) "triangle-alert" else "circle-check", if (velha) c.alerta else c.bom, 17.dp); Paragrafo((if (s.ultima != null) "Última cópia .zip feita ${haQuantoTempo(s.ultima)}." else "Você ainda não fez nenhuma cópia .zip por aqui.") + if (velha) " Que tal fazer uma agora?" else "", Modifier.weight(1f), cor = if (velha) c.alerta else c.texto2) }
        Botao("Fazer cópia de segurança (.zip)", "download", Tipo.PRIMARIO, Modifier.fillMaxWidth()) { guardar.launch(s.nomeDaCopia) }
        Botao("Restaurar uma cópia", "upload", m = Modifier.fillMaxWidth()) { abrir.launch(arrayOf("application/zip", "application/x-zip-compressed", "application/octet-stream", "application/vnd.sqlite3", "application/x-sqlite3")) }
        Paragrafo("Por garantia, o aplicativo também guarda sozinho uma cópia dos dados por dia (as últimas 14) e antes de importar, de restaurar, de limpar tudo e de renomear em todos os jogos." + if (s.guardadas.quantas > 0) " " + (if (s.guardadas.quantas == 1) "Há 1 guardada agora." else "Há ${s.guardadas.quantas} guardadas agora.") else "", n = 13, cor = c.fraco)
    }
    Painel("Removidos recentemente", "history") {
        Paragrafo(if (s.lixeira.isEmpty()) "Nenhum jogo removido nos últimos $DIAS_NA_LIXEIRA dias." else "Ficam aqui por $DIAS_NA_LIXEIRA dias, com nota, opinião, capa, rejogadas e os lugares nos favoritos e nos próximos.", cor = c.fraco)
        for (l in s.lixeira) Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
            Capa(null, Modifier.size(32.dp, 48.dp), 32.dp, 5.dp, arquivo = l.capa)
            Column(Modifier.weight(1f)) { Rotulo(l.nome, peso = Peso.MEIO); Rotulo("Removido em ${l.quando}", n = 13, cor = c.fraco, linhas = 2) }
            Botao("Devolver", "undo-2", compacto = true) { cb.trazerDeVolta(l.id) }
        }
    }
    Painel("Planilha do Excel", "file-spreadsheet") {
        Paragrafo("Exporta a biblioteca no formato da planilha “Jogos Zerados”: zerados, abandonados, fila e desejos, rejogadas, painel e listas. Serve para conferir, imprimir ou guardar em outro formato.")
        Botao("Exportar planilha (.xlsx)", "download") { exportar.launch(s.nomeDaPlanilha) }
    }
    Row(Modifier.fillMaxWidth().caixa(c, c.superficie, c.linha).toque { avancado = !avancado }.padding(14.dp), Arrangement.spacedBy(10.dp), Alignment.CenterVertically) {
        Icone("sliders-horizontal", c.fraco)
        Column(Modifier.weight(1f)) { Rotulo("Avançado", peso = Peso.FORTE); Paragrafo("Importar planilha, capas em lote e renomear valores", n = 13, cor = c.fraco) }
        Icone(if (avancado) "chevron-up" else "chevron-down", c.fraco)
    }
    if (avancado) { ImportarPlanilha(cb); CapasEmLote(cb, t); Renomear(cb, t) }
    Painel("Começar do zero", "trash-2") {
        Paragrafo(if (s.limpavel) "Apaga tudo o que você catalogou e deixa o Masterizando Games vazio, como na primeira vez. Antes de limpar, ele pede confirmação e guarda uma cópia de tudo." else "O Masterizando Games já está vazio. É só começar a catalogar.")
        if (s.limpavel) Botao("Limpar tudo", "trash-2", Tipo.PERIGO) { cb.janela = Janela.Limpar }
        s.limpeza?.let { (nome, quando) ->
            Risco()
            Paragrafo("O que havia antes da limpeza de $quando está guardado.", cor = c.fraco)
            Botao("Trazer de volta", "undo-2") { cb.janela = Janela.Confirmar("Trazer de volta?", "A biblioteca de antes da limpeza volta inteira e entra no lugar da atual" + if (t.jogos.isNotEmpty()) " (${plural(t.jogos.size, "jogo", "jogos")}). A atual também fica guardada." else ".", "Trazer de volta") { cb.trazerBiblioteca(nome) } }
        }
    }
}

@Composable
private fun ImportarPlanilha(cb: Cerebro) {
    var manda by remember { mutableStateOf(false) }
    val abrir = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { if (it != null) cb.previaDaPlanilha(it, manda) }
    Painel("Importar planilha", "folder-input") {
        Paragrafo("Lê as abas de jogos zerados, abandonados e da fila, as rejogadas, as listas de consoles e os favoritos. Antes de gravar, o aplicativo mostra uma prévia e guarda uma cópia dos dados.")
        Interruptor("A planilha manda: substituir os valores do aplicativo pelos da planilha", manda) { manda = it }
        Paragrafo(if (manda) "Os valores da planilha substituem os do aplicativo. Células vazias nunca apagam nada, e capa e opinião nunca são apagadas." else "Só os campos vazios no aplicativo são preenchidos, e a situação só avança (Jogando para Zerado). Capa e opinião nunca são apagadas.", n = 13, cor = cara.fraco)
        Botao("Escolher a planilha (.xlsx)", "folder-input") { abrir.launch(arrayOf(PLANILHA, "application/octet-stream")) }
    }
}

@Composable
private fun CapasEmLote(cb: Cerebro, t: Tudo) {
    var trocar by remember { mutableStateOf(false) }
    // aqui é preciso o nome de cada arquivo, que a janela da galeria não entrega: por isso, a janela de arquivos
    val abrir = rememberLauncherForActivityResult(ActivityResultContracts.OpenMultipleDocuments()) { if (it.isNotEmpty()) cb.capasEmLote(it, trocar) }
    val sem = t.jogos.count { it.capa == null }
    Painel("Capas em lote", "images") {
        Paragrafo("Escolha várias imagens de uma vez. O nome de cada arquivo vira o nome do jogo (por exemplo, “Hollow Knight.jpg”): se o jogo já existe, a capa entra nele; se não existe, ele é criado na fila. " +
            if (sem == 0) "Todos os jogos já têm capa." else if (sem == 1) "1 jogo está sem capa agora." else "$sem jogos estão sem capa agora.")
        Interruptor("Substituir as capas que já existem", trocar) { trocar = it }
        Botao("Escolher as imagens", "image-plus") { abrir.launch(arrayOf("image/*")) }
    }
}

@Composable
private fun Renomear(cb: Cerebro, t: Tudo) {
    var campo by remember { mutableStateOf("console") }
    var escolhido by remember { mutableStateOf("") }
    var novo by remember { mutableStateOf("") }
    var valores by remember { mutableStateOf(emptyList<Acervo.EmUso>()) }
    LaunchedEffect(t, campo) { cb.fazer(reler = false, depois = { l: List<Acervo.EmUso> -> valores = l; if (l.none { it.nome == escolhido }) escolhido = "" }) { it.emUso(campo) } }
    Painel("Renomear em todos os jogos", "text-cursor-input") {
        Paragrafo("Troca o nome de um console, gênero ou subgênero em todos os jogos que o usam e nas listas de sugestões. Se o nome novo já existir, os dois se juntam.")
        Segmentos(NOMES_DOS_CAMPOS.map { (k, n) -> Escolha(k, n.replaceFirstChar { it.uppercase() }) }, campo) { campo = it; escolhido = ""; novo = "" }
        Lista(valores.map { Escolha(it.nome, "${it.nome} (${plural(it.quantos, "jogo", "jogos")})") }, escolhido, Modifier.fillMaxWidth(), "Escolha o que renomear") { escolhido = it }
        Campo(novo, { novo = it }, Modifier.fillMaxWidth(), "Nome novo", limite = 60)
        val v = valores.firstOrNull { it.nome == escolhido }
        Botao("Renomear", "check", ligado = v != null && novo.isNotBlank()) {
            val junta = valores.any { chave(it.valor) == chave(novo) && chave(it.valor) != chave(v!!.valor) && it.genero == v.genero }
            cb.janela = Janela.Confirmar("Renomear em todos os jogos?", "“${v!!.valor}” passa a se chamar “${novo.trim()}” em ${plural(v.quantos, "jogo", "jogos")}." + (if (junta) " Atenção: esse nome já é usado por outros jogos, e os dois grupos vão virar um só." else "") + " Uma cópia dos dados é guardada antes, e o aviso traz o botão “Desfazer”.", "Renomear") { cb.renomear(campo, v.valor, novo, v.genero) { novo = ""; escolhido = "" } }
        }
    }
}

@Composable
private fun Personalizar(cb: Cerebro, s: Situacao) {
    val c = cara
    val g = cb.gostos
    Painel("Aparência", "palette") {
        for ((k, nome, texto) in listOf(Triple("retro", "Retrô", "Pixel art, fim de tarde e TV de tubo"), Triple("futurista", "Futurista", "Preto, amarelo e vermelho, com falhas de sinal")))
            Column(Modifier.fillMaxWidth().caixa(c, c.superficie2, if (g.cara == k) c.acento else c.linha, if (g.cara == k) 2.dp else 1.dp).toque("Cara $nome", androidx.compose.ui.semantics.Role.RadioButton) { cb.mudarGosto("cara", k) }.padding(8.dp), Arrangement.spacedBy(8.dp)) {
                Image(figura(if (k == "retro") "retro-tarde" else "futurista-cidade"), null, Modifier.fillMaxWidth().height(74.dp).clip(c.forma(8.dp)), contentScale = ContentScale.Crop, filterQuality = FilterQuality.None)
                Row(horizontalArrangement = Arrangement.spacedBy(9.dp), verticalAlignment = Alignment.CenterVertically) { Icone(if (k == "retro") "gamepad-2" else "zap", if (g.cara == k) c.acento else c.texto2); Column(Modifier.weight(1f)) { Rotulo(nome, peso = Peso.FORTE); Paragrafo(texto, n = 13, cor = c.fraco) }; if (g.cara == k) Icone("circle-check", c.acento) }
            }
        Paragrafo("Para trocar de qualquer tela, use o botão no topo.", n = 13, cor = c.fraco)
        ComNome("Capas da Biblioteca") { Segmentos(listOf(Escolha("p", "Pequenas"), Escolha("m", "Médias"), Escolha("g", "Grandes")), g.capas) { cb.mudarGosto("coverSize", it) } }
    }
    Painel("Início", "house") {
        ComNome("Ao abrir o aplicativo") { Segmentos(listOf(Escolha("home", "Início", "house"), Escolha("library", "Biblioteca", "library-big")), g.inicio) { cb.mudarGosto("start", it) } }
        ComNome("Meta de ${cb.hoje.year}") { Botao(if (g.meta > 0) "${plural(g.meta, "jogo", "jogos")}. Mudar" else "Definir meta", "target") { cb.janela = Janela.Meta } }
        ComNome("O que aparece no Início") {
            Paragrafo("O Início começa com quatro seções. Ligue as outras que quiser ver.", n = 13, cor = c.fraco)
            for ((k, nome) in SECOES_DO_INICIO) Interruptor(nome, k !in g.escondidas, Modifier.fillMaxWidth()) { liga -> cb.fazer<Unit> { it.esconderSecoes(if (liga) g.escondidas - k else g.escondidas + k) } }
        }
    }
    Painel("Jornada", "calendar") {
        var data by remember(s.jornada) { mutableStateOf(s.jornada) }
        Paragrafo("A data em que você começou a registrar os seus jogos. As Estatísticas contam os dias a partir dela.")
        CampoData(data, { data = it }, "Início da jornada")
        Botao("Salvar data", "check", ligado = data != s.jornada) { cb.fazer<Unit>(depois = { cb.aviso("ok", "Data guardada.") }) { it.mudarInicioDaJornada(data) } }
    }
    ListasDeSugestoes(cb, s.listas)
}

@Composable
private fun ListasDeSugestoes(cb: Cerebro, l: Listas) {
    val c = cara
    var abertas by remember { mutableStateOf(false) }
    Painel("Listas de sugestões", "list") {
        Paragrafo("As sugestões dos campos Console, Gênero e Subgênero. Um valor novo digitado num jogo entra na lista sozinho; aqui você arruma a ordem e tira o que não usa.")
        if (!abertas) { Botao("Editar as listas", "pen-line") { abertas = true }; return@Painel }
        var consoles by remember(l) { mutableStateOf(l.consoles.joinToString("\n")) }
        var generos by remember(l) { mutableStateOf(l.generos.joinToString("\n")) }
        val tipos = remember(l) { mutableStateMapOf<String, String>().apply { for (g in l.generos) put(g, l.tipos[g].orEmpty().joinToString("\n")) } }
        var genero by remember(l) { mutableStateOf(l.generos.firstOrNull().orEmpty()) }
        Paragrafo("Um item por linha. Valores que já estão em jogos continuam aparecendo.", n = 13, cor = c.fraco)
        ComNome("Consoles") { CampoComprido(consoles, { consoles = it }, "", "Consoles", 20000, 6) }
        ComNome("Gêneros") { CampoComprido(generos, { generos = it }, "", "Gêneros", 20000, 6) }
        ComNome("Subgêneros de") {
            Lista(l.generos.map { Escolha(it, it) }, genero, Modifier.fillMaxWidth(), "Gênero") { genero = it }
            CampoComprido(tipos[genero].orEmpty(), { tipos[genero] = it }, "", "Subgêneros de $genero", 5000, 5)
        }
        Botao("Salvar listas", "check", Tipo.PRIMARIO, Modifier.fillMaxWidth()) { cb.fazer<Unit>(depois = { abertas = false; cb.aviso("ok", "Listas guardadas.") }) { it.guardarListas(consoles.lines(), generos.lines(), tipos.mapValues { x -> x.value.lines() }) } }
        Botao("Voltar gêneros para a lista padrão", tipo = Tipo.FANTASMA, m = Modifier.fillMaxWidth(), meio = true) {
            cb.janela = Janela.Confirmar("Voltar os gêneros para a lista padrão?", "As listas de gêneros e subgêneros voltam ao padrão. Os jogos não mudam, e os gêneros que eles usam continuam aparecendo.", "Voltar para o padrão") { cb.fazer<Unit>(depois = { abertas = false }) { it.generosPadrao() } }
        }
        Botao("Fechar sem salvar", tipo = Tipo.FANTASMA, m = Modifier.fillMaxWidth()) { abertas = false }
    }
}

@Composable
private fun Sobre() {
    val c = cara
    Painel("Onde ficam os seus dados", "folder-open") { Paragrafo("Jogos e capas ficam na área particular do aplicativo, onde nenhum outro aplicativo entra. Atualizar não mexe neles. Desinstalar apaga: antes, faça uma cópia de segurança.") }
    Painel("Sobre", "info") {
        Rotulo("Masterizando Games ${BuildConfig.VERSION_NAME}", n = 17, peso = Peso.FORTE)
        Paragrafo("O diário dos seus jogos: guarde a sua coleção, cronometre cada jogatina, dê nota, escreva o que achou e veja o seu ano em jogos. Para Linux, Windows e Android.")
        Paragrafo("Não coleta nenhum dado seu e funciona 100% sem internet. Não tem conta, anúncio nem rastreador: o que você escreve fica só neste aparelho.")
        Paragrafo("É um programa de código aberto (licença GPL-3.0): qualquer pessoa pode ler como ele é feito, conferir e melhorar.")
        Paragrafo("Achou um defeito ou teve uma ideia? Conte na página do projeto:")
        SelectionContainer { Paragrafo("https://github.com/M0rd3k4z/masterizando-games/issues", cor = c.acento) }
        Paragrafo("No Android, feito com Kotlin e Jetpack Compose (licença Apache 2.0). Fontes Jersey 10, Rajdhani e Oxanium (licença SIL OFL) e ícones Lucide (licença ISC). Os textos dessas licenças vêm dentro do aplicativo.", n = 13, cor = c.fraco)
        var licenca by remember { mutableStateOf<String?>(null) }
        val a = androidx.compose.ui.platform.LocalContext.current.assets
        Botao("Ler as licenças", "notebook-text", compacto = true) { licenca = listOf("LICENSE", "LICENCA-Compose-Apache-2.0.txt", "LICENCA-icones-Lucide.txt", "LICENCA-Jersey-10-OFL.txt", "LICENCA-Oxanium-OFL.txt", "LICENCA-Rajdhani-OFL.txt").joinToString("\n\n————————\n\n") { n -> try { a.open(n).use { String(it.readBytes()) } } catch (e: java.io.IOException) { "" } } }
        licenca?.let { texto -> Folha("Licenças", { licenca = null }, rola = false) { val linhas = remember(texto) { texto.lines() }; androidx.compose.foundation.lazy.LazyColumn(Modifier.weight(1f, fill = false)) { items(linhas.size) { Paragrafo(linhas[it], n = 12) } } } }
    }
}
