import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Tempo exato em três campos: horas : minutos : segundos. `text` junta os três ("1:23:45"; vazio quando não há tempo).
FocusScope {
    id: t
    property string text: ""
    property bool grande: false          // números maiores, com o nome de cada campo em cima
    property bool juntando: false
    property string nomeLeitor: ""
    signal editingFinished()             // saiu dos três campos ou apertou Enter
    signal enter()
    implicitWidth: linha.implicitWidth
    implicitHeight: linha.implicitHeight

    function partes() { return { h: horas.campo.text, m: minutos.campo.text, s: segundos.campo.text } }
    function comecar() { horas.campo.forceActiveFocus() }
    function dois(v) { return ("0" + (v || "0")).slice(-Math.max(2, v.length)) }
    function juntar() {
        var p = partes()
        juntando = true
        text = +p.h || +p.m || +p.s ? (p.h || "0") + ":" + dois(p.m) + ":" + dois(p.s) : ""
        juntando = false
    }
    function separar() {
        if (juntando) return
        var p = text === "" ? ["", "", ""] : text.split(":")
        horas.campo.text = p[0] || ""
        minutos.campo.text = p[1] || ""
        segundos.campo.text = p[2] || ""
    }
    onTextChanged: separar()
    onActiveFocusChanged: if (!activeFocus) editingFinished()

    component Parte: ColumnLayout {
        id: parte
        property string nome: ""
        property string nomeCurto: ""
        property int digitos: 2
        property var seguinte: null
        property alias campo: caixa
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        spacing: 4
        Rotulo { visible: t.grande; text: parte.nome; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold); Layout.alignment: Qt.AlignHCenter }
        Campo {
            id: caixa
            Layout.fillWidth: true
            Layout.minimumWidth: 44
            implicitHeight: t.grande ? 58 : 40
            font.pixelSize: t.grande ? 26 : Tema.tTexto
            font.weight: t.grande ? Tema.peso(Font.Bold) : Tema.peso(Font.Normal)
            horizontalAlignment: TextInput.AlignHCenter
            leftPadding: 4
            rightPadding: 4
            placeholderText: t.grande ? "0" : parte.nomeCurto
            inputMethodHints: Qt.ImhDigitsOnly
            validator: RegularExpressionValidator { regularExpression: parte.digitos === 2 ? /[0-9]{0,2}/ : /[0-9]{0,5}/ }
            invalido: parte.digitos === 2 && +text > 59
            nomeLeitor: (t.nomeLeitor ? t.nomeLeitor + ", " : "") + parte.nome.toLowerCase()
            onTextEdited: t.juntar()
            onActiveFocusChanged: if (activeFocus) selectAll()
            onAccepted: { t.editingFinished(); t.enter() }
            // quem digita "1:23:45" direto passa de um campo para o outro nos dois-pontos
            Keys.onPressed: function(event) {
                if (event.text === ":" && parte.seguinte) { parte.seguinte.forceActiveFocus(); event.accepted = true }
            }
        }
    }
    component Pontos: Rotulo {
        text: ":"
        fraco: true
        font.pixelSize: Tema.px(t.grande ? 26 : 17)
        font.weight: Tema.peso(Font.Bold)
        Layout.alignment: Qt.AlignBottom
        Layout.bottomMargin: t.grande ? 13 : 9
    }
    RowLayout {
        id: linha
        anchors.fill: parent
        spacing: 6
        Parte { id: horas; objectName: "horas"; nome: "Horas"; nomeCurto: "horas"; digitos: 5; seguinte: minutos.campo; campo.focus: true }
        Pontos {}
        Parte { id: minutos; objectName: "minutos"; nome: "Minutos"; nomeCurto: "min"; seguinte: segundos.campo }
        Pontos {}
        Parte { id: segundos; objectName: "segundos"; nome: "Segundos"; nomeCurto: "seg" }
    }
}
