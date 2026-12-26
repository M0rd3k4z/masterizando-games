import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Cadastro de um jogo novo. Só o nome é obrigatório; os campos mudam conforme a situação.
Item {
    id: pagina
    property bool focoProprio: true       // o foco começa no nome do jogo
    property var constantes: app.constants()
    property var listas: app.taxonomy()
    property string situacao: app.lastStatus(Nav.params.status || "")
    property string capaArquivo: ""
    property string capaUrl: ""
    property int nota: 0
    property var parecidos: []
    property bool enviado: false
    property var preenchidas: []          // datas que o app preencheu sozinho (não as digitadas)
    readonly property bool naFila: situacao === "backlog" || situacao === "wishlist"
    readonly property var dicas: {
        var m = {}
        constantes.statuses.forEach(function(s) { m[s.key] = s.hint })
        return m
    }
    readonly property var autoData: ({ playing: "inicio", played: "fim", dropped: "fim" })

    function aparece(campo) { return (constantes.fieldStatuses[campo] || []).indexOf(situacao) >= 0 }
    function escolherSituacao(k) {
        situacao = k
        var hoje = app.today()
        var datas = { inicio: campos.inicio, fim: campos.fim }
        // tira as datas automáticas da situação anterior que não servem para a nova
        preenchidas.forEach(function(nome) {
            if (autoData[k] !== nome && datas[nome].text === hoje) datas[nome].text = ""
        })
        preenchidas = []
        var alvo = datas[autoData[k]]
        if (alvo && !alvo.text) { alvo.text = hoje; preenchidas = [autoData[k]] }
    }
    function prepararCapa(fonte) {
        var r = app.stageCover(fonte)
        if (r.error) { Nav.toast("error", r.error); return }
        if (!r.file) return
        if (capaArquivo) app.discardCover(capaArquivo)
        capaArquivo = r.file
        capaUrl = r.url
    }
    function dados() {
        var d = campos.valores()
        d.name = nome.escrito
        d.status = situacao
        if (aparece("score")) d.score = nota
        if (aparece("hundred")) d.hundred = cem.checked ? 1 : 0
        d.review = opiniao.text
        return d
    }
    function enviar(outro, confirmar) {
        Qt.inputMethod.commit()
        if (!nome.escrito.trim()) { nome.invalido = true; nome.forceActiveFocus(); Nav.toast("error", "Informe o nome do jogo."); return }
        var r = app.addGame(dados(), capaArquivo, !!confirmar)
        if (r.error) { Nav.toast("error", r.error); return }
        if (r.duplicate) {
            duplicado.texto = "“" + r.duplicate.name + "” já está na biblioteca (" + r.duplicate.status
                              + (r.duplicate.console ? ", " + r.duplicate.console : "") + "). Quer cadastrar de novo mesmo assim?"
            duplicado.outro = outro
            duplicado.open()
            return
        }
        enviado = true
        if (naFila && proximos.checked) {
            var f = app.queueAdd(r.id)
            if (f.error) Nav.toast("error", f.error)
        }
        if (outro) {
            Nav.toast("ok", "“" + r.name + "” adicionado em " + r.statusLabel + ". Pode cadastrar o próximo.")
            limpar(r.console)
        } else {
            Nav.toast("ok", "“" + r.name + "” adicionado em " + r.statusLabel + ".")
            Nav.replace("game", { id: r.id })
        }
    }
    function limpar(consoleMantido) {
        capaArquivo = ""; capaUrl = ""; nota = 0; enviado = false; parecidos = []
        nome.trocar("")
        opiniao.text = ""
        cem.checked = false
        proximos.checked = false
        campos.limpar(consoleMantido)
        listas = app.taxonomy()
        preenchidas = []
        escolherSituacao(situacao)
        nome.forceActiveFocus()
    }
    function definirNome(t) { nome.text = t; parecidos = app.findGames(t) }   // usado nos testes
    function cancelar() {
        if (capaArquivo && !enviado) app.discardCover(capaArquivo)
        capaArquivo = ""
        Nav.back()
    }
    function digitando() {
        var w = pagina.Window.window
        return !!w && !!w.activeFocusItem && w.activeFocusItem.hasOwnProperty("cursorPosition")
    }

    Component.onCompleted: {
        if (Nav.params.console) campos.consoleCampo.text = Nav.params.console
        escolherSituacao(situacao)
        if (!Tema.toque) nome.forceActiveFocus()      // no celular o teclado cobriria metade da tela antes da hora
    }
    Component.onDestruction: if (capaArquivo && !enviado) app.discardCover(capaArquivo)
    Keys.onEscapePressed: { if (pagina.digitando() && nome.text.trim() !== "") pagina.forceActiveFocus(); else pagina.cancelar() }
    Keys.onPressed: function(event) {
        if (event.matches(StandardKey.Paste)) { pagina.prepararCapa("colar"); event.accepted = true }
    }
    function contem(item) {
        while (item) { if (item === pagina) return true; item = item.parent }
        return false
    }
    Connections {
        target: Nav
        function onPasteCover() { if (pagina.contem(pagina.Window.activeFocusItem)) pagina.prepararCapa("colar") }
    }

    Confirmar {
        id: duplicado
        property bool outro: false
        titulo: "Esse jogo já existe"
        sim: "Cadastrar mesmo assim"
        nao: "Voltar"
        onConfirmado: pagina.enviar(outro, true)
    }

    ScrollView {
        id: rolagem
        anchors.fill: parent
        contentWidth: availableWidth
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

        ColumnLayout {
            x: Math.max(Tema.margem, (rolagem.availableWidth - width) / 2)
            width: Math.min(rolagem.availableWidth - Tema.margem * 2, 1100)
            spacing: 18

            Item { Layout.preferredHeight: 6 }
            RowLayout {
                Layout.fillWidth: true
                ColumnLayout {
                    Layout.fillWidth: Tema.celular
                    spacing: 2
                    Rotulo { text: "Adicionar jogo"; titulo: true; font.pixelSize: Tema.tTitulo; font.weight: Tema.peso(Font.ExtraBold) }
                    Rotulo { text: "Só o nome é obrigatório. Os campos mudam conforme a situação."; fraco: true; Layout.fillWidth: Tema.celular; wrapMode: Tema.celular ? Text.WordWrap : Text.NoWrap }
                }
                Item { visible: !Tema.celular; Layout.fillWidth: true }
                Botao { visible: !Tema.celular; text: "Cancelar"; tipo: "fantasma"; dica: "Esc"; onClicked: pagina.cancelar() }
            }

            Linha {
                Layout.fillWidth: true
                spacing: 28

                // Capa
                ColumnLayout {
                    id: colunaCapa
                    readonly property int larga: Tema.celular ? 160 : 240
                    Layout.alignment: Tema.celular ? Qt.AlignHCenter : Qt.AlignTop
                    Layout.preferredWidth: larga
                    Layout.maximumWidth: larga
                    spacing: 8
                    Caixa {
                        Layout.preferredWidth: colunaCapa.larga
                        Layout.preferredHeight: colunaCapa.larga * 1.5
                        radius: 14
                        color: soltar.containsDrag ? Tema.accentSoft : Tema.surface
                        border.width: pagina.capaUrl !== "" && !soltar.containsDrag ? 0 : 2
                        border.color: soltar.containsDrag ? Tema.accent : "transparent"
                        Tracejado { visible: pagina.capaUrl === "" && !soltar.containsDrag; anchors.fill: parent; raio: 14; cor: areaCapa.containsMouse ? Tema.accent : Tema.line2 }
                        Capa {
                            anchors.fill: parent
                            visible: pagina.capaUrl !== ""
                            url: pagina.capaUrl
                            raio: 14
                            cem: cem.checked && pagina.aparece("hundred")
                            seloGrande: true
                        }
                        ColumnLayout {
                            visible: pagina.capaUrl === ""
                            anchors.centerIn: parent
                            width: parent.width - 40
                            spacing: 8
                            Icone { Layout.alignment: Qt.AlignHCenter; nome: "image-plus"; cor: Tema.accent; tamanho: 30 }
                            Rotulo { Layout.alignment: Qt.AlignHCenter; text: "Capa"; font.weight: Tema.peso(Font.Bold) }
                            Rotulo {
                                Layout.fillWidth: true
                                horizontalAlignment: Text.AlignHCenter
                                wrapMode: Text.WordWrap
                                elide: Text.ElideNone
                                fraco: true
                                font.pixelSize: Tema.px(13)
                                text: Tema.toque ? "Toque para escolher uma imagem" : "Clique para escolher, arraste uma imagem para cá ou cole com Ctrl+V"
                            }
                        }
                        Clique {
                            id: areaCapa
                            nome: "Escolher a imagem da capa"
                            raio: Tema.raio
                            onClicked: pagina.prepararCapa("arquivo")
                        }
                        DropArea {
                            id: soltar
                            anchors.fill: parent
                            onDropped: function(drop) { if (drop.hasUrls) pagina.prepararCapa(drop.urls[0].toString()) }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        visible: pagina.capaUrl !== ""
                        Botao { Layout.fillWidth: true; compacto: true; text: "Trocar capa"; icone: "image-plus"; onClicked: pagina.prepararCapa("arquivo") }
                        Botao { compacto: true; tipo: "fantasma"; icone: "trash-2"; dica: "Tirar a capa"
                                onClicked: { app.discardCover(pagina.capaArquivo); pagina.capaArquivo = ""; pagina.capaUrl = "" } }
                    }
                }

                // Campos
                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignTop
                    spacing: 20

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        Rotulo { text: "Nome do jogo"; font.weight: Tema.peso(Font.DemiBold) }
                        Campo { nomeLeitor: "Nome do jogo";
                            id: nome
                            Layout.fillWidth: true
                            font.pixelSize: Tema.px(17)
                            implicitHeight: 46
                            maximumLength: 200
                            placeholderText: "Ex.: Hollow Knight"
                            onTextEdited: { invalido = false; procura.restart() }
                            onPreeditTextChanged: { invalido = false; procura.restart() }
                            Keys.onReturnPressed: pagina.enviar(false)
                            Keys.onEnterPressed: pagina.enviar(false)
                            Timer { id: procura; interval: 180; onTriggered: pagina.parecidos = app.findGames(nome.escrito) }
                        }
                        Repeater {
                            model: pagina.parecidos
                            Caixa {
                                id: parecido
                                required property var modelData
                                Layout.fillWidth: true
                                implicitHeight: 48
                                radius: 10
                                color: modelData.exact ? Tema.alfa(Tema.warn, .12) : Tema.surface
                                border.width: 1
                                border.color: modelData.exact ? Tema.alfa(Tema.warn, .5) : Tema.line
                                RowLayout {
                                    anchors.fill: parent
                                    anchors.leftMargin: 8
                                    anchors.rightMargin: 8
                                    spacing: 10
                                    Capa { Layout.preferredWidth: 26; Layout.preferredHeight: 36; raio: 4; url: parecido.modelData.cover; nome: "" }
                                    Icone { visible: parecido.modelData.exact; nome: "triangle-alert"; cor: Tema.warn; tamanho: 16 }
                                    Rotulo {
                                        Layout.fillWidth: true
                                        font.pixelSize: Tema.px(14)
                                        text: (parecido.modelData.exact ? "Já está na biblioteca: " : "Parecido: ") + parecido.modelData.name
                                              + " (" + parecido.modelData.status + (parecido.modelData.console ? ", " + parecido.modelData.console : "") + ")"
                                    }
                                    Botao { compacto: true; tipo: "fantasma"; text: "Abrir"; icone: "external-link"; onClicked: Nav.openGame(parecido.modelData.id) }
                                }
                            }
                        }
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        Rotulo { text: "Situação"; font.weight: Tema.peso(Font.DemiBold) }
                        Situacoes {
                            Layout.fillWidth: true
                            lista: pagina.constantes.statuses
                            atual: pagina.situacao
                            onEscolhida: function(k) { pagina.escolherSituacao(k) }
                        }
                        Rotulo { text: pagina.dicas[pagina.situacao] || ""; Layout.fillWidth: true; wrapMode: Text.WordWrap; fraco: true; font.pixelSize: Tema.px(13) }
                    }

                    CamposJogo {
                        id: campos
                        Layout.fillWidth: true
                        situacao: pagina.situacao
                        listas: pagina.listas
                        constantes: pagina.constantes
                    }

                    Painel {
                        Layout.fillWidth: true
                        titulo: pagina.naFila ? "Anotações" : "Sua opinião"
                        icone: pagina.naFila ? "pencil" : "star"
                        Notas {
                            visible: pagina.aparece("score")
                            nota: pagina.nota
                            onEscolhida: function(n) { pagina.nota = n }
                        }
                        Interruptor {
                            id: cem
                            visible: pagina.aparece("hundred")
                            dourado: true
                            text: "Fiz 100% (mostra o selo dourado na capa)"
                        }
                        AreaTexto {
                            id: opiniao
                            Layout.fillWidth: true
                            alturaMinima: pagina.naFila ? 84 : 120
                            placeholderText: pagina.naFila ? "Por que você quer jogar, quem indicou… (opcional)" : "O que você achou do jogo? (opcional)"
                        }
                        Interruptor {
                            id: proximos
                            visible: pagina.naFila
                            text: "Já colocar nos próximos"
                        }
                    }

                    Linha {
                        Layout.fillWidth: true
                        spacing: 10
                        Botao { text: "Adicionar jogo"; icone: "check"; tipo: "primario"; onClicked: pagina.enviar(false) }
                        Botao { text: "Adicionar e cadastrar outro"; icone: "plus"; onClicked: pagina.enviar(true) }
                        Item { visible: !Tema.celular; Layout.fillWidth: true }
                        Botao { text: "Cancelar"; tipo: "fantasma"; onClicked: pagina.cancelar() }
                    }
                    Item { Layout.preferredHeight: 30 }
                }
            }
        }
    }
}
