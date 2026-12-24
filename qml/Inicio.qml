import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Início: o retrato do seu backlog. O que você está jogando, o que vem depois e como o ano está indo.
Item {
    id: pagina
    property var h: ({ hasData: true, total: 0,
        profile: { name: "", note: "", avatar: "", banner: "", bannerBlur: true, bannerMode: "auto", bannerGame: 0, hasBannerImage: false },
        counts: {}, time: "", hundredCount: 0,
        year: { year: "", finished: 0, goal: 0, goalPct: 0, goalLeft: 0, hundred: 0, dropped: 0, started: 0, replays: 0, time: "" },
        playing: [], queue: [], queueMax: 5, queueTime: "", queueCandidates: 0, stalled: [], favorites: [], recent: [],
        hundred: [], reviews: [], scores: [], scored: 0, radar: [], medals: [], medalsEarned: 0,
        heat: { weeks: [], labels: [], activeDays: 0 }, backlog: { count: 0, wishlist: 0, time: "" } })
    readonly property bool larga: coluna.width >= 1040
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

            // ---------------- Faixa do perfil ----------------
            Item {
                id: faixa
                Layout.fillWidth: true
                Layout.topMargin: 22
                implicitHeight: 190
                readonly property bool comImagem: pagina.h.profile.banner !== ""
                readonly property color tinta: comImagem ? "#ffffff" : Tema.text
                readonly property color tintaFraca: comImagem ? Qt.rgba(1, 1, 1, .76) : Tema.muted
                Rectangle { anchors.fill: parent; radius: Tema.raioG; color: Tema.surface; border.width: 1; border.color: Tema.line; visible: !faixa.comImagem }
                Capa {
                    visible: faixa.comImagem
                    anchors.fill: parent
                    raio: Tema.raioG
                    desfoque: pagina.h.profile.bannerBlur ? 44 : 0
                    url: pagina.h.profile.banner
                    nome: ""
                }
                Rectangle {
                    visible: faixa.comImagem
                    anchors.fill: parent
                    radius: Tema.raioG
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: Qt.rgba(.03, .04, .08, .9) }
                        GradientStop { position: .55; color: Qt.rgba(.03, .04, .08, .66) }
                        GradientStop { position: 1; color: Qt.rgba(.03, .04, .08, .5) }
                    }
                }
                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 28
                    anchors.rightMargin: 30
                    spacing: 20
                    Avatar {
                        url: pagina.h.profile.avatar
                        nome: pagina.h.profile.name
                        tamanho: 76
                        sobreImagem: faixa.comImagem
                        Clique { nome: "Editar perfil"; raio: width / 2; activeFocusOnTab: false; onClicked: perfil.abrir() }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 4
                        Rotulo {
                            Layout.fillWidth: true
                            text: pagina.h.profile.name !== "" ? pagina.h.profile.name : "Seu backlog"
                            titulo: true
                            font.pixelSize: 30
                            font.weight: Font.ExtraBold
                            color: faixa.tinta
                        }
                        Rotulo {
                            Layout.fillWidth: true
                            text: pagina.h.profile.note !== "" ? pagina.h.profile.note
                                  : "Coloque seu nome, uma foto e um recado em Editar perfil."
                            wrapMode: Text.WordWrap
                            maximumLineCount: 2
                            color: faixa.tintaFraca
                        }
                    }
                    Row {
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
                                        color: numero.modelData.ouro ? Tema.gold : faixa.tinta
                                        font.family: Tema.fonteTitulo
                                        font.pixelSize: 28
                                        font.weight: Font.ExtraBold
                                    }
                                    Text { text: numero.modelData.legenda; color: faixa.tintaFraca; font.family: Tema.fonte; font.pixelSize: 13 }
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
                Rectangle {
                    anchors.top: parent.top
                    anchors.right: parent.right
                    anchors.margins: 10
                    width: linhaEditar.implicitWidth + 20
                    height: 28
                    radius: 14
                    color: areaEditar.containsMouse ? (faixa.comImagem ? Qt.rgba(1, 1, 1, .24) : Tema.surface3)
                                                    : (faixa.comImagem ? Qt.rgba(0, 0, 0, .32) : Tema.surface2)
                    Row {
                        id: linhaEditar
                        anchors.centerIn: parent
                        spacing: 6
                        Icone { nome: "pencil"; cor: faixa.comImagem ? "#ffffff" : Tema.text2; tamanho: 13; anchors.verticalCenter: parent.verticalCenter }
                        Text { text: "Editar perfil"; color: faixa.comImagem ? "#ffffff" : Tema.text2; font.family: Tema.fonte; font.pixelSize: 12
                               font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
                    }
                    Clique { id: areaEditar; nome: "Editar perfil"; raio: 13; onClicked: perfil.abrir() }
                }
            }

            // ---------------- Biblioteca vazia ----------------
            ColumnLayout {
                visible: !pagina.h.hasData
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignHCenter      // no meio da página, não encostado à esquerda
                Layout.topMargin: 30
                Layout.bottomMargin: 60
                spacing: 14
                Rectangle {
                    Layout.alignment: Qt.AlignHCenter
                    width: 76; height: 76; radius: 38
                    color: Tema.accentSoft
                    Icone { anchors.centerIn: parent; nome: "gamepad-2"; cor: Tema.accent; tamanho: 34 }
                }
                Rotulo { Layout.alignment: Qt.AlignHCenter; text: "Comece o seu backlog"; titulo: true; font.pixelSize: 26; font.weight: Font.ExtraBold }
                Rotulo {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.maximumWidth: 560
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.WordWrap
                    elide: Text.ElideNone
                    fraco: true
                    text: "Adicione os jogos que você zerou, está jogando ou ainda quer jogar. Tudo fica guardado só neste computador, sem internet."
                }
                RowLayout {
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
                Layout.bottomMargin: 40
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
                        visible: pagina.mostra("playing")
                        Layout.fillWidth: true
                        spacing: 14
                        Secao {
                            Layout.fillWidth: true
                            titulo: "Jogando agora"
                            detalhe: pagina.h.playing.length > 1 ? pagina.h.playing.length + " jogos em andamento" : ""
                        }
                        Flow {
                            id: jogando
                            visible: pagina.h.playing.length > 0
                            Layout.fillWidth: true
                            spacing: 14
                            readonly property int porLinha: width >= 700 ? 2 : 1
                            Repeater {
                                model: pagina.h.playing
                                Rectangle {
                                    id: cj
                                    required property var modelData
                                    width: Math.floor((jogando.width - (jogando.porLinha - 1) * 14) / jogando.porLinha)
                                    height: 152
                                    radius: Tema.raioG
                                    color: sobreJogando.hovered ? Tema.surface2 : Tema.surface
                                    border.width: 1
                                    border.color: Tema.line
                                    HoverHandler { id: sobreJogando }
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
                                        Rotulo { text: cj.modelData.name; font.pixelSize: 16; font.weight: Font.Bold; Layout.fillWidth: true }
                                        RowLayout {
                                            spacing: 8
                                            Etiqueta2 { pequena: true; texto: cj.modelData.console; fundo: cj.modelData.consoleColor || Tema.surface3
                                                        tinta: app.inkOn(cj.modelData.consoleColor) }
                                            Rotulo { text: cj.modelData.sinceAgo; fraco: true; font.pixelSize: 13; Layout.fillWidth: true }
                                        }
                                        Rotulo {
                                            visible: botoesTempo.meu
                                            text: app.stopwatchText
                                            color: botoesTempo.contando ? Tema.accent : Tema.text2
                                            font.pixelSize: 22
                                            font.weight: Font.ExtraBold
                                            font.features: ({ "tnum": 1 })
                                        }
                                        Rectangle {
                                            visible: cj.modelData.progress >= 0 && !botoesTempo.meu
                                            Layout.fillWidth: true
                                            Layout.topMargin: 4
                                            height: 6
                                            radius: 3
                                            color: Tema.surface3
                                            Rectangle { width: parent.width * Math.min(100, cj.modelData.progress) / 100; height: parent.height; radius: 3; color: Tema.accent }
                                        }
                                        Rotulo {
                                            visible: !botoesTempo.meu
                                            Layout.fillWidth: true
                                            fraco: true
                                            font.pixelSize: 13
                                            text: cj.modelData.progress >= 0
                                                  ? cj.modelData.playtime + " de " + cj.modelData.estimate.replace("≈ ", "") + ", " + cj.modelData.remaining
                                                  : (cj.modelData.playtime ? cj.modelData.playtime + " de jogo" : (cj.modelData.remaining || "Sem tempo anotado"))
                                        }
                                        RowLayout {
                                            Layout.topMargin: 4
                                            spacing: 8
                                            Cronometro { id: botoesTempo; jogoId: cj.modelData.id }
                                            Botao { visible: !botoesTempo.meu; compacto: true; icone: "flag"; text: "Zerei"; onClicked: Nav.askFinish(cj.modelData.id) }
                                            Botao { compacto: true; icone: "ellipsis"; dica: "Ações rápidas"; onClicked: rapido.abrir(cj.modelData, this) }
                                        }
                                    }
                                }
                            }
                        }
                        Rectangle {
                            visible: pagina.h.playing.length === 0
                            Layout.fillWidth: true
                            implicitHeight: 84
                            radius: Tema.raioG
                            color: "transparent"
                            Tracejado { anchors.fill: parent; raio: Tema.raioG }
                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 22
                                anchors.rightMargin: 18
                                spacing: 14
                                Icone { nome: "circle-play"; cor: Tema.muted; tamanho: 24 }
                                Rotulo { Layout.fillWidth: true; wrapMode: Text.WordWrap; elide: Text.ElideNone; color: Tema.text2
                                         text: "Nada em andamento. Comece um jogo dos próximos ou deixe o sorteio escolher." }
                                Botao { text: "O que jogar agora"; icone: "dices"; onClicked: Nav.askSuggest() }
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
                        Row {
                            id: fila
                            Layout.fillWidth: true
                            spacing: 12
                            readonly property int larguraVaga: Math.floor((principal.width - (pagina.h.queueMax - 1) * spacing) / Math.max(1, pagina.h.queueMax))
                            readonly property int larguraCapa: Math.max(84, Math.min(126, larguraVaga - 38))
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
                                    HoverHandler { id: sobreVaga }
                                    // o lugar na fila, grande, atrás da capa
                                    Text {
                                        x: -3
                                        anchors.bottom: moldura.bottom
                                        anchors.bottomMargin: -Math.round(font.pixelSize * .17)
                                        text: vaga.index + 1
                                        font.family: Tema.fonteTitulo
                                        font.pixelSize: Math.round(fila.alturaCapa * .66)
                                        font.weight: Font.ExtraBold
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
                                        Rectangle {
                                            visible: vaga.jogo !== null && sobreVaga.hovered
                                            anchors.fill: parent
                                            radius: 10
                                            color: "transparent"
                                            border.width: 2
                                            border.color: Tema.accent
                                        }
                                        // vaga livre
                                        Rectangle { visible: vaga.jogo === null; anchors.fill: parent; radius: 10; color: sobreVaga.hovered ? Tema.surface : Tema.bg }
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
                                                font.family: Tema.fonte; font.pixelSize: 12; font.weight: Font.DemiBold
                                                anchors.horizontalCenter: parent.horizontalCenter
                                            }
                                        }
                                        // ações da vaga ocupada
                                        Rectangle {
                                            visible: vaga.jogo !== null && sobreVaga.hovered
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
                                        font.pixelSize: 13
                                        font.weight: Font.DemiBold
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
                                            color: Tema.muted; font.family: Tema.fonte; font.pixelSize: 12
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
                            font.pixelSize: 14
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
                            Rectangle {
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
                                        Rotulo { text: parado.modelData.name; font.weight: Font.DemiBold; Layout.fillWidth: true
                                                 Clique { nome: "Abrir " + parado.modelData.name; raio: 4; onClicked: Nav.openGame(parado.modelData.id) } }
                                        Rotulo { text: parado.modelData.idle; fraco: true; font.pixelSize: 13; Layout.fillWidth: true }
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
                                    Rectangle {
                                        visible: favorito.modelData.position === 1
                                        x: -9; y: -11
                                        width: 30; height: 30; radius: 15
                                        color: Tema.gold
                                        border.width: 2
                                        border.color: Tema.bg
                                        Icone { anchors.centerIn: parent; nome: "crown"; cor: Tema.goldInk; tamanho: 16 }
                                    }
                                    Rectangle {
                                        visible: favorito.modelData.position > 1
                                        x: 6; y: 6
                                        width: 22; height: 22; radius: 11
                                        color: Tema.alfa(Tema.bgDeep, .85)
                                        Text { anchors.centerIn: parent; text: favorito.modelData.position; color: "#ffffff"; font.family: Tema.fonte
                                               font.pixelSize: 11; font.weight: Font.Bold }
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
                            Rectangle {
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
                                        Rotulo { text: opiniao.modelData.name; font.weight: Font.Bold; Layout.fillWidth: true }
                                        Nota { jogo: opiniao.modelData }
                                    }
                                    Rotulo { text: opiniao.modelData.text; Layout.fillWidth: true; wrapMode: Text.WordWrap; maximumLineCount: 3
                                             color: Tema.text2; font.pixelSize: 14; lineHeight: 1.25 }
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

                    // ---- O ano e a meta ----
                    ColumnLayout {
                        visible: pagina.mostra("year")
                        Layout.fillWidth: true
                        spacing: 10
                        RowLayout {
                            Layout.fillWidth: true
                            Rotulo { text: "Em " + pagina.h.year.year; titulo: true; font.pixelSize: 21; font.weight: Font.Bold; Layout.fillWidth: true }
                            Botao { compacto: true; tipo: "fantasma"; icone: "target"; text: pagina.h.year.goal > 0 ? "Mudar a meta" : "Definir meta"
                                    onClicked: meta.abrir(pagina.h.year.goal) }
                        }
                        RowLayout {
                            spacing: 12
                            Text {
                                text: pagina.h.year.finished
                                color: Tema.accent
                                font.family: Tema.fonteTitulo
                                font.pixelSize: 54
                                font.weight: Font.ExtraBold
                                lineHeight: .9
                            }
                            ColumnLayout {
                                spacing: 0
                                Rotulo { text: pagina.h.year.finished === 1 ? "jogo zerado" : "jogos zerados"; font.weight: Font.Bold; font.pixelSize: 16 }
                                Rotulo {
                                    fraco: true
                                    font.pixelSize: 13
                                    text: pagina.h.year.goal > 0
                                          ? (pagina.h.year.goalLeft > 0 ? "de " + pagina.h.year.goal + " da meta, " + (pagina.h.year.goalLeft === 1 ? "falta 1" : "faltam " + pagina.h.year.goalLeft)
                                                                         : "meta de " + pagina.h.year.goal + " batida")
                                          : "sem meta definida"
                                }
                            }
                        }
                        Rectangle {
                            visible: pagina.h.year.goal > 0
                            Layout.fillWidth: true
                            height: 8
                            radius: 4
                            color: Tema.surface2
                            Rectangle { width: parent.width * pagina.h.year.goalPct / 100; height: parent.height; radius: 4
                                        color: pagina.h.year.goalLeft > 0 ? Tema.accent : Tema.ok }
                        }
                        Rotulo {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            elide: Text.ElideNone
                            color: Tema.text2
                            font.pixelSize: 14
                            text: {
                                var y = pagina.h.year, partes = []
                                if (y.time && y.time !== "0h") partes.push(y.time + " de jogo")
                                if (y.hundred) partes.push(y.hundred + " com 100%")
                                if (y.replays) partes.push(pagina.plural(y.replays, "rejogada", "rejogadas"))
                                if (y.dropped) partes.push(pagina.plural(y.dropped, "abandonado", "abandonados"))
                                return partes.length ? partes.join(", ") + "." : "O ano está só começando."
                            }
                        }
                        Botao { compacto: true; text: "Ver a retrospectiva"; icone: "calendar-days"; onClicked: Nav.go("retro", {}) }
                    }

                    Rectangle { visible: pagina.mostra("year") && (pagina.mostra("recent") && pagina.h.recent.length > 0); Layout.fillWidth: true; height: 1; color: Tema.line }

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

                    Rectangle { visible: (pagina.mostra("year") || (pagina.mostra("recent") && pagina.h.recent.length > 0)) && pagina.mostra("scores"); Layout.fillWidth: true; height: 1; color: Tema.line }

                    // ---- Suas notas ----
                    ColumnLayout {
                        visible: pagina.mostra("scores")
                        Layout.fillWidth: true
                        spacing: 10
                        RowLayout {
                            Layout.fillWidth: true
                            Rotulo { text: "Suas notas"; font.pixelSize: 17; font.weight: Font.Bold; Layout.fillWidth: true }
                            Rotulo { text: pagina.plural(pagina.h.scored, "jogo com nota", "jogos com nota"); fraco: true; font.pixelSize: 13 }
                        }
                        Histograma { Layout.fillWidth: true; barras: pagina.h.scores }
                    }

                    Rectangle { visible: pagina.mostra("genres") && pagina.h.radar.length >= 3; Layout.fillWidth: true; height: 1; color: Tema.line }

                    // ---- Gêneros ----
                    ColumnLayout {
                        visible: pagina.mostra("genres") && pagina.h.radar.length >= 3
                        Layout.fillWidth: true
                        spacing: 4
                        Rotulo { text: "O que você mais zera"; font.pixelSize: 17; font.weight: Font.Bold }
                        Radar { Layout.fillWidth: true; Layout.preferredHeight: 236; eixos: pagina.h.radar }
                    }

                    Rectangle { visible: pagina.mostra("medals"); Layout.fillWidth: true; height: 1; color: Tema.line }

                    // ---- Medalhas ----
                    ColumnLayout {
                        visible: pagina.mostra("medals")
                        Layout.fillWidth: true
                        spacing: 12
                        RowLayout {
                            Layout.fillWidth: true
                            Rotulo { text: "Medalhas"; font.pixelSize: 17; font.weight: Font.Bold }
                            Rotulo { text: pagina.h.medalsEarned + " de " + pagina.h.medals.length; fraco: true; font.pixelSize: 13; Layout.fillWidth: true }
                            Botao { compacto: true; tipo: "fantasma"; text: "Ver todas"; onClicked: Nav.go("stats", { aba: "medalhas" }) }
                        }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 14
                            Repeater {
                                model: pagina.h.medals
                                Medalha { required property var modelData; medalha: modelData; compacta: true }
                            }
                        }
                    }

                    Rectangle { visible: pagina.mostra("activity"); Layout.fillWidth: true; height: 1; color: Tema.line }

                    // ---- Atividade ----
                    ColumnLayout {
                        visible: pagina.mostra("activity")
                        Layout.fillWidth: true
                        spacing: 10
                        Rotulo { text: "Atividade"; font.pixelSize: 17; font.weight: Font.Bold }
                        MapaAtividade { Layout.fillWidth: true; dados: pagina.h.heat }
                        Rotulo {
                            Layout.fillWidth: true
                            fraco: true
                            font.pixelSize: 13
                            wrapMode: Text.WordWrap
                            elide: Text.ElideNone
                            text: pagina.h.heat.activeDays > 0
                                  ? pagina.plural(pagina.h.heat.activeDays, "dia com registro", "dias com registro") + " nos últimos seis meses."
                                  : "Cada jogo começado, zerado ou adicionado acende um quadradinho."
                        }
                    }
                }
            }
        }
    }

    AcoesRapidas { id: rapido }
    Perfil { id: perfil }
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
