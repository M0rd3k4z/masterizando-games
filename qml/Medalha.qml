import QtQuick
import QtQuick.Layouts

// Medalha: emblema com a cor do nível (bronze, prata, ouro) e, no modo completo, o progresso.
Item {
    id: md
    property var medalha: ({})
    property bool compacta: false          // só o emblema, com o resto na dica
    readonly property int nivel: medalha.tier || 0
    readonly property color cor: Tema.corMedalha(nivel)
    implicitWidth: compacta ? 46 : 300
    implicitHeight: compacta ? 46 : Math.max(64, textos.implicitHeight)
    HoverHandler { id: sobre }
    Rectangle {
        id: emblema
        width: md.compacta ? 46 : 58
        height: width
        radius: width / 2
        anchors.verticalCenter: parent.verticalCenter
        color: md.nivel > 0 ? Tema.alfa(md.cor, Tema.claro ? .14 : .16) : Tema.surface2
        border.width: 2
        border.color: md.nivel > 0 ? md.cor : Tema.line2
        Icone { anchors.centerIn: parent; nome: md.medalha.icon || "medal"; cor: md.cor; tamanho: md.compacta ? 21 : 26 }
        Row {      // um ponto por nível conquistado
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: -3
            spacing: 2
            visible: md.nivel > 0
            Repeater {
                model: md.nivel
                Rectangle { width: 7; height: 7; radius: 4; color: md.cor; border.width: 1; border.color: Tema.surface }
            }
        }
    }
    ColumnLayout {
        id: textos
        visible: !md.compacta
        anchors.left: emblema.right
        anchors.leftMargin: 14
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        spacing: 2
        RowLayout {
            spacing: 8
            Rotulo { text: md.medalha.name || ""; font.weight: Font.Bold; Layout.fillWidth: true }
            Rotulo { text: md.nivel > 0 ? md.medalha.tierName : "Ainda não"; font.pixelSize: 13; font.weight: Font.DemiBold
                     color: md.nivel > 0 ? md.cor : Tema.faint }
        }
        Rotulo { text: md.medalha.what || ""; fraco: true; font.pixelSize: 13; Layout.fillWidth: true }
        RowLayout {
            spacing: 10
            Layout.topMargin: 4
            Rectangle {
                Layout.fillWidth: true
                height: 6
                radius: 3
                color: Tema.surface3
                Rectangle {
                    width: parent.width * Math.min(100, md.medalha.pct || 0) / 100
                    height: parent.height
                    radius: 3
                    color: md.nivel > 0 ? md.cor : Tema.muted
                }
            }
            Rotulo { text: md.medalha.progress || ""; fraco: true; font.pixelSize: 12 }
        }
    }
    Loader {
        active: md.compacta && sobre.hovered
        sourceComponent: Component {
            Dica {
                parent: md; visible: true; delay: 150
                text: (md.medalha.name || "") + (md.nivel > 0 ? " (" + md.medalha.tierName.toLowerCase() + ")" : "")
                      + "\n" + (md.medalha.what || "") + ": " + (md.medalha.progress || "")
            }
        }
    }
}
