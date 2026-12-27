import QtQuick
import QtQuick.Layouts

// Nome, jogos zerados, tempo e nota média na mesma linha, para comparar uma coluna com a outra.
ColumnLayout {
    id: t
    property var linhas: []
    property string filtro: ""           // "genre" ou "console": tocar na linha abre a Biblioteca só com ela
    readonly property int larguraNome: width < 620 ? 108 : 150
    readonly property int larguraNota: 48
    readonly property bool comTempo: linhas.some(function(l) { return l.tempo !== "" })
    signal abrir(var filtros)
    spacing: 2
    RowLayout {
        Layout.fillWidth: true
        Layout.bottomMargin: 6
        spacing: 20
        Item { Layout.preferredWidth: t.larguraNome; implicitHeight: 1 }
        Rotulo { Layout.fillWidth: true; Layout.preferredWidth: 1; text: "Jogos zerados"; fraco: true; font.pixelSize: 14 }
        Rotulo { visible: t.comTempo; Layout.fillWidth: true; Layout.preferredWidth: 1; text: "Tempo"; fraco: true; font.pixelSize: 14 }
        Rotulo { Layout.preferredWidth: t.larguraNota; text: "Média"; fraco: true; font.pixelSize: 14; horizontalAlignment: Text.AlignRight }
    }
    Repeater {
        model: t.linhas
        Rectangle {
            id: linha
            required property var modelData
            Layout.fillWidth: true
            implicitHeight: 34
            color: area.containsMouse ? Tema.surface2 : "transparent"
            RowLayout {
                anchors.fill: parent
                spacing: 20
                Rotulo { Layout.preferredWidth: t.larguraNome; text: linha.modelData.nome; font.pixelSize: 16; color: linha.modelData.topJogos || linha.modelData.topTempo ? Tema.text : Tema.text2 }
                BarraFina { Layout.fillWidth: true; Layout.preferredWidth: 1; folga: 40; pct: linha.modelData.pctJogos; valor: linha.modelData.jogos; destaque: linha.modelData.topJogos }
                BarraFina { visible: t.comTempo; Layout.fillWidth: true; Layout.preferredWidth: 1; pct: linha.modelData.pctTempo; valor: linha.modelData.tempo; destaque: linha.modelData.topTempo }
                Rotulo { Layout.preferredWidth: t.larguraNota; text: linha.modelData.media || "sem"; color: linha.modelData.topMedia ? Tema.text : Tema.muted; font.pixelSize: 15; font.weight: linha.modelData.topMedia ? Font.DemiBold : Font.Normal; horizontalAlignment: Text.AlignRight }
            }
            Clique {
                id: area
                enabled: t.filtro !== ""
                raio: 4; folga: 0
                nome: "Ver na Biblioteca: " + linha.modelData.nome
                onClicked: { var a = { status: "played" }; a[t.filtro] = linha.modelData.nome; t.abrir(a) }
            }
        }
    }
}
