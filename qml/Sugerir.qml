import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// "O que jogar agora": sorteia um jogo da fila (ou um que você já começou), com peso para
// os Próximos e para o que você marcou como "quero muito".
Janela {
    id: s
    largura: 700
    titulo: "O que jogar agora"
    subtitulo: "Um sorteio entre os seus jogos. Os Próximos e os que você quer muito têm mais chance."
    property var opcoes: ({ counts: { backlog: 0, playing: 0, wishlist: 0 }, genres: [] })
    property string faixa: ""
    property var fontes: ["backlog", "playing"]
    property var sugestao: null       // { game, why, pool } ou { empty: true }
    property var vistos: []

    function abrir() {
        var o = app.suggestOptions()
        if (!o.error) opcoes = o
        genero.model = [{ value: "", label: "Qualquer gênero" }].concat(opcoes.genres.map(function(g) { return { value: g, label: g } }))
        genero.selecionar("")
        vistos = []
        sortear()
        open()
    }
    function sortear() {
        var r = app.suggest({ band: faixa, genre: genero.valor, sources: fontes, exclude: vistos })
        if (r.error) { Nav.toast("error", r.error); return }
        sugestao = r
        if (r.game) vistos = (r.restarted ? [] : vistos).concat([r.game.id])
    }
    function recomecar() { vistos = []; sortear() }
    function alternar(fonte) {
        var f = fontes.slice()
        var i = f.indexOf(fonte)
        if (i >= 0) { if (f.length > 1) f.splice(i, 1) } else f.push(fonte)
        fontes = f
        recomecar()
    }

    Flow {
        Layout.fillWidth: true
        spacing: 10
        Segmentos {
            compacto: true
            atual: s.faixa
            opcoes: [{ key: "", label: "Qualquer duração" }, { key: "curto", label: "Curto", dica: "Até 10 horas" },
                     { key: "medio", label: "Médio", dica: "De 10 a 30 horas" }, { key: "longo", label: "Longo", dica: "Mais de 30 horas" }]
            onEscolhido: function(k) { s.faixa = k; s.recomecar() }
        }
        Lista { id: genero; width: 200; implicitHeight: 36; onEscolhido: function(v) { s.recomecar() } }
    }
    Flow {
        Layout.fillWidth: true
        spacing: 8
        Repeater {
            model: [{ key: "backlog", label: "Na fila" }, { key: "playing", label: "Jogando" }, { key: "wishlist", label: "Lista de desejos" }]
            Caixa {
                id: fonte
                required property var modelData
                readonly property bool marcada: s.fontes.indexOf(modelData.key) >= 0
                implicitWidth: linhaFonte.implicitWidth + 24
                implicitHeight: 32
                radius: 16
                color: marcada ? Tema.accentSoft : (areaFonte.containsMouse ? Tema.surface3 : Tema.surface2)
                border.width: 1
                border.color: marcada ? Tema.accent : Tema.line
                Row {
                    id: linhaFonte
                    anchors.centerIn: parent
                    spacing: 6
                    Icone { nome: fonte.marcada ? "check" : "plus"; cor: fonte.marcada ? Tema.accent : Tema.muted; tamanho: 14; anchors.verticalCenter: parent.verticalCenter }
                    Text { text: fonte.modelData.label + " (" + (s.opcoes.counts[fonte.modelData.key] || 0) + ")"; color: Tema.text
                           font.family: Tema.fonte; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold); anchors.verticalCenter: parent.verticalCenter }
                }
                Clique { id: areaFonte; nome: fonte.modelData.label; raio: 17; marcavel: true; marcado: fonte.marcada; onClicked: s.alternar(fonte.modelData.key) }
            }
        }
    }

    Rectangle { Layout.fillWidth: true; height: 1; color: Tema.line }

    // O sorteado
    RowLayout {
        visible: !!s.sugestao && !!s.sugestao.game
        Layout.fillWidth: true
        spacing: 22
        Capa {
            Layout.preferredWidth: Tema.celular ? 110 : 150
            Layout.preferredHeight: Tema.celular ? 165 : 225
            url: s.sugestao && s.sugestao.game ? s.sugestao.game.cover : ""
            nome: s.sugestao && s.sugestao.game ? s.sugestao.game.name : ""
            corBase: s.sugestao && s.sugestao.game ? (s.sugestao.game.consoleColor || Tema.surface3) : Tema.surface3
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignVCenter
            spacing: 10
            Rotulo {
                Layout.fillWidth: true
                text: s.sugestao && s.sugestao.game ? s.sugestao.game.name : ""
                titulo: true
                font.pixelSize: Tema.px(26)
                font.weight: Tema.peso(Font.ExtraBold)
                wrapMode: Text.WordWrap
                maximumLineCount: 3
            }
            Flow {
                Layout.fillWidth: true
                spacing: 8
                Etiqueta2 { texto: s.sugestao && s.sugestao.game ? s.sugestao.game.console : ""
                            fundo: s.sugestao && s.sugestao.game && s.sugestao.game.consoleColor ? s.sugestao.game.consoleColor : Tema.surface3
                            tinta: app.inkOn(s.sugestao && s.sugestao.game ? s.sugestao.game.consoleColor : "") }
                Rotulo { visible: text !== ""; height: 24; verticalAlignment: Text.AlignVCenter; color: Tema.text2; font.pixelSize: Tema.px(14)
                         text: s.sugestao && s.sugestao.game ? (s.sugestao.game.genre + (s.sugestao.game.subgenre ? " › " + s.sugestao.game.subgenre : "")) : "" }
                Rotulo { visible: text !== ""; height: 24; verticalAlignment: Text.AlignVCenter; color: Tema.text2; font.pixelSize: Tema.px(14)
                         text: s.sugestao && s.sugestao.game ? (s.sugestao.game.status === "playing" && s.sugestao.game.remaining ? s.sugestao.game.remaining : s.sugestao.game.estimate) : "" }
            }
            Rotulo { Layout.fillWidth: true; wrapMode: Text.WordWrap; elide: Text.ElideNone; color: Tema.text2
                     text: s.sugestao ? (s.sugestao.why || "") : "" }
            Rotulo { Layout.fillWidth: true; fraco: true; font.pixelSize: Tema.px(13)
                     text: s.sugestao && s.sugestao.pool ? (s.sugestao.pool === 1 ? "É o único que combina com essas escolhas."
                           : s.sugestao.pool + " jogos combinam com essas escolhas.") : "" }
            // Flow (e não uma linha fixa): com letras maiores ou janela estreita, o último botão desce
            // para a linha de baixo em vez de sair da janela.
            Flow {
                Layout.fillWidth: true
                Layout.topMargin: 6
                spacing: 10
                Botao {
                    visible: !!s.sugestao && !!s.sugestao.game && s.sugestao.game.status !== "playing"
                    text: "Começar a jogar"
                    icone: "play"
                    tipo: "primario"
                    onClicked: { var id = s.sugestao.game.id; s.close(); var r = app.quickStatus(id, "playing"); if (r.error) Nav.toast("error", r.error); else Nav.openGame(id) }
                }
                Botao {
                    text: "Abrir o jogo"
                    icone: "external-link"
                    tipo: s.sugestao && s.sugestao.game && s.sugestao.game.status === "playing" ? "primario" : "secundario"
                    onClicked: { var id = s.sugestao.game.id; s.close(); Nav.openGame(id) }
                }
                Botao { visible: !!s.sugestao && s.sugestao.pool > 1; text: "Sortear outro"; icone: "shuffle"; onClicked: s.sortear() }
            }
        }
    }
    // Ninguém serve
    ColumnLayout {
        visible: !!s.sugestao && !!s.sugestao.empty
        Layout.fillWidth: true
        Layout.topMargin: 10
        Layout.bottomMargin: 10
        spacing: 8
        Icone { Layout.alignment: Qt.AlignHCenter; nome: "dices"; cor: Tema.muted; tamanho: 34 }
        Rotulo { Layout.alignment: Qt.AlignHCenter; text: "Nenhum jogo combina com essas escolhas"; font.weight: Tema.peso(Font.Bold); font.pixelSize: Tema.px(17) }
        Rotulo {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            elide: Text.ElideNone
            fraco: true
            text: s.faixa !== "" ? "O filtro de duração só encontra jogos que têm duração estimada. Tire o filtro ou anote a estimativa nos jogos da fila."
                                 : "Coloque jogos na fila (situação “Na fila”) para ter o que sortear."
        }
    }
}
