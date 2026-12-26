import QtQuick

// Abas de uma tela. lista: [{key, label}].
Item {
    id: a
    property var lista: []
    property string atual: lista.length ? lista[0].key : ""
    signal escolhida(string chave)
    implicitHeight: 44
    implicitWidth: linha.implicitWidth
    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Tema.line }
    Flickable {
      anchors.fill: parent
      contentWidth: linha.width
      interactive: contentWidth > width
      clip: interactive
      flickableDirection: Flickable.HorizontalFlick
      boundsBehavior: Flickable.StopAtBounds
      Row {
        id: linha
        height: a.height
        spacing: 4
        Repeater {
            model: a.lista
            Item {
                id: aba
                required property var modelData
                readonly property bool marcada: a.atual === modelData.key
                width: rot.implicitWidth + (Tema.celular ? 22 : 28)
                height: linha.height
                Text {
                    id: rot
                    anchors.centerIn: parent
                    text: aba.modelData.label
                    color: aba.marcada ? Tema.text : (area.containsMouse ? Tema.text2 : Tema.muted)
                    font.family: Tema.fonte
                    font.pixelSize: Tema.px(15)
                    font.weight: aba.marcada ? Tema.peso(Font.Bold) : Tema.peso(Font.Medium)
                }
                Rectangle {
                    anchors.bottom: parent.bottom
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: parent.width - 16
                    height: 3
                    radius: 0
                    color: Tema.accent
                    visible: aba.marcada
                }
                Clique {
                    id: area
                    nome: aba.modelData.label
                    folga: 2
                    marcavel: true
                    marcado: aba.marcada
                    onClicked: { a.atual = aba.modelData.key; a.escolhida(aba.modelData.key) }
                }
            }
        }
      }
    }
}
