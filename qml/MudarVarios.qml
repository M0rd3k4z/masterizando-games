import QtQuick
import QtQuick.Layouts

// Muda a situação, o console ou o gênero de vários jogos de uma vez. O que ficar vazio não muda.
Janela {
    id: m
    property var ids: []
    property var constantes: app.constants()
    property var listas: ({ consoles: [], genres: [], types: {} })
    property string situacao: ""
    readonly property string quantos: ids.length + (ids.length === 1 ? " jogo" : " jogos")
    readonly property bool temData: ["playing", "played", "dropped"].indexOf(situacao) >= 0
    readonly property bool temMudanca: situacao !== "" || console_.escrito.trim() !== "" || genero.escrito.trim() !== ""
    titulo: "Mudar " + quantos
    subtitulo: "Preencha só o que quer mudar. O que ficar vazio continua como está em cada jogo."
    largura: 620
    fechaFora: false

    function abrir(escolhidos) {
        ids = escolhidos
        listas = app.taxonomy()
        situacao = ""
        console_.text = ""
        genero.text = ""
        subgenero.text = ""
        hoje.checked = false
        open()
    }
    function salvar() {
        var r = app.updateMany(ids, { status: situacao, console: console_.text.trim(), genre: genero.text.trim(),
                                      subgenre: genero.text.trim() ? subgenero.text.trim() : "" }, temData && hoje.checked)
        if (r.error) Nav.toast("error", r.error); else close()
    }

    Rotulo { text: "Situação"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
    Situacoes {
        Layout.fillWidth: true
        lista: m.constantes.statuses
        atual: m.situacao
        onEscolhida: function(k) { m.situacao = m.situacao === k ? "" : k }      // um segundo clique tira a escolha
    }
    Interruptor {
        id: hoje
        visible: m.temData
        text: m.situacao === "playing" ? "Anotar que comecei hoje, nos que não têm data" : "Anotar que terminei hoje, nos que não têm data"
    }
    Rotulo { text: "Console"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
    CampoLista { id: console_; nomeLeitor: "Console"; Layout.fillWidth: true; maximumLength: 60; placeholderText: "Continua como está"; opcoes: m.listas.consoles || [] }
    RowLayout {
        Layout.fillWidth: true
        spacing: 14
        ColumnLayout {
            Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 6
            Rotulo { text: "Gênero"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
            CampoLista { id: genero; nomeLeitor: "Gênero"; Layout.fillWidth: true; maximumLength: 60; placeholderText: "Continua como está"; opcoes: m.listas.genres || [] }
        }
        ColumnLayout {
            Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 6
            Rotulo { text: "Subgênero"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
            CampoLista {
                id: subgenero
                nomeLeitor: "Subgênero"
                Layout.fillWidth: true
                maximumLength: 60
                enabled: genero.escrito.trim() !== ""
                placeholderText: enabled ? "Escolha ou escreva" : "Escolha o gênero antes"
                opcoes: (m.listas.types && m.listas.types[genero.escrito.trim()]) || []
            }
        }
    }
    RowLayout {
        Layout.topMargin: 6
        Item { Layout.fillWidth: true }
        Botao { text: "Cancelar"; tipo: "fantasma"; onClicked: m.close() }
        Botao { text: "Mudar " + m.quantos; tipo: "primario"; icone: "check"; enabled: m.temMudanca; onClicked: m.salvar() }
    }
}
