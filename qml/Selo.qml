import QtQuick

// Selo dourado de 100%.
Rectangle {
    id: selo
    property bool grande: false
    implicitWidth: linha.implicitWidth + (grande ? 18 : 12)
    implicitHeight: grande ? 28 : 22
    radius: height / 2
    gradient: Gradient {
        orientation: Gradient.Vertical
        GradientStop { position: 0; color: Tema.goldHi }
        GradientStop { position: .45; color: Tema.gold }
        GradientStop { position: 1; color: Tema.goldLo }
    }
    border.width: 1
    border.color: Qt.rgba(1, 1, 1, .45)
    Row {
        id: linha
        anchors.centerIn: parent
        spacing: 4
        Icone { nome: "trophy"; cor: Tema.goldInk; tamanho: selo.grande ? 15 : 12; anchors.verticalCenter: parent.verticalCenter }
        Text {
            text: "100%"
            color: Tema.goldInk
            font.family: Tema.fonte
            font.pixelSize: selo.grande ? 13 : 11
            font.weight: Font.ExtraBold
            anchors.verticalCenter: parent.verticalCenter
        }
    }
}
