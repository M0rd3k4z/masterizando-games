import QtQuick
import QtQuick.Layouts

// Quanto tempo cada jogo tomou, com a capa: [{jogo, nome, tempo, total, pct, destaque}]. Tocar abre o jogo.
ColumnLayout {
    id: t
    property var linhas: []
    property bool estreito: false
    spacing: 14
    Repeater {
        model: t.linhas
        Item {
            id: gasto
            required property var modelData
            readonly property bool temJogo: !!modelData.jogo
            Layout.fillWidth: true
            implicitHeight: 52
            RowLayout {
                anchors.fill: parent
                spacing: 16
                Item {
                    Layout.preferredWidth: 36; Layout.preferredHeight: 50
                    Capa { anchors.fill: parent; visible: gasto.temJogo; raio: 3; nome: ""; url: gasto.temJogo ? gasto.modelData.jogo.cover : ""; corBase: Tema.surface3 }
                }
                ColumnLayout {
                    Layout.preferredWidth: t.estreito ? 150 : 250
                    Layout.maximumWidth: t.estreito ? 150 : 250
                    spacing: 2
                    Rotulo { Layout.fillWidth: true; wrapMode: Text.WordWrap; maximumLineCount: total.visible ? 1 : 2; text: gasto.modelData.nome; font.pixelSize: 16
                             color: gasto.modelData.destaque || areaGasto.containsMouse ? Tema.text : Tema.muted }
                    Rotulo { id: total; visible: text !== ""; Layout.fillWidth: true; text: gasto.modelData.total || ""; fraco: true; font.pixelSize: 13 }
                }
                BarraFina { Layout.fillWidth: true; pct: gasto.modelData.pct; valor: gasto.modelData.tempo; destaque: gasto.modelData.destaque; folga: 104 }
            }
            Clique { id: areaGasto; enabled: gasto.temJogo; raio: 4; folga: 0; nome: "Abrir " + gasto.modelData.nome; onClicked: Nav.openGame(gasto.modelData.jogo.id) }
        }
    }
}
