import QtQuick
import QtQuick.Layouts

// A biblioteca inteira numa barra, repartida pela situação dos jogos. Tocar numa parte abre a Biblioteca nela.
ColumnLayout {
    id: b
    property var partes: []
    property string sobre: ""
    readonly property int total: partes.reduce(function(s, p) { return s + p.jogos }, 0)
    function cor(chave) { return chave === "playing" ? Tema.agora : chave === "played" ? Tema.text : chave === "dropped" ? "#5a5650" : chave === "backlog" ? "#a8a296" : "#7d776c" }
    spacing: 18
    Row {
        id: barra
        Layout.fillWidth: true
        height: 28
        spacing: 2
        Repeater {
            model: b.partes
            Rectangle {
                id: parte
                required property var modelData
                width: Math.max(6, (barra.width - (b.partes.length - 1) * 2) * modelData.jogos / b.total)
                height: 28
                radius: 4
                color: b.cor(modelData.chave)
                opacity: b.sobre === "" || b.sobre === modelData.chave ? 1 : .35
                Behavior on opacity { NumberAnimation { duration: 120 } }
                Clique { raio: 4; nome: parte.modelData.nome + ": " + parte.modelData.jogos; onContainsMouseChanged: b.sobre = containsMouse ? parte.modelData.chave : ""
                         onClicked: Nav.openLibrary({ status: parte.modelData.chave }) }
            }
        }
    }
    Flow {
        Layout.fillWidth: true
        spacing: 28
        Repeater {
            model: b.partes
            Item {
                id: nome
                required property var modelData
                width: conteudo.width; height: 44
                Row {
                    id: conteudo
                    spacing: 10
                    Rectangle { y: 7; width: 10; height: 10; radius: 3; color: b.cor(nome.modelData.chave) }
                    Column {
                        Rotulo { text: nome.modelData.jogos; font.pixelSize: 20 }
                        Rotulo { text: nome.modelData.nome; fraco: b.sobre !== nome.modelData.chave; font.pixelSize: 14 }
                    }
                }
                Clique { raio: 4; nome: "Ver na Biblioteca: " + parent.modelData.nome; onContainsMouseChanged: b.sobre = containsMouse ? parent.modelData.chave : ""
                         onClicked: Nav.openLibrary({ status: parent.modelData.chave }) }
            }
        }
    }
}
