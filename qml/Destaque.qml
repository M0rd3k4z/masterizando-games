import QtQuick
import QtQuick.Layouts

// O jogo do momento, no topo do Início: capa, tempo e os botões do cronômetro. Embaixo, os outros que estão em
// andamento: um clique na capinha troca o jogo, e o triângulo já liga o cronômetro. Ao fundo, a onda das últimas semanas.
Item {
    id: d
    property var jogo: null
    property var acoes: null                    // janela de ações rápidas
    property real sobra: 0                      // a onda vai até a borda da janela
    property var outros: []
    property var ritmo: ({})                    // app.rhythm(): horas por semana
    signal trocar(int id)
    // aqui, e não na capinha: trocar o jogo refaz a fila, e a capinha tocada deixa de existir no meio do caminho
    function ligar(id) { trocar(id); Nav.showError(app.startStopwatch(id)) }
    readonly property bool temJogo: !!jogo && !!jogo.id
    readonly property bool meu: temJogo && app.stopwatch.active && app.stopwatch.gameId === jogo.id
    readonly property bool contando: meu && app.stopwatch.running
    readonly property var semanas: ritmo.semanas || []
    implicitHeight: 344

    // ---------------- A onda: o ponto mais alto é a semana em que mais se jogou ----------------
    Item {
        id: onda
        anchors.right: parent.right
        anchors.rightMargin: -d.sobra
        y: 6
        width: Math.max(d.width * .5, (d.width + 2 * d.sobra) * .6)
        height: 300
        visible: d.width >= 1000        // em janela estreita ela passaria por trás do nome do jogo
        Image {
            anchors.fill: parent
            source: d.semanas.length ? "image://linhas/onda/" + d.semanas.join("-") : ""
            sourceSize: Qt.size(Math.round(width), height)
        }
        HoverHandler { id: sobreOnda; }
        readonly property int semana: {
            if (!sobreOnda.hovered || !d.semanas.length) return -1
            var p = Math.round(sobreOnda.point.position.x / width * (d.semanas.length + 6) - 3)
            return p >= 0 && p < d.semanas.length && sobreOnda.point.position.x > width * .16 ? p : -1
        }
        Rectangle { visible: onda.semana >= 0; x: (onda.semana + 3) / (d.semanas.length + 6) * onda.width; y: 34; width: 1; height: onda.height - 40; color: "#6e6960" }
        Rotulo {
            visible: onda.semana >= 0
            readonly property real horas: visible ? d.semanas[onda.semana] / 10 : 0
            x: Math.max(0, Math.min(onda.width - width - 20, (onda.semana + 3) / (d.semanas.length + 6) * onda.width - width / 2))
            y: 8
            text: visible ? d.ritmo.faixas[onda.semana] + ", " + (horas >= 1 ? Math.round(horas) + "h" : (horas > 0 ? "menos de 1h" : "nada")) : ""
            font.pixelSize: 14
        }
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
        // ---------------- Os outros em andamento ----------------
        Row {
            visible: d.outros.length > 0
            Layout.topMargin: 8
            spacing: 10
            Repeater {
                model: d.outros.slice(0, 7)
                Item {
                    id: outro
                    required property var modelData
                    objectName: "outroJogo"
                    width: 46; height: 69
                    opacity: sobreOutro.hovered || clique.activeFocus ? 1 : .62
                    Behavior on opacity { NumberAnimation { duration: 140 } }
                    HoverHandler { id: sobreOutro }
                    Capa { anchors.fill: parent; raio: 4; url: outro.modelData.cover; nome: ""; corBase: outro.modelData.consoleColor || Tema.surface3 }
                    Clique { id: clique; nome: "Trocar para " + outro.modelData.name; onClicked: d.trocar(outro.modelData.id) }
                    Rectangle {
                        objectName: "ligarOutro"
                        visible: sobreOutro.hovered
                        anchors.centerIn: parent
                        width: 32; height: 32; radius: 16
                        color: Tema.agora
                        Icone { anchors.centerIn: parent; nome: "play"; cor: Tema.agoraInk; tamanho: 15 }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: d.ligar(outro.modelData.id) }
                    }
                    Loader { active: sobreOutro.hovered; sourceComponent: Component { Dica { parent: outro; visible: true; text: outro.modelData.name } } }
                }
            }
            Botao { visible: d.outros.length > 7; anchors.verticalCenter: parent.verticalCenter; tipo: "fantasma"; compacto: true; text: "mais " + (d.outros.length - 7); onClicked: Nav.openLibrary({ status: "playing" }) }
        }
    }
}
