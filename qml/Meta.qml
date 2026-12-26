import QtQuick
import QtQuick.Layouts

// Meta do ano: quantos jogos zerar. É opcional e ninguém cobra.
Janela {
    id: m
    property int atual: 0
    largura: 440
    titulo: "Meta de " + new Date().getFullYear()
    subtitulo: "Quantos jogos você quer zerar este ano? A meta é só um norte: dá para mudar ou tirar quando quiser."
    function abrir(valor) { atual = valor || 0; campo.text = atual > 0 ? String(atual) : ""; open() }
    function salvar(texto) {
        var r = app.setGoal(texto)
        if (r.error) { Nav.toast("error", r.error); return }
        close()
    }
    onOpened: if (!Tema.toque) { campo.forceActiveFocus(); campo.selectAll() }
    RowLayout {
        Layout.fillWidth: true
        spacing: 10
        Campo {
            id: campo
            Layout.preferredWidth: 110
            placeholderText: "Ex.: 12"
            inputMethodHints: Qt.ImhDigitsOnly
            validator: IntValidator { bottom: 0; top: 999 }
            horizontalAlignment: TextInput.AlignHCenter
            font.pixelSize: Tema.px(18)
            font.weight: Tema.peso(Font.Bold)
            onAccepted: m.salvar(text)
        }
        Rotulo { text: "jogos zerados no ano"; color: Tema.text2; Layout.fillWidth: true }
    }
    RowLayout {
        Layout.fillWidth: true
        Layout.topMargin: 4
        Botao { visible: m.atual > 0; text: "Ficar sem meta"; tipo: "fantasma"; onClicked: m.salvar("") }
        Item { Layout.fillWidth: true }
        Botao { text: "Cancelar"; tipo: "fantasma"; onClicked: m.close() }
        Botao { text: "Salvar meta"; icone: "target"; tipo: "primario"; onClicked: m.salvar(campo.text) }
    }
}
