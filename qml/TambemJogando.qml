import QtQuick
import QtQuick.Layouts

// Os outros jogos em andamento, logo abaixo do principal: capa, nome, tempo e o botão de iniciar. Quem inicia vai para o alto.
ColumnLayout {
    id: t
    property var jogos: []
    property var acoes: null             // janela de ações rápidas
    signal ligar(int id)
    readonly property int limite: 8
    readonly property int colunas: Math.max(1, Math.min(4, Math.floor((width + 28) / 300)))
    spacing: 18
    Secao {
        Layout.fillWidth: true
        titulo: "Também jogando"
        detalhe: t.jogos.length + (t.jogos.length === 1 ? " jogo" : " jogos")
        acao: t.jogos.length > t.limite ? "Ver todos" : ""
        onAcionado: Nav.openLibrary({ status: "playing" })
    }
    Flow {
        id: grade
        Layout.fillWidth: true
        spacing: 28
        Repeater {
            model: t.jogos.slice(0, t.limite)
            Item {
                id: jogo
                required property var modelData
                objectName: "outroJogo"
                width: Math.floor((grade.width - (t.colunas - 1) * 28) / t.colunas)
                height: 150
                Clique { id: area; nome: "Abrir " + jogo.modelData.name; raio: 6; onClicked: Nav.openGame(jogo.modelData.id) }
                Capa { id: capa; width: 100; height: 150; raio: 6; url: jogo.modelData.cover; nome: jogo.modelData.name; corBase: jogo.modelData.consoleColor || Tema.surface3 }
                ColumnLayout {
                    anchors { left: capa.right; leftMargin: 16; right: parent.right; top: parent.top; bottom: parent.bottom }
                    spacing: 3
                    Rotulo { Layout.fillWidth: true; text: jogo.modelData.name; font.pixelSize: 16; lineHeight: 1.1; wrapMode: Text.WordWrap; maximumLineCount: 2; color: area.containsMouse ? Tema.text : Tema.text2 }
                    Rotulo { text: jogo.modelData.playtime || "0h"; font.pixelSize: 24; font.weight: Tema.fino }
                    Rotulo { Layout.fillWidth: true; fraco: true; font.pixelSize: 13
                             text: jogo.modelData.progress >= 0 ? jogo.modelData.progress + "% de " + jogo.modelData.estimate.replace("≈ ", "") : jogo.modelData.sinceAgo }
                    Item { Layout.fillHeight: true }
                    RowLayout {
                        spacing: 4
                        Botao { objectName: "ligarOutro"; compacto: true; tipo: "contorno"; icone: "play"; text: "Iniciar"; dica: "Ligar o cronômetro"; onClicked: t.ligar(jogo.modelData.id) }
                        Botao { compacto: true; tipo: "fantasma"; icone: "ellipsis"; dica: "Anotar tempo e outras ações"; onClicked: t.acoes.abrir(jogo.modelData, this) }
                    }
                }
            }
        }
    }
}
