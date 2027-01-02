import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Página de um jogo. Abre para leitura; "Editar" mostra os campos, e tudo se salva sozinho (ao sair de cada campo, depois de uma pausa na
// digitação e, por garantia, antes de trocar de tela ou fechar a janela).
Item {
    id: pagina
    // Fixado ao abrir. Não pode acompanhar Nav.params: ao navegar, os parâmetros mudam antes de esta tela
    // sair, e o texto que ainda não foi salvo seria gravado no jogo errado (ou em nenhum).
    property int jogoId: 0
    property var jogo: ({ replays: [], history: [], sessions: [] })
    property var nav: ({})
    property var listas: ({ consoles: [], genres: [], types: {}, completions: [] })
    property var constantes: app.constants()
    property bool detalhes: false        // histórico, rejogadas e favoritos, quando a pessoa pede
    property bool editando: false        // campos à mostra
    property bool salvo: false
    property bool salvando: false
    readonly property bool encerrado: jogo.status === "endless" && !!jogo.finishedOn
    readonly property bool naFila: jogo.status === "backlog" || jogo.status === "wishlist"
    readonly property bool larga: conteudo.width >= 980
    focus: true

    function carregar() {
        var r = app.game(jogoId)
        if (r.error) { Nav.toast("error", r.error); Nav.replace(Nav.inicio, {}); return }
        jogo = r
        nav = app.neighbors(Nav.comAno(), jogoId)
        listas = app.taxonomy()
        preencher()
    }
    // outra tela (ou uma janela) mexeu neste jogo: mostra os dados novos sem perder o que está sendo digitado
    function atualizar() {
        var r = app.game(jogoId)
        if (r.error) return
        jogo = r
        preencher()
    }
    function preencher() {
        if (!titulo.activeFocus) titulo.text = jogo.name || ""
        if (!opiniao.area.activeFocus) opiniao.text = jogo.review || ""
        if (!dataCem.campo.activeFocus) dataCem.text = jogo.hundredOn || ""
        campos.preencher()
    }
    function aparece(campo, valor) {
        var lista = constantes.fieldStatuses[campo] || []
        return lista.indexOf(jogo.status) >= 0 || (valor !== undefined && valor !== "" && valor !== 0 && valor !== false)
    }
    function salvar(novos) {
        if (!jogo || !jogo.id) return false
        salvando = true
        var r = app.updateGame(jogoId, novos)
        salvando = false
        if (r.error) { Nav.toast("error", r.error); atualizar(); return false }
        jogo = r.game
        if (r.created && r.created.length) listas = app.taxonomy()
        preencher()
        if (r.auto && r.auto.length) Nav.toast("info", "Data de " + r.auto.join(" e ") + " preenchida com hoje.")
        salvo = true
        avisoSalvo.restart()
        return true
    }
    function salvarSeMudou(campo, valor, atual) {
        if ((valor || "") !== (atual || "")) { var o = {}; o[campo] = valor; salvar(o) }
    }
    function nomeDigitado() { return titulo.text.replace(/\s+/g, " ").trim() }
    function editar(campo) {
        editando = true
        rolagem.contentItem.contentY = 0
        if (campo) Qt.callLater(function() { campo.forceActiveFocus(Qt.TabFocusReason) })
        else pagina.forceActiveFocus()
    }
    // "Pronto": se algum campo tem um valor que não vale, continua editando para a pessoa corrigir.
    function terminar() {
        if (!descarregar()) return
        editando = false
        pagina.forceActiveFocus()
        rolagem.contentItem.contentY = 0
        atualizar()
    }
    // Chamado pela janela antes de trocar de tela e ao fechar: grava o que foi digitado e ainda não foi salvo.
    // Devolve se deu tudo certo.
    function descarregar() {
        if (!jogo || !jogo.id) return true
        var certo = true
        var p = campos.pendentes()
        var nome = nomeDigitado()
        if (nome !== "" && nome !== jogo.name) p.name = nome
        if (opiniao.text.trim() !== (jogo.review || "")) p.review = opiniao.text.trim()
        if (jogo.hundred && dataCem.text.trim() !== (jogo.hundredOn || "")) p.hundred_on = dataCem.text.trim()
        salvando = true
        for (var c in p) {
            var o = {}
            o[c] = p[c]
            var r = app.updateGame(jogoId, o)
            if (r.error) { certo = false; Nav.toast("error", r.error) } else jogo = r.game
        }
        salvando = false
        return certo
    }
    function trocarCapa(fonte) {
        salvando = true
        var r = app.setCover(jogoId, fonte)
        salvando = false
        if (r && r.error) Nav.toast("error", r.error)
        else if (r && r.url) atualizar()
    }
    function fila(colocar) {
        salvando = true
        var r = colocar ? app.queueAdd(jogoId) : app.queueRemove(jogoId)
        salvando = false
        if (r.error) Nav.toast("error", r.error)
        atualizar()
    }
    function ir(id) { if (id) Nav.replace("game", { id: id, editar: editando }) }
    function digitando() {
        var w = pagina.Window.window
        return !!w && !!w.activeFocusItem && w.activeFocusItem.hasOwnProperty("cursorPosition")
    }
    function periodo(r) {
        var datas = r.startedOn && r.finishedOn && r.startedOn !== r.finishedOn ? r.startedOn + " a " + r.finishedOn
                    : (r.finishedOn || r.startedOn || "Sem data")
        var extras = [r.playtime, r.console].filter(function(x) { return !!x })
        return datas + (extras.length ? ", " + extras.join(", ") : "")
    }

    Component.onCompleted: { jogoId = Nav.params.id || 0; editando = !!Nav.params.editar; carregar() }
    Connections { target: app; function onDataChanged() { if (!pagina.salvando) pagina.atualizar() } }
    Timer { id: avisoSalvo; interval: 2200; onTriggered: pagina.salvo = false }

    Keys.onLeftPressed: pagina.ir(pagina.nav.prev)
    Keys.onRightPressed: pagina.ir(pagina.nav.next)
    Keys.onEscapePressed: { if (pagina.digitando()) pagina.forceActiveFocus(); else if (pagina.editando) pagina.terminar(); else Nav.back() }
    Keys.onPressed: function(event) {
        if (event.matches(StandardKey.Paste)) { pagina.trocarCapa("colar"); event.accepted = true }
        else if (event.key === Qt.Key_E && !event.modifiers && !pagina.digitando()) {
            if (pagina.editando) pagina.terminar(); else pagina.editar(null)
            event.accepted = true
        }
    }
    function contem(item) {
        while (item) { if (item === pagina) return true; item = item.parent }
        return false
    }
    Connections {
        target: Nav
        function onPasteCover() { if (pagina.contem(pagina.Window.activeFocusItem)) pagina.trocarCapa("colar") }
    }

    ScrollView {
        id: rolagem
        anchors.fill: parent
        contentWidth: availableWidth
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

        Item {
            width: rolagem.availableWidth
            implicitHeight: conteudo.implicitHeight + 60

            ColumnLayout {
                id: conteudo
                anchors.horizontalCenter: parent.horizontalCenter
                width: Math.min(parent.width - Tema.margem * 2, Tema.larguraMax)
                y: 18
                spacing: 22

                // Voltar e Anterior/Próximo
                RowLayout {
                    Layout.fillWidth: true
                    Botao { text: ""; icone: "arrow-left"; tipo: "fantasma"; dica: "Voltar (Esc)"; onClicked: Nav.back() }
                    Item { Layout.fillWidth: true }
                    Botao { text: ""; tipo: "fantasma"; icone: "chevron-left"; compacto: true; enabled: !!pagina.nav.prev
                            dica: pagina.nav.prevName ? "Anterior: " + pagina.nav.prevName : ""; onClicked: pagina.ir(pagina.nav.prev) }
                    Botao { text: ""; tipo: "fantasma"; icone: "chevron-right"; compacto: true; enabled: !!pagina.nav.next
                            dica: pagina.nav.nextName ? "Próximo: " + pagina.nav.nextName : ""; onClicked: pagina.ir(pagina.nav.next) }
                }

                // ---------------- Capa e dados principais ----------------
                Linha {
                    Layout.fillWidth: true
                    spacing: 56; Layout.topMargin: 30
                    ColumnLayout {
                        Layout.alignment: Qt.AlignTop
                        Layout.preferredWidth: capaGrande.larga
                        Layout.maximumWidth: capaGrande.larga
                        spacing: 10
                        Capa {
                            id: capaGrande
                            readonly property int larga: 320
                            Layout.preferredWidth: larga
                            Layout.preferredHeight: larga * 1.5
                            url: pagina.jogo.cover || ""
                            nome: pagina.jogo.name || ""
                            detalhe: pagina.jogo.console || ""
                            corBase: pagina.jogo.consoleColor || Tema.surface3
                            cem: !!pagina.jogo.hundred
                            seloGrande: true
                            raio: 14
                            DropArea {
                                id: soltar
                                anchors.fill: parent
                                onDropped: function(drop) { if (drop.hasUrls) pagina.trocarCapa(drop.urls[0].toString()) }
                            }
                            Caixa {
                                anchors.fill: parent
                                radius: 14
                                visible: soltar.containsDrag
                                color: Tema.alfa(Tema.accent, .25)
                                border.width: 3
                                border.color: Tema.accent
                                Rotulo { anchors.centerIn: parent; text: "Solte a imagem aqui"; font.weight: Tema.peso(Font.Bold) }
                            }
                        }
                        RowLayout {
                            visible: pagina.editando || !pagina.jogo.cover
                            Layout.fillWidth: true
                            spacing: 6
                            Botao { Layout.fillWidth: true; compacto: true; icone: "image-plus"; text: pagina.jogo.cover ? "Trocar capa" : "Escolher capa"
                                    dica: "Também dá para arrastar uma imagem para a capa ou colar com Ctrl+V"; onClicked: pagina.trocarCapa("arquivo") }
                            Botao { compacto: true; icone: "trash-2"; tipo: "fantasma"; dica: "Remover a capa"; visible: !!pagina.jogo.cover
                                    onClicked: { pagina.salvando = true; app.removeCover(pagina.jogoId); pagina.salvando = false; pagina.atualizar() } }
                        }
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignTop
                        spacing: 14
                        // Nome, com Editar ou Pronto ao lado
                        RowLayout {
                            visible: !pagina.editando
                            Layout.fillWidth: true
                            spacing: 14
                            Rotulo {
                                Layout.fillWidth: true
                                text: pagina.jogo.name || ""
                                titulo: true
                                font.pixelSize: 48
                                font.weight: Tema.fino
                                wrapMode: Text.Wrap
                                elide: Text.ElideNone
                            }
                            Botao { Layout.alignment: Qt.AlignTop; text: ""; tipo: "fantasma"; icone: "pencil"; dica: "Editar os dados deste jogo (E)"; onClicked: pagina.editar(null) }
                        }
                        RowLayout {
                            visible: pagina.editando
                            Layout.fillWidth: true
                            Rotulo { Layout.fillWidth: true; fraco: true; font.pixelSize: Tema.px(14); text: "Cada mudança se salva sozinha." }
                            Botao { text: "Pronto"; icone: "check"; tipo: "primario"; dica: "Voltar à leitura (Esc)"; onClicked: pagina.terminar() }
                        }
                        // Nome do jogo: clique para renomear (quebra em várias linhas quando é comprido)
                        TextArea {
                            id: titulo
                            visible: pagina.editando
                            Layout.fillWidth: true
                            Layout.leftMargin: -8
                            font.family: Tema.fonteTitulo
                            font.variableAxes: Tema.eixosTitulo
                            font.pixelSize: Tema.px(34)
                            font.weight: Tema.peso(Font.ExtraBold)
                            color: Tema.text
                            selectionColor: Tema.accent
                            selectedTextColor: Tema.accentInk
                            wrapMode: TextArea.Wrap
                            leftPadding: 8
                            rightPadding: 8
                            topPadding: 2
                            bottomPadding: 2
                            hoverEnabled: true
                            selectByMouse: true
                            background: Caixa {
                                radius: 10
                                color: titulo.activeFocus ? Tema.surface2 : "transparent"
                                border.width: titulo.activeFocus ? 2 : (titulo.hovered ? 1 : 0)
                                border.color: titulo.activeFocus ? Tema.accent : Tema.line2
                            }
                            function confirmar() {
                                var v = pagina.nomeDigitado()
                                if (!v) { text = pagina.jogo.name || ""; return }
                                if (v !== text) text = v
                                pagina.salvarSeMudou("name", v, pagina.jogo.name)
                            }
                            onActiveFocusChanged: if (!activeFocus) confirmar()
                            Accessible.name: "Nome do jogo"
                            Keys.onTabPressed: nextItemInFocusChain(true).forceActiveFocus(Qt.TabFocusReason)
                            Keys.onBacktabPressed: nextItemInFocusChain(false).forceActiveFocus(Qt.BacktabFocusReason)
                            Keys.onReturnPressed: pagina.forceActiveFocus()
                            Keys.onEnterPressed: pagina.forceActiveFocus()
                            Keys.onEscapePressed: { text = pagina.jogo.name || ""; pagina.forceActiveFocus() }
                            Keys.onPressed: function(event) {
                                if (event.matches(StandardKey.Paste) && app.clipboardHasCover()) { event.accepted = true; pagina.trocarCapa("colar") }
                            }
                            Loader {
                                active: titulo.hovered && !titulo.activeFocus
                                sourceComponent: Component { Dica { parent: titulo; visible: true; delay: 700; text: "Clique para mudar o nome" } }
                            }
                        }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 8
                            Etiqueta2 { texto: pagina.jogo.console || ""; fundo: pagina.jogo.consoleColor || Tema.surface3; tinta: app.inkOn(pagina.jogo.consoleColor || "") }
                            Rotulo {
                                visible: !!pagina.jogo.genre
                                text: (pagina.jogo.genre || "") + (pagina.jogo.subgenre ? " › " + pagina.jogo.subgenre : "")
                                color: Tema.text2; font.pixelSize: Tema.px(14); height: 24; verticalAlignment: Text.AlignVCenter
                            }
                        }
                        Flow {
                            visible: pagina.editando || pagina.jogo.status !== "playing"
                            Layout.fillWidth: true
                            spacing: 10
                            Caixa {
                                visible: !pagina.editando
                                height: 28; radius: 14; width: linhaSituacao.implicitWidth + 24
                                readonly property color cor: Tema.statusColor(pagina.jogo.status || "backlog")
                                color: Tema.alfa(cor, .18)
                                border.width: 1; border.color: cor
                                Row {
                                    id: linhaSituacao
                                    anchors.centerIn: parent
                                    spacing: 7
                                    Rectangle { width: 9; height: 9; radius: 0; color: Tema.statusColor(pagina.jogo.status || "backlog"); anchors.verticalCenter: parent.verticalCenter }
                                    Rotulo { text: pagina.jogo.statusLabel || ""; font.pixelSize: Tema.px(14); font.weight: Tema.peso(Font.Bold); anchors.verticalCenter: parent.verticalCenter }
                                }
                            }
                            Nota { visible: !pagina.editando && pagina.jogo.score > 0; height: 28; pequena: false; jogo: pagina.jogo }
                            Botao {
                                visible: !pagina.editando && !pagina.jogo.score && pagina.aparece("score")
                                height: 28; compacto: true; tipo: "fantasma"; icone: "star"; text: "Dar uma nota"
                                onClicked: pagina.editar(null)
                            }
                            Row {
                                visible: !pagina.editando && !!pagina.jogo.hundred
                                height: 28
                                spacing: 7
                                Selo { anchors.verticalCenter: parent.verticalCenter }
                                Rotulo { visible: !!pagina.jogo.hundredOn; text: "em " + (pagina.jogo.hundredOn || ""); fraco: true; font.pixelSize: Tema.px(13); anchors.verticalCenter: parent.verticalCenter }
                            }
                            Caixa {
                                visible: pagina.jogo.topPosition > 0
                                height: 28; radius: 8; width: favTxt.implicitWidth + 16
                                color: Tema.alfa(Tema.gold, .16); border.width: 1; border.color: Tema.alfa(Tema.gold, .5)
                                Text { id: favTxt; anchors.centerIn: parent; text: pagina.jogo.topPosition + "º nos favoritos"; color: Tema.goldText; font.family: Tema.fonte; font.pixelSize: Tema.px(12); font.weight: Tema.peso(Font.Bold) }
                                Clique { nome: "Abrir os favoritos"; raio: 7; onClicked: Nav.go("favorites", {}) }
                            }
                            Caixa {
                                visible: pagina.jogo.queuePos > 0
                                height: 28; radius: 8; width: filaTxt.implicitWidth + 16
                                color: Tema.accentSoft; border.width: 1; border.color: Tema.alfa(Tema.accent, .5)
                                Text { id: filaTxt; anchors.centerIn: parent; text: pagina.jogo.queuePos + "º dos próximos"; color: Tema.accent; font.family: Tema.fonte; font.pixelSize: Tema.px(12); font.weight: Tema.peso(Font.Bold) }
                            }
                            Row {
                                visible: !!pagina.jogo.idle
                                height: 28
                                spacing: 5
                                Icone { nome: "circle-pause"; cor: Tema.warn; tamanho: 15; anchors.verticalCenter: parent.verticalCenter }
                                Rotulo { text: pagina.jogo.idle || ""; color: Tema.warn; font.pixelSize: Tema.px(14); anchors.verticalCenter: parent.verticalCenter }
                            }
                        }
                        Situacoes {
                            visible: pagina.editando
                            Layout.fillWidth: true
                            lista: pagina.constantes.statuses
                            atual: pagina.jogo.status || ""
                            onEscolhida: function(k) { if (k !== pagina.jogo.status) pagina.salvar({ status: k }) }
                        }

                        // ---- Jogando: progresso e "Zerei" ----
                        Linha {
                            visible: pagina.jogo.status === "playing"
                            Layout.fillWidth: true
                            Layout.topMargin: 4
                            spacing: 18
                            Botao { text: "Zerado"; icone: "flag"; tipo: "contorno"; dica: "Marcar como zerado, com nota e data"; onClicked: { pagina.descarregar(); Nav.askFinish(pagina.jogoId) } }
                            Botao { text: "Dropar"; icone: "circle-x"; dica: "Parar de jogar e anotar o motivo"; onClicked: { pagina.descarregar(); Nav.askDrop(pagina.jogoId) } }
                            ColumnLayout {
                                visible: pagina.jogo.progress >= 0 || !!pagina.jogo.remaining
                                Layout.fillWidth: true
                                Layout.maximumWidth: 380
                                spacing: 5
                                Rectangle {
                                    visible: pagina.jogo.progress >= 0
                                    Layout.fillWidth: true
                                    height: 6
                                    radius: 0
                                    color: Tema.surface3
                                    Rectangle { width: parent.width * Math.min(100, pagina.jogo.progress || 0) / 100; height: parent.height; radius: 0; color: Tema.accent }
                                }
                                Rotulo {
                                    Layout.fillWidth: true
                                    fraco: true
                                    font.pixelSize: Tema.px(13)
                                    text: pagina.jogo.progress >= 0 ? (pagina.jogo.progress + "% da estimativa, " + pagina.jogo.remaining) : (pagina.jogo.remaining || "")
                                }
                            }
                        }

                        // ---- Infinito: finalizar, ou voltar a jogar ----
                        Botao {
                            visible: pagina.jogo.status === "endless"
                            Layout.topMargin: 4
                            text: pagina.encerrado ? "Voltar a jogar" : "Finalizar"
                            icone: pagina.encerrado ? "rotate-ccw" : "circle-check"
                            tipo: pagina.encerrado ? "secundario" : "contorno"
                            dica: pagina.encerrado ? "Tirar a data do fim: ele volta para o Início" : "Parei de jogar: guardar no ano em que terminou"
                            onClicked: { if (pagina.encerrado) pagina.salvar({ finished_on: "" }); else { pagina.descarregar(); Nav.askEnd(pagina.jogoId) } }
                        }

                        // ---- Jogando (ou de volta a um zerado): cronômetro ----
                        Rotulo { visible: pagina.jogo.status === "played" && !pagina.editando; Layout.topMargin: 6; text: "Continua jogando? Anote o pós-zeramento."; fraco: true; font.pixelSize: Tema.px(14) }
                        RowLayout {
                            visible: pagina.jogo.status === "playing" || (pagina.jogo.status === "played" && !pagina.editando) || (pagina.jogo.status === "endless" && !pagina.encerrado) || botoesTempo.meu
                            Layout.topMargin: 4
                            spacing: 14
                            Rotulo {
                                visible: botoesTempo.meu
                                text: app.stopwatchText
                                color: botoesTempo.contando ? Tema.agora : Tema.text2
                                font.pixelSize: Tema.px(26)
                                font.weight: Tema.peso(Font.ExtraBold)
                                font.features: ({ "tnum": 1 })
                            }
                            Cronometro { id: botoesTempo; jogoId: pagina.jogoId; compacto: false }
                        }

                        // ---- Na fila: começar e Próximos ----
                        ColumnLayout {
                            visible: pagina.naFila
                            Layout.fillWidth: true
                            Layout.topMargin: 4
                            spacing: 8
                            Linha {
                                spacing: 10
                                Botao { text: "Começar a jogar"; icone: "play"; tipo: "primario"; onClicked: pagina.salvar({ status: "playing" }) }
                                Botao {
                                    visible: pagina.jogo.queuePos > 0 || !pagina.jogo.queueFull
                                    text: pagina.jogo.queuePos > 0 ? "Tirar dos próximos" : "Colocar nos próximos"
                                    icone: pagina.jogo.queuePos > 0 ? "list-x" : "list-plus"
                                    onClicked: pagina.fila(!(pagina.jogo.queuePos > 0))
                                }
                            }
                            Rotulo {
                                visible: text !== ""
                                Layout.fillWidth: true
                                fraco: true
                                font.pixelSize: Tema.px(13)
                                wrapMode: Text.WordWrap
                                elide: Text.ElideNone
                                text: pagina.jogo.queuePos > 0 ? ""
                                      : (pagina.jogo.queueFull ? "Os " + pagina.constantes.queueMax + " lugares dos próximos estão ocupados. Tire um jogo de lá para colocar este."
                                                               : "Os próximos são os jogos que você decidiu jogar em seguida, em ordem.")
                            }
                        }

                        // ---- Zerado ou abandonado: nota e 100% ----
                        Notas {
                            visible: pagina.editando && pagina.aparece("score", pagina.jogo.score)
                            Layout.topMargin: 4
                            nota: pagina.jogo.score || 0
                            onEscolhida: function(n) { pagina.salvar({ score: n }) }
                        }
                        RowLayout {
                            visible: pagina.editando && pagina.aparece("hundred", pagina.jogo.hundred)
                            spacing: 14
                            Interruptor {
                                dourado: true
                                text: pagina.jogo.hundred ? "Fiz 100%" : "Marcar 100%"
                                checked: !!pagina.jogo.hundred
                                onToggled: pagina.salvar({ hundred: checked ? 1 : 0 })
                            }
                            Rotulo { visible: !!pagina.jogo.hundred; text: "em"; fraco: true }
                            CampoData {
                                id: dataCem
                                visible: !!pagina.jogo.hundred
                                Layout.preferredWidth: 290
                                Layout.maximumWidth: 290
                                onConfirmado: function(v) { pagina.salvarSeMudou("hundred_on", v, pagina.jogo.hundredOn) }
                            }
                        }
                        // o lugar deste jogo na sua história
                        Rotulo {
                            objectName: "historiaDoJogo"
                            visible: !pagina.editando && text !== ""
                            Layout.fillWidth: true
                            Layout.maximumWidth: 720
                            Layout.topMargin: 10
                            text: pagina.jogo.story || ""
                            font.pixelSize: 21; lineHeight: 1.25
                            wrapMode: Text.WordWrap; elide: Text.ElideNone
                        }
                        // Os dados, para ler
                        Fatos { visible: !pagina.editando && itens.length > 0; Layout.fillWidth: true; Layout.topMargin: 6; jogo: pagina.jogo; constantes: pagina.constantes }
                        RowLayout {
                            visible: pagina.editando
                            spacing: 8
                            opacity: pagina.salvo ? 1 : 0
                            Behavior on opacity { NumberAnimation { duration: 200 } }
                            Icone { nome: "circle-check"; cor: Tema.ok; tamanho: 16 }
                            Rotulo { text: "Salvo"; color: Tema.ok; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
                        }
                    }
                }

                // ---------------- Campos e lateral ----------------
                GridLayout {
                    Layout.fillWidth: true
                    columns: pagina.larga && (pagina.detalhes || pagina.editando) ? 2 : 1
                    columnSpacing: 40
                    rowSpacing: 22

                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignTop
                        spacing: 22

                        CamposJogo {
                            id: campos
                            visible: pagina.editando
                            Layout.fillWidth: true
                            situacao: pagina.jogo.status || "backlog"
                            jogo: pagina.jogo
                            listas: pagina.listas
                            constantes: pagina.constantes
                            onMudou: function(campo, valor) { var o = {}; o[campo] = valor; pagina.salvar(o) }
                        }

                        Painel {
                            visible: !pagina.editando
                            Layout.fillWidth: true
                            Layout.maximumWidth: 720
                            titulo: pagina.naFila ? "Anotações" : "Sua opinião"
                            icone: "pen-line"
                            TextEdit {
                                visible: text !== ""
                                Layout.fillWidth: true
                                text: pagina.jogo.review || ""
                                textFormat: TextEdit.PlainText
                                readOnly: true
                                selectByMouse: true
                                activeFocusOnTab: false
                                wrapMode: TextEdit.Wrap
                                color: Tema.text
                                selectionColor: Tema.accent
                                selectedTextColor: Tema.accentInk
                                font.family: Tema.fonte
                                font.pixelSize: 19
                                Accessible.name: "Sua opinião"
                            }
                            RowLayout {
                                visible: !pagina.jogo.review
                                spacing: 12
                                Botao { text: pagina.naFila ? "Escrever uma anotação" : "Escrever a sua opinião"; icone: "pencil"; onClicked: pagina.editar(opiniao.area) }
                            }
                        }

                        Painel {
                            visible: pagina.editando
                            Layout.fillWidth: true
                            titulo: pagina.naFila ? "Anotações" : "Sua opinião"
                            icone: "pencil"
                            AreaTexto {
                                id: opiniao
                                Layout.fillWidth: true
                                alturaMinima: 150
                                placeholderText: pagina.naFila ? "Por que você quer jogar, quem indicou…" : "O que você achou do jogo?"
                                onEditado: pagina.salvarSeMudou("review", text.trim(), pagina.jogo.review)
                            }
                            Rotulo { fraco: true; font.pixelSize: Tema.px(12); text: "Salva sozinho enquanto você escreve." }
                        }

                        Painel {
                            id: vezes
                            property bool todas: false
                            readonly property int poucas: 6
                            visible: (pagina.detalhes || pagina.editando) && (!pagina.naFila || pagina.jogo.sessions.length > 0)
                            Layout.fillWidth: true
                            titulo: "Histórico de jogatinas"
                            icone: "timer"
                            Rotulo {
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap
                                elide: Text.ElideNone
                                fraco: true
                                font.pixelSize: Tema.px(14)
                                text: pagina.jogo.sessions.length === 0
                                      ? "Cada jogatina que você concluir no cronômetro ou anotar aparece aqui, com o dia e o tempo exato."
                                      : (pagina.jogo.sessions.length === 1 ? "1 jogatina, " : pagina.jogo.sessions.length + " jogatinas, ") + pagina.jogo.sessionsTime + " ao todo. "
                                        + (pagina.jogo.postTime ? "O que é de depois de zerar fica à parte do tempo que você levou para zerar." : "Já está somado no tempo jogado.")
                            }
                            Repeater {
                                model: vezes.todas ? pagina.jogo.sessions : pagina.jogo.sessions.slice(0, vezes.poucas)
                                RowLayout {
                                    id: vez
                                    required property var modelData
                                    Layout.fillWidth: true
                                    spacing: 12
                                    Rotulo { text: vez.modelData.day; color: Tema.text2; font.pixelSize: Tema.px(14); Layout.preferredWidth: 90 }
                                    Rotulo { text: vez.modelData.time; font.weight: Tema.peso(Font.Bold); Layout.fillWidth: !vez.modelData.post; font.features: ({ "tnum": 1 }) }
                                    Rotulo { visible: vez.modelData.post; text: "depois de zerar"; fraco: true; font.pixelSize: Tema.px(13); Layout.fillWidth: true }
                                    Botao { visible: pagina.editando; compacto: true; tipo: "fantasma"; icone: "pencil"; dica: "Corrigir"; onClicked: corrigirVez.corrigir(vez.modelData, pagina.jogo.name, pagina.jogo.status === "played") }
                                    Botao { visible: pagina.editando; compacto: true; tipo: "fantasma"; icone: "trash-2"; dica: "Apagar esta jogatina"
                                            onClicked: { apagarVez.alvo = vez.modelData; apagarVez.open() } }
                                }
                            }
                            RowLayout {
                                spacing: 10
                                Botao { text: "Anotar tempo"; icone: "plus"; onClicked: Nav.askTime(pagina.jogoId) }
                                Botao {
                                    visible: pagina.jogo.sessions.length > vezes.poucas
                                    tipo: "fantasma"
                                    text: vezes.todas ? "Mostrar menos" : "Ver todas"
                                    onClicked: vezes.todas = !vezes.todas
                                }
                            }
                        }

                        Painel {
                            visible: (pagina.detalhes || pagina.editando) && (pagina.jogo.status === "played" || pagina.jogo.status === "dropped" || pagina.jogo.replays.length > 0)
                            Layout.fillWidth: true
                            titulo: "Rejogadas"
                            icone: "repeat"
                            Rotulo {
                                visible: pagina.jogo.replays.length === 0
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap
                                elide: Text.ElideNone
                                fraco: true
                                font.pixelSize: Tema.px(14)
                                text: "Jogou de novo? Registre aqui. A data e o tempo entram no diário e no total de horas, sem mexer na primeira vez."
                            }
                            Repeater {
                                model: pagina.jogo.replays
                                RowLayout {
                                    id: rj
                                    required property var modelData
                                    Layout.fillWidth: true
                                    spacing: 12
                                    Icone { nome: "repeat"; cor: Tema.muted; tamanho: 17; Layout.alignment: Qt.AlignTop; Layout.topMargin: 3 }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 1
                                        Rotulo { text: pagina.periodo(rj.modelData); font.weight: Tema.peso(Font.DemiBold); Layout.fillWidth: true }
                                        Rotulo { visible: rj.modelData.note !== ""; text: rj.modelData.note; Layout.fillWidth: true; wrapMode: Text.WordWrap
                                                 elide: Text.ElideNone; color: Tema.text2; font.pixelSize: Tema.px(14) }
                                    }
                                    Botao { visible: pagina.editando; compacto: true; tipo: "fantasma"; icone: "pencil"; dica: "Corrigir"; onClicked: rejogada.abrir(rj.modelData) }
                                    Botao { visible: pagina.editando; compacto: true; tipo: "fantasma"; icone: "trash-2"; dica: "Apagar esta rejogada"
                                            onClicked: { apagarRejogada.alvo = rj.modelData.id; apagarRejogada.open() } }
                                }
                            }
                            Botao { text: "Registrar rejogada"; icone: "plus"; onClicked: rejogada.abrir(null) }
                        }
                    }

                    // Lateral
                    ColumnLayout {
                        visible: (pagina.detalhes || pagina.editando)
                        Layout.preferredWidth: pagina.larga ? 300 : -1
                        Layout.maximumWidth: pagina.larga ? 300 : 100000
                        Layout.fillWidth: !pagina.larga
                        Layout.alignment: Qt.AlignTop
                        spacing: 22
                        Painel {
                            Layout.fillWidth: true
                            titulo: "Favoritos"
                            icone: "heart"
                            Rotulo {
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap
                                elide: Text.ElideNone
                                fraco: true
                                font.pixelSize: Tema.px(14)
                                text: pagina.jogo.topPosition > 0 ? "Está em " + pagina.jogo.topPosition + "º nos seus 10 favoritos."
                                      : (pagina.jogo.topFull ? "Os 10 favoritos estão completos." : "Ainda não está nos seus 10 favoritos.")
                            }
                            Botao {
                                Layout.fillWidth: true
                                text: pagina.jogo.topPosition > 0 || pagina.jogo.topFull ? "Organizar os favoritos" : "Colocar nos favoritos"
                                icone: pagina.jogo.topPosition > 0 || pagina.jogo.topFull ? "heart" : "plus"
                                onClicked: {
                                    if (pagina.jogo.topPosition > 0 || pagina.jogo.topFull) { Nav.go("favorites", {}); return }
                                    pagina.salvando = true
                                    var r = app.addFavorite(pagina.jogoId)
                                    pagina.salvando = false
                                    if (r.error) Nav.toast("error", r.error); else pagina.atualizar()
                                }
                            }
                        }
                        Painel {
                            visible: pagina.jogo.history.length > 0
                            Layout.fillWidth: true
                            titulo: "Histórico"
                            icone: "history"
                            Repeater {
                                model: pagina.jogo.history
                                RowLayout {
                                    id: hist
                                    required property var modelData
                                    Layout.fillWidth: true
                                    spacing: 10
                                    Icone { nome: hist.modelData.icon; cor: Tema.muted; tamanho: 16; Layout.alignment: Qt.AlignTop; Layout.topMargin: 2 }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 0
                                        Rotulo { text: hist.modelData.text; font.pixelSize: Tema.px(14); Layout.fillWidth: true; wrapMode: Text.WordWrap; elide: Text.ElideNone }
                                        Rotulo { text: hist.modelData.date; fraco: true; font.pixelSize: Tema.px(12) }
                                    }
                                }
                            }
                        }
                        Painel {
                            visible: pagina.editando
                            Layout.fillWidth: true
                            titulo: "Remover"
                            icone: "trash-2"
                            Rotulo {
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap
                                elide: Text.ElideNone
                                fraco: true
                                font.pixelSize: Tema.px(14)
                                text: "O jogo sai da biblioteca, mas fica " + pagina.constantes.trashDays + " dias em Ajustes › Removidos recentemente. Dá para desfazer."
                            }
                            Botao {
                                Layout.fillWidth: true
                                tipo: "perigo"
                                icone: "trash-2"
                                text: "Remover da biblioteca"
                                onClicked: {
                                    pagina.salvando = true
                                    var r = app.deleteGame(pagina.jogoId)
                                    pagina.salvando = false
                                    if (r.error) { Nav.toast("error", r.error); return }
                                    pagina.jogo = ({ replays: [], history: [], sessions: [] })      // nada mais para gravar ao sair
                                    Nav.back()
                                }
                            }
                        }
                    }
                }
                Botao {
                    objectName: "verDetalhes"
                    visible: !pagina.editando
                    Layout.leftMargin: -12
                    tipo: "fantasma"
                    icone: pagina.detalhes ? "chevron-up" : "chevron-down"
                    text: pagina.detalhes ? "Mostrar menos" : "Histórico, rejogadas e favoritos"
                    onClicked: pagina.detalhes = !pagina.detalhes
                }
            }
        }
    }

    // ---------------- Corrigir ou apagar uma vez que jogou ----------------
    Tempo { id: corrigirVez }
    Confirmar {
        id: apagarVez
        property var alvo: ({})
        titulo: "Apagar esta jogatina?"
        texto: "O tempo dela (" + (alvo.time || "") + ", em " + (alvo.day || "") + ") sai do total do jogo e do diário."
        sim: "Apagar"
        perigo: true
        onConfirmado: { var r = app.deleteSession(alvo.id); if (r.error) Nav.toast("error", r.error) }
    }

    // ---------------- Registrar ou corrigir uma rejogada ----------------
    Janela {
        id: rejogada
        fechaFora: false
        property var atual: null
        largura: 560
        titulo: atual ? "Corrigir a rejogada" : "Registrar rejogada"
        subtitulo: "De " + (pagina.jogo.name || "") + ". Preencha o que você lembrar."
        function abrir(r) {
            atual = r
            rjInicio.text = r ? r.startedOn : ""
            rjFim.text = r ? r.finishedOn : app.today()
            rjTempo.text = r ? r.playtimeEdit : ""
            rjConsole.text = r ? r.console : (pagina.jogo.console || "")
            rjNota.text = r ? r.note : ""
            open()
        }
        function salvar() {
            var dados = { started_on: rjInicio.text, finished_on: rjFim.text, playtime: rjTempo.text, console: rjConsole.text.trim(), note: rjNota.text }
            pagina.salvando = true
            var r = atual ? app.updateReplay(atual.id, dados) : app.addReplay(pagina.jogoId, dados)
            pagina.salvando = false
            if (r.error) { Nav.toast("error", r.error); return }
            pagina.jogo = r.game
            close()
        }
        GridLayout {
            Layout.fillWidth: true
            columns: 2
            columnSpacing: 16
            rowSpacing: 6
            Rotulo { text: "Começou em"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
            Rotulo { text: "Terminou em"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
            CampoData { nomeLeitor: "Começou em"; id: rjInicio; Layout.fillWidth: true; Layout.preferredWidth: 1; comHoje: false }
            CampoData { nomeLeitor: "Terminou em"; id: rjFim; Layout.fillWidth: true; Layout.preferredWidth: 1; comHoje: false }
            Rotulo { text: "Tempo desta vez (h : min : s)"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold); Layout.topMargin: 8 }
            Rotulo { text: "Onde jogou"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold); Layout.topMargin: 8 }
            CampoTempo { nomeLeitor: "Tempo desta vez"; id: rjTempo; Layout.fillWidth: true; Layout.preferredWidth: 1 }
            CampoLista { nomeLeitor: "Onde jogou"; id: rjConsole; Layout.fillWidth: true; Layout.preferredWidth: 1; placeholderText: "Console"; opcoes: pagina.listas.consoles || [] }
        }
        Rotulo { text: "Anotação"; fraco: true; font.pixelSize: Tema.px(13); font.weight: Tema.peso(Font.DemiBold) }
        AreaTexto { nomeLeitor: "Anotação"; id: rjNota; Layout.fillWidth: true; alturaMinima: 70; placeholderText: "O que mudou desta vez? (opcional)" }
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 4
            Item { Layout.fillWidth: true }
            Botao { text: "Cancelar"; tipo: "fantasma"; onClicked: rejogada.close() }
            Botao { text: rejogada.atual ? "Salvar" : "Registrar rejogada"; tipo: "primario"; onClicked: rejogada.salvar() }
        }
    }
    Confirmar {
        id: apagarRejogada
        property int alvo: 0
        titulo: "Apagar esta rejogada?"
        texto: "O tempo dela sai do total de horas e ela some do diário. A primeira vez que você jogou continua como está."
        sim: "Apagar"
        perigo: true
        onConfirmado: {
            pagina.salvando = true
            var r = app.deleteReplay(alvo)
            pagina.salvando = false
            if (r.error) Nav.toast("error", r.error); else pagina.jogo = r.game
        }
    }
}
