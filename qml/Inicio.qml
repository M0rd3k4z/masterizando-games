import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Início: o retrato do seu backlog. O que você está jogando, o que vem depois e como o ano está indo.
Item {
    id: pagina
    property var h: ({ hasData: true, total: 0,
        counts: {}, time: "", hundredCount: 0,
        year: { year: "", finished: 0, goal: 0, goalPct: 0, goalLeft: 0, hundred: 0, dropped: 0, started: 0, replays: 0, time: "" },
        playing: [], queue: [], queueMax: 5, queueTime: "", queueCandidates: 0, stalled: [], favorites: [], recent: [],
        hundred: [], reviews: [], scores: [], scored: 0, radar: [],
        heat: { weeks: [], labels: [], activeDays: 0 }, backlog: { count: 0, wishlist: 0, time: "" } })
    readonly property bool larga: coluna.width >= 1040
    // no topo vai o jogo do cronômetro; sem ele, o último em que se mexeu
    readonly property var principalJogo: {
        var lista = h.playing
        for (var i = 0; i < lista.length; ++i) if (app.stopwatch.active && lista[i].id === app.stopwatch.gameId) return lista[i]
        return lista.length ? lista[0] : null
    }
    readonly property var outros: h.playing.filter(function(j) { return !principalJogo || j.id !== principalJogo.id })
    readonly property bool anoAoLado: !Tema.retro && larga && mostra("playing")
    readonly property var ocultas: app.ui.hidden || []

    function carregar() {
        var r = app.home()
        if (r.error) { Nav.toast("error", r.error); return }
        h = r
    }
    function mostra(secao) { return ocultas.indexOf(secao) < 0 }
    function feito(r) { if (r && r.error) Nav.toast("error", r.error) }
    function plural(n, um, varios) { return n + " " + (n === 1 ? um : varios) }

    Component.onCompleted: carregar()
    Connections { target: app; function onDataChanged() { pagina.carregar() } }

    ScrollView {
        id: rolagem
        anchors.fill: parent
        contentWidth: availableWidth
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

        ColumnLayout {
            id: coluna
            x: Math.max(Tema.margem, (rolagem.availableWidth - width) / 2)
            width: Math.min(rolagem.availableWidth - Tema.margem * 2, Tema.larguraMax)
            spacing: 30

            // ---------------- O jogo do momento e o ano ----------------
            RowLayout {
                visible: pagina.h.hasData && (pagina.mostra("playing") || pagina.mostra("year"))
                Layout.fillWidth: true
                Layout.topMargin: Tema.retro && pagina.mostra("playing") ? 0 : 26
                spacing: 26
                Destaque {
                    visible: pagina.mostra("playing")
                    Layout.fillWidth: true
                    jogo: pagina.principalJogo
                    acoes: rapido
                    sobra: coluna.x
                }
                MetaAno {
                    visible: pagina.mostra("year") && (pagina.anoAoLado || !pagina.mostra("playing"))
                    painel: pagina.anoAoLado
                    Layout.fillWidth: !painel
                    Layout.preferredWidth: painel ? 320 : -1
                    ano: pagina.h.year
                    onMudarMeta: meta.abrir(pagina.h.year.goal)
                }
            }
            MetaAno {
                visible: pagina.h.hasData && pagina.mostra("year") && pagina.mostra("playing") && !pagina.anoAoLado
                Layout.fillWidth: true
                ano: pagina.h.year
                onMudarMeta: meta.abrir(pagina.h.year.goal)
            }

            // ---------------- Biblioteca vazia ----------------
            ColumnLayout {
                visible: !pagina.h.hasData
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignHCenter      // no meio da página, não encostado à esquerda
                Layout.topMargin: 30
                Layout.bottomMargin: 60
                spacing: 14
                Caixa {
                    Layout.alignment: Qt.AlignHCenter
                    width: 76; height: 76; radius: 38
                    color: Tema.accentSoft
                    Icone { anchors.centerIn: parent; nome: "gamepad-2"; cor: Tema.accent; tamanho: 34 }
                }
                Rotulo { Layout.alignment: Qt.AlignHCenter; text: "Comece o seu backlog"; titulo: true; font.pixelSize: Tema.px(26); font.weight: Tema.peso(Font.ExtraBold) }
                Rotulo {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.maximumWidth: 560
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.WordWrap
                    elide: Text.ElideNone
                    fraco: true
                    text: "Adicione os jogos que você zerou, está jogando ou ainda quer jogar. Tudo fica guardado só neste " + Tema.aparelho + ", sem internet."
                }
                Linha {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.topMargin: 6
                    spacing: 10
                    Botao { text: "Adicionar o primeiro jogo"; icone: "plus"; tipo: "primario"; onClicked: Nav.go("add", {}) }
                    Botao { text: "Restaurar cópia de segurança"; icone: "archive"; onClicked: Nav.go("settings", { aba: "dados" }) }
                    Botao { text: "Importar planilha"; icone: "file-spreadsheet"; onClicked: Nav.go("settings", { aba: "dados", abrir: "avancado" }) }
                }
            }

            GridLayout {
                visible: pagina.h.hasData
                Layout.fillWidth: true
                columns: pagina.larga ? 2 : 1
                columnSpacing: 44
                rowSpacing: 34

                // ================= Coluna principal =================
                ColumnLayout {
                    id: principal
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignTop
                    spacing: 34

                    // ---- Jogando agora ----
                    ColumnLayout {
                        visible: pagina.mostra("playing") && pagina.outros.length > 0
                        Layout.fillWidth: true
                        spacing: 14
                        Secao {
                            Layout.fillWidth: true
                            titulo: "Também jogando"
                            detalhe: pagina.outros.length > 1 ? pagina.outros.length + " jogos" : ""
                        }
                        Flow {
                            id: jogando
                            Layout.fillWidth: true
                            spacing: 14
                            readonly property int porLinha: width >= 2 * 388 + spacing ? 2 : 1       // 388: a capa e os botões, sem passar da moldura
                            Repeater {
                                model: pagina.outros
                                Caixa {
                                    id: cj
                                    required property var modelData
                                    width: Math.floor((jogando.width - (jogando.porLinha - 1) * 14) / jogando.porLinha)
                                    height: 152
                                    radius: Tema.raioG
                                    color: sobreJogando.hovered ? Tema.surface2 : Tema.surface
                                    border.width: 1
                                    border.color: Tema.line
                                    HoverHandler { id: sobreJogando; enabled: !Tema.toque }
                                    Clique { nome: "Abrir " + cj.modelData.name; raio: Tema.raioG; onClicked: Nav.openGame(cj.modelData.id) }
                                    Capa {
                                        id: capaJogando
                                        x: 14; y: 14; width: 83; height: 124; raio: 8
                                        url: cj.modelData.cover; nome: cj.modelData.name; corBase: cj.modelData.consoleColor || Tema.surface3
                                    }
                                    ColumnLayout {
                                        anchors.left: capaJogando.right
                                        anchors.leftMargin: 16
                                        anchors.right: parent.right
                                        anchors.rightMargin: 16
                                        anchors.verticalCenter: parent.verticalCenter
                                        spacing: 5
                                        Rotulo { text: cj.modelData.name; font.pixelSize: Tema.px(16); font.weight: Tema.peso(Font.Bold); Layout.fillWidth: true }
                                        RowLayout {
                                            spacing: 8
                                            Etiqueta2 { pequena: true; texto: cj.modelData.console; fundo: cj.modelData.consoleColor || Tema.surface3
                                                        tinta: app.inkOn(cj.modelData.consoleColor) }
                                            Rotulo { text: cj.modelData.sinceAgo; fraco: true; font.pixelSize: Tema.px(13); Layout.fillWidth: true }
                                        }
                                        Rotulo {
                                            visible: botoesTempo.meu
                                            text: app.stopwatchText
                                            color: botoesTempo.contando ? Tema.accent : Tema.text2
                                            font.pixelSize: Tema.px(22)
                                            font.weight: Tema.peso(Font.ExtraBold)
                                            font.features: ({ "tnum": 1 })
                                        }
                                        Rectangle {
                                            visible: cj.modelData.progress >= 0 && !botoesTempo.meu
                                            Layout.fillWidth: true
                                            Layout.topMargin: 4
                                            height: 6
                                            radius: 0
                                            color: Tema.surface3
                                            Rectangle { width: parent.width * Math.min(100, cj.modelData.progress) / 100; height: parent.height; radius: 0; color: Tema.accent }
                                        }
                                        Rotulo {
                                            visible: !botoesTempo.meu
                                            Layout.fillWidth: true
                                            fraco: true
                                            font.pixelSize: Tema.px(13)
                                            text: cj.modelData.progress >= 0
                                                  ? cj.modelData.playtime + " de " + cj.modelData.estimate.replace("≈ ", "") + ", " + cj.modelData.remaining
                                                  : (cj.modelData.playtime ? cj.modelData.playtime + " de jogo" : (cj.modelData.remaining || "Sem tempo anotado"))
                                        }
                                        RowLayout {
                                            Layout.topMargin: 4
                                            spacing: 8
                                            Cronometro { id: botoesTempo; jogoId: cj.modelData.id; semAnotar: Tema.celular }
                                            Botao { visible: !botoesTempo.meu; compacto: true; icone: "flag"; text: Tema.apertado ? "" : "Zerei"; dica: Tema.apertado ? "Zerei este jogo" : ""; onClicked: Nav.askFinish(cj.modelData.id) }
                                            Botao { compacto: true; icone: "ellipsis"; dica: "Ações rápidas"; onClicked: rapido.abrir(cj.modelData, this) }
                                        }
                                    }
                                }
                            }
                        }
                    }

                    // ---- Próximos ----
                    ColumnLayout {
                        visible: pagina.mostra("queue")
                        Layout.fillWidth: true
                        spacing: 14
                        Secao {
                            Layout.fillWidth: true
                            titulo: "Próximos"
                            detalhe: pagina.h.queue.length === 0 ? "Até " + pagina.h.queueMax + " jogos, na ordem em que você quer jogar"
                                     : (pagina.h.queueTime !== "" ? pagina.h.queueTime + " pela frente" : "")
                            acao: "Ver a fila"
                            iconeAcao: "list"
                            onAcionado: Nav.openLibrary({ status: "backlog" })
                        }
                        Flow {
                            id: fila
                            Layout.fillWidth: true
                            spacing: 12
                            readonly property int porLinha: Tema.celular ? 3 : Math.max(1, pagina.h.queueMax)
                            readonly property int larguraVaga: Math.floor((principal.width - (porLinha - 1) * spacing) / porLinha)
                            readonly property int larguraCapa: Math.max(Tema.celular ? 60 : 84, Math.min(126, larguraVaga - (Tema.celular ? 28 : 38)))
                            readonly property int alturaCapa: Math.round(larguraCapa * 1.5)
                            Repeater {
                                model: pagina.h.queueMax
                                Item {
                                    id: vaga
                                    required property int index
                                    readonly property var jogo: index < pagina.h.queue.length ? pagina.h.queue[index] : null
                                    readonly property bool primeiraVazia: index === pagina.h.queue.length
                                    width: fila.larguraVaga
                                    height: fila.alturaCapa + 48
                                    HoverHandler { id: sobreVaga; enabled: !Tema.toque }
                                    // o lugar na fila, grande, atrás da capa
                                    Text {
                                        x: -3
                                        anchors.bottom: moldura.bottom
                                        anchors.bottomMargin: -Math.round(font.pixelSize * .17)
                                        text: vaga.index + 1
                                        font.family: Tema.fonteTitulo
                                        font.variableAxes: Tema.eixosTitulo
                                        font.pixelSize: Math.round(fila.alturaCapa * .66)
                                        font.weight: Tema.peso(Font.ExtraBold)
                                        color: vaga.jogo ? Qt.tint(Tema.bg, Tema.alfa(Tema.accent, .3)) : Qt.tint(Tema.bg, Tema.alfa(Tema.muted, .16))
                                        style: Text.Outline
                                        styleColor: vaga.jogo ? Qt.tint(Tema.bg, Tema.alfa(Tema.accent, .78)) : Qt.tint(Tema.bg, Tema.alfa(Tema.muted, .4))
                                    }
                                    Item {
                                        id: moldura
                                        x: parent.width - width
                                        width: fila.larguraCapa
                                        height: fila.alturaCapa
                                        Capa {
                                            visible: vaga.jogo !== null
                                            anchors.fill: parent
                                            raio: 10
                                            url: vaga.jogo ? vaga.jogo.cover : ""
                                            nome: vaga.jogo ? vaga.jogo.name : ""
                                            corBase: vaga.jogo && vaga.jogo.consoleColor ? vaga.jogo.consoleColor : Tema.surface3
                                        }
                                        Clique {
                                            nome: vaga.jogo ? "Abrir " + vaga.jogo.name : "Escolher um jogo para os próximos"
                                            onClicked: {
                                                if (vaga.jogo) Nav.openGame(vaga.jogo.id)
                                                else if (pagina.h.queueCandidates > 0) escolherFila.abrir()
                                                else Nav.go("add", { status: "backlog" })
                                            }
                                        }
                                        Caixa {
                                            visible: vaga.jogo !== null && sobreVaga.hovered
                                            anchors.fill: parent
                                            radius: 10
                                            color: "transparent"
                                            border.width: 2
                                            border.color: Tema.accent
                                        }
                                        // vaga livre
                                        Caixa { visible: vaga.jogo === null; anchors.fill: parent; radius: 10; color: sobreVaga.hovered ? Tema.surface : Tema.bg }
                                        Tracejado { visible: vaga.jogo === null; anchors.fill: parent; raio: 10; cor: sobreVaga.hovered ? Tema.accent : Tema.line2 }
                                        Column {
                                            visible: vaga.jogo === null
                                            anchors.centerIn: parent
                                            spacing: 6
                                            Icone { nome: "plus"; cor: sobreVaga.hovered ? Tema.accent : Tema.muted; tamanho: 22; anchors.horizontalCenter: parent.horizontalCenter }
                                            Text {
                                                visible: vaga.primeiraVazia
                                                text: "Escolher"
                                                color: sobreVaga.hovered ? Tema.accent : Tema.muted
                                                font.family: Tema.fonte; font.pixelSize: Tema.px(12); font.weight: Tema.peso(Font.DemiBold)
                                                anchors.horizontalCenter: parent.horizontalCenter
                                            }
                                        }
                                        Botao {      // sem mouse não há o que passar por cima: as mesmas ações ficam num botão
                                            visible: Tema.toque && vaga.jogo !== null
                                            anchors { right: parent.right; bottom: parent.bottom; margins: 5 }
                                            compacto: true; icone: "ellipsis"; dica: "Ações rápidas"
                                            onClicked: rapido.abrir(vaga.jogo, this)
                                        }
                                        // ações da vaga ocupada
                                        Caixa {
                                            visible: vaga.jogo !== null && sobreVaga.hovered && !Tema.toque
                                            anchors.bottom: parent.bottom
                                            anchors.horizontalCenter: parent.horizontalCenter
                                            anchors.bottomMargin: 5
                                            width: acoesVaga.implicitWidth + 8
                                            height: 34
                                            radius: 10
                                            color: Tema.alfa(Tema.bgDeep, .92)
                                            border.width: 1
                                            border.color: Tema.line2
                                            Row {
                                                id: acoesVaga
                                                anchors.centerIn: parent
                                                spacing: 1
                                                Repeater {
                                                    model: [
                                                        { icone: "play", dica: "Começar a jogar", acao: "jogar", cor: true },
                                                        { icone: "arrow-left", dica: "Jogar antes", acao: "antes", some: vaga.index === 0 },
                                                        { icone: "arrow-right", dica: "Jogar depois", acao: "depois", some: vaga.index >= pagina.h.queue.length - 1 },
                                                        { icone: "x", dica: "Tirar dos próximos", acao: "tirar" }
                                                    ]
                                                    Botao {
                                                        required property var modelData
                                                        visible: !modelData.some
                                                        compacto: true
                                                        implicitWidth: 26
                                                        implicitHeight: 26
                                                        tipo: modelData.cor ? "ativo" : "fantasma"
                                                        icone: modelData.icone
                                                        dica: modelData.dica
                                                        onClicked: {
                                                            var id = vaga.jogo.id
                                                            if (modelData.acao === "jogar") pagina.feito(app.quickStatus(id, "playing"))
                                                            else if (modelData.acao === "antes") pagina.feito(app.queueMove(id, -1))
                                                            else if (modelData.acao === "depois") pagina.feito(app.queueMove(id, 1))
                                                            else pagina.feito(app.queueRemove(id))
                                                        }
                                                    }
                                                }
                                            }
                                        }
                                    }
                                    Rotulo {
                                        id: nomeVaga
                                        x: moldura.x
                                        width: moldura.width
                                        anchors.top: moldura.bottom
                                        anchors.topMargin: 8
                                        text: vaga.jogo ? vaga.jogo.name : ""
                                        font.pixelSize: Tema.px(13)
                                        font.weight: Tema.peso(Font.DemiBold)
                                    }
                                    Row {
                                        x: moldura.x
                                        anchors.top: nomeVaga.bottom
                                        anchors.topMargin: 2
                                        spacing: 5
                                        visible: vaga.jogo !== null
                                        Icone { visible: !!vaga.jogo && vaga.jogo.interest === "high"; nome: "flame"; cor: Tema.warn; tamanho: 13; anchors.verticalCenter: parent.verticalCenter }
                                        Text {
                                            text: vaga.jogo ? (vaga.jogo.estimate || vaga.jogo.console) : ""
                                            color: Tema.muted; font.family: Tema.fonte; font.pixelSize: Tema.px(12)
                                        }
                                    }
                                }
                            }
                        }
                        Rotulo {
                            visible: pagina.h.queue.length === 0
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            elide: Text.ElideNone
                            fraco: true
                            font.pixelSize: Tema.px(14)
                            text: pagina.h.queueCandidates > 0
                                  ? "Você tem " + pagina.plural(pagina.h.queueCandidates, "jogo esperando", "jogos esperando") + ". Escolha os que vêm primeiro: assim, quando terminar um, o próximo já está decidido."
                                  : "Quando você tiver jogos na fila ou na lista de desejos, escolha aqui os que vêm primeiro."
                        }
                    }

                    // ---- Parados ----
                    ColumnLayout {
                        visible: pagina.mostra("stalled") && pagina.h.stalled.length > 0
                        Layout.fillWidth: true
                        spacing: 6
                        Secao {
                            Layout.fillWidth: true
                            Layout.bottomMargin: 6
                            titulo: "Parados"
                            detalhe: "Em “Jogando” há mais de dois meses sem novidade. Ainda vale?"
                        }
                        Repeater {
                            model: pagina.h.stalled
                            Caixa {
                                id: parado
                                required property var modelData
                                Layout.fillWidth: true
                                implicitHeight: 68
                                radius: Tema.raio
                                color: Tema.surface
                                border.width: 1
                                border.color: Tema.line
                                RowLayout {
                                    anchors.fill: parent
                                    anchors.leftMargin: 10
                                    anchors.rightMargin: 12
                                    spacing: 12
                                    Capa { Layout.preferredWidth: 34; Layout.preferredHeight: 51; raio: 5; url: parado.modelData.cover; nome: ""
                                           corBase: parado.modelData.consoleColor || Tema.surface3
                                           MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Nav.openGame(parado.modelData.id) } }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 0
                                        Rotulo { text: parado.modelData.name; font.weight: Tema.peso(Font.DemiBold); Layout.fillWidth: true
                                                 Clique { nome: "Abrir " + parado.modelData.name; raio: 4; onClicked: Nav.openGame(parado.modelData.id) } }
                                        Rotulo { text: parado.modelData.idle; fraco: true; font.pixelSize: Tema.px(13); Layout.fillWidth: true }
                                    }
                                    Botao { compacto: true; text: "Ainda estou jogando"; onClicked: pagina.feito(app.touchGame(parado.modelData.id)) }
                                    Botao { compacto: true; tipo: "fantasma"; text: "Voltar para a fila"; onClicked: pagina.feito(app.quickStatus(parado.modelData.id, "backlog")) }
                                    Botao { compacto: true; tipo: "fantasma"; text: "Abandonar"; onClicked: pagina.feito(app.quickStatus(parado.modelData.id, "dropped")) }
                                }
                            }
                        }
                    }

                    // ---- Favoritos ----
                    ColumnLayout {
                        visible: pagina.mostra("favorites")
                        Layout.fillWidth: true
                        spacing: 14
                        Secao {
                            Layout.fillWidth: true
                            titulo: "Favoritos"
                            detalhe: pagina.h.favorites.length > 0 ? "" : "Os jogos da sua vida, em ordem"
                            acao: pagina.h.favorites.length > 0 ? "Organizar" : "Escolher favoritos"
                            iconeAcao: "heart"
                            onAcionado: Nav.go("favorites", {})
                        }
                        Flow {
                            visible: pagina.h.favorites.length > 0
                            Layout.fillWidth: true
                            Layout.topMargin: 4
                            spacing: 12
                            Repeater {
                                model: pagina.h.favorites
                                CapaJogo {
                                    id: favorito
                                    required property var modelData
                                    jogo: modelData
                                    largura: modelData.position === 1 ? 118 : 96
                                    mostrarNome: false
                                    Caixa {
                                        visible: favorito.modelData.position === 1
                                        x: -9; y: -11
                                        width: 30; height: 30; radius: 15
                                        color: Tema.gold
                                        border.width: 2
                                        border.color: Tema.bg
                                        Icone { anchors.centerIn: parent; nome: "crown"; cor: Tema.goldInk; tamanho: 16 }
                                    }
                                    Caixa {
                                        visible: favorito.modelData.position > 1
                                        x: 6; y: 6
                                        width: 22; height: 22; radius: 11
                                        color: Tema.alfa(Tema.bgDeep, .85)
                                        Text { anchors.centerIn: parent; text: favorito.modelData.position; color: "#ffffff"; font.family: Tema.fonte
                                               font.pixelSize: Tema.px(11); font.weight: Tema.peso(Font.Bold) }
                                    }
                                }
                            }
                        }
                    }

                    // ---- Vitrine do 100% ----
                    ColumnLayout {
                        visible: pagina.mostra("hundred") && pagina.h.hundred.length > 0
                        Layout.fillWidth: true
                        spacing: 14
                        Secao {
                            Layout.fillWidth: true
                            titulo: "Vitrine do 100%"
                            detalhe: pagina.plural(pagina.h.hundredCount, "jogo completo", "jogos completos")
                            acao: "Ver todos"
                            onAcionado: Nav.openLibrary({ hundred: "sim" })
                        }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 12
                            Repeater {
                                model: pagina.h.hundred.slice(0, Math.max(1, Math.floor((principal.width + 12) / 108)))
                                CapaJogo { required property var modelData; jogo: modelData; largura: 96; mostrarNome: false }
                            }
                        }
                    }

                    // ---- Últimas opiniões ----
                    ColumnLayout {
                        visible: pagina.mostra("reviews") && pagina.h.reviews.length > 0
                        Layout.fillWidth: true
                        spacing: 10
                        Secao { Layout.fillWidth: true; Layout.bottomMargin: 4; titulo: "Últimas opiniões" }
                        Repeater {
                            model: pagina.h.reviews
                            Caixa {
                                id: opiniao
                                required property var modelData
                                Layout.fillWidth: true
                                implicitHeight: Math.max(92, textoOpiniao.implicitHeight + 28)
                                radius: Tema.raio
                                color: areaOpiniao.containsMouse ? Tema.surface2 : Tema.surface
                                border.width: 1
                                border.color: Tema.line
                                Clique { id: areaOpiniao; nome: "Abrir " + opiniao.modelData.name + ", com a sua opinião"; raio: Tema.raio; onClicked: Nav.openGame(opiniao.modelData.id) }
                                Capa { id: capaOpiniao; x: 12; y: 12; width: 44; height: 66; raio: 6; url: opiniao.modelData.cover; nome: ""
                                       corBase: opiniao.modelData.consoleColor || Tema.surface3 }
                                ColumnLayout {
                                    id: textoOpiniao
                                    anchors.left: capaOpiniao.right
                                    anchors.leftMargin: 14
                                    anchors.right: parent.right
                                    anchors.rightMargin: 16
                                    y: 12
                                    spacing: 4
                                    RowLayout {
                                        spacing: 10
                                        Rotulo { text: opiniao.modelData.name; font.weight: Tema.peso(Font.Bold); Layout.fillWidth: true }
                                        Nota { jogo: opiniao.modelData }
                                    }
                                    Rotulo { text: opiniao.modelData.text; Layout.fillWidth: true; wrapMode: Text.WordWrap; maximumLineCount: 3
                                             color: Tema.text2; font.pixelSize: Tema.px(14); lineHeight: 1.25 }
                                }
                            }
                        }
                    }
                }

                // ================= Coluna lateral =================
                ColumnLayout {
                    id: lateral
                    Layout.alignment: Qt.AlignTop
                    Layout.fillWidth: !pagina.larga
                    Layout.preferredWidth: pagina.larga ? 372 : -1
                    Layout.maximumWidth: pagina.larga ? 372 : 100000
                    Layout.minimumWidth: pagina.larga ? 372 : 0
                    spacing: 26

                    // ---- Últimos zerados ----
                    ColumnLayout {
                        visible: pagina.mostra("recent") && pagina.h.recent.length > 0
                        Layout.fillWidth: true
                        spacing: 14
                        Secao {
                            Layout.fillWidth: true
                            titulo: "Últimos zerados"
                            acao: "Ver todos"
                            onAcionado: Nav.openLibrary({ status: "played", sort: "finished" })
                        }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 12
                            Repeater {
                                model: pagina.h.recent.slice(0, pagina.larga ? 3 : Math.max(1, Math.floor((lateral.width + 12) / 108)))
                                CapaJogo { required property var modelData; jogo: modelData; largura: pagina.larga ? 116 : 96; legenda: modelData.finished; mostrarNota: true }
                            }
                        }
                    }

                    Rectangle { visible: pagina.mostra("recent") && pagina.h.recent.length > 0 && pagina.mostra("scores"); Layout.fillWidth: true; height: 1; color: Tema.line }

                    // ---- Suas notas ----
                    ColumnLayout {
                        visible: pagina.mostra("scores")
                        Layout.fillWidth: true
                        spacing: 10
                        RowLayout {
                            Layout.fillWidth: true
                            Rotulo { text: "Suas notas"; font.pixelSize: Tema.px(17); font.weight: Tema.peso(Font.Bold); Layout.fillWidth: true }
                            Rotulo { text: pagina.plural(pagina.h.scored, "jogo com nota", "jogos com nota"); fraco: true; font.pixelSize: Tema.px(13) }
                        }
                        Histograma { Layout.fillWidth: true; barras: pagina.h.scores }
                    }

                    Rectangle { visible: pagina.mostra("genres") && pagina.h.radar.length >= 3; Layout.fillWidth: true; height: 1; color: Tema.line }

                    // ---- Gêneros ----
                    ColumnLayout {
                        visible: pagina.mostra("genres") && pagina.h.radar.length >= 3
                        Layout.fillWidth: true
                        spacing: 4
                        Rotulo { text: "O que você mais zera"; font.pixelSize: Tema.px(17); font.weight: Tema.peso(Font.Bold) }
                        Radar { Layout.fillWidth: true; Layout.preferredHeight: 236; eixos: pagina.h.radar }
                    }

                    Rectangle { visible: pagina.mostra("activity"); Layout.fillWidth: true; height: 1; color: Tema.line }

                    // ---- Atividade ----
                    ColumnLayout {
                        visible: pagina.mostra("activity")
                        Layout.fillWidth: true
                        spacing: 10
                        Rotulo { text: "Atividade"; font.pixelSize: Tema.px(17); font.weight: Tema.peso(Font.Bold) }
                        MapaAtividade { Layout.fillWidth: true; dados: pagina.h.heat }
                        Rotulo {
                            Layout.fillWidth: true
                            fraco: true
                            font.pixelSize: Tema.px(13)
                            wrapMode: Text.WordWrap
                            elide: Text.ElideNone
                            text: pagina.h.heat.activeDays > 0
                                  ? pagina.plural(pagina.h.heat.activeDays, "dia com registro", "dias com registro") + " nos últimos seis meses."
                                  : "Cada jogo começado, zerado ou adicionado acende um quadradinho."
                        }
                    }
                }
            }

            // ---------------- Totais ----------------
            RowLayout {
                visible: pagina.h.hasData
                Layout.fillWidth: true
                Layout.bottomMargin: 34
                Flow {
                    Layout.fillWidth: true
                    spacing: pagina.larga ? 30 : 20
                    Layout.alignment: Qt.AlignVCenter
                    Repeater {
                        model: [
                            { valor: String(pagina.h.counts.played || 0), legenda: "zerados", args: { status: "played", sort: "finished" } },
                            { valor: String(pagina.h.counts.playing || 0), legenda: "jogando", args: { status: "playing" } },
                            { valor: String(pagina.h.backlog.count), legenda: "na fila", args: { status: "backlog" } },
                            { valor: pagina.h.time || "0h", legenda: "jogadas", args: null },
                            { valor: String(pagina.h.hundredCount), legenda: "com 100%", args: { hundred: "sim" }, ouro: true }
                        ]
                        Item {
                            id: numero
                            required property var modelData
                            width: textosNumero.implicitWidth
                            height: textosNumero.implicitHeight
                            Column {
                                id: textosNumero
                                spacing: -2
                                Text {
                                    text: numero.modelData.valor
                                    color: numero.modelData.ouro ? Tema.goldText : Tema.dado
                                    font.family: Tema.fonteTitulo
                                    font.variableAxes: Tema.eixosTitulo
                                    font.pixelSize: Tema.px(28)
                                    font.weight: Tema.peso(Font.ExtraBold)
                                }
                                Text { text: numero.modelData.legenda; color: Tema.muted; font.family: Tema.fonte; font.pixelSize: Tema.px(13) }
                            }
                            Clique {
                                nome: numero.modelData.valor + " " + numero.modelData.legenda + ", ver na Biblioteca"
                                enabled: numero.modelData.args !== null
                                onClicked: Nav.openLibrary(numero.modelData.args)
                            }
                        }
                    }
                }
            }
        }
    }

    AcoesRapidas { id: rapido }
    Meta { id: meta }
    EscolherJogo {
        id: escolherFila
        titulo: "Qual jogo vem a seguir?"
        subtitulo: "Jogos da fila e da lista de desejos que ainda não estão nos próximos."
        escopo: "queue"
        vazio: "Nenhum jogo da fila com esse nome."
        onEscolhido: function(id, nome) { pagina.feito(app.queueAdd(id)) }
    }
}
