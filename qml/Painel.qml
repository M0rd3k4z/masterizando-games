import QtQuick
import QtQuick.Layouts

// Caixa com fundo, borda e título opcional.
Caixa {
    id: p
    property string titulo: ""
    property string icone: ""
    property int folga: 0
    default property alias conteudo: col.data
    property alias coluna: col
    color: "transparent"
    radius: Tema.raioG
    border.width: 0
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
            Icone { visible: false; nome: p.icone; cor: Tema.accent; tamanho: 17 }
            Rotulo { text: p.titulo; color: Tema.muted; font.pixelSize: 15; Layout.fillWidth: true }
        }
    }
}
