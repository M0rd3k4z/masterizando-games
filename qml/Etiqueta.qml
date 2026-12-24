import QtQuick

// Etiqueta de filtro ativo, com ✕ para tirar.
Rectangle {
    id: e
    property string texto: ""
    signal remover()
    implicitWidth: linha.implicitWidth + 22
    implicitHeight: 30
    radius: 15
    color: Tema.accentSoft
    border.width: 1
    border.color: Tema.alfa(Tema.accent, .45)
    Row {
        id: linha
        anchors.centerIn: parent
        spacing: 6
        Text {
            text: e.texto
            color: Tema.text
            font.family: Tema.fonte
            font.pixelSize: 13
            font.weight: Font.DemiBold
            anchors.verticalCenter: parent.verticalCenter
        }
        Icone { nome: "x"; cor: area.containsMouse ? Tema.danger : Tema.muted; tamanho: 14; anchors.verticalCenter: parent.verticalCenter }
    }
    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: e.remover()
    }
}
