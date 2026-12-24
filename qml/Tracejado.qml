import QtQuick

// Contorno tracejado com cantos redondos (lugar vago).
Canvas {
    id: c
    property color cor: Tema.line2
    property int raio: 10
    property real espessura: 1.5
    onCorChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    onPaint: {
        var ctx = getContext("2d")
        ctx.reset()
        if (width < 4 || height < 4) return
        ctx.strokeStyle = String(cor)
        ctx.lineWidth = espessura
        ctx.setLineDash([5, 4])
        ctx.beginPath()
        ctx.roundedRect(espessura / 2, espessura / 2, width - espessura, height - espessura, raio, raio)
        ctx.stroke()
    }
}
