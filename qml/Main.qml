import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtQuick.Window

ApplicationWindow {
    id: janela
    width: 1320
    height: 880
    // 980 x 620 é o menor tamanho confortável; numa tela menor que isso a janela se contenta com a tela
    minimumWidth: app.mobile ? 0 : Math.max(760, Math.min(980, Screen.desktopAvailableWidth))
    minimumHeight: app.mobile ? 0 : Math.max(480, Math.min(620, Screen.desktopAvailableHeight - 36))
    visible: false
    title: "Masterizando Games"
    color: Tema.bg
    font.family: Tema.fonte
    font.pixelSize: Tema.tTexto

    readonly property var paginas: ({ home: "Inicio.qml", library: "Biblioteca.qml", game: "Jogo.qml", add: "Adicionar.qml",
                                      diary: "Diario.qml", stats: "Estatisticas.qml", retro: "Retrospectiva.qml", favorites: "Favoritos.qml", settings: "Ajustes.qml" })
    // em qual botão do topo cada tela "mora"
    readonly property var donos: ({ home: "home", favorites: "home", library: "library", game: "library", add: "library",
                                    diary: "diary", stats: "stats", retro: "stats", settings: "settings" })
    readonly property var menu: [
        { page: "home", label: "Início", icon: "house" },
        { page: "library", label: "Biblioteca", icon: "library-big" },
        { page: "diary", label: "Diário", icon: "notebook-text" },
        { page: "stats", label: "Estatísticas", icon: "chart-column" },
        { page: "settings", label: "Ajustes", icon: "settings" }
    ]
    readonly property var listaAtalhos: [
        ["/ ou Ctrl+F", "Procurar jogo"], ["N ou Ctrl+N", "Adicionar jogo"], ["Ctrl+J", "O que jogar agora"], ["Ctrl+T", "Trocar a cara: retrô ou futurista"],
        ["Ctrl+1 a Ctrl+5", "Início, Biblioteca, Diário, Estatísticas e Ajustes"],
        ["Tab e setas", "Andar pela tela e pelos jogos"], ["M", "Ações rápidas do jogo escolhido"],
        ["Espaço", "Escolher vários jogos na Biblioteca"],
        ["E", "Editar o jogo aberto"],
        ["← →", "Jogo anterior e próximo (na página do jogo)"], ["Esc ou Alt+←", "Voltar"],
        ["Ctrl+V", "Colar a capa copiada (na página do jogo e ao adicionar)"], ["? ou F1", "Mostrar estes atalhos"]]
    readonly property bool digitando: activeFocusItem !== null && activeFocusItem.hasOwnProperty("cursorPosition")
    readonly property bool contando: app.stopwatch.active
    // no celular em pé: o menu desce para o rodapé e a busca abre por um botão
    readonly property bool celular: Tema.celular
    property bool buscaAberta: false
    readonly property bool buscando: celular && buscaAberta
    readonly property bool apertada: width < (contando ? 1460 : 1260)      // o menu fica só com os ícones
    // na janela bem pequena o nome do app vira só as iniciais
    readonly property bool estreita: width < (apertada ? (contando ? 1000 : 860) : 0)
    readonly property bool comNomeSorteio: width >= (contando ? 1660 : 1450)
    // tamanho e lugar da janela fora do modo maximizado, lembrados para a próxima abertura
    property var normal: ({ x: 0, y: 0, w: 1320, h: 880 })

    function aviso(tipo, texto, rotulo, acao) {
        avisos.append({ tipo: tipo, texto: texto, rotulo: rotulo || "", acao: acao || "" })
        if (avisos.count > 4) avisos.remove(0)
    }
    function abrirPagina() {
        Qt.inputMethod.commit()
        // antes de trocar de tela, grava o que estava sendo digitado na tela atual
        if (carregador.item && carregador.item.descarregar) carregador.item.descarregar()
        var manterBusca = busca.activeFocus && Nav.page === "library"
        if (Nav.page !== "library") buscaAberta = false        // no celular, o topo volta ao normal; o filtro continua na Biblioteca
        carregador.source = ""
        carregador.source = paginas[Nav.page] || "Inicio.qml"
        if (!manterBusca && carregador.item && !carregador.item.focoProprio) carregador.item.forceActiveFocus()
    }
    // Chamado ao fechar a janela e quando o sistema encerra o app: nada digitado se perde.
    function guardarTudo() {
        Qt.inputMethod.commit()
        if (carregador.item && carregador.item.descarregar) carregador.item.descarregar()
        app.saveStopwatch()
        if (!app.mobile) app.saveWindowState(normal.x, normal.y, normal.w, normal.h, visibility === Window.Maximized)
    }
    // O botão de um aviso ("Desfazer", "Abrir"): tira o aviso e faz o que ele oferece. Fica na janela porque
    // o próprio aviso deixa de existir no instante em que sai da lista.
    function usarAviso(indice) {
        if (indice < 0 || indice >= avisos.count) return
        var acao = avisos.get(indice).acao
        avisos.remove(indice)
        if (carregador.item) carregador.item.forceActiveFocus()      // o botão sumiu: Esc e as setas continuam valendo
        executar(acao)
    }
    function executar(acao) {
        var r = app.runAction(acao)
        if (r && r.error) { aviso("error", r.error); return }
        if (r && r.open) Nav.openGame(r.open)
        else if (r && r.go) Nav.go(r.go, r.tab ? { aba: r.tab } : {})
    }
    function cabeNaTela(x, y, w, h) {
        var telas = Qt.application.screens
        for (var i = 0; i < telas.length; ++i) {
            var t = telas[i]
            if (x + w > t.virtualX + 120 && x < t.virtualX + t.width - 120 && y >= t.virtualY - 10 && y < t.virtualY + t.height - 120) return true
        }
        return false
    }

    // Quem anda com a tecla Tab vê sempre onde está: a tela rola até o item que recebeu o foco.
    onActiveFocusItemChanged: {
        var item = activeFocusItem
        if (!item) return
        for (var p = item.parent; p; p = p.parent) {
            if (p.contentY === undefined || p.contentHeight === undefined || !p.contentItem || p.contentHeight <= p.height) continue
            var y = item.mapToItem(p.contentItem, 0, 0).y, folga = 24
            if (item.height + 2 * folga < p.height) {
                if (y - folga < p.contentY) p.contentY = Math.max(0, y - folga)
                else if (y + item.height + folga > p.contentY + p.height)
                    p.contentY = Math.max(0, Math.min(p.contentHeight - p.height, y + item.height + folga - p.height))
            }
            return
        }
    }

    onClosing: function(fechar) {
        guardarTudo()
        if (app.mobile && voltar()) fechar.accepted = false
    }
    readonly property bool temOndeVoltar: buscaAberta || Nav.history.length > 0 || Nav.page !== Nav.inicio
    function voltar() {
        if (!temOndeVoltar) return false
        if (buscaAberta) fecharBusca(); else Nav.back()
        return true
    }
    function fecharBusca() {
        buscaAberta = false
        busca.trocar("")
        Nav.setLibraryArg("q", "")
        if (carregador.item) carregador.item.forceActiveFocus()
    }
    // O Android fecha sem avisar um aplicativo que ficou para trás: ao sair da frente, tudo é gravado.
    Connections {
        target: Qt.application
        enabled: app.mobile
        function onStateChanged() { if (Qt.application.state !== Qt.ApplicationActive) janela.guardarTudo() }
    }
    onWidthChanged: anotar.restart()
    onHeightChanged: anotar.restart()
    onXChanged: anotar.restart()
    onYChanged: anotar.restart()
    Timer {
        id: anotar
        interval: 350
        onTriggered: if (janela.visibility === Window.Windowed) janela.normal = { x: janela.x, y: janela.y, w: janela.width, h: janela.height }
    }

    Component.onCompleted: {
        Nav.inicio = app.ui.start === "library" ? "library" : "home"
        Nav.page = Nav.inicio
        if (app.mobile) { Qt.callLater(janela.abrirPagina); show(); avisosDaAbertura(); return }      // o tamanho é o da tela
        var s = app.windowState()
        var lembrado = s.w >= minimumWidth && s.h >= minimumHeight
        // nunca abre maior que a tela (a moldura da janela também ocupa um pouco da altura)
        width = Math.max(minimumWidth, Math.min(lembrado ? s.w : width, Screen.desktopAvailableWidth))
        height = Math.max(minimumHeight, Math.min(lembrado ? s.h : height, Screen.desktopAvailableHeight - 36))
        if (lembrado && cabeNaTela(s.x, s.y, width, height)) { x = s.x; y = s.y }
        normal = { x: x, y: y, w: width, h: height }
        Qt.callLater(janela.abrirPagina)
        if (s.max) showMaximized(); else show()
        avisosDaAbertura()
    }
    function avisosDaAbertura() {
        var notas = app.startupNotes()
        for (var i = 0; i < notas.length; ++i) aviso(notas[i].kind, notas[i].text)
        if (app.stopwatch.recovered) Qt.callLater(sobrou.open)
    }

    function trocarCara() {
        var r = app.setUi("cara", Tema.retro ? "futurista" : "retro")
        if (r && r.error) aviso("error", r.error)
    }

    // Usado pelos testes automáticos para navegar e mexer nas telas.
    function testar(acao, valor) {
        var v = valor ? JSON.parse(valor) : {}
        if (acao === "ir") Nav.go(v.page, v.params || {})
        else if (acao === "args") { Nav.libraryScroll = 0; Nav.libraryArgs = v }
        else if (acao === "cara") app.setUi("cara", v.cara)
        else if (acao === "ui") app.setUi(v.nome, v.valor)
        else if (acao === "tamanho") { janela.width = v.w; janela.height = v.h }
        else if (acao === "pagina") return JSON.stringify(carregador.item[v.f].apply(carregador.item, v.a || []) || null)
        else if (acao === "prop") { carregador.item[v.p] = v.v }
        else if (acao === "busca") { busca.text = v.q; atrasoBusca.triggered() }
        else if (acao === "atalhos") atalhos.open()
        else if (acao === "zerar") zerar.abrir(v.id)
        else if (acao === "sugerir") sugerir.abrir()
        else if (acao === "anotarTempo") tempo.anotar(v.id)
        else if (acao === "pararCronometro") Nav.askStop()
        else if (acao === "guardar") guardarTudo()
        else if (acao === "avisos") { var t = []; for (var i = 0; i < avisos.count; ++i) t.push(avisos.get(i).texto); return JSON.stringify(t) }
        return ""
    }
    // No celular, a primeira visita a cada tela engasgava: aqui elas ficam prontas uma a uma, sem segurar quem está usando.
    property var prontas: []
    Timer {
        interval: 400; repeat: true; running: app.mobile && janela.visible && janela.prontas.length < Object.keys(janela.paginas).length
        onTriggered: {
            var nomes = Object.keys(janela.paginas)
            janela.prontas = janela.prontas.concat([Qt.createComponent(janela.paginas[nomes[janela.prontas.length]], Component.Asynchronous, janela)])
        }
    }
    Binding { target: Tema; property: "cara"; value: app.ui.cara }
    Binding { target: Tema; property: "capas"; value: app.ui.coverSize }
    Binding { target: Tema; property: "larguraJanela"; value: janela.width }
    Binding { target: Tema; property: "toque"; value: app.mobile }
    Connections {
        target: Nav
        function onPageChanged() { Qt.callLater(janela.abrirPagina) }
        function onParamsChanged() { Qt.callLater(janela.abrirPagina) }
        function onToast(kind, text) { janela.aviso(kind, text) }
        function onFocusSearch() { janela.buscaAberta = true; busca.forceActiveFocus(); busca.selectAll() }
        // Zerou com o cronômetro ligado neste jogo: primeiro o tempo é guardado, para entrar no total.
        function onAskFinish(id) {
            if (app.stopwatch.active && app.stopwatch.gameId === id) tempo.guardarCronometro(function() { zerar.abrir(id) })
            else zerar.abrir(id)
        }
        function onAskTime(id) { tempo.anotar(id) }
        function onAskStop() { tempo.guardarCronometro() }
        function onAskSuggest() { sugerir.abrir() }
        // A caixa de busca acompanha o filtro (tirar a etiqueta "Busca" também limpa a caixa).
        function onLibraryArgsChanged() {
            var q = Nav.libraryArgs.q || ""
            if (busca.escrito.trim() !== q) busca.trocar(q)
        }
    }
    Connections {
        target: app
        function onRetrospectiveSeasonChanged() { if (!app.retrospectiveSeason) Nav.closeRetrospective() }
        function onNotice(kind, text, label, action) { janela.aviso(kind, text, label, action) }
        // Um aviso com botão deixa de valer quando a ação dele já foi feita por outro caminho.
        function onNoticesGone(acao) {
            for (var i = avisos.count - 1; i >= 0; --i) {
                var a = avisos.get(i).acao
                if (a !== "" && (acao === "*" || a === acao)) avisos.remove(i)
            }
        }
        function onOpenGame(id) { Nav.openGame(id) }
        function onStopwatchFound() { sobrou.open() }
    }

    // ---------------- Barra do topo ----------------
    header: Rectangle {
        height: linhaTopo.height + (relogioCelular.visible ? 48 : 0)
        color: Tema.bg
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Tema.line }
        RowLayout {
            id: linhaTopo
            objectName: "topo"
            width: parent.width
            height: janela.celular ? 58 : 66
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.leftMargin: janela.apertada ? 14 : 22
            anchors.rightMargin: janela.apertada ? 14 : 22
            spacing: 6
            Botao {
                visible: janela.buscando || (janela.celular && ["home", "library", "diary", "stats", "settings"].indexOf(Nav.page) < 0)
                tipo: "fantasma"; icone: "arrow-left"; dica: "Voltar"
                onClicked: janela.voltar()
            }
            // O nome, com a letra e a sombra de cada cara. Na janela bem pequena vira só MG.
            Item {
                visible: !janela.buscando
                Layout.preferredWidth: nomeDoApp.implicitWidth + 6
                Layout.preferredHeight: 48
                Layout.rightMargin: janela.apertada ? 6 : 14
                Repeater {
                    readonly property int passo: 2
                    model: Tema.retro ? [{ x: passo, y: passo, cor: "#8a2d50" }] : [{ x: passo - 1, y: 0, cor: "#ff2a4d" }, { x: 1 - passo, y: 0, cor: "#3df2e4" }]
                    Text { required property var modelData; x: nomeDoApp.x + modelData.x; y: nomeDoApp.y + modelData.y; text: nomeDoApp.text; font: nomeDoApp.font; lineHeight: nomeDoApp.lineHeight; color: modelData.cor }
                }
                Rotulo {
                    id: nomeDoApp
                    objectName: "nomeDoApp"
                    anchors.verticalCenter: parent.verticalCenter
                    x: 2
                    text: janela.estreita ? "MG" : "MASTERIZANDO\nGAMES"
                    lineHeight: Tema.retro ? .72 : .92
                    elide: Text.ElideNone
                    titulo: true
                    color: Tema.retro ? "#ffc857" : Tema.accent
                    font.pixelSize: janela.estreita ? (Tema.retro ? 34 : 18) : (Tema.retro ? 27 : 17)
                    font.weight: Tema.peso(Font.ExtraBold)
                }
                Clique { nome: "Início"; activeFocusOnTab: false; onClicked: Nav.go("home", {}) }
            }
            Repeater {
                model: janela.celular ? [] : janela.menu
                Botao {
                    required property var modelData
                    text: janela.apertada ? "" : modelData.label
                    icone: modelData.icon
                    dica: janela.apertada ? modelData.label : ""
                    tipo: janela.donos[Nav.page] === modelData.page ? "ativo" : "fantasma"
                    onClicked: Nav.go(modelData.page, {})
                }
            }
            Item { visible: !janela.buscando; Layout.fillWidth: true; Layout.minimumWidth: 6 }
            Botao { visible: janela.celular && !janela.buscando; objectName: "abrirBusca"; tipo: "fantasma"; icone: "search"; dica: "Procurar jogo"; onClicked: Nav.focusSearch() }
            // O cronômetro ligado aparece em qualquer tela.
            Relogio { visible: janela.contando && !janela.celular; Layout.rightMargin: 4; onErro: function(texto) { janela.aviso("error", texto) } }
            Campo {
                id: busca
                visible: !janela.celular || janela.buscaAberta
                Layout.preferredWidth: 300
                Layout.maximumWidth: janela.celular ? 9999 : 300
                Layout.minimumWidth: 150
                Layout.fillWidth: true
                leftPadding: 38
                rightPadding: 34
                placeholderText: width < 190 ? "Procurar" : "Procurar jogo"
                Icone { nome: "search"; cor: Tema.muted; tamanho: 17; anchors.left: parent.left; anchors.leftMargin: 12; anchors.verticalCenter: parent.verticalCenter }
                Rectangle {
                    visible: busca.escrito === "" && !busca.activeFocus && !app.mobile
                    anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter
                    width: 20; height: 20; radius: 0; color: "transparent"; border.width: 1; border.color: Tema.line2
                    Text { anchors.centerIn: parent; text: "/"; color: Tema.muted; font.family: Tema.fonte; font.pixelSize: Tema.px(12) }
                }
                Icone {
                    visible: busca.escrito !== ""
                    nome: "x"; cor: Tema.muted; tamanho: 16
                    anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter
                    MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: { busca.trocar(""); Nav.setLibraryArg("q", "") } }
                }
                onTextEdited: atrasoBusca.restart()
                onPreeditTextChanged: atrasoBusca.restart()
                Keys.onEscapePressed: {
                    trocar("")
                    Nav.setLibraryArg("q", "")
                    if (carregador.item) carregador.item.forceActiveFocus()
                }
                Keys.onReturnPressed: atrasoBusca.triggered()
                Keys.onEnterPressed: atrasoBusca.triggered()
                Timer {
                    id: atrasoBusca
                    interval: 220
                    onTriggered: {
                        var q = busca.escrito.trim()
                        if (q === (Nav.libraryArgs.q || "") && Nav.page === "library") return
                        Nav.setLibraryArg("q", q)
                        if (Nav.page !== "library" && q !== "") Nav.go("library", {})
                    }
                }
            }
            Botao {
                visible: !janela.buscando
                tipo: janela.celular ? "fantasma" : "secundario"
                icone: "dices"
                text: janela.comNomeSorteio ? "O que jogar" : ""
                dica: "O que jogar agora (Ctrl+J)"
                Layout.leftMargin: 4
                onClicked: sugerir.abrir()
            }
            Botao {
                objectName: "trocarCara"
                visible: !janela.buscando
                tipo: janela.celular ? "fantasma" : "secundario"
                icone: Tema.retro ? "zap" : "gamepad-2"
                text: janela.comNomeSorteio ? (Tema.retro ? "Futurista" : "Retrô") : ""
                dica: (Tema.retro ? "Mudar para a cara futurista" : "Mudar para a cara retrô") + " (Ctrl+T)"
                Layout.leftMargin: 2
                onClicked: janela.trocarCara()
            }
            Botao {
                visible: !janela.buscando
                text: janela.apertada ? "" : "Adicionar jogo"
                dica: janela.apertada ? "Adicionar jogo (N)" : ""
                icone: "plus"
                tipo: "primario"
                Layout.leftMargin: 2
                onClicked: Nav.go("add", { status: Nav.page === "library" ? (Nav.libraryArgs.status || "") : "" })
            }
        }
        Relogio {
            id: relogioCelular
            objectName: "relogioCelular"
            visible: janela.contando && janela.celular
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 8
            anchors.horizontalCenter: parent.horizontalCenter
            onErro: function(texto) { janela.aviso("error", texto) }
        }
    }

    // ---------------- Menu do celular ----------------
    footer: Rectangle {
        visible: janela.celular && !Qt.inputMethod.visible
        height: visible ? 62 : 0
        color: Tema.bgDeep
        Rectangle { width: parent.width; height: 1; color: Tema.line }
        Row {
            objectName: "rodape"
            anchors.fill: parent
            Repeater {
                model: janela.menu
                Item {
                    id: aba
                    required property var modelData
                    readonly property bool aqui: janela.donos[Nav.page] === modelData.page
                    width: parent.width / janela.menu.length
                    height: parent.height
                    Rectangle { visible: aba.aqui; width: parent.width * .5; height: 3; color: Tema.accent; anchors.horizontalCenter: parent.horizontalCenter }
                    Column {
                        anchors.centerIn: parent
                        spacing: 3
                        Icone { nome: aba.modelData.icon; cor: aba.aqui ? Tema.accent : Tema.muted; tamanho: 21; anchors.horizontalCenter: parent.horizontalCenter }
                        Rotulo { text: aba.modelData.label; color: aba.aqui ? Tema.text : Tema.muted; font.pixelSize: Tema.px(12); anchors.horizontalCenter: parent.horizontalCenter }
                    }
                    Clique { nome: aba.modelData.label; folga: 2; onClicked: Nav.go(aba.modelData.page, {}) }
                }
            }
        }
    }

    // ---------------- Conteúdo ----------------
    Loader {
        id: carregador
        anchors.fill: parent
        asynchronous: false
        focus: true
        Image {      // a cidade ao fundo do futurista
            parent: carregador.parent
            z: -1
            visible: !Tema.retro
            anchors.bottom: parent.bottom
            width: Math.max(parent.width, 1600); height: width * 420 / 1600
            source: visible ? "../recursos/caras/futurista-cidade.png" : ""
            Rectangle { anchors.fill: parent; color: Tema.bg; opacity: .62 }
        }
        onStatusChanged: if (status === Loader.Error) console.error("Falha ao abrir a tela", source)
    }

    // ---------------- Avisos ----------------
    ListModel { id: avisos }
    Column {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: janela.celular ? 12 : 22
        spacing: 10
        z: 100
        Repeater {
            model: avisos
            Caixa {
                id: av
                Accessible.role: Accessible.AlertMessage
                Accessible.name: texto
                required property int index
                required property string tipo
                required property string texto
                required property string rotulo
                required property string acao
                readonly property color cor: tipo === "error" ? Tema.danger : (tipo === "ok" ? Tema.ok : Tema.accent)
                width: Math.min(480, janela.width - (janela.celular ? 24 : 60))
                height: linhaAviso.implicitHeight + 24
                radius: 14
                color: Tema.surface
                border.width: 1
                border.color: tipo === "error" ? Tema.danger : (tipo === "ok" ? Tema.alfa(Tema.ok, .5) : Tema.line2)
                HoverHandler { id: sobreAviso }
                Timer {
                    running: !sobreAviso.hovered
                    interval: av.rotulo !== "" ? 10000 : (av.tipo === "error" ? 8000 : 4800)
                    onTriggered: avisos.remove(av.index)
                }
                RowLayout {
                    id: linhaAviso
                    anchors.fill: parent
                    anchors.margins: 12
                    anchors.leftMargin: 14
                    spacing: 10
                    Icone {
                        nome: av.tipo === "error" ? "triangle-alert" : (av.tipo === "ok" ? "circle-check" : (av.tipo === "undo" ? "undo-2" : "info"))
                        cor: av.cor
                        tamanho: 19
                        Layout.alignment: Qt.AlignTop
                    }
                    Rotulo { text: av.texto; wrapMode: Text.WordWrap; elide: Text.ElideNone; Layout.fillWidth: true; font.pixelSize: Tema.px(14) }
                    Botao {
                        visible: av.rotulo !== ""
                        text: av.rotulo
                        compacto: true
                        tipo: "secundario"
                        icone: av.acao.indexOf("undo") === 0 ? "undo-2" : ""
                        onClicked: janela.usarAviso(av.index)
                    }
                    Botao { compacto: true; tipo: "fantasma"; icone: "x"; onClicked: avisos.remove(av.index) }
                }
            }
        }
    }

    // ---------------- Atalhos de teclado ----------------
    // O gesto de voltar do Android. Com uma janela aberta, é ela que fecha; no começo, o gesto sai do aplicativo.
    Shortcut { sequence: "Back"; enabled: app.mobile && janela.temOndeVoltar && !janela.Overlay.overlay.visible; onActivated: janela.voltar() }
    Shortcut { sequence: "Ctrl+F"; onActivated: Nav.focusSearch() }
    Shortcut { sequence: "/"; enabled: !janela.digitando; onActivated: Nav.focusSearch() }
    Shortcut { sequence: "Ctrl+N"; onActivated: Nav.go("add", {}) }
    Shortcut { sequence: "N"; enabled: !janela.digitando; onActivated: Nav.go("add", {}) }
    Shortcut { sequence: "Ctrl+J"; onActivated: sugerir.abrir() }
    Shortcut { sequence: "Ctrl+T"; onActivated: janela.trocarCara() }
    Shortcut { sequence: "Alt+Left"; onActivated: Nav.back() }
    Shortcut { sequence: "Ctrl+1"; onActivated: Nav.go("home", {}) }
    Shortcut { sequence: "Ctrl+2"; onActivated: Nav.go("library", {}) }
    Shortcut { sequence: "Ctrl+3"; onActivated: Nav.go("diary", {}) }
    Shortcut { sequence: "Ctrl+4"; onActivated: Nav.go("stats", {}) }
    Shortcut { sequence: "Ctrl+5"; onActivated: Nav.go("settings", {}) }
    Shortcut { sequence: "F1"; onActivated: atalhos.open() }
    Shortcut { sequence: "?"; enabled: !janela.digitando; onActivated: atalhos.open() }

    Janela {
        id: atalhos
        titulo: "Atalhos de teclado"
        largura: 520
        Repeater {
            model: janela.listaAtalhos
            RowLayout {
                required property var modelData
                Layout.fillWidth: true
                spacing: 12
                Caixa {
                    Layout.preferredWidth: 150; Layout.preferredHeight: 28; radius: 7; color: Tema.surface2; border.width: 1; border.color: Tema.line2
                    Text { anchors.centerIn: parent; text: parent.parent.modelData[0]; color: Tema.text; font.family: Tema.fonte; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.Bold) }
                }
                Rotulo { text: parent.modelData[1]; Layout.fillWidth: true; wrapMode: Text.WordWrap; elide: Text.ElideNone; font.pixelSize: Tema.px(14); color: Tema.text2 }
            }
        }
    }
    Zerar { id: zerar }
    Tempo { id: tempo }
    // O app fechou (ou caiu) com um tempo contado e ainda não guardado.
    Janela {
        id: sobrou
        titulo: "Sobrou um tempo no cronômetro"
        subtitulo: "Você estava jogando " + app.stopwatch.name + " em " + app.stopwatch.day + ". O que faço com o tempo que já estava contado?"
        largura: 500
        fechaFora: false
        Rotulo { text: app.stopwatchText; titulo: true; font.pixelSize: Tema.px(38); font.weight: Tema.peso(Font.ExtraBold); Layout.alignment: Qt.AlignHCenter }
        Linha {
            Layout.fillWidth: true
            Layout.topMargin: 4
            Botao { Layout.fillWidth: Tema.celular; Layout.row: Tema.celular ? 2 : 0; text: "Decidir depois"; tipo: "fantasma"; onClicked: sobrou.close() }
            Item { visible: !Tema.celular; Layout.fillWidth: true; Layout.row: 0; Layout.column: 1 }
            Botao {
                Layout.fillWidth: Tema.celular
                Layout.row: Tema.celular ? 1 : 0
                Layout.column: Tema.celular ? 0 : 2
                text: "Continuar contando"
                icone: "play"
                onClicked: { sobrou.close(); var r = app.startStopwatch(app.stopwatch.gameId); if (r.error) janela.aviso("error", r.error) }
            }
            Botao { Layout.fillWidth: Tema.celular; Layout.row: 0; Layout.column: Tema.celular ? 0 : 3; text: "Guardar"; icone: "check"; tipo: "primario"; onClicked: { sobrou.close(); Nav.askStop() } }
        }
    }
    Sugerir { id: sugerir }
}
