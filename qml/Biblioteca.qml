import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Biblioteca: capas ou tabela, abas por situação, filtros com etiquetas e ordenação.
Item {
    id: pagina
    property var dados: ({ games: [], counts: {}, options: {}, chips: [], filters: {}, total: 0 })
    property var constantes: app.constants()
    property bool filtrosAbertos: false
    property bool focoProprio: false     // voltou de um jogo aberto pelo teclado: o foco fica na lista
    property bool escolhendo: false      // modo de escolher vários jogos para mudar de uma vez
    property var escolhidos: ({})        // {id: true}
    readonly property int quantosEscolhidos: Object.keys(escolhidos).length
    readonly property string vista: app.ui.view === "table" ? "table" : "grid"
    readonly property var args: Nav.libraryArgs
    readonly property string aba: args.status || ""
    readonly property bool abaFila: aba === "backlog" || aba === "wishlist"
    readonly property var lista: vista === "grid" ? grade : tabela
    // filtros que só valem para quem já jogou: somem nas abas da fila
    readonly property var soJogados: ["score", "diff", "time", "year", "hundred"]
    readonly property var nomesSituacao: {
        var m = {}
        constantes.statuses.forEach(function(s) { m[s.key] = s.label })
        return m
    }

    function carregar(manterRolagem) {
        var y = manterRolagem && lista ? lista.contentY - lista.originY : Nav.libraryScroll
        var escolhido = manterRolagem ? idAtual() : Nav.libraryFoco
        var r = app.library(Nav.comAno())
        if (r.error) { Nav.toast("error", r.error); return }
        dados = r
        manterEscolhidos()
        var i = r.games.findIndex(function(g) { return g.id === escolhido })
        if (lista) lista.currentIndex = Math.max(0, i)
        Qt.callLater(function() { pagina.rolarPara(y) })
    }
    function idAtual() {
        var g = lista ? dados.games[lista.currentIndex] : null
        return g ? g.id : 0
    }
    // Só fica escolhido o que está na tela: mudar um jogo que um filtro escondeu seria uma surpresa.
    function manterEscolhidos() {
        if (!quantosEscolhidos) return
        var m = {}
        dados.games.forEach(function(g) { if (escolhidos[g.id]) m[g.id] = true })
        escolhidos = m
    }
    function alternar(id) {
        var m = Object.assign({}, escolhidos)
        if (m[id]) delete m[id]; else m[id] = true
        escolhidos = m
    }
    function escolherTodos() {
        var m = {}
        dados.games.forEach(function(g) { m[g.id] = true })
        escolhidos = m
    }
    function pararDeEscolher() { escolhendo = false; escolhidos = ({}) }
    function clicado(g) { if (escolhendo) alternar(g.id); else Nav.openGame(g.id) }
    function mudarEscolhidos() {
        mudarVarios.abrir(dados.games.filter(function(g) { return escolhidos[g.id] }).map(function(g) { return g.id }))
    }
    function descricao(g) {
        return (escolhidos[g.id] ? "Escolhido, " : "") + g.name + ", " + g.statusLabel + (g.console ? ", " + g.console : "") + (g.score ? ", nota " + g.score + ", " + g.scoreLabel : "")
    }
    function teclaNaLista(event) {
        var g = dados.games[lista.currentIndex]
        if (escolhendo && event.key === Qt.Key_A && event.modifiers === Qt.ControlModifier) { escolherTodos(); event.accepted = true; return }
        if (!g || (event.modifiers & (Qt.ControlModifier | Qt.AltModifier))) return
        if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) clicado(g)
        else if (event.key === Qt.Key_Space) { escolhendo = true; alternar(g.id) }
        else if (!escolhendo && (event.key === Qt.Key_M || event.key === Qt.Key_Menu) && lista.currentItem) rapido.abrir(g, lista.currentItem.capaDele)
        else if (event.key === Qt.Key_Home) lista.currentIndex = 0
        else if (event.key === Qt.Key_End) lista.currentIndex = dados.games.length - 1
        else return
        event.accepted = true
    }
    function rolarPara(y) {
        var l = lista
        if (l) l.contentY = l.originY + Math.max(0, Math.min(y, l.contentHeight - l.height))
    }
    // chamado pela janela antes de sair desta tela: guarda onde a lista estava
    function descarregar() {
        Nav.libraryScroll = lista ? Math.max(0, lista.contentY - lista.originY) : 0
        Nav.libraryFoco = lista && lista.activeFocus ? idAtual() : 0
    }
    function mudar(nome, valor) { Nav.setLibraryArg(nome, valor) }
    function trocarArgs(novos) { Nav.libraryScroll = 0; Nav.libraryArgs = novos }
    function tirarFiltros(nomes) {
        var a = Object.assign({}, Nav.libraryArgs)
        nomes.forEach(function(n) { delete a[n] })
        trocarArgs(a)
    }
    function limparFiltros() {
        var a = {}
        ;["status", "sort", "dir"].forEach(function(n) { if (Nav.libraryArgs[n]) a[n] = Nav.libraryArgs[n] })
        trocarArgs(a)
    }
    function ordenarPor(chave) {
        var a = Object.assign({}, Nav.libraryArgs)
        if (dados.sort === chave) a.dir = dados.desc ? "asc" : "desc"
        else { a.sort = chave; delete a.dir }
        trocarArgs(a)
    }
    function opcoes(nome) {
        var itens = (dados.options && dados.options[nome]) || []
        return [{ value: "", label: "Todos" }].concat(itens.map(function(o) {
            return { value: o.value, label: o.label + "  (" + o.count + ")" }
        }))
    }
    function filtroVisivel(nome) {
        if (args[nome]) return true
        if (nome === "sub") return !!args.genre
        var abas = constantes.filterTabs[nome]
        if (abas) return aba === "" || abas.indexOf(aba) >= 0
        return !(abaFila && soJogados.indexOf(nome) >= 0)
    }

    Component.onCompleted: {
        carregar(false)
        if (Nav.libraryFoco && idAtual() === Nav.libraryFoco) { focoProprio = true; lista.forceActiveFocus(Qt.TabFocusReason) }
    }
    Keys.onDownPressed: if (lista && dados.games.length) lista.forceActiveFocus(Qt.TabFocusReason)
    Connections { target: app; function onDataChanged() { pagina.carregar(true) } }
    Connections { target: Nav; function onLibraryArgsChanged() { pagina.carregar(false) } }
    onVistaChanged: Qt.callLater(function() { pagina.rolarPara(0) })
    Keys.onEscapePressed: function(event) { if (escolhendo) pararDeEscolher(); else if (filtrosAbertos) filtrosAbertos = false; else event.accepted = false }

    Item {
        id: miolo
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.horizontalCenter: parent.horizontalCenter
        width: Math.min(parent.width - Tema.margem * 2, Tema.larguraMax)

        ColumnLayout {
            id: topo
            width: parent.width
            y: 22
            spacing: 14

            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                ColumnLayout {
                    spacing: 6
                    Rotulo { text: "Biblioteca"; titulo: true; font.pixelSize: 38; font.weight: Tema.fino }
                    Rotulo {
                        objectName: "fraseBiblioteca"
                        fraco: true
                        font.pixelSize: 17
                        // sem filtro, a frase da aba; com filtro, "34 de 52 jogos"
                        text: pagina.dados.story || (dados.games.length !== dados.total ? dados.games.length + " de " : "")
                              + dados.total + (dados.total === 1 ? " jogo" : " jogos")
                    }
                }
                Item { Layout.fillWidth: true }
                EscolhaAno {
                    objectName: "anoBiblioteca"
                    anos: pagina.dados.anos || []
                    comTodos: true
                    atual: pagina.dados.ano || ""
                    onEscolhido: function(a) { Nav.libraryScroll = 0; Nav.libraryAno = a; pagina.carregar() }
                }
                Botao {
                    visible: pagina.dados.total > 0 && (pagina.filtrosAbertos || pagina.escolhendo)
                    text: "Escolher vários"
                    icone: "list-checks"
                    dica: "Mudar a situação, o console ou o gênero de vários jogos de uma vez"
                    tipo: pagina.escolhendo ? "ativo" : "secundario"
                    onClicked: if (pagina.escolhendo) pagina.pararDeEscolher(); else pagina.escolhendo = true
                }
                Segmentos {
                    visible: pagina.filtrosAbertos && pagina.vista === "grid"
                    compacto: true
                    atual: app.ui.coverSize
                    opcoes: [{ key: "p", label: "P", dica: "Capas pequenas" }, { key: "m", label: "M", dica: "Capas médias" },
                             { key: "g", label: "G", dica: "Capas grandes" }]
                    onEscolhido: function(k) { app.setUi("coverSize", k) }
                }
                Segmentos {
                    visible: pagina.filtrosAbertos
                    compacto: true
                    atual: pagina.vista
                    opcoes: [{ key: "grid", label: "Capas", icon: "layout-grid" }, { key: "table", label: "Tabela", icon: "table-2" }]
                    onEscolhido: function(k) { app.setUi("view", k) }
                }
                Botao {
                    objectName: "abrirFiltros"
                    tipo: pagina.filtrosAbertos ? "ativo" : "fantasma"
                    icone: "sliders-horizontal"
                    dica: "Filtros, ordem e tamanho das capas"
                    onClicked: pagina.filtrosAbertos = !pagina.filtrosAbertos
                    Rectangle { visible: pagina.dados.panelCount > 0; anchors { right: parent.right; top: parent.top; margins: 6 } width: 8; height: 8; radius: 4; color: Tema.text }
                }
            }

            // Abas por situação
            Fileira {
                Layout.fillWidth: true
                spacing: 8
                Repeater {
                    model: [{ key: "", label: "Todos" }].concat(pagina.constantes.statuses)
                    Caixa {
                        id: abaItem
                        required property var modelData
                        readonly property bool marcada: pagina.aba === modelData.key
                        readonly property int quantos: modelData.key ? (pagina.dados.counts[modelData.key] || 0) : (pagina.dados.allCount || 0)
                        implicitWidth: linhaAba.implicitWidth + 18
                        implicitHeight: 38
                        radius: 19
                        color: "transparent"
                        border.width: 0
                        border.color: marcada ? Tema.line2 : Tema.line
                        Row {
                            id: linhaAba
                            anchors.centerIn: parent
                            spacing: 8
                            Rectangle {
                                visible: abaItem.marcada
                                width: 7; height: 7; radius: 4
                                color: Tema.accent
                                anchors.verticalCenter: parent.verticalCenter
                            }
                            Text {
                                text: abaItem.modelData.label
                                color: abaItem.marcada ? Tema.text : Tema.muted
                                font.family: Tema.fonte
                                font.pixelSize: Tema.px(14)
                                font.weight: abaItem.marcada ? Tema.peso(Font.Bold) : Tema.peso(Font.Medium)
                                anchors.verticalCenter: parent.verticalCenter
                            }
                            Text {
                                visible: abaItem.marcada; text: abaItem.quantos
                                color: Tema.muted
                                font.family: Tema.fonte
                                font.pixelSize: Tema.px(13)
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }
                        Clique {
                            id: areaAba
                            nome: abaItem.modelData.label + ", " + abaItem.quantos
                            raio: 19
                            marcavel: true
                            marcado: abaItem.marcada
                            onClicked: {
                                // a ordem da fila só existe nas abas da fila: ao sair delas, volta para a ordem padrão
                                var a = Object.assign({}, Nav.libraryArgs)
                                if (abaItem.modelData.key) a.status = abaItem.modelData.key; else delete a.status
                                var vaiFila = abaItem.modelData.key === "backlog" || abaItem.modelData.key === "wishlist"
                                if (!vaiFila && (a.sort === "priority" || a.sort === "estimate")) { delete a.sort; delete a.dir }
                                ;["est", "interest"].forEach(function(n) {
                                    var abas = pagina.constantes.filterTabs[n] || []
                                    if (abaItem.modelData.key && abas.indexOf(abaItem.modelData.key) < 0) delete a[n]
                                })
                                pagina.trocarArgs(a)
                            }
                        }
                    }
                }
            }

            // Filtros, etiquetas e ordem
            GridLayout {
                visible: pagina.filtrosAbertos || (!!pagina.dados.chips && pagina.dados.chips.length > 0)
                Layout.fillWidth: true
                columns: 4
                columnSpacing: 10
                rowSpacing: 10
                Botao {
                    visible: false
                    text: "Filtros"
                    icone: "sliders-horizontal"
                    tipo: pagina.filtrosAbertos ? "ativo" : "secundario"
                    onClicked: pagina.filtrosAbertos = !pagina.filtrosAbertos
                    Caixa {
                        visible: pagina.dados.panelCount > 0
                        anchors.right: parent.right
                        anchors.top: parent.top
                        anchors.margins: -6
                        width: 20; height: 20; radius: 10
                        color: Tema.accent
                        Text { anchors.centerIn: parent; text: pagina.dados.panelCount || ""; color: Tema.accentInk; font.family: Tema.fonte; font.pixelSize: Tema.px(11); font.weight: Tema.peso(Font.Bold) }
                    }
                }
                Flow {
                    Layout.row: 0
                    Layout.column: 1
                    Layout.columnSpan: 1
                    Layout.fillWidth: true
                    spacing: 8
                    Repeater {
                        model: pagina.dados.chips
                        Etiqueta {
                            required property var modelData
                            texto: modelData.label
                            onRemover: pagina.tirarFiltros(modelData.remove)
                        }
                    }
                    Botao {
                        visible: pagina.dados.chips && pagina.dados.chips.length > 1
                        compacto: true
                        tipo: "fantasma"
                        text: "Limpar filtros"
                        onClicked: pagina.limparFiltros()
                    }
                }
                Lista {
                    id: ordem
                    nomeLeitor: "Ordem"
                    Layout.row: 0
                    Layout.column: 2
                    Layout.preferredWidth: 200
                    model: pagina.constantes.sorts.filter(function(s) { return pagina.abaFila || pagina.aba === "" || s.key !== "priority" })
                                                  .map(function(s) { return { value: s.key, label: s.label } })
                    onModelChanged: selecionar(pagina.dados.sort || "updated")
                    Component.onCompleted: selecionar(pagina.dados.sort || "updated")
                    Connections { target: pagina; function onDadosChanged() { ordem.selecionar(pagina.dados.sort || "updated") } }
                    onEscolhido: function(v) { var a = Object.assign({}, Nav.libraryArgs); a.sort = v; delete a.dir; pagina.trocarArgs(a) }
                }
                Botao {
                    Layout.row: 0
                    Layout.column: 3
                    icone: pagina.dados.desc ? "arrow-down-wide-narrow" : "arrow-up-narrow-wide"
                    dica: pagina.dados.desc ? "Do maior para o menor" : "Do menor para o maior"
                    onClicked: pagina.mudar("dir", pagina.dados.desc ? "asc" : "desc")
                }
            }

            // Vários de uma vez
            Caixa {
                Layout.fillWidth: true
                visible: pagina.escolhendo
                implicitHeight: linhaVarios.implicitHeight + 16
                radius: Tema.raio
                color: Tema.accentSoft
                border.width: 1
                border.color: Tema.alfa(Tema.accent, .45)
                Linha {
                    id: linhaVarios
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.leftMargin: 16
                    anchors.rightMargin: 10
                    spacing: 8
                    Rotulo {
                        Layout.fillWidth: true
                        font.weight: Tema.peso(Font.DemiBold)
                        text: pagina.quantosEscolhidos === 0 ? "Clique" + " nos jogos que quer mudar"
                              : pagina.quantosEscolhidos + (pagina.quantosEscolhidos === 1 ? " jogo escolhido" : " jogos escolhidos")
                    }
                  RowLayout {
                    spacing: 8
                    Botao {
                        visible: pagina.quantosEscolhidos < pagina.dados.games.length
                        tipo: "fantasma"; text: "Escolher todos (" + pagina.dados.games.length + ")"; onClicked: pagina.escolherTodos()
                    }
                    Botao { visible: pagina.quantosEscolhidos > 0; tipo: "fantasma"; text: "Nenhum"; onClicked: pagina.escolhidos = ({}) }
                    Botao { text: "Mudar…"; icone: "pencil"; tipo: "primario"; enabled: pagina.quantosEscolhidos > 0; onClicked: pagina.mudarEscolhidos() }
                    Botao { tipo: "fantasma"; icone: "x"; dica: "Parar de escolher (Esc)"; onClicked: pagina.pararDeEscolher() }
                  }
                }
            }

            // Painel de filtros
            Caixa {
                Layout.fillWidth: true
                visible: pagina.filtrosAbertos
                implicitHeight: gradeFiltros.implicitHeight + 36
                radius: Tema.raioG
                color: Tema.surface
                border.width: 1
                border.color: Tema.line
                GridLayout {
                    id: gradeFiltros
                    anchors.fill: parent
                    anchors.margins: 18
                    columns: Math.max(2, Math.floor(width / 250))
                    columnSpacing: 16
                    rowSpacing: 12
                    Repeater {
                        model: pagina.constantes.panelFilters
                        ColumnLayout {
                            id: faceta
                            required property string modelData
                            visible: pagina.filtroVisivel(modelData)
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            spacing: 6
                            Rotulo { text: pagina.constantes.filterTitles[faceta.modelData]; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
                            Lista {
                                Layout.fillWidth: true
                                nomeLeitor: pagina.constantes.filterTitles[faceta.modelData]
                                destaque: !!pagina.args[faceta.modelData]
                                model: pagina.opcoes(faceta.modelData)
                                onModelChanged: selecionar(pagina.args[faceta.modelData] || "")
                                Component.onCompleted: selecionar(pagina.args[faceta.modelData] || "")
                                onEscolhido: function(v) { pagina.mudar(faceta.modelData, v) }
                            }
                        }
                    }
                }
            }
        }

        // ---------------- Capas ----------------
        ScrollView {
            id: areaGrade
            visible: pagina.vista === "grid" && pagina.dados.games.length > 0
            anchors.top: topo.bottom
            anchors.topMargin: 18
            anchors.bottom: parent.bottom
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.rightMargin: -14
            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
            GridView {
                id: grade
                clip: true
                // teclado: Tab chega na lista, as setas escolhem, Enter abre e M mostra as ações rápidas
                activeFocusOnTab: true
                keyNavigationEnabled: true
                highlightFollowsCurrentItem: false
                onCurrentIndexChanged: if (activeFocus) positionViewAtIndex(currentIndex, GridView.Contain)
                onActiveFocusChanged: if (activeFocus) positionViewAtIndex(Math.max(0, currentIndex), GridView.Contain)
                Keys.onPressed: function(event) { pagina.teclaNaLista(event) }
                Accessible.role: Accessible.List
                Accessible.name: "Lista de jogos"
                readonly property int colunas: Math.max(2, Math.floor(width / Tema.larguraCapa))
                cellWidth: Math.floor(width / colunas)
                readonly property int vao: 40
                cellHeight: Math.round((cellWidth - vao) * 1.5) + 66
                model: pagina.vista === "grid" ? pagina.dados.games : []
                boundsBehavior: Flickable.StopAtBounds
                reuseItems: true
                cacheBuffer: 800
                delegate: Item {
                    id: cartao
                    required property var modelData
                    width: grade.cellWidth
                    height: grade.cellHeight
                    readonly property int largura: width - grade.vao
                    readonly property bool marcado: pagina.escolhendo && !!pagina.escolhidos[modelData.id]
                    readonly property bool escolhido: GridView.isCurrentItem && grade.activeFocus
                    Accessible.role: Accessible.ListItem
                    Accessible.focusable: true
                    Accessible.name: pagina.descricao(cartao.modelData)
                    Accessible.checkable: pagina.escolhendo
                    Accessible.checked: marcado
                    readonly property var capaDele: capa
                    readonly property bool naFila: modelData.status === "backlog" || modelData.status === "wishlist"
                    HoverHandler { id: sobre }
                    TapHandler { acceptedButtons: Qt.RightButton; enabled: !pagina.escolhendo; onTapped: rapido.abrir(cartao.modelData, capa) }
                    Item {
                        id: corpo
                        width: cartao.largura
                        height: parent.height - 22
                        y: sobre.hovered ? -3 : 0
                        Behavior on y { NumberAnimation { duration: 120 } }
                        Rectangle { z: -2; x: -20; y: -8; width: parent.width + 40; height: capa.height + 50; color: "#000000" }
                        Capa {
                            id: capa
                            width: parent.width
                            height: Math.round(width * 1.5)
                            url: cartao.modelData.cover
                            nome: cartao.modelData.name
                            detalhe: cartao.modelData.console
                            corBase: cartao.modelData.consoleColor || Tema.surface3
                            cem: cartao.modelData.hundred
                            Caixa {
                                anchors.fill: parent
                                radius: Tema.raio
                                color: "transparent"
                                border.width: cartao.escolhido ? 4 : (cartao.marcado ? 3 : 2)
                                border.color: Tema.accent
                                visible: sobre.hovered || cartao.escolhido || cartao.marcado
                                opacity: cartao.escolhido ? 1 : .8
                            }
                            // o que se quer saber de um jogo sem abrir: aparece com o mouse ou com as setas
                            Rectangle {
                                visible: opacity > 0
                                opacity: (sobre.hovered || cartao.escolhido) && !pagina.escolhendo ? 1 : 0
                                Behavior on opacity { NumberAnimation { duration: 140 } }
                                anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
                                height: Math.min(parent.height * .62, detalhes.implicitHeight + 64)
                                gradient: Gradient { GradientStop { position: 0; color: "#00000000" } GradientStop { position: .45; color: "#d9000000" } GradientStop { position: 1; color: "#f5000000" } }
                                Column {
                                    id: detalhes
                                    anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 12 }
                                    spacing: 3
                                    Rotulo { visible: cartao.modelData.score > 0; width: parent.width; text: cartao.modelData.score + "  " + (cartao.modelData.scoreLabel || ""); font.pixelSize: 17; font.weight: Tema.peso(Font.DemiBold) }
                                    Rotulo { width: parent.width; color: cartao.modelData.status === "playing" ? Tema.agora : Tema.text2; font.pixelSize: 14; text: cartao.modelData.statusLabel + (cartao.modelData.queuePos > 0 ? ", " + cartao.modelData.queuePos + "º nos próximos" : "") }
                                    Rotulo { visible: text !== ""; width: parent.width; fraco: true; font.pixelSize: 14; text: [cartao.modelData.console, cartao.naFila ? cartao.modelData.estimate : ""].filter(function(x) { return !!x }).join(", ") }
                                }
                            }
                            // lugar na fila "Próximos"
                            Caixa {
                                visible: cartao.modelData.queuePos > 0 && (pagina.aba === "backlog" || pagina.aba === "wishlist") && !sobre.hovered
                                anchors.left: parent.left
                                anchors.bottom: parent.bottom
                                anchors.margins: 8
                                height: 24
                                width: linhaFila.implicitWidth + 16
                                radius: 12
                                color: Tema.accent
                                Row {
                                    id: linhaFila
                                    anchors.centerIn: parent
                                    spacing: 4
                                    Icone { nome: "list-ordered"; cor: Tema.accentInk; tamanho: 13; anchors.verticalCenter: parent.verticalCenter }
                                    Text { text: cartao.modelData.queuePos + "º"; color: Tema.accentInk; font.family: Tema.fonte; font.pixelSize: Tema.px(12)
                                           font.weight: Tema.peso(Font.ExtraBold); anchors.verticalCenter: parent.verticalCenter }
                                }
                            }
                            // marca de escolhido
                            Caixa {
                                visible: pagina.escolhendo
                                anchors { top: parent.top; left: parent.left; margins: 8 }
                                width: 28; height: 28; radius: 7
                                color: cartao.marcado ? Tema.accent : Tema.alfa(Tema.bg, .75)
                                border.width: 2
                                border.color: cartao.marcado ? Tema.accent : Tema.text2
                                Icone { anchors.centerIn: parent; visible: cartao.marcado; nome: "check"; cor: Tema.accentInk; tamanho: 18 }
                            }
                            Botao {
                                visible: (sobre.hovered) && !pagina.escolhendo
                                anchors.top: parent.top
                                anchors.left: parent.left
                                anchors.right: undefined
                                anchors.bottom: undefined
                                anchors.margins: 8
                                compacto: true
                                icone: "ellipsis"
                                dica: "Ações rápidas"
                                onClicked: rapido.abrir(cartao.modelData, this)
                            }
                        }
                        MouseArea {
                            anchors.fill: capa
                            z: -1
                            cursorShape: Qt.PointingHandCursor
                            onClicked: pagina.clicado(cartao.modelData)
                        }
                        Rotulo {
                            id: nomeJogo
                            anchors.top: capa.bottom
                            anchors.topMargin: 10
                            width: parent.width
                            text: cartao.modelData.name
                            color: Tema.text2; font.pixelSize: 15
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: pagina.clicado(cartao.modelData) }
                        }
                        RowLayout {
                            visible: false
                            anchors.top: nomeJogo.bottom
                            anchors.topMargin: 5
                            width: parent.width
                            spacing: 6
                            Rectangle { width: 7; height: 7; radius: 4; color: cartao.modelData.status === "played" || cartao.modelData.status === "playing" ? Tema.statusColor(cartao.modelData.status) : "transparent"; border.width: 1; border.color: Tema.statusColor(cartao.modelData.status) }
                            Rotulo {
                                text: pagina.aba === "" ? cartao.modelData.statusLabel : (cartao.modelData.console || cartao.modelData.genre)
                                font.pixelSize: Tema.px(13); color: Tema.text2; Layout.fillWidth: false; Layout.maximumWidth: implicitWidth
                            }
                            Rotulo {
                                text: pagina.aba === "" ? cartao.modelData.console : (cartao.modelData.console ? cartao.modelData.genre : "")
                                fraco: true; font.pixelSize: Tema.px(13); Layout.fillWidth: true
                            }
                            Icone { visible: cartao.naFila && cartao.modelData.interest === "high"; nome: "flame"; cor: Tema.warn; tamanho: 14 }
                            Icone { visible: cartao.naFila && cartao.modelData.interest === "someday"; nome: "snowflake"; cor: Tema.muted; tamanho: 14 }
                            Rotulo {
                                visible: cartao.modelData.estimate !== "" && !cartao.modelData.score
                                text: cartao.modelData.estimate
                                font.pixelSize: Tema.px(12); font.weight: Tema.peso(Font.DemiBold); color: Tema.text2
                            }
                            Etiqueta2 {
                                texto: cartao.modelData.score ? String(cartao.modelData.score) : ""
                                fundo: cartao.modelData.scoreColor || Tema.surface3
                                tinta: cartao.modelData.scoreInk || Tema.text
                                pequena: true
                            }
                        }
                    }
                }
            }
        }

        // ---------------- Tabela ----------------
        ScrollView {
            id: areaTabela
            visible: pagina.vista === "table" && pagina.dados.games.length > 0
            anchors.top: topo.bottom
            anchors.topMargin: 18
            anchors.bottom: parent.bottom
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.rightMargin: -14
            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
            ListView {
                id: tabela
                clip: true
                // teclado: Tab chega na lista, as setas escolhem, Enter abre e M mostra as ações rápidas
                activeFocusOnTab: true
                keyNavigationEnabled: true
                highlightFollowsCurrentItem: false
                onCurrentIndexChanged: if (activeFocus) positionViewAtIndex(currentIndex, ListView.Contain)
                onActiveFocusChanged: if (activeFocus) positionViewAtIndex(Math.max(0, currentIndex), ListView.Contain)
                Keys.onPressed: function(event) { pagina.teclaNaLista(event) }
                Accessible.role: Accessible.List
                Accessible.name: "Lista de jogos"
                model: pagina.vista === "table" ? pagina.dados.games : []
                boundsBehavior: Flickable.StopAtBounds
                headerPositioning: ListView.OverlayHeader
                readonly property int util: width - 14
                readonly property bool compacta: util < 1010
                readonly property bool comNomeNota: util >= 1100
                // colunas da aba atual: a fila mostra duração e vontade no lugar de nota, tempo e término
                readonly property var colunas: {
                    var c = [{ key: "name", label: "Jogo", w: 0 }]
                    if (pagina.aba === "") c.push({ key: "status", label: "Situação", w: compacta ? 118 : 134 })
                    c.push({ key: "console", label: "Console", w: compacta ? 112 : 128 })
                    c.push({ key: "genre", label: "Gênero", w: compacta ? 160 : 200 })
                    if (pagina.abaFila) {
                        c.push({ key: "estimate", label: "Duração", w: 100 })
                        c.push({ key: "interest", label: "Vontade", w: 138, sort: "priority" })
                    } else {
                        c.push({ key: "score", label: "Nota", w: comNomeNota ? 128 : 62 })
                        c.push({ key: "playtime", label: "Tempo", w: compacta ? 96 : 108 })
                        c.push({ key: "finished", label: "Término", w: 104 })
                    }
                    return c
                }
                readonly property var larguras: {
                    var m = {}, fixas = 0
                    colunas.forEach(function(c) { m[c.key] = c.w; fixas += c.w })
                    m.name = Math.max(170, util - fixas - 56)
                    return m
                }
                header: Rectangle {
                    width: tabela.width
                    height: 40
                    z: 3
                    color: Tema.bg
                    Rectangle { anchors.bottom: parent.bottom; width: tabela.util; height: 1; color: Tema.line }
                    Row {
                        x: 56
                        height: parent.height
                        Repeater {
                            model: tabela.colunas
                            Item {
                                id: cab
                                required property var modelData
                                readonly property string chave: modelData.sort || modelData.key
                                width: tabela.larguras[modelData.key]
                                height: parent.height
                                Row {
                                    anchors.verticalCenter: parent.verticalCenter
                                    spacing: 4
                                    Text {
                                        text: cab.modelData.label
                                        color: pagina.dados.sort === cab.chave ? Tema.accent : Tema.muted
                                        font.family: Tema.fonte; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.Bold)
                                    }
                                    Icone {
                                        visible: pagina.dados.sort === cab.chave
                                        nome: "chevron-down"
                                        rotation: pagina.dados.desc ? 0 : 180
                                        cor: Tema.accent; tamanho: 14
                                        anchors.verticalCenter: parent.verticalCenter
                                    }
                                }
                                Clique { nome: "Ordenar por " + cab.modelData.label; raio: 4; folga: 4; onClicked: pagina.ordenarPor(cab.chave) }
                            }
                        }
                    }
                }
                delegate: Caixa {
                    id: linha
                    required property var modelData
                    required property int index
                    width: tabela.util
                    height: 60
                    readonly property bool marcado: pagina.escolhendo && !!pagina.escolhidos[modelData.id]
                    readonly property bool escolhido: ListView.isCurrentItem && tabela.activeFocus
                    Accessible.role: Accessible.ListItem
                    Accessible.focusable: true
                    Accessible.name: pagina.descricao(linha.modelData)
                    Accessible.checkable: pagina.escolhendo
                    Accessible.checked: marcado
                    readonly property var capaDele: miniCapa
                    color: marcado ? Tema.accentSoft : areaLinha.containsMouse || escolhido ? Tema.surface : "transparent"
                    radius: 8
                    border.width: escolhido ? 2 : 0
                    border.color: Tema.accent
                    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Tema.line; opacity: .6 }
                    MouseArea {
                        id: areaLinha
                        anchors.fill: parent
                        hoverEnabled: true
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        cursorShape: Qt.PointingHandCursor
                        onClicked: function(m) { if (m.button === Qt.RightButton && !pagina.escolhendo) rapido.abrir(linha.modelData, miniCapa); else pagina.clicado(linha.modelData) }
                    }
                    Capa {
                        id: miniCapa
                        x: 8; y: 6; width: 32; height: 48; raio: 5
                        url: linha.modelData.cover; nome: ""; corBase: linha.modelData.consoleColor || Tema.surface3
                    }
                    // marca de escolhido
                    Caixa {
                        visible: pagina.escolhendo
                        x: 12; y: 18
                        width: 24; height: 24; radius: 7
                        color: linha.marcado ? Tema.accent : Tema.alfa(Tema.bg, .75)
                        border.width: 2
                        border.color: linha.marcado ? Tema.accent : Tema.text2
                        Icone { anchors.centerIn: parent; visible: linha.marcado; nome: "check"; cor: Tema.accentInk; tamanho: 16 }
                    }
                    Row {
                        x: 56
                        height: parent.height
                        Item {
                            width: tabela.larguras.name; height: parent.height
                            Row {
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 8
                                width: parent.width - 14
                                Rotulo {
                                    text: linha.modelData.name; font.weight: Tema.peso(Font.DemiBold)
                                    width: Math.min(implicitWidth, parent.width - (selo.visible ? selo.width + 8 : 0) - (lugar.visible ? lugar.width + 8 : 0))
                                }
                                Selo { id: selo; visible: linha.modelData.hundred; anchors.verticalCenter: parent.verticalCenter }
                                Caixa {
                                    id: lugar
                                    visible: linha.modelData.queuePos > 0
                                    anchors.verticalCenter: parent.verticalCenter
                                    width: textoLugar.implicitWidth + 14; height: 20; radius: 10
                                    color: Tema.accentSoft; border.width: 1; border.color: Tema.alfa(Tema.accent, .5)
                                    Text { id: textoLugar; anchors.centerIn: parent; text: linha.modelData.queuePos + "º dos próximos"; color: Tema.accent
                                           font.family: Tema.fonte; font.pixelSize: Tema.px(11); font.weight: Tema.peso(Font.Bold) }
                                }
                            }
                        }
                        Item {
                            visible: pagina.aba === ""
                            width: tabela.larguras.status || 0; height: parent.height
                            Row {
                                anchors.verticalCenter: parent.verticalCenter; spacing: 7
                                Rectangle { width: 8; height: 8; radius: 0; color: Tema.statusColor(linha.modelData.status); anchors.verticalCenter: parent.verticalCenter }
                                Rotulo { text: linha.modelData.statusLabel; font.pixelSize: Tema.px(14); color: Tema.text2 }
                            }
                        }
                        Item {
                            width: tabela.larguras.console || 0; height: parent.height
                            Etiqueta2 { anchors.verticalCenter: parent.verticalCenter; texto: linha.modelData.console; pequena: true
                                        fundo: linha.modelData.consoleColor || Tema.surface3; tinta: app.inkOn(linha.modelData.consoleColor) }
                        }
                        Item {
                            width: tabela.larguras.genre || 0; height: parent.height
                            Rotulo { anchors.verticalCenter: parent.verticalCenter; width: parent.width - 10; font.pixelSize: Tema.px(14); color: Tema.text2
                                     text: linha.modelData.genre + (linha.modelData.subgenre ? " › " + linha.modelData.subgenre : "") }
                        }
                        Item {
                            visible: pagina.abaFila
                            width: tabela.larguras.estimate || 0; height: parent.height
                            Rotulo { anchors.verticalCenter: parent.verticalCenter; text: linha.modelData.estimate; font.pixelSize: Tema.px(14); color: Tema.text2 }
                        }
                        Item {
                            visible: pagina.abaFila
                            width: tabela.larguras.interest || 0; height: parent.height
                            Row {
                                anchors.verticalCenter: parent.verticalCenter; spacing: 6
                                Icone { visible: linha.modelData.interest === "high"; nome: "flame"; cor: Tema.warn; tamanho: 15; anchors.verticalCenter: parent.verticalCenter }
                                Icone { visible: linha.modelData.interest === "someday"; nome: "snowflake"; cor: Tema.muted; tamanho: 15; anchors.verticalCenter: parent.verticalCenter }
                                Rotulo { font.pixelSize: Tema.px(14); color: linha.modelData.interest === "" ? Tema.muted : Tema.text2
                                         text: linha.modelData.interest === "high" ? "Quero muito" : (linha.modelData.interest === "someday" ? "Talvez um dia" : "Quero jogar") }
                            }
                        }
                        Item {
                            visible: !pagina.abaFila
                            width: tabela.larguras.score || 0; height: parent.height
                            Nota { anchors.verticalCenter: parent.verticalCenter; jogo: linha.modelData; comNome: tabela.comNomeNota }
                        }
                        Item {
                            visible: !pagina.abaFila
                            width: tabela.larguras.playtime || 0; height: parent.height
                            Rotulo { anchors.verticalCenter: parent.verticalCenter; font.pixelSize: Tema.px(14); color: Tema.text2
                                     text: linha.modelData.playtime || (linha.modelData.status === "playing" ? linha.modelData.estimate : "") }
                        }
                        Item {
                            visible: !pagina.abaFila
                            width: tabela.larguras.finished || 0; height: parent.height
                            Rotulo { anchors.verticalCenter: parent.verticalCenter; text: linha.modelData.finished; font.pixelSize: Tema.px(14); color: Tema.text2 }
                        }
                    }
                }
            }
        }

        // ---------------- Vazio ----------------
        ColumnLayout {
            visible: pagina.dados.games.length === 0
            anchors.top: topo.bottom
            anchors.topMargin: 60
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.min(560, parent.width)
            spacing: 14
            Caixa {
                Layout.alignment: Qt.AlignHCenter
                width: 72; height: 72; radius: 36
                color: Tema.surface2
                Icone { anchors.centerIn: parent; nome: pagina.dados.total === 0 ? "gamepad-2" : (pagina.dados.filtered ? "search" : "bookmark"); cor: Tema.accent; tamanho: 32 }
            }
            Rotulo {
                Layout.alignment: Qt.AlignHCenter
                titulo: true
                font.pixelSize: Tema.px(22)
                font.weight: Tema.peso(Font.Bold)
                text: pagina.dados.total === 0 ? "Sua biblioteca está vazia"
                     : (pagina.dados.filtered ? "Nenhum jogo com esses filtros"
                        : "Nenhum jogo em " + (pagina.nomesSituacao[pagina.aba] || "") + " ainda")
            }
            Rotulo {
                Layout.alignment: Qt.AlignHCenter
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                elide: Text.ElideNone
                fraco: true
                text: pagina.dados.total === 0
                      ? "Adicione o primeiro jogo, restaure uma cópia de segurança (.zip) ou importe a sua planilha."
                      : (pagina.dados.filtered ? "Tire algum filtro para ver mais jogos."
                         : (pagina.abaFila ? "Guarde aqui os jogos que você ainda vai jogar. Os mais esperados podem ir para os Próximos."
                                           : "Quando você adicionar um jogo nessa situação, ele aparece aqui."))
            }
            Linha {
                Layout.alignment: Qt.AlignHCenter
                Layout.topMargin: 6
                spacing: 10
                Botao {
                    visible: !pagina.dados.filtered
                    text: pagina.dados.total === 0 ? "Adicionar o primeiro jogo" : "Adicionar em " + (pagina.nomesSituacao[pagina.aba] || "")
                    icone: "plus"
                    tipo: "primario"
                    onClicked: Nav.go("add", { status: pagina.aba })
                }
                Botao { visible: !!pagina.dados.filtered; text: "Limpar filtros"; tipo: "primario"; onClicked: pagina.limparFiltros() }
                Botao { visible: pagina.dados.total === 0; text: "Restaurar cópia de segurança"; icone: "archive"; onClicked: Nav.go("settings", { aba: "dados" }) }
                Botao { visible: pagina.dados.total === 0; text: "Importar planilha"; icone: "file-spreadsheet"; onClicked: Nav.go("settings", { aba: "dados", abrir: "avancado" }) }
            }
        }
    }

    AcoesRapidas { id: rapido }
    MudarVarios { id: mudarVarios; onClosed: pagina.forceActiveFocus() }
}
