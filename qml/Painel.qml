import QtQuick
import QtQuick.Layouts

// Caixa com fundo, borda e título opcional.
Caixa {
    id: p
    property string titulo: ""
    property string icone: ""
    property int folga: 20
    default property alias conteudo: col.data
    property alias coluna: col
    color: Tema.surface
    radius: Tema.raioG
    border.width: 1
    border.color: Tema.line
    implicitHeight: col.implicitHeight + folga * 2
    implicitWidth: col.implicitWidth + folga * 2
    ColumnLayout {
        id: col
        anchors.fill: parent
        anchors.margins: p.folga
        spacing: 14
        RowLayout {
            visible: p.titulo !== ""
            spacing: 10
            Icone { visible: p.icone !== ""; nome: p.icone; cor: Tema.accent; tamanho: 19 }
            Rotulo { text: p.titulo; color: Tema.titulo; font.pixelSize: Tema.px(17); font.weight: Tema.peso(Font.Bold); Layout.fillWidth: true }
        }
    }
}
