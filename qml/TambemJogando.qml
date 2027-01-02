import QtQuick
import QtQuick.Layouts

// Os outros jogos em andamento, logo abaixo do principal: capa, nome, tempo e o botão de iniciar. Quem inicia vai para o alto.
// Os infinitos têm uma seção igual, só deles, com o tempo deste ano; neles, o cronômetro fica no próprio cartão.
ColumnLayout {
    id: t
    property var jogos: []
    property bool infinitos: false
    property string ano: ""
    property var acoes: null             // janela de ações rápidas
    signal ligar(int id)
    readonly property int limite: 8
    readonly property int colunas: Math.max(1, Math.min(4, Math.floor((width + 28) / 300)))
    spacing: 18
    Secao {
        Layout.fillWidth: true
        titulo: t.infinitos ? "Infinitos" : "Também jogando"
        detalhe: t.jogos.length + (t.jogos.length === 1 ? " jogo" : " jogos")
        acao: t.jogos.length > t.limite ? "Ver todos" : ""
        onAcionado: Nav.openLibrary({ status: t.infinitos ? "endless" : "playing" })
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
                readonly property bool contando: app.stopwatch.active && app.stopwatch.gameId === modelData.id
                objectName: t.infinitos ? "infinito" : "outroJogo"
                width: Math.floor((grade.width - (t.colunas - 1) * 28) / t.colunas)
                height: 150
                Clique { id: area; nome: "Abrir " + jogo.modelData.name; raio: 6; onClicked: Nav.openGame(jogo.modelData.id) }
                Capa { id: capa; width: 100; height: 150; raio: 6; url: jogo.modelData.cover; nome: jogo.modelData.name; corBase: jogo.modelData.consoleColor || Tema.surface3 }
                ColumnLayout {
                    anchors { left: capa.right; leftMargin: 16; right: parent.right; top: parent.top; bottom: parent.bottom }
                    spacing: 3
                    Rotulo { Layout.fillWidth: true; text: jogo.modelData.name; font.pixelSize: 16; lineHeight: 1.1; wrapMode: Text.WordWrap; maximumLineCount: 2; color: area.containsMouse ? Tema.text : Tema.text2 }
                    Rotulo { text: jogo.contando && t.infinitos ? app.stopwatchText : t.infinitos ? jogo.modelData.esteAno : jogo.modelData.playtime || "0h"
                             color: jogo.contando && app.stopwatch.running ? Tema.agora : Tema.text; font.pixelSize: 24; font.weight: Tema.fino }
                    Rotulo { Layout.fillWidth: true; fraco: true; font.pixelSize: 13
                             text: t.infinitos ? (jogo.contando ? "nesta jogatina" : "em " + t.ano + (jogo.modelData.quando ? ", " + jogo.modelData.quando : ""))
                                   : jogo.modelData.progress >= 0 ? jogo.modelData.progress + "% de " + jogo.modelData.estimate.replace("≈ ", "") : jogo.modelData.sinceAgo }
                    Item { Layout.fillHeight: true }
                    RowLayout {
                        spacing: 4
                        Botao { visible: t.infinitos && jogo.contando; compacto: true; icone: app.stopwatch.running ? "pause" : "play"; dica: app.stopwatch.running ? "Pausar" : "Continuar"
                                onClicked: Nav.showError(app.stopwatch.running ? app.pauseStopwatch() : app.startStopwatch(jogo.modelData.id)) }
                        Botao { visible: t.infinitos && jogo.contando; compacto: true; tipo: "contorno"; icone: "check"; text: "Concluir"; onClicked: Nav.askStop() }
                        Botao { objectName: "ligarOutro"; visible: !t.infinitos || !jogo.contando; compacto: true; tipo: "contorno"; icone: "play"; text: "Iniciar"; dica: "Ligar o cronômetro"; onClicked: t.ligar(jogo.modelData.id) }
                        Botao { visible: !t.infinitos || !jogo.contando; compacto: true; tipo: "fantasma"; icone: "ellipsis"; dica: "Anotar tempo e outras ações"; onClicked: t.acoes.abrir(jogo.modelData, this) }
                    }
                }
            }
        }
    }
}
