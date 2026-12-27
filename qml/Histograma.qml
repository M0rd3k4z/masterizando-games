import QtQuick

// Notas de 1 a 11 em colunas: a altura é quantos jogos receberam cada nota.
Item {
    id: h
    property var barras: []          // [{value, label, color, games, pct}]
    property int folga: 4
    property var comuns: []         // as notas de que a frase fala: ficam acesas, e as outras apagam um pouco
    implicitHeight: 128
    Row {
        anchors.fill: parent
        spacing: h.folga
        Repeater {
            model: h.barras
            Item {
                id: col
                required property var modelData
                width: Math.max(4, (h.width - h.folga * (h.barras.length - 1)) / Math.max(1, h.barras.length))
                height: h.height
                readonly property real alturaMax: h.height - 40
                HoverHandler { id: sobre }
                Text {
                    anchors.bottom: barra.top
                    anchors.bottomMargin: 3
                    anchors.horizontalCenter: parent.horizontalCenter
                    visible: col.modelData.games > 0
                    text: col.modelData.games
                    color: Tema.text2
                    font.family: Tema.fonte
                    font.pixelSize: 15
                    font.weight: Tema.peso(Font.Bold)
                }
                Rectangle {
                    id: barra
                    anchors.bottom: rotulo.top
                    anchors.bottomMargin: 5
                    width: Math.min(22, col.width * .62); anchors.horizontalCenter: parent.horizontalCenter
                    height: col.modelData.games > 0 ? Math.max(4, col.alturaMax * col.modelData.pct / 100) : 3
                    topLeftRadius: 4; topRightRadius: 4
                    color: col.modelData.games === 0 ? Tema.surface3 : (h.comuns.length === 0 || h.comuns.indexOf(col.modelData.value) >= 0 || sobre.hovered ? Tema.text : Tema.contexto)
                    opacity: sobre.hovered ? 1 : .92
                }
                Text {
                    id: rotulo
                    anchors.bottom: parent.bottom
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: col.modelData.value
                    color: col.modelData.games > 0 ? Tema.text2 : Tema.faint
                    font.family: Tema.fonte
                    font.pixelSize: 15
                    font.weight: col.modelData.value === 11 ? Tema.peso(Font.Bold) : Tema.peso(Font.Normal)
                }
                Loader {
                    active: sobre.hovered
                    sourceComponent: Component {
                        Dica {
                            parent: col; visible: true; delay: 120
                            text: col.modelData.value + " · " + col.modelData.label + ": " + col.modelData.games
                                  + (col.modelData.games === 1 ? " jogo" : " jogos")
                        }
                    }
                }
            }
        }
    }
}
