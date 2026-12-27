import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Diário: o que você jogou, mês a mês. O resumo de cada ano fica na Retrospectiva.
Item {
    id: pagina
    property var d: ({ years: [], year: "", kind: "", entries: [], kinds: [], hasAny: false })
    property string anoDiario: ""
    property string tipo: ""
    readonly property var icones: ({ finished: "circle-check", started: "circle-play", dropped: "circle-x", hundred: "trophy", replay: "repeat", session: "timer" })

    function corTipo(k) {
        switch (k) {
        case "finished": return Tema.statusColor("played")
        case "started": return Tema.statusColor("playing")
        case "dropped": return Tema.statusColor("dropped")
        case "hundred": return Tema.goldText
        }
        return Tema.accent
    }
    function carregar() {
        var r = app.diary({ year: anoDiario, kind: tipo, esteAno: true })
        if (r.error) { Nav.toast("error", r.error); return }
        d = r
        anoDiario = r.year
    }
    property string aberta: ""        // a linha do diário que está mostrando os detalhes
    function anos(lista) { return lista.map(function(y) { return { key: y, label: y, value: y } }) }
    function plural(n, um, varios) { return n + " " + (n === 1 ? um : varios) }
    Component.onCompleted: carregar()
    Connections { target: app; function onDataChanged() { pagina.carregar() } }
    Keys.onEscapePressed: Nav.back()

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
            spacing: 16
            ColumnLayout {
                spacing: 0
                Layout.fillWidth: true
                Rotulo { text: "Diário"; titulo: true; font.pixelSize: 38; font.weight: Tema.fino }
                Rotulo { visible: false; text: "O que você começou, zerou, largou e rejogou, pela data de cada coisa."; fraco: true; Layout.fillWidth: true; wrapMode: Text.WordWrap }
            }
        }

        // ================= Mês a mês =================
        Item {
            anchors.top: topo.bottom
            anchors.topMargin: 16
            anchors.bottom: parent.bottom
            anchors.left: parent.left
            anchors.right: parent.right

            Fileira {
                id: controles
                visible: pagina.d.hasAny
                height: visible ? implicitHeight : 0
                width: parent.width
                spacing: 10
                Segmentos {
                    visible: pagina.d.years.length > 1 && pagina.d.years.length <= 6
                    compacto: true
                    atual: pagina.d.year
                    opcoes: pagina.anos(pagina.d.years)
                    onEscolhido: function(k) { pagina.anoDiario = k; pagina.carregar(); lista.positionViewAtBeginning() }
                }
                Lista {
                    id: listaAnos
                    visible: pagina.d.years.length > 6
                    width: 120
                    implicitHeight: 36
                    model: pagina.anos(pagina.d.years)
                    onModelChanged: selecionar(pagina.d.year)
                    onEscolhido: function(v) { pagina.anoDiario = v; pagina.carregar(); lista.positionViewAtBeginning() }
                }
                Repeater {
                    model: pagina.d.kinds
                    Caixa {
                        id: filtro
                        required property var modelData
                        readonly property bool marcado: pagina.d.kind === modelData.key
                        visible: modelData.key === "" || modelData.count > 0 || marcado
                        implicitWidth: linhaFiltro.implicitWidth + 24
                        implicitHeight: 36
                        radius: 18
                        color: "transparent"
                        border.width: 0
                        border.color: marcado ? Tema.line2 : Tema.line
                        Row {
                            id: linhaFiltro
                            anchors.centerIn: parent
                            spacing: 7
                            Icone { visible: false; nome: pagina.icones[filtro.modelData.key] || "list"; cor: pagina.corTipo(filtro.modelData.key)
                                    tamanho: 14; anchors.verticalCenter: parent.verticalCenter }
                            Text { text: filtro.modelData.label; color: filtro.marcado ? Tema.text : Tema.muted; font.family: Tema.fonte; font.pixelSize: Tema.px(14)
                                   font.weight: filtro.marcado ? Tema.peso(Font.Bold) : Tema.peso(Font.Medium); anchors.verticalCenter: parent.verticalCenter }
                            Text { visible: filtro.marcado; text: filtro.modelData.count; color: Tema.muted; font.family: Tema.fonte; font.pixelSize: Tema.px(13); anchors.verticalCenter: parent.verticalCenter }
                        }
                        Clique { id: areaFiltro; nome: filtro.modelData.label + ", " + filtro.modelData.count; raio: 18; marcavel: true; marcado: filtro.marcado
                                    onClicked: { pagina.tipo = filtro.modelData.key; pagina.carregar(); lista.positionViewAtBeginning() } }
                    }
                }
            }

            LinhaDoAno {
                id: linhaDoAno
                visible: miolo.width >= 1100 && pagina.d.entries.length > 0 && !!historia.titulo
                anchors.right: parent.right
                anchors.top: controles.bottom
                anchors.topMargin: 28
                width: 340
                historia: pagina.d.story || ({})
                onIr: function(indice) { lista.positionViewAtIndex(indice, ListView.Beginning) }
            }
            ScrollView {
                visible: pagina.d.entries.length > 0
                anchors.top: controles.bottom
                anchors.topMargin: 4
                anchors.bottom: parent.bottom
                anchors.left: parent.left
                anchors.right: linhaDoAno.visible ? linhaDoAno.left : parent.right
                anchors.rightMargin: linhaDoAno.visible ? 50 : -14
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                ListView {
                    id: lista
                    clip: true
                    // teclado: Tab chega na lista, as setas escolhem e Enter abre o jogo
                    activeFocusOnTab: true
                    keyNavigationEnabled: true
                    highlightFollowsCurrentItem: false
                    onCurrentIndexChanged: if (activeFocus) positionViewAtIndex(currentIndex, ListView.Contain)
                    onActiveFocusChanged: if (activeFocus) positionViewAtIndex(Math.max(0, currentIndex), ListView.Contain)
                    Keys.onReturnPressed: abrirAtual()
                    Keys.onEnterPressed: abrirAtual()
                    function abrirAtual() { var e = model[currentIndex]; if (e) Nav.openGame(e.id) }
                    Accessible.role: Accessible.List
                    Accessible.name: "Diário"
                    model: pagina.d.entries
                    boundsBehavior: Flickable.StopAtBounds
                    bottomMargin: 30
                    delegate: Column {
                        id: entrada
                        Accessible.role: Accessible.ListItem
                        Accessible.focusable: true
                        Accessible.name: "Dia " + modelData.day + ", " + modelData.what + " " + modelData.name + (modelData.time ? ", " + modelData.time : "")
                        required property var modelData
                        required property int index
                        width: Math.min(lista.width - 14, 820)
                        readonly property var anterior: index > 0 ? pagina.d.entries[index - 1] : null
                        readonly property string chave: modelData.id + modelData.kind + modelData.day + modelData.month
                        readonly property bool aberta: pagina.aberta === chave
                        readonly property bool novoMes: !anterior || anterior.month !== modelData.month
                        readonly property bool novoDia: novoMes || anterior.day !== modelData.day
                        Item {
                            visible: entrada.novoMes
                            width: parent.width
                            height: 62
                            Rotulo { id: nomeMes; anchors.bottom: parent.bottom; anchors.bottomMargin: 10; text: entrada.modelData.month
                                     color: Tema.muted; font.pixelSize: 15 }
                            Rotulo { anchors.left: nomeMes.right; anchors.leftMargin: 14; anchors.right: parent.right; anchors.baseline: nomeMes.baseline
                                     text: entrada.modelData.monthSummary; fraco: true; font.pixelSize: Tema.px(13) }

                        }
                        Caixa {
                            width: parent.width
                            height: 74
                            radius: 10
                            readonly property bool escolhida: entrada.ListView.isCurrentItem && lista.activeFocus
                            color: areaEntrada.containsMouse || escolhida ? Tema.surface2 : "transparent"
                            border.width: escolhida ? 2 : 0
                            border.color: Tema.accent
                            MouseArea { id: areaEntrada; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                        onClicked: pagina.aberta = entrada.aberta ? "" : entrada.chave
                                        onDoubleClicked: Nav.openGame(entrada.modelData.id) }
                            Column {
                                visible: entrada.novoDia
                                x: 8
                                width: 40
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: -3
                                Text { text: entrada.modelData.day; color: Tema.text; font.family: Tema.fonteTitulo; font.variableAxes: Tema.eixosTitulo; font.pixelSize: Tema.px(22); font.weight: Tema.peso(Font.ExtraBold) }
                                Text { text: entrada.modelData.weekday; color: Tema.muted; font.family: Tema.fonte; font.pixelSize: Tema.px(12) }
                            }
                            Capa { id: capaEntrada; x: 80; anchors.verticalCenter: parent.verticalCenter; width: 36; height: 54; raio: 5
                                   url: entrada.modelData.cover; nome: ""; corBase: entrada.modelData.consoleColor || Tema.surface3 }
                            RowLayout {
                                anchors.left: capaEntrada.right
                                anchors.leftMargin: 16
                                anchors.right: parent.right
                                anchors.rightMargin: 12
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 10
                                Icone { visible: false; nome: pagina.icones[entrada.modelData.kind] || "circle-check"; cor: pagina.corTipo(entrada.modelData.kind); tamanho: 18 }
                                Rotulo { text: entrada.modelData.what; color: Tema.muted; font.pixelSize: 15; Layout.preferredWidth: 100 }
                                Rotulo { text: entrada.modelData.name; font.weight: Tema.peso(Font.Bold); Layout.fillWidth: true }
                                Icone { opacity: areaEntrada.containsMouse || entrada.aberta ? 1 : 0; nome: entrada.aberta ? "chevron-up" : "chevron-down"; cor: Tema.muted; tamanho: 18 }
                                Rotulo { visible: false; text: entrada.modelData.time; fraco: true; font.pixelSize: Tema.px(13) }
                                Etiqueta2 { pequena: true; texto: ""; fundo: entrada.modelData.consoleColor || Tema.surface3
                                            tinta: app.inkOn(entrada.modelData.consoleColor) }
                                Nota { visible: false && entrada.modelData.showScore && entrada.modelData.score > 0; jogo: entrada.modelData; larguraNome: 100 }
                            }
                        }
                        Item {      // tempo, nota e console do dia que se tocou
                            visible: entrada.aberta
                            width: parent.width
                            height: 66
                            Row {
                                x: 132; y: 6
                                spacing: 26
                                Repeater {
                                    model: [["Tempo", entrada.modelData.time], ["Nota", entrada.modelData.score > 0 ? entrada.modelData.score + ", " + (entrada.modelData.scoreLabel || "") : ""], ["Console", entrada.modelData.console]].filter(function(p) { return !!p[1] })
                                    Column { required property var modelData; Rotulo { text: parent.modelData[0]; fraco: true; font.pixelSize: 13 } Rotulo { text: parent.modelData[1]; font.pixelSize: 16 } }
                                }
                                Botao { compacto: true; text: "Abrir o jogo"; onClicked: Nav.openGame(entrada.modelData.id) }
                            }
                        }
                    }
                }
            }

            ColumnLayout {
                visible: pagina.d.entries.length === 0
                anchors.top: controles.bottom
                anchors.topMargin: 70
                anchors.horizontalCenter: parent.horizontalCenter
                width: Math.min(540, parent.width)
                spacing: 12
                Icone { Layout.alignment: Qt.AlignHCenter; nome: "notebook-text"; cor: Tema.muted; tamanho: 38 }
                Rotulo { Layout.alignment: Qt.AlignHCenter; titulo: true; font.pixelSize: Tema.px(21); font.weight: Tema.peso(Font.Bold)
                         text: pagina.d.hasAny ? (pagina.d.kind === "" ? "O diário de " + pagina.d.year + " ainda está em branco" : "Nada desse tipo em " + pagina.d.year) : "O diário ainda está em branco" }
                Rotulo { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; elide: Text.ElideNone; fraco: true
                         text: pagina.d.hasAny ? (pagina.d.kind === "" ? "O próximo jogo que você começar, zerar ou jogar aparece aqui. Os outros anos ficam ali em cima." : "Escolha outro tipo ou outro ano.") : "Ele se escreve sozinho: basta anotar nos jogos a data em que você começou e terminou." }
            }
        }
    }
}
