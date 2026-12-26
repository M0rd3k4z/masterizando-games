import QtQuick
import QtQuick.Layouts

// Uma linha de gráfico de barras: rótulo, barra proporcional e números.
RowLayout {
    id: b
    property string rotulo: ""
    property real pct: 0
    property string valor: ""
    property string extra: ""
    property color cor: Tema.accent
    property int larguraRotulo: 170
    spacing: 12
    Rotulo { text: b.rotulo; Layout.preferredWidth: Tema.celular ? Math.min(b.larguraRotulo, Math.round(Tema.larguraJanela * .33)) : b.larguraRotulo; font.pixelSize: Tema.px(14); color: Tema.text2 }
    Rectangle {
        Layout.fillWidth: true
        height: 10
        radius: 0
        color: Tema.surface2
        Rectangle {
            width: Math.max(b.pct > 0 ? 6 : 0, parent.width * b.pct / 100)
            height: parent.height
            radius: 0
            color: b.cor
        }
    }
    Rotulo { text: b.valor; font.pixelSize: Tema.px(14); font.weight: Tema.peso(Font.Bold); Layout.preferredWidth: Tema.celular ? 26 : 34; horizontalAlignment: Text.AlignRight }
    Rotulo { visible: b.extra !== ""; text: b.extra; fraco: true; font.pixelSize: Tema.px(13); Layout.preferredWidth: Tema.celular ? 52 : 96 }
}
