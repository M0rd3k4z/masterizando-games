import QtQuick
import QtQuick.Layouts

// O jogo do momento, no topo do Início: capa, tempo e os botões do cronômetro, com a onda do ano ao lado. Os outros que
// estão em andamento vêm logo embaixo (TambemJogando).
Item {
    id: d
    property var jogo: null
    property var acoes: null                    // janela de ações rápidas
    property real sobra: 0                      // a onda vai até a borda da janela
    property var ritmo: ({})                    // app.rhythm(): horas por semana
    readonly property bool temJogo: !!jogo && !!jogo.id
    readonly property bool meu: temJogo && app.stopwatch.active && app.stopwatch.gameId === jogo.id
    readonly property bool contando: meu && app.stopwatch.running
    implicitHeight: Math.max(356, textos.y + textos.implicitHeight + 24)

    // ---------------- A onda, à direita do jogo (em janela estreita, quem a mostra é o Início, embaixo) ----------------
    Onda {
        id: onda
        visible: d.width >= 1000 && temDados
        ritmo: d.ritmo
        anchors.right: parent.right
        anchors.rightMargin: -Math.max(0, Math.min(d.sobra - 40, 240))
        y: 20
        width: d.width - 204 - d.width * .40 - 56 - anchors.rightMargin
    }

    Capa {
        id: capa
        visible: d.temJogo
        y: 38
        width: 172; height: 258; raio: 10
        url: d.temJogo ? d.jogo.cover : ""
        nome: d.temJogo ? d.jogo.name : ""
        Clique { nome: d.temJogo ? "Abrir " + d.jogo.name : ""; onClicked: Nav.openGame(d.jogo.id) }
    }
    ColumnLayout {
        id: textos
        x: d.temJogo ? 204 : 0
        y: d.temJogo ? 34 : 96
        width: Math.min(d.width - x, d.width < 1000 ? 560 : d.width * .40)
        spacing: 6
        Rotulo { visible: d.temJogo; text: d.temJogo ? (d.contando ? "Jogando agora" : "Em andamento") + (d.jogo.console ? ", " + d.jogo.console : "") : ""; fraco: true; font.pixelSize: 15 }
        Rotulo {
            id: nome
            objectName: "nomeDoDestaque"
            Layout.fillWidth: true
            text: d.temJogo ? d.jogo.name : "Nada em andamento"
            font.pixelSize: text.length > 24 ? 28 : 42
            font.weight: Tema.fino
            wrapMode: Text.WordWrap
            maximumLineCount: 2
            Clique { nome: d.temJogo ? "Abrir " + d.jogo.name : ""; enabled: d.temJogo; onClicked: Nav.openGame(d.jogo.id) }
        }
        Rotulo { visible: !d.temJogo; Layout.fillWidth: true; Layout.maximumWidth: 420; wrapMode: Text.WordWrap; elide: Text.ElideNone; color: Tema.text2; text: "Comece um jogo dos próximos ou deixe o sorteio escolher." }
        Rotulo {
            visible: d.temJogo
            text: d.meu ? app.stopwatchText : (d.temJogo && d.jogo.playtime ? d.jogo.playtime : "0h")
            color: d.contando ? Tema.agora : Tema.text
            font.family: Tema.fonte
            font.weight: Tema.fino
            font.features: ({ "tnum": 1 })
            font.pixelSize: 60
        }
        Rectangle {
            visible: d.temJogo && d.jogo.progress >= 0
            Layout.preferredWidth: 300
            Layout.preferredHeight: 2
            Layout.bottomMargin: 4
            color: Tema.surface3
            Rectangle { width: parent.width * Math.min(100, d.temJogo ? d.jogo.progress : 0) / 100; height: 2; color: Tema.text }
            HoverHandler { id: sobreTempo; margin: 8 }
            Loader { active: sobreTempo.hovered; sourceComponent: Component { Dica { parent: sobreTempo.parent; visible: true; text: d.jogo.progress + "% de " + d.jogo.estimate.replace("≈ ", "") + ", " + d.jogo.remaining } } }
        }
        RowLayout {
            Layout.topMargin: 2
            spacing: 8
            Cronometro { visible: d.temJogo; jogoId: d.temJogo ? d.jogo.id : 0; compacto: false; destaque: true; semAnotar: true }
            Botao { visible: d.temJogo && !d.meu; icone: "flag"; text: "Zerei!"; onClicked: Nav.askFinish(d.jogo.id) }
            Botao { visible: d.temJogo; tipo: "fantasma"; icone: "ellipsis"; dica: "Anotar tempo e outras ações"; onClicked: d.acoes.abrir(d.jogo, this) }
            Botao { visible: !d.temJogo; tipo: "primario"; text: "O que jogar agora"; icone: "dices"; onClicked: Nav.askSuggest() }
        }
    }
}
