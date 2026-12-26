import QtQuick
import QtQuick.Layouts

// O jogo do momento, no topo do Início. No retrô, uma cena em pixel art com o jogo na TV; no futurista,
// a arte da capa com falhas de sinal. Sem jogo em andamento, convida a escolher um.
Item {
    id: d
    property var jogo: null
    property var acoes: null                    // janela de ações rápidas
    property real sobra: 0                      // no retrô a cena passa das margens da página
    readonly property bool temJogo: !!jogo && !!jogo.id
    readonly property bool meu: temJogo && app.stopwatch.active && app.stopwatch.gameId === jogo.id
    readonly property bool contando: meu && app.stopwatch.running
    property int hora: new Date().getHours()
    readonly property bool noite: hora >= 19 || hora < 6
    // no celular a cena fica em cima, menor, e o texto embaixo dela
    readonly property bool empilhado: Tema.celular && Tema.retro
    readonly property int u: empilhado ? 3 : 4                     // pontos da tela para cada ponto do desenho
    readonly property int alturaCena: 104 * u
    implicitHeight: empilhado ? alturaCena + quadroTexto.height - 20 : (Tema.retro ? 416 : (Tema.celular ? coisas.implicitHeight + 48 : 392))

    // ---------------- Retrô: a cena ----------------
    Loader {
        active: Tema.retro
        x: -d.sobra
        width: d.width + 2 * d.sobra
        height: d.empilhado ? d.alturaCena : d.height
        sourceComponent: Component {
            Item {
                id: cena
                clip: true
                component Ponto: Image { smooth: false; width: implicitWidth * d.u; height: implicitHeight * d.u }
                readonly property string pasta: "../recursos/caras/retro-"
                readonly property real xTv: d.empilhado ? Math.round(width / 2) - 30 * d.u : width - d.sobra - 60 * 4 - Math.max(0, Math.min(120, (d.width - 1000) / 2))
                // a cidade se repete nas telas muito largas
                Row {
                    Repeater {
                        model: Math.ceil(cena.width / (960 * d.u))
                        Ponto { source: cena.pasta + (d.noite ? "noite" : "tarde") + ".png" }
                    }
                }
                Ponto {
                    x: d.empilhado ? 24 : Math.max(cena.xTv - 210, d.sobra + quadroTexto.width + 16); y: 14 * d.u
                    source: cena.pasta + (d.noite ? "lua" : "sol") + ".png"
                }
                Row {       // o sol se põe atrás dos prédios
                    visible: !d.noite
                    Repeater {
                        model: d.noite ? 0 : Math.ceil(cena.width / (960 * d.u))
                        Ponto { source: cena.pasta + "tarde-predios.png" }
                    }
                }
                Ponto { x: cena.xTv - Math.round(32.5 * d.u); y: 88 * d.u; source: cena.pasta + "brilho.png"; visible: d.temJogo }
                Rectangle { x: cena.xTv + 5 * d.u; y: 43 * d.u; width: 43 * d.u; height: 35 * d.u; color: "#0c0712" }
                Image {
                    visible: d.temJogo && !!d.jogo.cover
                    objectName: "capaNaTv"
                    x: cena.xTv + 5 * d.u; y: 43 * d.u; width: 43 * d.u; height: 35 * d.u
                    // nítida, e não em pixel art: uma foto em 43 x 35 pontos virava um borrão
                    source: d.temJogo && d.jogo.cover ? "image://capa/0/0/" + d.jogo.cover.split("/").pop() + "?foco=0.08" : ""
                    sourceSize: Qt.size(width, height)
                    opacity: d.meu && !d.contando ? .45 : 1
                    Repeater {      // linhas de TV antiga
                        model: parent.visible ? 35 : 0
                        Rectangle { required property int index; y: index * d.u + Math.floor(d.u / 2); width: parent.width; height: Math.floor(d.u / 2); color: "#0c0712"; opacity: .28 }
                    }
                }
                Ponto { x: cena.xTv; y: 24 * d.u; source: cena.pasta + "tv.png" }
                Ponto { x: cena.xTv + 43 * d.u; y: 28 * d.u; source: cena.pasta + (d.contando ? "gato-acordado" : "gato-dormindo") + ".png" }
                Ponto { x: cena.xTv - 22 * d.u; y: 86 * d.u; source: cena.pasta + "console.png" }
                Ponto { x: cena.xTv - 70 * d.u; y: 57 * d.u; source: cena.pasta + "jogador.png"; visible: d.width >= 960 }
            }
        }
    }

    // ---------------- Futurista: a arte ----------------
    Loader {
        active: !Tema.retro
        anchors.fill: parent
        sourceComponent: Component {
            Caixa {
                id: quadro
                radius: 18
                corte: 42
                color: Tema.surface
                border.width: 2
                border.color: "#ff2a4d"
                Item {
                    id: arte
                    visible: d.temJogo && !!d.jogo.cover
                    readonly property string arquivo: visible ? d.jogo.cover.split("/").pop() : ""
                    anchors.right: parent.right; anchors.rightMargin: 2
                    y: 2
                    width: Math.round(Math.min(520, quadro.width * .56)); height: quadro.height - 4
                    Image {
                        id: grande
                        anchors.fill: parent
                        source: arte.arquivo ? "image://capa/" + (40 / arte.width).toFixed(5) + "/0/" + arte.arquivo : ""
                        sourceSize: Qt.size(arte.width, arte.height)
                    }
                    // falhas de sinal: três faixas da mesma arte fora do lugar
                    Repeater {
                        model: [{ y: .24, h: 14, x: -16, cor: "#3df2e4" }, { y: .62, h: 20, x: -30, cor: "#ff2a4d" }, { y: .70, h: 5, x: -24, cor: "#3df2e4" }]
                        Item {
                            id: falha
                            required property var modelData
                            y: Math.round(arte.height * modelData.y); width: arte.width; height: modelData.h
                            clip: true
                            Image { x: falha.modelData.x; y: -falha.y; width: arte.width; height: arte.height; source: grande.source; sourceSize: grande.sourceSize }
                            Rectangle { anchors.fill: parent; color: falha.modelData.cor; opacity: .38 }
                        }
                    }
                    Image { anchors.fill: parent; anchors.bottomMargin: 42; fillMode: Image.Tile; source: "../recursos/caras/futurista-linhas.png"; opacity: .2; smooth: false }
                    Rectangle {
                        anchors.fill: parent
                        gradient: Gradient {
                            orientation: Gradient.Horizontal
                            GradientStop { position: 0; color: Tema.surface }
                            GradientStop { position: .16; color: Tema.alfa(Tema.surface, .86) }
                            GradientStop { position: .55; color: Tema.alfa(Tema.surface, 0) }
                        }
                    }
                }
            }
        }
    }

    // ---------------- O que se lê e se clica, igual nas duas ----------------
    Caixa {
        id: quadroTexto
        x: Tema.retro ? 3 : 0
        y: d.empilhado ? d.alturaCena - 20 : (Tema.retro ? 22 : 0)
        width: d.empilhado ? d.width - 6 : (Tema.retro ? Math.min(590, d.width * .6) : d.width)
        height: d.empilhado ? coisas.implicitHeight + 40 : (Tema.retro ? d.height - 44 : d.height)
        radius: 18
        color: Tema.retro ? Tema.alfa(Tema.bg, .95) : "transparent"
        border.width: Tema.retro ? 2 : 0
        border.color: Tema.text
        ColumnLayout {
            id: coisas
            anchors.left: parent.left
            anchors.leftMargin: Tema.celular ? 18 : 28
            anchors.verticalCenter: parent.verticalCenter
            width: Tema.celular ? parent.width - 36 : (Tema.retro ? parent.width - 52 : Math.min(parent.width - 56, 620))
            spacing: Tema.retro ? 6 : 10
            Caixa {
                visible: d.temJogo
                Layout.preferredWidth: etiqueta.implicitWidth + (Tema.retro ? 0 : 24)
                Layout.preferredHeight: etiqueta.implicitHeight + (Tema.retro ? 0 : 6)
                color: Tema.retro ? "transparent" : "#ff2a4d"
                radius: 8
                Rotulo {
                    id: etiqueta
                    anchors.centerIn: parent
                    text: d.temJogo ? "Jogando agora" + (d.jogo.console ? ", " + d.jogo.console : "") : ""
                    color: Tema.retro ? Tema.muted : Tema.bg
                    font.weight: Tema.peso(Font.Bold)
                }
            }
            Item {
                Layout.fillWidth: true
                Layout.maximumWidth: Tema.retro ? 10000 : (Tema.celular ? 10000 : Math.max(300, d.width * .56))
                implicitHeight: nome.implicitHeight
                Repeater {      // sombra colorida das letras do futurista
                    model: Tema.retro ? [] : [{ x: 2, cor: "#ff2a4d" }, { x: -2, cor: "#3df2e4" }]
                    Text { required property var modelData; x: modelData.x; width: nome.width; text: nome.text; font: nome.font; color: modelData.cor; opacity: .75
                           wrapMode: nome.wrapMode; maximumLineCount: nome.maximumLineCount; elide: nome.elide; lineHeight: nome.lineHeight; textFormat: Text.PlainText }
                }
                Rotulo {
                    id: nome
                    objectName: "nomeDoDestaque"
                    width: parent.width
                    text: d.temJogo ? d.jogo.name : "Nada em andamento"
                    titulo: Tema.retro
                    font.pixelSize: Tema.celular ? (Tema.retro ? 42 : 34) : (Tema.retro ? 60 : 52)
                    font.weight: Tema.peso(Font.Bold)
                    wrapMode: Text.WordWrap
                    maximumLineCount: 2
                    lineHeight: Tema.retro ? .8 : .88
                }
                Clique { nome: d.temJogo ? "Abrir " + d.jogo.name : ""; enabled: d.temJogo; onClicked: Nav.openGame(d.jogo.id) }
            }
            Rotulo {
                visible: !d.temJogo
                Layout.fillWidth: true
                Layout.maximumWidth: 520
                wrapMode: Text.WordWrap
                elide: Text.ElideNone
                color: Tema.text2
                text: "Comece um jogo dos próximos ou deixe o sorteio escolher."
            }
            Rotulo {
                visible: d.temJogo
                text: d.meu ? app.stopwatchText : (d.temJogo && d.jogo.playtime ? d.jogo.playtime : "0h")
                titulo: true
                color: d.meu && !d.contando ? Tema.muted : (Tema.retro ? Tema.accent : Tema.accent)
                font.pixelSize: Tema.celular ? (Tema.retro ? 72 : 54) : (Tema.retro ? 92 : 66)
                font.weight: Tema.peso(Font.ExtraBold)
                font.features: ({ "tnum": 1 })
                lineHeight: Tema.retro ? .78 : 1
            }
            Linha {
                visible: d.temJogo
                Layout.fillWidth: true
                spacing: 14
                Rectangle {
                    visible: d.temJogo && d.jogo.progress >= 0
                    Layout.preferredWidth: 200
                    Layout.fillWidth: Tema.celular
                    Layout.preferredHeight: 8
                    color: Tema.surface3
                    Rectangle { width: parent.width * Math.min(100, d.temJogo ? d.jogo.progress : 0) / 100; height: parent.height; color: Tema.dado }
                }
                Rotulo {
                    Layout.fillWidth: true
                    color: Tema.retro ? Tema.muted : Tema.dado
                    text: {
                        if (!d.temJogo) return ""
                        if (d.jogo.progress >= 0) return (d.meu ? d.jogo.playtime + " de " : "de ") + d.jogo.estimate.replace("≈ ", "") + ", " + d.jogo.remaining
                        if (d.meu && d.jogo.playtime) return "Já tinha " + d.jogo.playtime + " de jogo"
                        return d.jogo.sinceAgo || d.jogo.remaining || ""
                    }
                }
            }
            RowLayout {
                Layout.topMargin: 8
                spacing: 8
                Cronometro { visible: d.temJogo; jogoId: d.temJogo ? d.jogo.id : 0; compacto: false; destaque: true; semAnotar: Tema.apertado }
                Botao { visible: d.temJogo && !d.meu; icone: "flag"; text: "Zerei!"; onClicked: Nav.askFinish(d.jogo.id) }
                Botao { visible: d.temJogo; icone: "ellipsis"; dica: "Ações rápidas"; onClicked: d.acoes.abrir(d.jogo, this) }
                Botao { visible: !d.temJogo; tipo: "primario"; text: "O que jogar agora"; icone: "dices"; onClicked: Nav.askSuggest() }
            }
        }
    }
}
