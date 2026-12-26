import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Data em dd/mm/aaaa, com botão "Hoje" e um calendário (que também pula de ano em ano).
RowLayout {
    id: r
    property alias text: campo.text
    property alias campo: campo
    property bool invalido: false
    property string nomeLeitor: ""
    property bool comHoje: true
    signal confirmado(string valor)
    spacing: 6
    function definir(v) { campo.trocar(v); r.confirmado(v) }
    Campo {
        id: campo
        Layout.fillWidth: true
        placeholderText: "dd/mm/aaaa"
        invalido: r.invalido
        nomeLeitor: r.nomeLeitor ? r.nomeLeitor + ", dia, mês e ano" : ""
        inputMethodHints: Qt.ImhDate
        onEditingFinished: {
            var n = app.normalizeDate(text)
            if (n !== text) trocar(n)
            r.confirmado(text)
        }
    }
    Botao {
        compacto: true
        tipo: "fantasma"
        icone: "calendar"
        dica: "Escolher no calendário"
        onClicked: calendario.abrir()
    }
    Botao {
        visible: r.comHoje
        compacto: true
        tipo: "fantasma"
        text: "Hoje"
        onClicked: r.definir(app.today())
    }
    Popup {
        id: calendario
        y: r.height + 4
        x: Math.max(0, r.width - width)
        padding: 12
        property int mes: 0
        property int ano: 2026
        function abrir() {
            var p = (campo.text || app.today()).split("/")
            var d = p.length === 3 ? new Date(+p[2], +p[1] - 1, +p[0]) : new Date()
            if (isNaN(d.getTime())) d = new Date()
            mes = d.getMonth(); ano = d.getFullYear(); open()
        }
        function andar(meses) {
            var total = ano * 12 + mes + meses
            ano = Math.floor(total / 12)
            mes = total - ano * 12
        }
        background: Caixa { color: Tema.surface; radius: 14; border.width: 1; border.color: Tema.line2 }
        contentItem: ColumnLayout {
            spacing: 8
            RowLayout {
                spacing: 2
                Botao { compacto: true; tipo: "fantasma"; icone: "chevrons-left"; dica: "Ano anterior"; onClicked: calendario.andar(-12) }
                Botao { compacto: true; tipo: "fantasma"; icone: "chevron-left"; dica: "Mês anterior"; onClicked: calendario.andar(-1) }
                Rotulo {
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                    font.weight: Tema.peso(Font.Bold)
                    text: ["Janeiro","Fevereiro","Março","Abril","Maio","Junho","Julho","Agosto","Setembro","Outubro","Novembro","Dezembro"][calendario.mes] + " de " + calendario.ano
                }
                Botao { compacto: true; tipo: "fantasma"; icone: "chevron-right"; dica: "Mês seguinte"; onClicked: calendario.andar(1) }
                Botao { compacto: true; tipo: "fantasma"; icone: "chevrons-right"; dica: "Ano seguinte"; onClicked: calendario.andar(12) }
            }
            DayOfWeekRow {
                Layout.fillWidth: true
                locale: Qt.locale("pt_BR")
                delegate: Text {
                    required property string shortName
                    text: shortName.slice(0, 3)
                    color: Tema.muted
                    font.family: Tema.fonte
                    font.pixelSize: Tema.px(12)
                    horizontalAlignment: Text.AlignHCenter
                }
            }
            MonthGrid {
                id: grade
                month: calendario.mes
                year: calendario.ano
                locale: Qt.locale("pt_BR")
                Layout.fillWidth: true
                implicitWidth: 300
                delegate: Caixa {
                    required property var model
                    implicitWidth: 38
                    implicitHeight: 32
                    radius: 8
                    color: area.containsMouse ? Tema.surface3 : (model.today ? Tema.accentSoft : "transparent")
                    opacity: model.month === grade.month ? 1 : .35
                    Text {
                        anchors.centerIn: parent
                        text: parent.model.day
                        color: Tema.text
                        font.family: Tema.fonte
                        font.pixelSize: Tema.px(13)
                        font.weight: parent.model.today ? Tema.peso(Font.Bold) : Tema.peso(Font.Normal)
                    }
                    MouseArea {
                        id: area
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            var d = parent.model.date
                            var t = ("0" + d.getDate()).slice(-2) + "/" + ("0" + (d.getMonth() + 1)).slice(-2) + "/" + d.getFullYear()
                            calendario.close()
                            r.definir(t)
                        }
                    }
                }
            }
        }
    }
}
