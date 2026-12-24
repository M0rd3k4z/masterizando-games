import QtQuick
import QtQuick.Layouts

// Número grande com legenda (painéis de estatística). A linha de detalhe sempre ocupa
// o seu lugar, para todos os blocos de uma fileira ficarem alinhados.
Caixa {
    id: n
    property string valor: ""
    property string legenda: ""
    property string detalhe: ""
    property string icone: ""
    property bool dourado: false
    property color corIcone: Tema.accent
    implicitWidth: 200
    implicitHeight: 114
    radius: Tema.raioG
    color: dourado ? Tema.alfa(Tema.gold, .10) : Tema.surface
    border.width: 1
    border.color: dourado ? Tema.alfa(Tema.gold, .5) : Tema.line
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 2
        RowLayout {
            spacing: 8
            Icone { visible: n.icone !== ""; nome: n.icone; cor: n.dourado ? Tema.goldText : n.corIcone; tamanho: 16 }
            Rotulo { text: n.legenda; fraco: true; font.pixelSize: Tema.px(13); Layout.fillWidth: true }
        }
        Rotulo {
            text: n.valor
            titulo: true
            font.pixelSize: Tema.px(30)
            font.weight: Tema.peso(Font.ExtraBold)
            color: n.dourado ? Tema.goldText : Tema.text
            Layout.fillWidth: true
        }
        Rotulo { text: n.detalhe || " "; fraco: true; font.pixelSize: Tema.px(12); Layout.fillWidth: true }
    }
}
