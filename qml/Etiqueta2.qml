import QtQuick

// Etiqueta colorida (console, nota, dificuldade).
Rectangle {
    property string texto: ""
    property color fundo: Tema.surface3
    property color tinta: Tema.text
    property bool pequena: false
    implicitWidth: rot.implicitWidth + (pequena ? 12 : 16)
    implicitHeight: pequena ? 20 : 24
    radius: pequena ? 6 : 7
    color: fundo
    visible: texto !== ""
    Text {
        id: rot
        anchors.centerIn: parent
        text: parent.texto
        color: parent.tinta
        font.family: Tema.fonte
        font.pixelSize: parent.pequena ? 11 : 12
        font.weight: Font.Bold
    }
}
