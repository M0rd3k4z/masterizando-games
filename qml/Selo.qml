import QtQuick

// 100%: um troféu fino sobre a capa.
Caixa {
    id: selo
    property bool grande: false
    implicitWidth: grande ? 38 : 28
    implicitHeight: implicitWidth
    radius: implicitWidth / 2
    color: "#d9000000"
    Icone { anchors.centerIn: parent; nome: "trophy"; cor: Tema.text; tamanho: selo.grande ? 20 : 15 }
    HoverHandler { id: sobre }
    Loader { active: sobre.hovered; sourceComponent: Component { Dica { parent: selo; visible: true; text: "100% concluído" } } }
}
