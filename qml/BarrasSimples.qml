import QtQuick
import QtQuick.Layouts

// Barras de quantos jogos em cada linha: [{nome, jogos, pct, destaque}].
ColumnLayout {
    id: b
    property var linhas: []
    property int larguraNome: 190
    spacing: 8
    Repeater {
        model: b.linhas
        RowLayout {
            id: linha
            required property var modelData
            Layout.fillWidth: true
            spacing: 20
            Rotulo { Layout.preferredWidth: b.larguraNome; text: linha.modelData.nome; font.pixelSize: 16; color: linha.modelData.destaque ? Tema.text : Tema.text2 }
            BarraFina { Layout.fillWidth: true; folga: 44; pct: linha.modelData.pct; valor: linha.modelData.jogos; destaque: linha.modelData.destaque }
        }
    }
}
