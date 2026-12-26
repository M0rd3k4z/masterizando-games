import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Janela no meio da tela, com título e botão de fechar. O conteúdo entra embaixo do título.
Popup {
    id: j
    property string titulo: ""
    property string subtitulo: ""
    property int largura: 520
    property bool fechaFora: true      // janelas em que se escreve desligam: um clique fora não pode jogar o texto fora
    default property alias conteudo: corpo.data
    parent: Overlay.overlay
    anchors.centerIn: parent
    modal: true
    focus: true
    // `largura` é a preferida: cresce quando o conteúdo precisa de mais (a letra de cada cara tem uma largura diferente)
    width: Math.min(Math.max(largura, Math.ceil(corpo.Layout.minimumWidth) + leftPadding + rightPadding), (parent ? parent.width : 800) - (Tema.celular ? 20 : 40))
    // conteúdo maior que a tela (ou o teclado do celular aberto): rola dentro da janela
    height: Math.min(corpo.implicitHeight + topPadding + bottomPadding, (parent ? parent.height : 600) - (Tema.celular ? 20 : 0))
    padding: Tema.celular ? 16 : 24
    closePolicy: fechaFora ? (Popup.CloseOnEscape | Popup.CloseOnPressOutside) : Popup.CloseOnEscape
    Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, .55) }
    background: Caixa { color: Tema.surface; radius: 18; border.width: 1; border.color: Tema.line2 }
    contentItem: Flickable {
        contentHeight: corpo.height
        interactive: contentHeight > height + 1
        clip: interactive
        boundsBehavior: Flickable.StopAtBounds
      ColumnLayout {
        id: corpo
        width: parent.width
        spacing: 14
        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Rotulo { text: j.titulo; titulo: true; font.pixelSize: Tema.px(21); font.weight: Tema.peso(Font.Bold); Layout.fillWidth: true; wrapMode: Text.WordWrap; maximumLineCount: 2 }
                Rotulo { visible: j.subtitulo !== ""; text: j.subtitulo; fraco: true; font.pixelSize: Tema.px(14); Layout.fillWidth: true; wrapMode: Text.WordWrap; elide: Text.ElideNone }
            }
            Botao { compacto: true; tipo: "fantasma"; icone: "x"; dica: "Fechar (Esc)"; Layout.alignment: Qt.AlignTop; onClicked: j.close() }
        }
      }
    }
}
