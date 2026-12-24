import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Janela para escolher um jogo da biblioteca, com busca pelo nome.
// escopo: "all" (todos), "queue" (fila e desejos fora dos Próximos) ou "favorites" (fora dos favoritos).
Janela {
    id: j
    property string escopo: "all"
    property var jogos: []
    property string vazio: "Nenhum jogo com esse nome."
    signal escolhido(int id, string nome)
    largura: 560
    function abrir() { busca.text = ""; procurar(); open() }
    function procurar() {
        jogos = app.pickGames(busca.text, escopo)
        lista.currentIndex = jogos.length ? 0 : -1
    }
    function escolher(jogo) { close(); escolhido(jogo.id, jogo.name) }
    onOpened: busca.forceActiveFocus()

    Campo {
        id: busca
        Layout.fillWidth: true
        leftPadding: 38
        placeholderText: "Procurar pelo nome"
        Icone { nome: "search"; cor: Tema.muted; tamanho: 17; anchors.left: parent.left; anchors.leftMargin: 12; anchors.verticalCenter: parent.verticalCenter }
        onTextEdited: atraso.restart()
        Keys.onDownPressed: lista.currentIndex = Math.min(lista.currentIndex + 1, lista.count - 1)
        Keys.onUpPressed: lista.currentIndex = Math.max(lista.currentIndex - 1, 0)
        Keys.onReturnPressed: if (lista.currentIndex >= 0) j.escolher(j.jogos[lista.currentIndex])
        Keys.onEnterPressed: if (lista.currentIndex >= 0) j.escolher(j.jogos[lista.currentIndex])
        Timer { id: atraso; interval: 150; onTriggered: j.procurar() }
    }
    ScrollView {
        Layout.fillWidth: true
        Layout.preferredHeight: Math.max(160, Math.min(392, (j.parent ? j.parent.height : 700) - 270))
        clip: true
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
        ListView {
            id: lista
            model: j.jogos
            boundsBehavior: Flickable.StopAtBounds
            highlightMoveDuration: 0
            delegate: Rectangle {
                id: linha
                required property var modelData
                required property int index
                width: lista.width
                height: 56
                radius: 10
                color: lista.currentIndex === index ? Tema.surface3 : (area.containsMouse ? Tema.surface2 : "transparent")
                MouseArea { id: area; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: j.escolher(linha.modelData) }
                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 8
                    anchors.rightMargin: 12
                    spacing: 12
                    Capa { Layout.preferredWidth: 30; Layout.preferredHeight: 44; raio: 5; url: linha.modelData.cover; nome: ""
                           corBase: linha.modelData.consoleColor || Tema.surface3 }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 0
                        Rotulo { text: linha.modelData.name; font.weight: Font.DemiBold; Layout.fillWidth: true }
                        RowLayout {
                            spacing: 6
                            Rectangle { width: 7; height: 7; radius: 4; color: Tema.statusColor(linha.modelData.status) }
                            Rotulo { text: linha.modelData.statusLabel + (linha.modelData.console ? ", " + linha.modelData.console : "")
                                     fraco: true; font.pixelSize: 13; Layout.fillWidth: true }
                        }
                    }
                    Rotulo { visible: linha.modelData.estimate !== "" && j.escopo === "queue"; text: linha.modelData.estimate; fraco: true; font.pixelSize: 13 }
                    Icone { visible: linha.modelData.interest === "high"; nome: "flame"; cor: Tema.warn; tamanho: 15 }
                    Etiqueta2 { visible: j.escopo !== "queue"; pequena: true; texto: linha.modelData.score ? String(linha.modelData.score) : ""
                                fundo: linha.modelData.scoreColor || Tema.surface3; tinta: linha.modelData.scoreInk || Tema.text }
                }
            }
        }
    }
    Rotulo {
        Layout.fillWidth: true
        fraco: true
        font.pixelSize: 13
        wrapMode: Text.WordWrap
        elide: Text.ElideNone
        text: j.jogos.length === 0 ? j.vazio
              : (j.jogos.length >= 60 ? "Mostrando os 60 primeiros. Digite o nome para achar os outros." : "Enter escolhe o jogo destacado.")
    }
}
