import QtQuick
import QtQuick.Layouts

// Os campos de um jogo: console, gênero, datas, tempo, dificuldade, duração estimada...
// Usados na página do jogo (onde cada campo salva sozinho) e no cadastro de um jogo novo.
// Os campos mudam conforme a situação; um campo que já tem valor continua aparecendo.
ColumnLayout {
    id: f
    property string situacao: "backlog"
    property var jogo: ({})              // valores guardados (página do jogo); vazio no cadastro
    property var listas: ({ consoles: [], genres: [], types: {}, completions: [] })
    property var constantes: app.constants()
    property string interesse: ""
    property var mostrado: ({})          // o último valor que o app pôs em cada campo (para saber se a pessoa mexeu)
    property string generoDoSub: ""      // o gênero que valia quando o subgênero foi preenchido
    property alias inicio: inicio
    property alias fim: fim
    property alias consoleCampo: console_
    signal mudou(string campo, string valor)   // um campo foi confirmado com valor diferente do guardado
    spacing: 22
    readonly property bool naFila: situacao === "backlog" || situacao === "wishlist"
    readonly property bool larga: width > 700
    readonly property var nomes: ["console", "genre", "subgenre", "started_on", "finished_on", "playtime", "estimate",
                                  "difficulty", "completion", "drop_reason", "interest"]

    function tem(v) { return v !== undefined && v !== null && v !== "" && v !== 0 && v !== false }
    function aparece(campo, valor) {
        var lista = constantes.fieldStatuses[campo] || []
        return lista.indexOf(situacao) >= 0 || tem(valor)
    }
    // valor guardado de cada campo (com os nomes que o app.updateGame espera)
    function atual(campo) {
        switch (campo) {
        case "console": return jogo.console || ""
        case "genre": return jogo.genre || ""
        case "subgenre": return jogo.subgenre || ""
        case "started_on": return jogo.startedOn || ""
        case "finished_on": return jogo.finishedOn || ""
        case "playtime": return jogo.playtimeEdit || ""
        case "estimate": return jogo.estimateEdit || ""
        case "difficulty": return jogo.difficulty || ""
        case "completion": return jogo.completion || ""
        case "drop_reason": return jogo.dropReason || ""
        case "interest": return jogo.interest || ""
        }
        return ""
    }
    // o que está na tela agora
    function digitado(campo) {
        switch (campo) {
        case "console": return console_.text.trim()
        case "genre": return genero.text.trim()
        case "subgenre": return subgenero.text.trim()
        case "started_on": return inicio.text.trim()
        case "finished_on": return fim.text.trim()
        case "playtime": return tempo.text.trim()
        case "estimate": return estimativa.text.trim()
        case "difficulty": return dificuldade.valor
        case "completion": return condicao.text.trim()
        case "drop_reason": return motivo.text.trim()
        case "interest": return f.interesse
        }
        return ""
    }
    function confirmar(campo) {
        if (!jogo || !jogo.id) return
        var v = digitado(campo)
        if (v !== atual(campo)) mudou(campo, v)
    }
    // Mostra os valores guardados sem mexer no campo em que a pessoa está digitando. Um campo que só está com
    // o cursor (nada digitado ainda) acompanha: é o caso do subgênero logo depois de trocar o gênero com Tab.
    function preencher() {
        var pares = [[console_, "console"], [genero, "genre"], [subgenero, "subgenre"], [inicio.campo, "started_on"],
                     [fim.campo, "finished_on"], [tempo, "playtime"], [estimativa, "estimate"], [condicao, "completion"]]
        var m = {}
        pares.forEach(function(p) {
            var antes = f.mostrado[p[1]]
            var digitando = p[0].activeFocus && antes !== undefined && p[0].text !== antes
            if (digitando) { m[p[1]] = antes; return }
            p[0].text = f.atual(p[1])
            m[p[1]] = p[0].text
        })
        mostrado = m
        generoDoSub = genero.text.trim()
        if (!motivo.area.activeFocus) motivo.text = atual("drop_reason")
        dificuldade.selecionar(atual("difficulty"))
        interesse = atual("interest")
    }
    // O subgênero pertence ao gênero: trocou o gênero, o subgênero que não existe no novo sai da tela
    // (na página do jogo o app faz o mesmo ao gravar; no cadastro ainda não há nada gravado).
    function generoConfirmado() {
        var g = genero.text.trim()
        if (g === generoDoSub) return
        generoDoSub = g
        var lista = (listas.types && listas.types[g]) || []
        var s = subgenero.text.trim()
        if (s && lista.indexOf(s) < 0) {
            subgenero.text = ""
            var m = Object.assign({}, mostrado)
            m.subgenre = ""
            mostrado = m
        }
    }
    // campos digitados e ainda não gravados: {campo: valor}
    function pendentes() {
        var out = {}
        if (!jogo || !jogo.id) return out
        nomes.forEach(function(c) { var v = f.digitado(c); if (v !== f.atual(c)) out[c] = v })
        return out
    }
    // tudo o que está preenchido, para cadastrar um jogo novo
    function valores() {
        var d = { console: digitado("console"), genre: digitado("genre"), subgenre: digitado("subgenre") }
        ;["started_on", "finished_on", "playtime", "estimate", "difficulty", "completion", "drop_reason", "interest"].forEach(function(c) {
            if (f.aparece(c)) d[c] = f.digitado(c)
        })
        return d
    }
    function limpar(consoleMantido) {
        ;[genero, subgenero, inicio.campo, fim.campo, tempo, estimativa, condicao].forEach(function(c) { c.text = "" })
        mostrado = ({})
        generoDoSub = ""
        motivo.text = ""
        console_.text = consoleMantido || ""
        dificuldade.selecionar("")
        interesse = ""
    }

    Painel {
        Layout.fillWidth: true
        titulo: "Sobre o jogo"
        icone: "gamepad-2"
        GridLayout {
            Layout.fillWidth: true
            columns: Tema.celular ? 1 : (f.larga ? 3 : 2)
            columnSpacing: 16
            rowSpacing: 12
            ColumnLayout {
                Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.columnSpan: f.larga || Tema.celular ? 1 : 2; spacing: 6
                Rotulo { text: "Console"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
                CampoLista { nomeLeitor: "Console";
                    id: console_
                    Layout.fillWidth: true
                    placeholderText: "Escolha ou escreva"
                    opcoes: f.listas.consoles || []
                    onConfirmado: function(v) { f.confirmar("console") }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 6
                Rotulo { text: "Gênero"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
                CampoLista { nomeLeitor: "Gênero";
                    id: genero
                    Layout.fillWidth: true
                    placeholderText: "Escolha ou escreva"
                    opcoes: f.listas.genres || []
                    onConfirmado: function(v) { f.generoConfirmado(); f.confirmar("genre") }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 6
                Rotulo { text: "Subgênero"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
                CampoLista { nomeLeitor: "Subgênero";
                    id: subgenero
                    Layout.fillWidth: true
                    enabled: genero.escrito.trim() !== ""
                    placeholderText: enabled ? "Escolha ou escreva" : "Escolha o gênero antes"
                    opcoes: (f.listas.types && f.listas.types[genero.escrito.trim()]) || []
                    onConfirmado: function(v) { f.confirmar("subgenre") }
                }
            }
        }
    }

    Painel {
        Layout.fillWidth: true
        titulo: f.naFila ? "Para quando for jogar" : "Jogatina"
        icone: f.naFila ? "hourglass" : "clock"
        GridLayout {
            Layout.fillWidth: true
            columns: Tema.celular ? 1 : 2
            columnSpacing: 16
            rowSpacing: 12
            ColumnLayout {
                visible: f.aparece("started_on", f.jogo.startedOn)
                Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 6
                Rotulo { text: "Iniciado em"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
                CampoData { nomeLeitor: "Iniciado em"; id: inicio; Layout.fillWidth: true; onConfirmado: function(v) { f.confirmar("started_on") } }
            }
            ColumnLayout {
                visible: f.aparece("finished_on", f.jogo.finishedOn)
                Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 6
                Rotulo { text: f.situacao === "dropped" ? "Abandonado em" : "Finalizado em"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
                CampoData { id: fim; Layout.fillWidth: true; onConfirmado: function(v) { f.confirmar("finished_on") } }
            }
            ColumnLayout {
                visible: f.aparece("playtime", f.jogo.playtimeEdit)
                Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 6
                Rotulo { text: "Tempo jogado (horas : minutos : segundos)"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
                CampoTempo { nomeLeitor: "Tempo jogado";
                    id: tempo
                    Layout.fillWidth: true
                    onEditingFinished: f.confirmar("playtime")
                }
            }
            ColumnLayout {
                visible: f.aparece("difficulty", f.jogo.difficulty)
                Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 6
                Rotulo { text: "Dificuldade"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
                Lista { nomeLeitor: "Dificuldade";
                    id: dificuldade
                    Layout.fillWidth: true
                    model: [{ value: "", label: "—" }].concat(f.constantes.difficulties)
                    Component.onCompleted: selecionar(f.atual("difficulty"))
                    onEscolhido: function(v) { f.confirmar("difficulty") }
                }
            }
            ColumnLayout {
                visible: f.aparece("estimate", f.jogo.estimateEdit)
                Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 6
                Rotulo { text: "Duração estimada"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
                Campo { nomeLeitor: "Duração estimada";
                    id: estimativa
                    Layout.fillWidth: true
                    placeholderText: "Ex.: 12h ou 1h 30min"
                    onEditingFinished: f.confirmar("estimate")
                }
            }
            Rotulo {
                visible: f.naFila
                Layout.fillWidth: true; Layout.preferredWidth: 1
                Layout.alignment: Tema.celular ? Qt.AlignTop : Qt.AlignBottom
                Layout.topMargin: Tema.celular ? -6 : 0
                Layout.bottomMargin: 4
                wrapMode: Text.WordWrap
                elide: Text.ElideNone
                fraco: true
                font.pixelSize: Tema.px(13)
                text: "Quanto tempo o jogo deve levar. Ajuda a escolher o que jogar quando o tempo é curto."
            }
            ColumnLayout {
                visible: f.aparece("interest")
                Layout.fillWidth: true; Layout.columnSpan: Tema.celular ? 1 : 2; spacing: 6
                Rotulo { text: "Vontade de jogar"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
                Flow {
                    Layout.fillWidth: true
                    spacing: 12
                    Segmentos {
                        atual: f.interesse
                        opcoes: [{ key: "high", label: "Quero muito", icon: "flame" }, { key: "", label: "Quero jogar" },
                                 { key: "someday", label: "Talvez um dia", icon: "snowflake" }]
                        onEscolhido: function(k) { f.interesse = k; f.confirmar("interest") }
                    }
                    Rotulo {
                        height: 40
                        verticalAlignment: Text.AlignVCenter
                        fraco: true
                        font.pixelSize: Tema.px(13)
                        text: f.interesse === "someday" ? "Fica guardado, fora dos sorteios e dos totais da fila."
                              : (f.interesse === "high" ? "Tem mais chance em “O que jogar agora”." : "")
                    }
                }
            }
            ColumnLayout {
                visible: f.aparece("completion", f.jogo.completion)
                Layout.fillWidth: true; Layout.columnSpan: Tema.celular ? 1 : 2; spacing: 6
                Rotulo { text: "Condição de zeramento"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
                CampoLista { nomeLeitor: "Condição de zeramento";
                    id: condicao
                    Layout.fillWidth: true
                    placeholderText: "Ex.: Terminar a história, todas as fases…"
                    opcoes: f.listas.completions || []
                    onConfirmado: function(v) { f.confirmar("completion") }
                }
            }
            ColumnLayout {
                visible: f.aparece("drop_reason", f.jogo.dropReason)
                Layout.fillWidth: true; Layout.columnSpan: Tema.celular ? 1 : 2; spacing: 6
                Rotulo { text: "Por que abandonou"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
                AreaTexto { nomeLeitor: "Por que abandonou";
                    id: motivo
                    Layout.fillWidth: true
                    alturaMinima: 80
                    placeholderText: "O que fez você largar o jogo?"
                    onEditado: f.confirmar("drop_reason")
                }
            }
        }
    }
}
