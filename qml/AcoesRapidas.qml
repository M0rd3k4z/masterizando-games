import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Ações rápidas de um jogo (botão ⋯ ou botão direito): situação, nota, 100%, Próximos e vontade de jogar.
Popup {
    id: rapido
    property var jogo: null
    property var constantes: app.constants()
    readonly property bool naFila: !!jogo && (jogo.status === "backlog" || jogo.status === "wishlist")
    width: Math.min(404, (parent ? parent.width : 800) - 20)
    padding: Tema.celular ? 14 : 18
    modal: false
    focus: true
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    background: Caixa { color: Tema.surface; radius: 16; border.width: 1; border.color: Tema.line2 }

    function abrir(novoJogo, item) {
        jogo = novoJogo
        var p = item.mapToItem(parent, 0, 0)
        x = Math.round(Math.min(Math.max(10, p.x), parent.width - width - 10))
        y = Math.round(Math.max(10, Math.min(p.y + item.height + 6, parent.height - implicitHeight - 10)))
        open()
    }
    function atualizar(campos) {
        var r = app.updateGame(jogo.id, campos)
        if (r.error) { Nav.toast("error", r.error); return }
        jogo = r.game
        if (r.auto && r.auto.length) Nav.toast("info", "Data de " + r.auto.join(" e ") + " preenchida com hoje.")
    }
    function mover(passo) { var r = app.queueMove(jogo.id, passo); if (r.error) Nav.toast("error", r.error); else recarregar() }
    function recarregar() { var r = app.game(jogo.id); if (!r.error) jogo = r }

    contentItem: ColumnLayout {
        spacing: 12
        Rotulo { text: rapido.jogo ? rapido.jogo.name : ""; font.weight: Tema.peso(Font.Bold); font.pixelSize: Tema.px(16); Layout.fillWidth: true }
        Rotulo { text: "Situação"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
        Situacoes {
            Layout.fillWidth: true
            lista: rapido.constantes.statuses
            atual: rapido.jogo ? rapido.jogo.status : ""
            onEscolhida: function(k) { if (k !== rapido.jogo.status) rapido.atualizar({ status: k }) }
        }
        Rotulo { visible: nota.visible; text: "Nota"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
        Notas {
            id: nota
            visible: !!rapido.jogo && (rapido.jogo.status === "played" || rapido.jogo.status === "dropped" || rapido.jogo.score > 0)
            tamanho: Math.min(29, Math.floor((rapido.width - 2 * rapido.padding - 40) / 11))
            nota: rapido.jogo ? rapido.jogo.score : 0
            onEscolhida: function(n) { rapido.atualizar({ score: n }) }
        }
        Interruptor {
            visible: !!rapido.jogo && (rapido.jogo.status === "played" || rapido.jogo.hundred)
            dourado: true
            text: "Fiz 100%"
            checked: rapido.jogo ? rapido.jogo.hundred : false
            onToggled: rapido.atualizar({ hundred: checked ? 1 : 0 })
        }
        Rotulo { visible: rapido.naFila; text: "Vontade de jogar"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
        Segmentos {
            visible: rapido.naFila
            compacto: true
            atual: rapido.jogo ? (rapido.jogo.interest || "") : ""
            opcoes: [{ key: "high", label: "Quero muito", icon: "flame" }, { key: "", label: "Quero jogar" },
                     { key: "someday", label: "Talvez um dia", icon: "snowflake" }]
            onEscolhido: function(k) { rapido.atualizar({ interest: k }) }
        }
        RowLayout {      // mudar de lugar na fila, para quem não tem mouse
            visible: Tema.toque && !!rapido.jogo && rapido.jogo.queuePos > 0
            Layout.fillWidth: true
            spacing: 8
            Botao { Layout.fillWidth: true; icone: "arrow-left"; text: "Jogar antes"; enabled: !!rapido.jogo && rapido.jogo.queuePos > 1; onClicked: rapido.mover(-1) }
            Botao { Layout.fillWidth: true; icone: "arrow-right"; text: "Jogar depois"; onClicked: rapido.mover(1) }
        }
        Linha {
            visible: rapido.naFila
            Layout.fillWidth: true
            spacing: 8
            Botao {
                Layout.fillWidth: true
                icone: rapido.jogo && rapido.jogo.queuePos > 0 ? "list-x" : "list-plus"
                text: rapido.jogo && rapido.jogo.queuePos > 0 ? "Tirar dos próximos (" + rapido.jogo.queuePos + "º)" : "Colocar nos próximos"
                onClicked: {
                    var r = rapido.jogo.queuePos > 0 ? app.queueRemove(rapido.jogo.id) : app.queueAdd(rapido.jogo.id)
                    if (r.error) Nav.toast("error", r.error); else rapido.recarregar()
                }
            }
            Botao {
                Layout.fillWidth: Tema.celular
                icone: "play"
                text: "Começar"
                tipo: "primario"
                onClicked: { var id = rapido.jogo.id; rapido.close(); var r = app.quickStatus(id, "playing"); if (r.error) Nav.toast("error", r.error) }
            }
        }
        Botao {
            visible: Tema.celular && !!rapido.jogo && rapido.jogo.status === "playing"
            Layout.fillWidth: true
            icone: "clock"
            text: "Anotar tempo"
            onClicked: { var id = rapido.jogo.id; rapido.close(); Nav.askTime(id) }
        }
        Botao {
            visible: !!rapido.jogo && rapido.jogo.status === "playing"
            Layout.fillWidth: true
            icone: "circle-check"
            text: "Zerei este jogo"
            tipo: "primario"
            onClicked: { var id = rapido.jogo.id; rapido.close(); Nav.askFinish(id) }
        }
        Botao {
            Layout.fillWidth: true
            text: "Abrir a página do jogo"
            icone: "external-link"
            onClicked: { rapido.close(); Nav.openGame(rapido.jogo.id) }
        }
    }
}
