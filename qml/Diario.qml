import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Diário: o que você jogou, mês a mês; o resumo de cada ano; e as suas conquistas.
Item {
    id: pagina
    property string aba: Nav.params.aba || "mes"
    property var d: ({ years: [], year: "", kind: "", entries: [], kinds: [], hasAny: false })
    property var ano: ({ years: [], year: "", name: "", finished: 0, hundred: 0, dropped: 0, started: 0, replays: 0, time: "", hasTime: false,
                         avg: "", avgLabel: "", goal: 0, goalMet: false, months: [], busiest: "", busiestGames: 0, genres: [], consoles: [],
                         best: [], covers: [], longest: null, shortest: null, first: null, last: null, empty: true })
    property var conquistas: []
    property string anoDiario: ""
    property string tipo: ""
    property string anoResumo: ""
    property int jogoConquista: 0
    property string nomeJogoConquista: ""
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
    function carregarDiario() {
        var r = app.diary({ year: anoDiario, kind: tipo })
        if (r.error) { Nav.toast("error", r.error); return }
        d = r
        anoDiario = r.year
    }
    function carregarAno() {
        var r = app.yearSummary(anoResumo)
        if (r.error) { Nav.toast("error", r.error); return }
        ano = r
        anoResumo = r.year
    }
    function carregarConquistas() {
        var r = app.achievements()
        conquistas = r && r.error ? [] : r
    }
    function carregar() { carregarDiario(); carregarAno(); carregarConquistas() }
    function anos(lista) { return lista.map(function(y) { return { key: y, label: y, value: y } }) }
    function plural(n, um, varios) { return n + " " + (n === 1 ? um : varios) }
    function salvarImagem() {
        var caminho = app.askImagePath("meu-" + ano.year + "-nos-jogos.png")
        if (!caminho) return
        var escala = cartao.width * 2 <= 4096 ? 2 : 1
        var ok = cartao.grabToImage(function(foto) {
            if (foto.saveToFile(caminho)) Nav.toast("ok", "Imagem salva em " + caminho)
            else Nav.toast("error", "Não consegui salvar a imagem em " + caminho)
        }, Qt.size(Math.round(cartao.width * escala), Math.round(cartao.height * escala)))
        if (!ok) Nav.toast("error", "Não consegui gerar a imagem.")
    }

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
                Rotulo { text: "Diário"; titulo: true; font.pixelSize: Tema.tTitulo; font.weight: Font.ExtraBold }
                Rotulo { text: "O que você começou, zerou, largou e rejogou, pela data de cada coisa."; fraco: true }
            }
            Abas {
                Layout.fillWidth: true
                atual: pagina.aba
                lista: [{ key: "mes", label: "Mês a mês" }, { key: "ano", label: "Resumo do ano" }, { key: "conquistas", label: "Conquistas" }]
                onEscolhida: function(k) { pagina.aba = k }
            }
        }

        // ================= Mês a mês =================
        Item {
            visible: pagina.aba === "mes"
            anchors.top: topo.bottom
            anchors.topMargin: 16
            anchors.bottom: parent.bottom
            anchors.left: parent.left
            anchors.right: parent.right

            Flow {
                id: controles
                visible: pagina.d.hasAny
                width: parent.width
                spacing: 10
                Segmentos {
                    visible: pagina.d.years.length > 1 && pagina.d.years.length <= 6
                    compacto: true
                    atual: pagina.d.year
                    opcoes: pagina.anos(pagina.d.years)
                    onEscolhido: function(k) { pagina.anoDiario = k; pagina.carregarDiario(); lista.positionViewAtBeginning() }
                }
                Lista {
                    id: listaAnos
                    visible: pagina.d.years.length > 6
                    width: 120
                    implicitHeight: 36
                    model: pagina.anos(pagina.d.years)
                    onModelChanged: selecionar(pagina.d.year)
                    onEscolhido: function(v) { pagina.anoDiario = v; pagina.carregarDiario(); lista.positionViewAtBeginning() }
                }
                Repeater {
                    model: pagina.d.kinds
                    Rectangle {
                        id: filtro
                        required property var modelData
                        readonly property bool marcado: pagina.d.kind === modelData.key
                        visible: modelData.key === "" || modelData.count > 0 || marcado
                        implicitWidth: linhaFiltro.implicitWidth + 24
                        implicitHeight: 36
                        radius: 18
                        color: marcado ? Tema.surface3 : (areaFiltro.containsMouse ? Tema.surface2 : Tema.surface)
                        border.width: 1
                        border.color: marcado ? Tema.line2 : Tema.line
                        Row {
                            id: linhaFiltro
                            anchors.centerIn: parent
                            spacing: 7
                            Icone { visible: filtro.modelData.key !== ""; nome: pagina.icones[filtro.modelData.key] || "list"; cor: pagina.corTipo(filtro.modelData.key)
                                    tamanho: 14; anchors.verticalCenter: parent.verticalCenter }
                            Text { text: filtro.modelData.label; color: Tema.text; font.family: Tema.fonte; font.pixelSize: 14
                                   font.weight: filtro.marcado ? Font.Bold : Font.Medium; anchors.verticalCenter: parent.verticalCenter }
                            Text { text: filtro.modelData.count; color: Tema.muted; font.family: Tema.fonte; font.pixelSize: 13; anchors.verticalCenter: parent.verticalCenter }
                        }
                        Clique { id: areaFiltro; nome: filtro.modelData.label + ", " + filtro.modelData.count; raio: 18; marcavel: true; marcado: filtro.marcado
                                    onClicked: { pagina.tipo = filtro.modelData.key; pagina.carregarDiario(); lista.positionViewAtBeginning() } }
                    }
                }
            }

            ScrollView {
                visible: pagina.d.entries.length > 0
                anchors.top: controles.bottom
                anchors.topMargin: 4
                anchors.bottom: parent.bottom
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.rightMargin: -14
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
                        width: lista.width - 14
                        readonly property var anterior: index > 0 ? pagina.d.entries[index - 1] : null
                        readonly property bool novoMes: !anterior || anterior.month !== modelData.month
                        readonly property bool novoDia: novoMes || anterior.day !== modelData.day
                        Item {
                            visible: entrada.novoMes
                            width: parent.width
                            height: 62
                            Rotulo { id: nomeMes; anchors.bottom: parent.bottom; anchors.bottomMargin: 10; text: entrada.modelData.month
                                     titulo: true; font.pixelSize: 20; font.weight: Font.Bold }
                            Rotulo { anchors.left: nomeMes.right; anchors.leftMargin: 14; anchors.right: parent.right; anchors.baseline: nomeMes.baseline
                                     text: entrada.modelData.monthSummary; fraco: true; font.pixelSize: 13 }
                            Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Tema.line }
                        }
                        Rectangle {
                            width: parent.width
                            height: 66
                            radius: 10
                            readonly property bool escolhida: entrada.ListView.isCurrentItem && lista.activeFocus
                            color: areaEntrada.containsMouse || escolhida ? Tema.surface : "transparent"
                            border.width: escolhida ? 2 : 0
                            border.color: Tema.accent
                            MouseArea { id: areaEntrada; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                        onClicked: Nav.openGame(entrada.modelData.id) }
                            Column {
                                visible: entrada.novoDia
                                x: 8
                                width: 40
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: -3
                                Text { text: entrada.modelData.day; color: Tema.text; font.family: Tema.fonteTitulo; font.pixelSize: 22; font.weight: Font.ExtraBold }
                                Text { text: entrada.modelData.weekday; color: Tema.muted; font.family: Tema.fonte; font.pixelSize: 12 }
                            }
                            Capa { id: capaEntrada; x: 60; anchors.verticalCenter: parent.verticalCenter; width: 36; height: 54; raio: 5
                                   url: entrada.modelData.cover; nome: ""; corBase: entrada.modelData.consoleColor || Tema.surface3 }
                            RowLayout {
                                anchors.left: capaEntrada.right
                                anchors.leftMargin: 16
                                anchors.right: parent.right
                                anchors.rightMargin: 12
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 10
                                Icone { nome: pagina.icones[entrada.modelData.kind] || "circle-check"; cor: pagina.corTipo(entrada.modelData.kind); tamanho: 18 }
                                Rotulo { text: entrada.modelData.what; color: Tema.text2; font.pixelSize: 14 }
                                Rotulo { text: entrada.modelData.name; font.weight: Font.Bold; Layout.fillWidth: true }
                                Rotulo { visible: entrada.modelData.time !== ""; text: entrada.modelData.time; fraco: true; font.pixelSize: 13 }
                                Etiqueta2 { pequena: true; texto: entrada.modelData.console; fundo: entrada.modelData.consoleColor || Tema.surface3
                                            tinta: app.inkOn(entrada.modelData.consoleColor) }
                                Etiqueta2 { visible: entrada.modelData.showScore && entrada.modelData.score > 0
                                            texto: entrada.modelData.score ? String(entrada.modelData.score) : ""
                                            fundo: entrada.modelData.scoreColor || Tema.surface3; tinta: entrada.modelData.scoreInk || Tema.text }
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
                Rotulo { Layout.alignment: Qt.AlignHCenter; titulo: true; font.pixelSize: 21; font.weight: Font.Bold
                         text: pagina.d.hasAny ? "Nada desse tipo em " + pagina.d.year : "O diário ainda está em branco" }
                Rotulo { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; elide: Text.ElideNone; fraco: true
                         text: pagina.d.hasAny ? "Escolha outro tipo ou outro ano." : "Ele se escreve sozinho: basta anotar nos jogos a data em que você começou e terminou." }
            }
        }

        // ================= Resumo do ano =================
        ScrollView {
            id: rolagemAno
            visible: pagina.aba === "ano"
            anchors.top: topo.bottom
            anchors.topMargin: 16
            anchors.bottom: parent.bottom
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.rightMargin: -14
            contentWidth: availableWidth
            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
            ColumnLayout {
                width: rolagemAno.availableWidth - 14
                spacing: 16
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    Segmentos {
                        visible: pagina.ano.years.length > 1 && pagina.ano.years.length <= 6
                        compacto: true
                        atual: pagina.ano.year
                        opcoes: pagina.anos(pagina.ano.years)
                        onEscolhido: function(k) { pagina.anoResumo = k; pagina.carregarAno() }
                    }
                    Lista {
                        visible: pagina.ano.years.length > 6
                        Layout.preferredWidth: 120
                        implicitHeight: 36
                        model: pagina.anos(pagina.ano.years)
                        onModelChanged: selecionar(pagina.ano.year)
                        onEscolhido: function(v) { pagina.anoResumo = v; pagina.carregarAno() }
                    }
                    Item { Layout.fillWidth: true }
                    Botao { visible: !pagina.ano.empty; text: "Salvar como imagem"; icone: "file-image"; onClicked: pagina.salvarImagem() }
                }

                ColumnLayout {
                    visible: pagina.ano.empty
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignHCenter
                    Layout.topMargin: 50
                    spacing: 12
                    Icone { Layout.alignment: Qt.AlignHCenter; nome: "calendar-days"; cor: Tema.muted; tamanho: 38 }
                    Rotulo { Layout.alignment: Qt.AlignHCenter; titulo: true; font.pixelSize: 21; font.weight: Font.Bold; text: "Ainda não tem o que resumir" }
                    Rotulo { Layout.alignment: Qt.AlignHCenter; fraco: true; text: "O resumo aparece quando houver jogos com data neste ano." }
                }

                // O cartão que vira imagem
                Rectangle {
                    id: cartao
                    visible: !pagina.ano.empty
                    Layout.fillWidth: true
                    Layout.maximumWidth: 1040
                    Layout.alignment: Qt.AlignHCenter
                    implicitHeight: corpoCartao.implicitHeight + 68
                    radius: 20
                    color: Tema.surface
                    border.width: 1
                    border.color: Tema.line
                    ColumnLayout {
                        id: corpoCartao
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.top: parent.top
                        anchors.margins: 34
                        spacing: 26

                        RowLayout {
                            Layout.fillWidth: true
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 0
                                Rotulo { text: pagina.ano.year + " nos jogos"; titulo: true; font.pixelSize: 38; font.weight: Font.ExtraBold; Layout.fillWidth: true }
                                Rotulo { visible: pagina.ano.name !== ""; text: "O ano de " + pagina.ano.name; color: Tema.text2; font.pixelSize: 16; Layout.fillWidth: true }
                            }
                            Row {
                                spacing: 8
                                Layout.alignment: Qt.AlignTop
                                Icone { nome: "gamepad-2"; cor: Tema.muted; tamanho: 17; anchors.verticalCenter: parent.verticalCenter }
                                Text { text: "Backlog Local"; color: Tema.muted; font.family: Tema.fonteTitulo; font.pixelSize: 14; font.weight: Font.Bold
                                       anchors.verticalCenter: parent.verticalCenter }
                            }
                        }

                        // Números do ano
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 14
                            Repeater {
                                model: [
                                    { v: String(pagina.ano.finished), l: pagina.ano.finished === 1 ? "jogo zerado" : "jogos zerados", cor: "accent", some: false },
                                    { v: pagina.ano.time, l: "de jogo", cor: "", some: !pagina.ano.hasTime },
                                    { v: String(pagina.ano.hundred), l: "com 100%", cor: "gold", some: pagina.ano.hundred === 0 },
                                    { v: pagina.ano.avg, l: "de nota média" + (pagina.ano.avgLabel ? " (" + pagina.ano.avgLabel.toLowerCase() + ")" : ""), cor: "", some: pagina.ano.avg === "" }
                                ]
                                ColumnLayout {
                                    id: bloco
                                    required property var modelData
                                    visible: !modelData.some
                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 1
                                    spacing: -4
                                    Text { text: bloco.modelData.v; font.family: Tema.fonteTitulo; font.pixelSize: 46; font.weight: Font.ExtraBold
                                           color: bloco.modelData.cor === "accent" ? Tema.accent : (bloco.modelData.cor === "gold" ? Tema.goldText : Tema.text) }
                                    Rotulo { text: bloco.modelData.l; color: Tema.text2; font.pixelSize: 14; Layout.fillWidth: true }
                                }
                            }
                        }
                        Rotulo {
                            Layout.fillWidth: true
                            Layout.topMargin: -12
                            wrapMode: Text.WordWrap
                            elide: Text.ElideNone
                            color: Tema.text2
                            font.pixelSize: 14
                            text: {
                                var a = pagina.ano, partes = []
                                if (a.started) partes.push(pagina.plural(a.started, "jogo começado", "jogos começados"))
                                if (a.dropped) partes.push(pagina.plural(a.dropped, "abandonado", "abandonados"))
                                if (a.replays) partes.push(pagina.plural(a.replays, "rejogada", "rejogadas"))
                                var t = partes.length ? "Também: " + partes.join(", ") + "." : ""
                                if (a.goal > 0) t += (t ? " " : "") + (a.goalMet ? "Meta de " + a.goal + " jogos batida." : "Meta do ano: " + a.finished + " de " + a.goal + ".")
                                return t
                            }
                            visible: text !== ""
                        }

                        // Mês a mês
                        ColumnLayout {
                            visible: pagina.ano.finished > 0
                            Layout.fillWidth: true
                            spacing: 10
                            RowLayout {
                                Layout.fillWidth: true
                                Rotulo { text: "Zerados por mês"; font.pixelSize: 17; font.weight: Font.Bold }
                                Rotulo { Layout.fillWidth: true; horizontalAlignment: Text.AlignRight; fraco: true; font.pixelSize: 13
                                         text: pagina.ano.busiest ? "O mês mais cheio foi " + pagina.ano.busiest + ", com " + pagina.plural(pagina.ano.busiestGames, "jogo", "jogos") + "." : "" }
                            }
                            Row {
                                id: meses
                                Layout.fillWidth: true
                                height: 132
                                spacing: 8
                                Repeater {
                                    model: pagina.ano.months
                                    Item {
                                        id: mes
                                        required property var modelData
                                        width: (meses.width - 11 * meses.spacing) / 12
                                        height: meses.height
                                        Text { anchors.bottom: barraMes.top; anchors.bottomMargin: 4; anchors.horizontalCenter: parent.horizontalCenter
                                               visible: mes.modelData.games > 0; text: mes.modelData.games; color: Tema.text2
                                               font.family: Tema.fonte; font.pixelSize: 12; font.weight: Font.Bold }
                                        Rectangle {
                                            id: barraMes
                                            anchors.bottom: rotuloMes.top
                                            anchors.bottomMargin: 6
                                            width: parent.width
                                            height: mes.modelData.games > 0 ? Math.max(6, 88 * mes.modelData.pct / 100) : 3
                                            radius: 4
                                            color: mes.modelData.games === 0 ? Tema.surface3 : (mes.modelData.pct === 100 ? Tema.accent : Tema.alfa(Tema.accent, .45))
                                        }
                                        Text { id: rotuloMes; anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
                                               text: mes.modelData.label; color: Tema.muted; font.family: Tema.fonte; font.pixelSize: 12 }
                                    }
                                }
                            }
                        }

                        // Gêneros e consoles
                        GridLayout {
                            visible: pagina.ano.genres.length > 0 || pagina.ano.consoles.length > 0
                            Layout.fillWidth: true
                            columns: cartao.width >= 760 ? 2 : 1
                            columnSpacing: 40
                            rowSpacing: 20
                            ColumnLayout {
                                visible: pagina.ano.genres.length > 0
                                Layout.fillWidth: true
                                Layout.preferredWidth: 1
                                Layout.alignment: Qt.AlignTop
                                spacing: 8
                                Rotulo { text: "Gêneros do ano"; font.pixelSize: 17; font.weight: Font.Bold }
                                Repeater {
                                    model: pagina.ano.genres
                                    Barra { required property var modelData; Layout.fillWidth: true; rotulo: modelData.label; pct: modelData.pct
                                            valor: modelData.games; larguraRotulo: 150 }
                                }
                            }
                            ColumnLayout {
                                visible: pagina.ano.consoles.length > 0
                                Layout.fillWidth: true
                                Layout.preferredWidth: 1
                                Layout.alignment: Qt.AlignTop
                                spacing: 8
                                Rotulo { text: "Onde você jogou"; font.pixelSize: 17; font.weight: Font.Bold }
                                Repeater {
                                    model: pagina.ano.consoles
                                    Barra { required property var modelData; Layout.fillWidth: true; rotulo: modelData.label; pct: modelData.pct
                                            valor: modelData.games; larguraRotulo: 150; cor: Tema.destacar(app.consoleColor(modelData.label) || Tema.accent) }
                                }
                            }
                        }

                        // Os melhores
                        ColumnLayout {
                            visible: pagina.ano.best.length > 0
                            Layout.fillWidth: true
                            spacing: 12
                            Rotulo { text: "As maiores notas do ano"; font.pixelSize: 17; font.weight: Font.Bold }
                            Row {
                                spacing: 16
                                Repeater {
                                    model: pagina.ano.best
                                    CapaJogo { required property var modelData; jogo: modelData; largura: Math.min(128, (corpoCartao.width - 4 * 16) / 5)
                                               mostrarNota: true; legenda: modelData.scoreLabel }
                                }
                            }
                        }

                        // Destaques
                        GridLayout {
                            visible: pagina.ano.finished > 0
                            Layout.fillWidth: true
                            columns: cartao.width >= 760 ? 4 : 2
                            columnSpacing: 20
                            rowSpacing: 16
                            Repeater {
                                model: [
                                    { r: "Primeiro do ano", j: pagina.ano.first }, { r: "Mais recente", j: pagina.ano.last },
                                    { r: "Mais longo", j: pagina.ano.longest }, { r: "Mais curto", j: pagina.ano.shortest }
                                ]
                                ColumnLayout {
                                    id: destaque
                                    required property var modelData
                                    visible: !!modelData.j
                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 1
                                    spacing: 0
                                    Rotulo { text: destaque.modelData.r; fraco: true; font.pixelSize: 13 }
                                    Rotulo { text: destaque.modelData.j ? destaque.modelData.j.name : ""; font.weight: Font.Bold; Layout.fillWidth: true
                                             Clique { nome: "Abrir " + (destaque.modelData.j ? destaque.modelData.j.name : ""); raio: 4
                                                         onClicked: if (destaque.modelData.j) Nav.openGame(destaque.modelData.j.id) } }
                                    Rotulo { text: destaque.modelData.j ? destaque.modelData.j.extra : ""; color: Tema.text2; font.pixelSize: 13 }
                                }
                            }
                        }

                        // Tudo o que foi zerado
                        ColumnLayout {
                            visible: pagina.ano.covers.length > 0
                            Layout.fillWidth: true
                            spacing: 12
                            Rotulo { text: pagina.ano.finished > pagina.ano.covers.length ? "Os últimos " + pagina.ano.covers.length + " que você zerou" : "Tudo o que você zerou"
                                     font.pixelSize: 17; font.weight: Font.Bold }
                            Flow {
                                Layout.fillWidth: true
                                spacing: 8
                                Repeater {
                                    model: pagina.ano.covers
                                    CapaJogo { required property var modelData; jogo: modelData; largura: 62; mostrarNome: false }
                                }
                            }
                        }
                    }
                }
                Item { Layout.preferredHeight: 30 }
            }
        }

        // ================= Conquistas =================
        ScrollView {
            id: rolagemConquistas
            visible: pagina.aba === "conquistas"
            anchors.top: topo.bottom
            anchors.topMargin: 16
            anchors.bottom: parent.bottom
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.rightMargin: -14
            contentWidth: availableWidth
            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
            GridLayout {
                width: rolagemConquistas.availableWidth - 14
                columns: width >= 900 ? 2 : 1
                columnSpacing: 22
                rowSpacing: 22
                Painel {
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignTop
                    titulo: "Conquistas"
                    icone: "award"
                    Rotulo {
                        visible: pagina.conquistas.length === 0
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        elide: Text.ElideNone
                        fraco: true
                        text: "Marcos que você quer lembrar: o primeiro jogo zerado no difícil, o 50º jogo, uma série completa. Cada 100% entra aqui sozinho."
                    }
                    Repeater {
                        model: pagina.conquistas
                        RowLayout {
                            id: cq
                            required property var modelData
                            Layout.fillWidth: true
                            spacing: 12
                            Icone { nome: cq.modelData.kind === "hundred" ? "trophy" : "award"; cor: cq.modelData.kind === "hundred" ? Tema.goldText : Tema.accent; tamanho: 18 }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 0
                                Rotulo { text: cq.modelData.title; font.weight: Font.Bold; Layout.fillWidth: true }
                                Rotulo { visible: cq.modelData.game !== ""; text: cq.modelData.game; fraco: true; font.pixelSize: 13; Layout.fillWidth: true
                                         Clique { nome: "Abrir " + cq.modelData.game; raio: 4; enabled: cq.modelData.gameId > 0
                                                     onClicked: Nav.openGame(cq.modelData.gameId) } }
                            }
                            Rotulo { text: cq.modelData.date; fraco: true; font.pixelSize: 14 }
                            Botao {
                                compacto: true
                                tipo: "fantasma"
                                icone: "trash-2"
                                dica: cq.modelData.kind === "hundred" ? "Apagar (também desmarca o 100% do jogo)" : "Apagar"
                                onClicked: {
                                    apagar.alvo = cq.modelData.id
                                    apagar.texto = cq.modelData.kind === "hundred" ? "Isso também desmarca o 100% de “" + cq.modelData.game + "”." : ""
                                    apagar.open()
                                }
                            }
                        }
                    }
                }
                Painel {
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignTop
                    Layout.maximumWidth: columnsAtual === 2 ? 420 : 100000
                    Layout.preferredWidth: columnsAtual === 2 ? 420 : -1
                    readonly property int columnsAtual: parent.columns
                    titulo: "Registrar conquista"
                    icone: "plus"
                    Rotulo { text: "O que você conquistou"; fraco: true; font.pixelSize: 13; font.weight: Font.DemiBold }
                    Campo { nomeLeitor: "O que você conquistou"; id: tituloConquista; Layout.fillWidth: true; maximumLength: 200; placeholderText: "Ex.: Zerei 50 jogos" }
                    Rotulo { text: "Quando"; fraco: true; font.pixelSize: 13; font.weight: Font.DemiBold }
                    CampoData { nomeLeitor: "Quando"; id: quando; Layout.fillWidth: true }
                    Rotulo { text: "Jogo (opcional)"; fraco: true; font.pixelSize: 13; font.weight: Font.DemiBold }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        Botao { Layout.fillWidth: true; text: pagina.jogoConquista ? pagina.nomeJogoConquista : "Escolher um jogo"; icone: "gamepad-2"
                                onClicked: escolherJogo.abrir() }
                        Botao { visible: pagina.jogoConquista > 0; tipo: "fantasma"; icone: "x"; dica: "Sem jogo"
                                onClicked: { pagina.jogoConquista = 0; pagina.nomeJogoConquista = "" } }
                    }
                    Botao {
                        text: "Registrar conquista"
                        icone: "check"
                        tipo: "primario"
                        onClicked: {
                            var r = app.addAchievement(tituloConquista.text, quando.text, pagina.jogoConquista)
                            if (r.error) Nav.toast("error", r.error)
                            else { tituloConquista.text = ""; quando.text = ""; pagina.jogoConquista = 0; pagina.nomeJogoConquista = "" }
                        }
                    }
                }
                Item { Layout.preferredHeight: 20; Layout.columnSpan: parent.columns }
            }
        }
    }

    EscolherJogo {
        id: escolherJogo
        titulo: "De qual jogo é a conquista?"
        escopo: "all"
        onEscolhido: function(id, nome) { pagina.jogoConquista = id; pagina.nomeJogoConquista = nome }
    }
    Confirmar {
        id: apagar
        property int alvo: 0
        titulo: "Apagar esta conquista?"
        sim: "Apagar"
        perigo: true
        onConfirmado: { var r = app.deleteAchievement(alvo); if (r.error) Nav.toast("error", r.error) }
    }
}
