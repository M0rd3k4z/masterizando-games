import QtQuick
import QtQuick.Layouts

// Botões para escolher a situação do jogo (Zerado, Jogando...).
Flow {
    id: s
    property string atual: ""
    property var lista: []
    signal escolhida(string chave)
    spacing: 8
    Repeater {
        model: s.lista
        Caixa {
            id: item
            required property var modelData
            readonly property bool marcado: s.atual === modelData.key
            implicitWidth: linha.implicitWidth + 26
            implicitHeight: 38
            radius: 19
            color: marcado ? Tema.alfa(Tema.statusColor(modelData.key), .18) : (area.containsMouse ? Tema.surface3 : Tema.surface2)
            border.width: marcado ? 2 : 1
            border.color: marcado ? Tema.statusColor(modelData.key) : Tema.line
            Row {
                id: linha
                anchors.centerIn: parent
                spacing: 8
                Rectangle { width: 9; height: 9; radius: 0; color: Tema.statusColor(item.modelData.key); anchors.verticalCenter: parent.verticalCenter }
                Text {
                    text: item.modelData.label
                    color: Tema.text
                    font.family: Tema.fonte
                    font.pixelSize: Tema.px(14)
                    font.weight: item.marcado ? Tema.peso(Font.Bold) : Tema.peso(Font.Medium)
                    anchors.verticalCenter: parent.verticalCenter
                }
            }
            Clique {
                id: area
                nome: item.modelData.label
                raio: 19
                marcavel: true
                marcado: item.marcado
                onClicked: s.escolhida(item.modelData.key)
            }
        }
    }
}
