import QtQuick
import QtQuick.Layouts

// Um trecho da história nas Estatísticas: a conclusão à esquerda, o que a mostra à direita (embaixo, em janela estreita).
Item {
    id: t
    property string titulo: ""
    property string texto: ""
    property bool largo: false           // título em cima, desenho na largura toda
    readonly property bool lado: !largo && width >= 940
    default property alias conteudo: corpo.data
    Layout.fillWidth: true
    implicitHeight: grade.implicitHeight + 40
    Rectangle { width: parent.width; height: 1; color: Tema.line }
    GridLayout {
        id: grade
        y: 40
        width: parent.width
        columns: t.lado ? 2 : 1
        columnSpacing: 64
        rowSpacing: 28
        ColumnLayout {
            Layout.alignment: Qt.AlignTop
            Layout.fillWidth: !t.lado
            Layout.preferredWidth: t.lado ? 330 : -1
            Layout.maximumWidth: t.lado ? 330 : 940
            spacing: 10
            Rotulo { Layout.fillWidth: true; text: t.titulo; font.pixelSize: 26; font.weight: Font.Normal; lineHeight: 1.12; wrapMode: Text.WordWrap; elide: Text.ElideNone }
            Rotulo { visible: t.texto !== ""; Layout.fillWidth: true; text: t.texto; fraco: true; font.pixelSize: 16; lineHeight: 1.25; wrapMode: Text.WordWrap; elide: Text.ElideNone }
        }
        ColumnLayout {
            id: corpo
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignTop
            spacing: 14
        }
    }
}
