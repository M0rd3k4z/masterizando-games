import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Começar do zero: explica o que sai e só libera o botão depois de a pessoa escrever a palavra.
Janela {
    id: l
    property var info: ({})
    signal limpou()
    largura: 600
    fechaFora: false
    titulo: "Limpar tudo e começar do zero?"
    onAboutToShow: palavra.trocar("")
    onOpened: if (!Tema.toque) palavra.forceActiveFocus()
    function limpar() {
        if (!confirmar.enabled) return
        var r = app.wipeLibrary(palavra.escrito)
        if (r.error) { Nav.toast("error", r.error); return }
        close()
        limpou()
    }
    component Linha: RowLayout {
        property alias icone: figura.nome
        property alias cor: figura.cor
        property alias texto: frase.text
        Layout.fillWidth: true
        spacing: 12
        Icone { id: figura; tamanho: 18; Layout.alignment: Qt.AlignTop; Layout.topMargin: 2 }
        Rotulo { id: frase; Layout.fillWidth: true; wrapMode: Text.WordWrap; elide: Text.ElideNone; color: Tema.text2 }
    }
    Linha {
        icone: "trash-2"; cor: Tema.danger
        texto: "Sai tudo o que você catalogou: " + (l.info.total === 1 ? "1 jogo" : (l.info.total || 0) + " jogos")
               + ", com capas, notas, opiniões, tempos e histórico, além dos favoritos, dos próximos, da meta, dos removidos recentemente e das suas listas de sugestões."
    }
    Linha {
        icone: "archive"; cor: Tema.ok
        texto: "Antes de limpar, o Masterizando Games guarda uma cópia de tudo neste " + Tema.aparelho + ". Se mudar de ideia, dá para trazer de volta em Ajustes › Seus dados."
    }
    Linha {
        icone: "palette"; cor: Tema.muted
        texto: "A cara do aplicativo, os tamanhos e a pasta da cópia automática continuam como estão."
    }
    Rotulo { text: "Para confirmar, escreva " + (l.info.wipeWord || ""); font.weight: Tema.peso(Font.Bold); Layout.topMargin: 6 }
    Campo {
        id: palavra
        objectName: "palavraLimpar"
        nomeLeitor: "Para confirmar, escreva " + (l.info.wipeWord || "")
        Layout.fillWidth: true
        maximumLength: 20
        onAccepted: l.limpar()
    }
    RowLayout {
        Layout.fillWidth: true
        Layout.topMargin: 4
        spacing: 10
        Item { Layout.fillWidth: true }
        Botao { text: "Cancelar"; onClicked: l.close() }
        Botao {
            id: confirmar
            objectName: "confirmarLimpar"
            text: "Limpar tudo"
            icone: "trash-2"
            tipo: "perigo"
            enabled: palavra.escrito.trim().toUpperCase() === l.info.wipeWord
            onClicked: l.limpar()
        }
    }
}
