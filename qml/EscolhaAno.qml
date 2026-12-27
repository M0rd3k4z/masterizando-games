import QtQuick

// A escolha do ano. Com até cinco opções, lado a lado; com mais, numa lista. Só aparece quando há o que escolher.
Item {
    id: e
    property var anos: []                // ["2027", "2026", ...]
    property string atual: ""
    property bool comTodos: false
    signal escolhido(string ano)
    readonly property var opcoes: anos.map(function(a) { return { key: a, label: a, value: a } })
                                      .concat(comTodos ? [{ key: "todos", label: "Todos", value: "todos" }] : [])
    readonly property bool emLista: opcoes.length > 5
    visible: anos.length > 1
    implicitWidth: emLista ? 130 : lado.implicitWidth
    implicitHeight: 36
    Segmentos { id: lado; visible: !e.emLista; compacto: true; atual: e.atual; opcoes: e.opcoes; onEscolhido: function(k) { e.escolhido(k) } }
    Lista {
        visible: e.emLista
        width: 130; implicitHeight: 36
        model: e.opcoes
        onModelChanged: selecionar(e.atual)
        onEscolhido: function(v) { e.escolhido(v) }
    }
}
