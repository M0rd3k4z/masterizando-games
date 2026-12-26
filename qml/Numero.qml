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
    HoverHandler { id: sobreNumero }
    radius: Tema.raioG
    color: "transparent"
    border.width: 0
    border.color: Tema.line
    Icone { visible: false; anchors.right: parent.right; anchors.rightMargin: 16; y: 16; nome: n.icone; cor: n.icone === "circle-play" ? Tema.accent : Tema.line2; tamanho: 20 }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 0
        spacing: 2
        RowLayout {
            spacing: 8
            Icone { visible: false; nome: n.icone; cor: n.dourado ? Tema.goldText : n.corIcone; tamanho: 16 }
            Rotulo { text: n.legenda; fraco: true; font.pixelSize: Tema.px(13); Layout.fillWidth: true }
        }
        Rotulo {
            text: n.valor
            font.family: "Jersey 10"
            font.pixelSize: 68; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 30; lineHeight: .8
            color: n.dourado ? Tema.goldText : Tema.text
            Layout.fillWidth: true
        }
        Rotulo { opacity: sobreNumero.hovered ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 140 } } text: n.detalhe || " "; fraco: true; font.pixelSize: Tema.px(12); Layout.fillWidth: true }
    }
}
