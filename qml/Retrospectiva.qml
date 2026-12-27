import QtQuick
import QtQuick.Window
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Retrospectiva de um ano: o que você zerou, quanto jogou, os destaques, os meses e as suas opiniões.
// Tudo, menos as opiniões, vira imagem para guardar ou mostrar.
Item {
    id: pagina
    property var ritmo: ({})
    property var r: ({ hasData: false, firstYear: false, year: "", prevYear: "", finished: 0, finishedPrev: 0, finishedDelta: 0, started: 0,
                       timeYear: "", timeGames: "", replays: 0, avg: "", avgLabel: "", scored: 0, hundred: 0, months: [],
                       busiestMonth: "", busiestMonthCount: 0, busiestMonthGames: 0, weekday: "", weekdayGames: 0, favConsole: "", favGenre: "",
                       best: null, top: [], longest: null, first: null, last: null, memories: [], gamesWithReview: 0 })
    readonly property var anoVazio: ({ year: "", dropped: 0, replays: 0, goal: 0, goalMet: false, finished: 0,
                                       genres: [], consoles: [], best: [], covers: [], shortest: null })
    property var ano: anoVazio                       // gêneros, consoles, capas e meta do mesmo ano
    property string anoPedido: Nav.params.ano || ""
    readonly property bool larga: coluna.width >= 760

    function carregar() {
        var x = app.retrospective(anoPedido)
        if (x.error) { Nav.toast("error", x.error); return }
        r = x
        ritmo = app.rhythm(parseInt(r.year) || 0)
        // sem nada anotado no ano, o app responderia com outro ano
        var y = app.yearSummary(x.year)
        ano = !y.error && y.year === x.year ? y : anoVazio
    }
    function plural(n, um, varios) { return n + " " + (n === 1 ? um : varios) }
    function mudaAno(delta) { Nav.go("retro", { ano: String(parseInt(r.year) + delta) }) }
    function salvarImagem() {
        var caminho = app.askImagePath("meu-" + r.year + "-nos-jogos.png")
        if (!caminho) return
        gerarImagem(caminho, 8192)
    }
    // `limite`: o maior lado que a placa de vídeo desenha de uma vez. Numa tela ampliada, um
    // cartão comprido passaria dele. As mais simples param na metade: se não der, tenta de novo com ela.
    function gerarImagem(caminho, limite) {
        var escala = Math.min(2, limite / (Math.max(cartao.width, cartao.height) * Screen.devicePixelRatio))
        cartao.color = Tema.bg
        var ok = cartao.grabToImage(function(foto) {
            cartao.color = "transparent"
            if (String(foto.url) === "" && limite > 4096) { gerarImagem(caminho, 4096); return }
            if (foto.saveToFile(caminho)) Nav.toast("ok", "Imagem salva em " + caminho)
            else Nav.toast("error", "Não consegui salvar a imagem em " + caminho)
        }, Qt.size(Math.round(cartao.width * escala), Math.round(cartao.height * escala)))
        if (!ok) Nav.toast("error", "Não consegui gerar a imagem.")
    }

    Component.onCompleted: carregar()
    Connections { target: app; function onDataChanged() { pagina.carregar() } }
    Keys.onEscapePressed: Nav.back()

    ScrollView {
        id: rolagem
        anchors.fill: parent
        contentWidth: availableWidth
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

        Item {
            width: rolagem.availableWidth
            implicitHeight: cartao.height + (memorias.visible ? memorias.height : 0) + 20

        // O cartão que vira imagem
        Rectangle {
            id: cartao
            objectName: "cartao"
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.min(parent.width, Tema.larguraMax + Tema.margem * 2)
            height: coluna.implicitHeight + 44
            color: "transparent"
        ColumnLayout {
            id: coluna
            x: Tema.margem
            y: 22
            width: parent.width - Tema.margem * 2
            spacing: 20

            ColumnLayout {
                spacing: 0
                Layout.fillWidth: true
                Layout.rightMargin: controles.width
                Layout.bottomMargin: 0
                Rotulo { text: "Retrospectiva " + pagina.r.year; titulo: true; font.pixelSize: 38; font.weight: Tema.fino; Layout.fillWidth: true }
                Rotulo { visible: false; text: "O seu ano de jogos"; fraco: true; Layout.fillWidth: true }
            }

            // Sem dados no ano
            Painel {
                visible: pagina.r.year !== "" && !pagina.r.hasData
                Layout.fillWidth: true
                Rotulo { Layout.fillWidth: true; wrapMode: Text.WordWrap
                    text: "Ainda não há jogos registrados em " + pagina.r.year + ". Quando você começar, zerar, abandonar ou rejogar um jogo, ele aparece aqui." }
            }

            // A frase do ano, e os números que a completam
            Rotulo {
                objectName: "fraseDoAno"
                visible: pagina.r.hasData
                Layout.fillWidth: true
                Layout.topMargin: 6
                text: pagina.r.story ? pagina.r.story.titulo : ""
                font.pixelSize: pagina.larga ? 42 : 30; font.weight: Tema.fino; lineHeight: 1.08
                wrapMode: Text.WordWrap; elide: Text.ElideNone
            }
            Rotulo {
                visible: text !== "" && pagina.r.hasData
                Layout.fillWidth: true
                Layout.topMargin: -8
                text: pagina.r.story ? pagina.r.story.texto : ""
                color: Tema.text2; font.pixelSize: 18
                wrapMode: Text.WordWrap; elide: Text.ElideNone
            }
            GridLayout {
                visible: pagina.r.hasData
                Layout.fillWidth: true
                Layout.topMargin: 10
                columns: pagina.larga ? 4 : 2
                columnSpacing: 12
                rowSpacing: 18
                Repeater {
                    model: [
                        { k: "nota", big: pagina.r.avg || "–", label: "nota média", sub: pagina.r.avgLabel || "Ainda sem notas" },
                        { k: "comecados", big: String(pagina.r.started), label: pagina.r.started === 1 ? "jogo começado" : "jogos começados", sub: "" },
                        { k: "abandonados", big: String(pagina.r.dropped || 0), label: pagina.r.dropped === 1 ? "jogo abandonado" : "jogos abandonados", sub: "" },
                        { k: "cem", big: String(pagina.r.hundred), label: pagina.r.hundred === 1 ? "jogo com 100%" : "jogos com 100%",
                          sub: pagina.r.replays > 0 ? "e " + pagina.plural(pagina.r.replays, "rejogada", "rejogadas") : "" }
                    ]
                    delegate: ColumnLayout {
                        objectName: "numero"
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1      // todos com a mesma largura, seja qual for o texto
                        Layout.alignment: Qt.AlignTop
                        spacing: 2
                        Rotulo { text: modelData.big; font.pixelSize: 30 }
                        Rotulo { text: modelData.label + (modelData.sub ? ", " + modelData.sub.toLowerCase() : ""); fraco: true; font.pixelSize: 15; Layout.fillWidth: true }
                    }
                }
            }

            // Zerados por mês, e a roda: um traço por dia do ano, mais comprido quanto mais se jogou
            GridLayout {
                visible: pagina.r.hasData
                Layout.fillWidth: true
                Layout.topMargin: 20
                columns: coluna.width >= 960 ? 2 : 1
                columnSpacing: 64
                rowSpacing: 40
            Painel {
                Layout.preferredWidth: 1
                Layout.alignment: Qt.AlignTop
                visible: pagina.r.hasData
                Layout.fillWidth: true
                Rotulo {
                    Layout.fillWidth: true
                    Layout.bottomMargin: 16
                    wrapMode: Text.WordWrap; elide: Text.ElideNone
                    font.pixelSize: 24; lineHeight: 1.12
                    text: pagina.r.busiestMonth
                          ? pagina.r.busiestMonthCount > 1
                          ? "Seus meses mais intensos foram " + pagina.r.busiestMonth + ", com " + pagina.plural(pagina.r.busiestMonthGames, "jogo zerado", "jogos zerados") + " em cada."
                          : "Seu mês mais intenso foi " + pagina.r.busiestMonth + ", com " + pagina.plural(pagina.r.busiestMonthGames, "jogo zerado", "jogos zerados") + "."
                          : "Nenhum jogo zerado neste ano ainda."
                }
                RowLayout {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 190
                    spacing: 6
                    Repeater {
                        model: pagina.r.months
                        delegate: ColumnLayout {
                            objectName: "mes"
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            Layout.fillHeight: true
                            spacing: 4
                            Item {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                Rotulo { visible: modelData.games > 0; anchors.bottom: coluninha.top; anchors.bottomMargin: 3; anchors.horizontalCenter: parent.horizontalCenter
                                         text: modelData.games; font.pixelSize: 15; color: modelData.top ? Tema.text : Tema.muted }
                                Rectangle {
                                    id: coluninha
                                    width: Math.min(22, parent.width * .6); anchors.horizontalCenter: parent.horizontalCenter
                                    anchors.bottom: parent.bottom
                                    height: Math.max(modelData.games > 0 ? 6 : 2, (parent.height - 24) * modelData.pct / 100)
                                    topLeftRadius: modelData.games > 0 ? 4 : 0; topRightRadius: topLeftRadius
                                    color: modelData.games === 0 ? Tema.surface3 : (modelData.top ? Tema.text : Tema.contexto)
                                    opacity: 1
                                    ToolTip.visible: barra.hovered
                                    ToolTip.text: modelData.games + " zerado(s) · " + (modelData.time || "sem horas")
                                    HoverHandler { id: barra }
                                }
                            }
                            Rotulo {
                                Layout.alignment: Qt.AlignHCenter
                                text: modelData.label
                                fraco: true
                                font.pixelSize: Tema.px(12)
                            }
                        }
                    }
                }
            }
            ColumnLayout {
                Layout.alignment: Qt.AlignTop
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                spacing: 8
                Rotulo { visible: !!pagina.ritmo.tituloAno; Layout.fillWidth: true; text: pagina.ritmo.tituloAno || ""; font.pixelSize: 24; lineHeight: 1.12; wrapMode: Text.WordWrap; elide: Text.ElideNone }
                Rotulo { Layout.fillWidth: true; fraco: true; font.pixelSize: 15; wrapMode: Text.WordWrap; elide: Text.ElideNone
                         text: "Cada traço é um dia de " + pagina.r.year + ": quanto mais comprido, mais horas." + (pagina.ritmo.hoje >= 0 ? " Hoje está em coral." : "") }
            Item {
                id: roda
                readonly property int dia: {      // o dia que o mouse está apontando
                    if (!sobreRoda.hovered || !pagina.ritmo.dias) return -1
                    var x = sobreRoda.point.position.x - width / 2, y = sobreRoda.point.position.y - height / 2
                    if (Math.sqrt(x * x + y * y) < width * .25) return -1
                    var volta = (Math.atan2(y, x) + Math.PI / 2 + Math.PI * 2) % (Math.PI * 2) / (Math.PI * 2)
                    return Math.min(pagina.ritmo.dias.length - 1, Math.floor(volta * pagina.ritmo.dias.length + .5) % pagina.ritmo.dias.length)
                }
                HoverHandler { id: sobreRoda }
                Column {
                    visible: roda.dia >= 0
                    anchors.centerIn: parent
                    spacing: 2
                    readonly property real horas: visible ? pagina.ritmo.dias[roda.dia] / 10 : 0
                    Rotulo { anchors.horizontalCenter: parent.horizontalCenter; text: roda.dia >= 0 ? pagina.ritmo.nomesDias[roda.dia] : ""; font.pixelSize: 17 }
                    Rotulo { anchors.horizontalCenter: parent.horizontalCenter; fraco: true; font.pixelSize: 14
                             text: parent.horas >= 1 ? "cerca de " + Math.round(parent.horas) + "h" : (parent.horas > 0 ? "menos de 1h" : "nada") }
                }
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: 440
                Layout.preferredHeight: 440
                Image {
                    anchors.fill: parent
                    source: pagina.ritmo.dias ? "image://linhas/roda/" + pagina.ritmo.dias.join("-") + "/" + pagina.ritmo.hoje : ""
                    sourceSize: Qt.size(width, height)
                }
                Repeater {
                    model: ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
                    Rotulo {
                        required property int index
                        required property string modelData
                        readonly property real angulo: Math.PI * 2 * (index + .5) / 12 - Math.PI / 2
                        x: roda.width / 2 + Math.cos(angulo) * roda.width * .225 - width / 2
                        y: roda.height / 2 + Math.sin(angulo) * roda.height * .225 - height / 2
                        text: modelData; fraco: true; font.pixelSize: 12
                    }
                }
            }
            }
            }

            // Destaques
            GridLayout {
                visible: pagina.r.hasData
                Layout.fillWidth: true
                columns: pagina.larga ? 2 : 1
                columnSpacing: 16
                rowSpacing: 16

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    Layout.alignment: Qt.AlignTop
                    spacing: 16
                    Painel {
                        visible: pagina.r.best !== null
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignTop
                        titulo: "Melhor do ano"
                        icone: "star"
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 14
                            Capa {
                                Layout.preferredWidth: 96
                                Layout.preferredHeight: 138
                                Layout.alignment: Qt.AlignTop
                                url: pagina.r.best ? (pagina.r.best.cover || "") : ""
                                nome: pagina.r.best ? pagina.r.best.name : ""
                            }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 4
                                Rotulo { text: pagina.r.best ? pagina.r.best.name : ""; titulo: true; font.pixelSize: Tema.px(18); font.weight: Tema.peso(Font.DemiBold); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                                Nota { jogo: pagina.r.best || ({}); pequena: false }
                                Rotulo { text: pagina.r.best ? ("zerado em " + pagina.r.best.date + (pagina.r.best.time ? " · " + pagina.r.best.time : "")) : ""; fraco: true; font.pixelSize: Tema.px(13); wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            }
                        }
                    }
                    Painel {
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignTop
                        titulo: "Momentos"
                        icone: "flag"
                        Rotulo { visible: pagina.r.first !== null; Layout.fillWidth: true; wrapMode: Text.WordWrap
                            text: pagina.r.first ? "Primeiro zerado: " + pagina.r.first.name + " (" + pagina.r.first.date + ")" : "" }
                        Rotulo { visible: pagina.r.last !== null; Layout.fillWidth: true; wrapMode: Text.WordWrap
                            text: pagina.r.last ? "Último zerado: " + pagina.r.last.name + " (" + pagina.r.last.date + ")" : "" }
                        Rotulo { visible: pagina.r.longest !== null; Layout.fillWidth: true; wrapMode: Text.WordWrap
                            text: pagina.r.longest ? "O mais longo: " + pagina.r.longest.name + " (" + pagina.r.longest.time + ")" : "" }
                        Rotulo { visible: !!pagina.ano.shortest; Layout.fillWidth: true; wrapMode: Text.WordWrap
                            text: pagina.ano.shortest ? "O mais curto: " + pagina.ano.shortest.name + " (" + pagina.ano.shortest.extra + ")" : "" }
                        Rotulo { visible: pagina.r.weekday !== ""; Layout.fillWidth: true; wrapMode: Text.WordWrap
                            text: "Você zerou mais jogos " + pagina.r.weekday + " (" + pagina.plural(pagina.r.weekdayGames, "jogo", "jogos") + ")." }
                        Rotulo { visible: pagina.r.favConsole !== ""; Layout.fillWidth: true; wrapMode: Text.WordWrap
                            text: "Console dos zerados: " + pagina.r.favConsole + "." }
                        Rotulo { visible: pagina.r.favGenre !== ""; Layout.fillWidth: true; wrapMode: Text.WordWrap
                            text: "Gênero que mais zerou: " + pagina.r.favGenre + "." }
                    }
                }
                Painel {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    Layout.alignment: Qt.AlignTop
                    titulo: "Top 5 do ano"
                    icone: "trophy"
                    Repeater {
                        model: pagina.r.top
                        delegate: RowLayout {
                            Layout.fillWidth: true
                            spacing: 10
                            Rotulo { text: (index + 1) + "."; font.weight: Tema.peso(Font.Bold); color: Tema.accent; Layout.preferredWidth: 22 }
                            Capa { Layout.preferredWidth: 30; Layout.preferredHeight: 45; raio: 5; url: modelData.cover || ""; nome: ""
                                   corBase: modelData.consoleColor || Tema.surface3 }
                            Rotulo { text: modelData.name; Layout.fillWidth: true; elide: Text.ElideRight
                                     Clique { nome: "Abrir " + modelData.name; raio: 4; onClicked: Nav.openGame(modelData.id) } }
                            Nota { jogo: modelData; larguraNome: 100 }
                        }
                    }
                    Rotulo { visible: pagina.r.top.length === 0; text: "Nenhuma nota dada neste ano ainda."; fraco: true }
                }
            }

            // Gêneros e consoles
            GridLayout {
                visible: pagina.r.hasData && (pagina.ano.genres.length > 0 || pagina.ano.consoles.length > 0)
                Layout.fillWidth: true
                columns: pagina.larga ? 2 : 1
                columnSpacing: 16
                rowSpacing: 16
                Painel {
                    visible: pagina.ano.genres.length > 0
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    Layout.alignment: Qt.AlignTop
                    titulo: "Gêneros do ano"
                    icone: "tags"
                    Repeater {
                        model: pagina.ano.genres
                        Barra { required property var modelData; Layout.fillWidth: true; rotulo: modelData.label; pct: modelData.pct
                                valor: modelData.games; larguraRotulo: 150 }
                    }
                }
                Painel {
                    visible: pagina.ano.consoles.length > 0
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    Layout.alignment: Qt.AlignTop
                    titulo: "Onde você jogou"
                    icone: "gamepad-2"
                    Repeater {
                        model: pagina.ano.consoles
                        Barra { required property var modelData; Layout.fillWidth: true; rotulo: modelData.label; pct: modelData.pct
                                valor: modelData.games; larguraRotulo: 150; cor: Tema.destacar(app.consoleColor(modelData.label) || Tema.accent) }
                    }
                }
            }

            // Tudo o que foi zerado
            Painel {
                visible: pagina.ano.covers.length > 0
                Layout.fillWidth: true
                titulo: pagina.ano.finished > pagina.ano.covers.length ? "Os últimos " + pagina.ano.covers.length + " que você zerou" : "Tudo o que você zerou"
                icone: "circle-check"
                Flow {
                    Layout.fillWidth: true
                    spacing: 8
                    Repeater {
                        model: pagina.ano.covers
                        CapaJogo { required property var modelData; jogo: modelData; largura: 62; mostrarNome: false }
                    }
                }
            }

            Row {
                visible: pagina.r.hasData
                Layout.alignment: Qt.AlignRight
                spacing: 8
                Icone { nome: "gamepad-2"; cor: Tema.muted; tamanho: 16; anchors.verticalCenter: parent.verticalCenter }
                Text { text: "Masterizando Games"; color: Tema.muted; font.family: Tema.fonteTitulo; font.variableAxes: Tema.eixosTitulo; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.Bold); anchors.verticalCenter: parent.verticalCenter }
            }
        }
        }

        RowLayout {
            id: controles
            anchors.right: cartao.right
            anchors.rightMargin: Tema.margem
            y: 26
            spacing: 8
            Botao { compacto: true; tipo: "fantasma"; text: "← " + (parseInt(pagina.r.year) - 1); visible: pagina.r.year !== ""
                    dica: "Ver o ano anterior"; onClicked: pagina.mudaAno(-1) }
            Botao { compacto: true; tipo: "fantasma"; text: (parseInt(pagina.r.year) + 1) + " →"
                    visible: pagina.r.year !== "" && parseInt(pagina.r.year) < new Date().getFullYear()
                    dica: "Ver o ano seguinte"; onClicked: pagina.mudaAno(1) }
            Botao { visible: pagina.r.hasData; text: "Salvar como imagem"; icone: "file-image"
                    dica: "As suas opiniões não entram na imagem"; onClicked: pagina.salvarImagem() }
        }

        // Memórias: as suas opiniões
        Painel {
            id: memorias
            anchors.top: cartao.bottom
            anchors.left: cartao.left
            anchors.right: cartao.right
            anchors.leftMargin: Tema.margem
            anchors.rightMargin: Tema.margem
            visible: pagina.r.memories.length > 0
            titulo: "Memórias"
            icone: "pen-line"
            Rotulo { Layout.fillWidth: true; fraco: true; font.pixelSize: Tema.px(13)
                text: "Trechos das suas opiniões sobre os jogos que você zerou neste ano." }
            Repeater {
                model: pagina.r.memories
                delegate: ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4
                    Rotulo { text: "“" + modelData.text + (modelData.text.length >= 320 ? "…" : "") + "”"
                             wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: Tema.px(16); font.italic: true; lineHeight: 1.3 }
                    Rotulo { text: "— " + modelData.name + (modelData.score ? " · " + modelData.score : "")
                             fraco: true; font.pixelSize: Tema.px(13); Layout.fillWidth: true; elide: Text.ElideRight }
                }
            }
        }
        }
    }
}
