import QtQuick

// Barra de um valor, com o número logo depois da ponta. `destaque` é o que a frase do trecho está dizendo.
Item {
    id: b
    property real pct: 0
    property string valor: ""
    property bool destaque: false
    property int folga: 92               // o espaço do número
    implicitHeight: 24
    Rectangle {
        id: barra
        anchors.verticalCenter: parent.verticalCenter
        width: b.pct > 0 ? Math.max(3, (b.width - b.folga) * Math.min(100, b.pct) / 100) : 0
        height: 12
        color: b.destaque ? Tema.text : Tema.contexto
        topRightRadius: Math.min(4, width / 2)
        bottomRightRadius: Math.min(4, width / 2)
    }
    Rotulo {
        anchors.verticalCenter: parent.verticalCenter
        x: barra.width + (barra.width > 0 ? 10 : 0)
        text: b.valor
        color: b.destaque ? Tema.text : Tema.muted
        font.pixelSize: 15
        font.weight: b.destaque ? Font.Medium : Font.Normal
    }
}
