import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Pergunta de confirmação no meio da janela.
Popup {
    id: d
    property string titulo: ""
    property string texto: ""
    property string sim: "Confirmar"
    property string nao: "Cancelar"
    property bool perigo: false
    signal confirmado()
    parent: Overlay.overlay
    anchors.centerIn: parent
    modal: true
    focus: true
    width: Math.min(480, (parent ? parent.width : 600) - (Tema.celular ? 20 : 40))
    padding: Tema.celular ? 18 : 24
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, .55) }
    background: Caixa { color: Tema.surface; radius: 18; border.width: 1; border.color: Tema.line2 }
    contentItem: ColumnLayout {
        spacing: 14
        Rotulo { text: d.titulo; font.pixelSize: Tema.px(19); font.weight: Tema.peso(Font.Bold); Layout.fillWidth: true; wrapMode: Text.WordWrap }
        Rotulo { text: d.texto; color: Tema.text2; Layout.fillWidth: true; wrapMode: Text.WordWrap; visible: d.texto !== ""; elide: Text.ElideNone }
        RowLayout {
            Layout.topMargin: 6
            Item { Layout.fillWidth: true }
            Botao { text: d.nao; tipo: "fantasma"; onClicked: d.close() }
            Botao { text: d.sim; tipo: d.perigo ? "perigo" : "primario"; onClicked: { d.close(); d.confirmado() } }
        }
    }
}
