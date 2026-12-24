import QtQuick
import QtQuick.Layouts

// Título de uma seção de página, com um detalhe ao lado e uma ação opcional à direita.
RowLayout {
    id: s
    property string titulo: ""
    property string detalhe: ""
    property string acao: ""
    property string iconeAcao: ""
    signal acionado()
    spacing: 12
    Rotulo { text: s.titulo; titulo: true; font.pixelSize: 21; font.weight: Font.Bold }
    Rotulo { text: s.detalhe; fraco: true; font.pixelSize: 14; Layout.fillWidth: true; Layout.topMargin: 4 }
    Botao { visible: s.acao !== ""; text: s.acao; icone: s.iconeAcao; compacto: true; tipo: "fantasma"; onClicked: s.acionado() }
}
