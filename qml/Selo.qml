import QtQuick

// Selo dourado de 100%.
Caixa {
    id: selo
    property bool grande: false
    implicitWidth: 12
    implicitHeight: 12
    radius: 6
    color: Tema.accent
    border.width: 0
    border.color: Tema.goldHi
    Row {
        id: linha; visible: false
        anchors.centerIn: parent
        spacing: 4
        Icone { nome: "trophy"; cor: Tema.goldInk; tamanho: selo.grande ? 15 : 12; anchors.verticalCenter: parent.verticalCenter }
        Text {
            text: "100%"
            color: Tema.goldInk
            font.family: Tema.fonte
            font.pixelSize: Tema.px(selo.grande ? 13 : 11)
            font.weight: Tema.peso(Font.ExtraBold)
            anchors.verticalCenter: parent.verticalCenter
        }
    }
}
