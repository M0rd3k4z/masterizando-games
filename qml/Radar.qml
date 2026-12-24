import QtQuick

// Gráfico de radar: um eixo por gênero, mais longe do centro = mais jogos zerados.
Item {
    id: r
    property var eixos: []           // [{label, games, pct}], de 3 a 6
    implicitWidth: 300
    implicitHeight: 230
    readonly property int n: eixos ? eixos.length : 0
    readonly property real raio: Math.max(20, Math.min(width / 2 - 78, height / 2 - 30))
    readonly property real cx: width / 2
    readonly property real cy: height / 2
    function angulo(i) { return -Math.PI / 2 + i * 2 * Math.PI / Math.max(1, n) }
    function ponto(i, f) { return Qt.point(cx + Math.cos(angulo(i)) * raio * f, cy + Math.sin(angulo(i)) * raio * f) }
    onEixosChanged: tela.requestPaint()
    onWidthChanged: tela.requestPaint()
    onHeightChanged: tela.requestPaint()
    Connections {
        target: Tema
        function onAccentChanged() { tela.requestPaint() }
        function onPChanged() { tela.requestPaint() }
    }
    Canvas {
        id: tela
        anchors.fill: parent
        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            if (r.n < 3) return
            var i, k, p
            ctx.lineWidth = 1
            ctx.strokeStyle = String(Tema.line2)
            for (k = 1; k <= 3; ++k) {               // três anéis
                ctx.beginPath()
                for (i = 0; i < r.n; ++i) {
                    p = r.ponto(i, k / 3)
                    if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y)
                }
                ctx.closePath()
                ctx.stroke()
            }
            for (i = 0; i < r.n; ++i) {              // eixos
                p = r.ponto(i, 1)
                ctx.beginPath(); ctx.moveTo(r.cx, r.cy); ctx.lineTo(p.x, p.y); ctx.stroke()
            }
            ctx.beginPath()                           // a forma dos seus gêneros
            for (i = 0; i < r.n; ++i) {
                p = r.ponto(i, Math.max(.08, r.eixos[i].pct / 100))
                if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y)
            }
            ctx.closePath()
            ctx.fillStyle = String(Tema.accent)
            ctx.globalAlpha = .28
            ctx.fill()
            ctx.globalAlpha = 1
            ctx.strokeStyle = String(Tema.accent)
            ctx.lineWidth = 2
            ctx.stroke()
            ctx.fillStyle = String(Tema.accent)
            for (i = 0; i < r.n; ++i) {
                p = r.ponto(i, Math.max(.08, r.eixos[i].pct / 100))
                ctx.beginPath(); ctx.arc(p.x, p.y, 3, 0, 2 * Math.PI); ctx.fill()
            }
        }
    }
    Repeater {
        model: r.n >= 3 ? r.eixos : []
        Column {
            id: rot
            required property var modelData
            required property int index
            readonly property real c: Math.cos(r.angulo(index))
            readonly property real s: Math.sin(r.angulo(index))
            readonly property point p: r.ponto(index, 1)
            x: c > .3 ? p.x + 8 : (c < -.3 ? p.x - width - 8 : p.x - width / 2)
            y: s < -.3 ? p.y - height - 4 : (s > .3 ? p.y + 4 : p.y - height / 2)
            width: Math.min(76, Math.max(nomeEixo.implicitWidth, quantos.implicitWidth))
            Text {
                id: nomeEixo
                width: parent.width
                text: rot.modelData.label
                color: Tema.text
                font.family: Tema.fonte
                font.pixelSize: Tema.px(12)
                font.weight: Tema.peso(Font.DemiBold)
                elide: Text.ElideRight
                horizontalAlignment: rot.c > .3 ? Text.AlignLeft : (rot.c < -.3 ? Text.AlignRight : Text.AlignHCenter)
            }
            Text {
                id: quantos
                width: parent.width
                text: rot.modelData.games + (rot.modelData.games === 1 ? " jogo" : " jogos")
                color: Tema.muted
                font.family: Tema.fonte
                font.pixelSize: Tema.px(11)
                horizontalAlignment: nomeEixo.horizontalAlignment
            }
        }
    }
}
