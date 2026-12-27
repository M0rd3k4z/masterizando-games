import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Os 10 jogos favoritos, em ordem. Cada mudança é salva na hora.
Item {
    id: pagina
    property var vagas: []            // 10 lugares: um jogo ou { position, id: 0 }
    property var sugestoes: []
    property var historia: ({})       // o que os favoritos têm em comum
    property int quantos: 0
    property int vagaEscolhida: 0     // lugar (0 a 9) que vai receber o jogo escolhido na janela
    readonly property bool larga: coluna.width >= 1100

    function carregar() {
        var f = app.favorites()
        if (f.error) { Nav.toast("error", f.error); return }
        vagas = f.slots
        sugestoes = f.suggestions
        quantos = f.count
        historia = f.story || ({})
    }
    function ids() { return vagas.map(function(v) { return v.id || 0 }) }
    function gravar(novos) {
        var r = app.saveFavorites(novos)
        if (r.error) { Nav.toast("error", r.error); carregar() }
    }
    function colocar(posicao, id) {
        var e = ids()
        var antes = e.indexOf(id)
        if (antes >= 0) e[antes] = e[posicao]      // já estava na lista: troca de lugar
        e[posicao] = id
        gravar(e)
    }
    function colocarNoPrimeiroLivre(id) {
        var livre = ids().indexOf(0)
        if (livre < 0) { Nav.toast("error", "Os 10 lugares estão ocupados. Tire um jogo antes de colocar outro."); return }
        colocar(livre, id)
    }
    function mover(posicao, passo) {
        var alvo = posicao + passo
        if (alvo < 0 || alvo > 9) return
        var e = ids()
        var t = e[alvo]; e[alvo] = e[posicao]; e[posicao] = t
        gravar(e)
    }
    function tirar(posicao) {
        var e = ids()
        e[posicao] = 0
        gravar(e)
    }

    property bool detalhes: false      // as sugestões, quando a pessoa pede
    Component.onCompleted: carregar()
    Connections { target: app; function onDataChanged() { pagina.carregar() } }
    Keys.onEscapePressed: Nav.back()

    ScrollView {
        id: rolagem
        anchors.fill: parent
        contentWidth: availableWidth
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

        ColumnLayout {
            id: coluna
            x: Math.max(Tema.margem, (rolagem.availableWidth - width) / 2)
            width: Math.min(rolagem.availableWidth - Tema.margem * 2, Tema.larguraMax)
            spacing: 22

            Item { Layout.preferredHeight: 0 }
            Linha {
                Layout.fillWidth: true
                Botao { text: "Voltar"; icone: "arrow-left"; tipo: "fantasma"; dica: "Esc"; onClicked: Nav.back() }
                Item { Layout.fillWidth: true }
                Botao { tipo: pagina.detalhes ? "ativo" : "fantasma"; text: "Sugestões"; dica: "Os jogos de nota mais alta que ainda não estão aqui"; onClicked: pagina.detalhes = !pagina.detalhes }
            }
            ColumnLayout {
                spacing: 0
                Layout.fillWidth: true
                Rotulo { text: "Favoritos"; titulo: true; font.pixelSize: 38; font.weight: Tema.fino }
                Rotulo { visible: false; text: "Os 10 jogos da sua vida, em ordem. Eles aparecem no Início, e o primeiro vira a imagem da faixa."; fraco: true; Layout.fillWidth: true; wrapMode: Text.WordWrap }
            }

            GridLayout {
                Layout.fillWidth: true
                columns: pagina.larga ? 2 : 1
                columnSpacing: 30
                rowSpacing: 26

                Grid {
                    id: estante
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignTop
                    columns: 5; Layout.maximumWidth: 860; Layout.preferredWidth: 860
                    columnSpacing: 18
                    rowSpacing: 22
                    readonly property int larguraVaga: Math.max(110, Math.min(180, Math.floor((width - (columns - 1) * columnSpacing) / columns)))
                    Repeater {
                        model: pagina.vagas
                        Item {
                            id: vaga
                            required property var modelData
                            required property int index
                            readonly property bool ocupada: !!modelData.id
                            width: estante.larguraVaga
                            height: Math.round(width * 1.5) + 50
                            HoverHandler { id: sobreVaga }
                            Capa {
                                id: capaVaga
                                visible: vaga.ocupada
                                width: parent.width
                                height: Math.round(width * 1.5)
                                url: vaga.modelData.cover || ""
                                nome: vaga.modelData.name || ""
                                corBase: vaga.modelData.consoleColor || Tema.surface3
                                cem: !!vaga.modelData.hundred
                            }
                            Caixa { visible: !vaga.ocupada; width: parent.width; height: capaVaga.height; radius: Tema.raio
                                        color: sobreVaga.hovered ? Tema.surface2 : "#cc000000" }
                            Tracejado { visible: !vaga.ocupada; width: parent.width; height: capaVaga.height; raio: Tema.raio
                                        cor: sobreVaga.hovered ? Tema.accent : Tema.line2 }
                            Column {
                                visible: !vaga.ocupada
                                anchors.centerIn: capaVaga
                                spacing: 6
                                Icone { nome: "plus"; cor: sobreVaga.hovered ? Tema.accent : Tema.muted; tamanho: 24; anchors.horizontalCenter: parent.horizontalCenter }
                                Text { visible: sobreVaga.hovered; text: "Escolher"; color: sobreVaga.hovered ? Tema.accent : Tema.muted; font.family: Tema.fonte; font.pixelSize: Tema.px(13)
                                       font.weight: Tema.peso(Font.DemiBold); anchors.horizontalCenter: parent.horizontalCenter }
                            }
                            Clique {
                                nome: vaga.ocupada ? "Abrir " + vaga.modelData.name : "Escolher o favorito"
                                raio: Tema.raio
                                anchors.fill: undefined
                                width: parent.width
                                height: capaVaga.height
                                onClicked: {
                                    if (vaga.ocupada) Nav.openGame(vaga.modelData.id)
                                    else { pagina.vagaEscolhida = vaga.index; escolher.abrir() }
                                }
                            }
                            Caixa {
                                visible: vaga.ocupada && sobreVaga.hovered
                                width: parent.width; height: capaVaga.height
                                radius: Tema.raio
                                color: "transparent"
                                border.width: 2
                                border.color: Tema.accent
                            }
                            // lugar na lista (coroa no primeiro)
                            Caixa {
                                x: vaga.index === 0 && vaga.ocupada ? -10 : 8
                                y: vaga.index === 0 && vaga.ocupada ? -12 : 8
                                width: vaga.index === 0 && vaga.ocupada ? 34 : 26
                                height: width
                                radius: width / 2
                                color: vaga.index === 0 && vaga.ocupada ? Tema.gold : (vaga.ocupada ? Tema.alfa(Tema.bgDeep, .86) : Tema.surface2)
                                border.width: vaga.index === 0 && vaga.ocupada ? 2 : 0
                                border.color: Tema.bg
                                Icone { visible: vaga.index === 0 && vaga.ocupada; anchors.centerIn: parent; nome: "crown"; cor: Tema.goldInk; tamanho: 18 }
                                Text { visible: !(vaga.index === 0 && vaga.ocupada); anchors.centerIn: parent; text: vaga.index + 1
                                       color: vaga.ocupada ? "#ffffff" : Tema.muted; font.family: Tema.fonte; font.pixelSize: Tema.px(12); font.weight: Tema.peso(Font.Bold) }
                            }
                            // ações do lugar ocupado
                            Caixa {
                                visible: vaga.ocupada && (sobreVaga.hovered)
                                anchors.horizontalCenter: capaVaga.horizontalCenter
                                anchors.bottom: capaVaga.bottom
                                anchors.bottomMargin: 6
                                width: acoes.implicitWidth + 8
                                height: acoes.implicitHeight + 8
                                radius: 10
                                color: Tema.alfa(Tema.bgDeep, .92)
                                border.width: 1
                                border.color: Tema.line2
                                Grid {
                                    id: acoes
                                    readonly property int lado: 28
                                    anchors.centerIn: parent
                                    columns: 4
                                    spacing: 1
                                    Botao { compacto: true; implicitWidth: acoes.lado; implicitHeight: acoes.lado; tipo: "fantasma"; icone: "arrow-left"; dica: "Subir uma posição"
                                            visible: vaga.index > 0; onClicked: pagina.mover(vaga.index, -1) }
                                    Botao { compacto: true; implicitWidth: acoes.lado; implicitHeight: acoes.lado; tipo: "fantasma"; icone: "arrow-right"; dica: "Descer uma posição"
                                            visible: vaga.index < 9; onClicked: pagina.mover(vaga.index, 1) }
                                    Botao { compacto: true; implicitWidth: acoes.lado; implicitHeight: acoes.lado; tipo: "fantasma"; icone: "repeat"; dica: "Trocar por outro jogo"
                                            onClicked: { pagina.vagaEscolhida = vaga.index; escolher.abrir() } }
                                    Botao { compacto: true; implicitWidth: acoes.lado; implicitHeight: acoes.lado; tipo: "fantasma"; icone: "x"; dica: "Tirar dos favoritos"
                                            onClicked: pagina.tirar(vaga.index) }
                                }
                            }
                            Rotulo {
                                id: nomeVaga
                                anchors.top: capaVaga.bottom
                                anchors.topMargin: 8
                                width: parent.width
                                text: vaga.ocupada ? vaga.modelData.name : ""
                                font.pixelSize: Tema.px(14)
                                font.weight: Tema.peso(Font.Bold)
                            }
                            Rotulo {
                                anchors.top: nomeVaga.bottom
                                anchors.topMargin: 1
                                width: parent.width
                                visible: vaga.ocupada && sobreVaga.hovered
                                fraco: true
                                font.pixelSize: Tema.px(12)
                                text: vaga.ocupada ? [vaga.modelData.console, vaga.modelData.score ? "nota " + vaga.modelData.score : ""].filter(function(x) { return !!x }).join(", ") : ""
                            }
                        }
                    }
                }

                ColumnLayout {
                    visible: !pagina.detalhes && !!pagina.historia.titulo
                    Layout.preferredWidth: pagina.larga ? 340 : -1
                    Layout.maximumWidth: pagina.larga ? 340 : 760
                    Layout.fillWidth: !pagina.larga
                    Layout.alignment: Qt.AlignTop
                    spacing: 16
                    Rotulo { objectName: "fraseFavoritos"; Layout.fillWidth: true; text: pagina.historia.titulo || ""; font.pixelSize: 26; lineHeight: 1.12; wrapMode: Text.WordWrap; elide: Text.ElideNone }
                    Repeater {
                        model: pagina.historia.fatos || []
                        Rotulo { required property string modelData; Layout.fillWidth: true; text: modelData; color: Tema.text2; font.pixelSize: 16; lineHeight: 1.25; wrapMode: Text.WordWrap; elide: Text.ElideNone }
                    }
                }
                Painel {
                    visible: pagina.detalhes
                    Layout.preferredWidth: pagina.larga ? 310 : -1
                    Layout.maximumWidth: pagina.larga ? 310 : 100000
                    Layout.fillWidth: !pagina.larga
                    Layout.alignment: Qt.AlignTop
                    titulo: "Sugestões"
                    icone: "sparkles"
                    Rotulo { Layout.fillWidth: true; wrapMode: Text.WordWrap; elide: Text.ElideNone; fraco: true; font.pixelSize: Tema.px(13)
                             text: pagina.sugestoes.length > 0 ? "Os jogos de nota mais alta que ainda não estão na lista." : "Dê nota aos jogos para ver sugestões aqui." }
                    Repeater {
                        model: pagina.sugestoes
                        RowLayout {
                            id: sug
                            required property var modelData
                            Layout.fillWidth: true
                            spacing: 10
                            Capa { Layout.preferredWidth: 32; Layout.preferredHeight: 48; raio: 5; url: sug.modelData.cover; nome: ""; corBase: sug.modelData.consoleColor || Tema.surface3
                                   Clique { nome: "Abrir " + sug.modelData.name; raio: 5; onClicked: Nav.openGame(sug.modelData.id) } }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 0
                                Rotulo { text: sug.modelData.name; font.pixelSize: Tema.px(14); font.weight: Tema.peso(Font.Bold); Layout.fillWidth: true }
                                Rotulo { text: "Nota " + sug.modelData.score + " · " + sug.modelData.scoreLabel; fraco: true; font.pixelSize: Tema.px(12); Layout.fillWidth: true }
                            }
                            Botao { compacto: true; icone: "plus"; dica: "Colocar nos favoritos"; enabled: pagina.quantos < 10
                                    onClicked: pagina.colocarNoPrimeiroLivre(sug.modelData.id) }
                        }
                    }
                }
            }
            Item { Layout.preferredHeight: 30 }
        }
    }

    EscolherJogo {
        id: escolher
        titulo: "Qual jogo vai no " + (pagina.vagaEscolhida + 1) + "º lugar?"
        escopo: "favorites"
        vazio: "Nenhum jogo com esse nome fora dos favoritos."
        onEscolhido: function(id, nome) { pagina.colocar(pagina.vagaEscolhida, id) }
    }
}
