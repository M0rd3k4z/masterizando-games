import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Estatísticas: números da biblioteca, gêneros, consoles e a fila.
Item {
    id: pagina
    property var s: ({ hasData: true, story: {}, counts: {}, total: 0, scores: [], difficulties: [], systems: [], genres: [], years: [], subsByGenre: [],
                       favGenres: [], favSubs: [], radar: [], hundredCount: 0, scored: 0,
                       queue: { backlog: 0, wishlist: 0, someday: 0, high: 0, time: "", estimated: 0, missing: 0, bands: [], consoles: [],
                                pace: 0, paceMonths: 0, oldest: [], next: 0, queueMax: 5, balance: [], balanceIn: 0, balanceOut: 0, balancePeak: 1 } })
    property string aba: Nav.params.aba || "geral"
    property string ano: Nav.params.ano || ""      // vazio: o ano de agora
    onAnoChanged: carregar()
    readonly property bool deAgora: !s.ano || s.ano === s.este
    readonly property bool perpetua: aba === "perpetuas"
    // a Biblioteca abre no mesmo ano que está na tela
    function verNaBiblioteca(args) { Nav.openLibrary(Object.assign({ ano: deAgora ? "" : s.ano }, args)) }
    readonly property bool larga: coluna.width >= 900

    function carregar() {
        var r = app.stats(ano || "este")
        if (r.error) { Nav.toast("error", r.error); return }
        s = r
    }
    readonly property var h: s.story || ({})
    readonly property var vazio: ({ titulo: "", texto: "", linhas: [], meses: [], melhores: [], comuns: [], partes: [] })
    function trecho(nome) { var x = h[nome]; return x && x.titulo ? x : vazio }
    // os números da frase ficam acesos; o resto dela, um tom abaixo
    function acender(texto) { return texto.replace(/(\d) (jogo|hora|minuto|ano|m[eê]s)/g, "$1\u00a0$2").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/(\d+(?:[.,\/]\d+)*([ \u00a0](jogos?|horas?|minutos?|anos?|meses|mês))?)/g, "<font color=\"" + Tema.text + "\">$1</font>").replace(/\u00a0/g, "&nbsp;") }
    function plural(n, um, varios) { return n + " " + (n === 1 ? um : varios) }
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
            spacing: 20

            Item { Layout.preferredHeight: 2 }
            Linha {
                Layout.fillWidth: true
                spacing: 12
                ColumnLayout {
                    spacing: 0
                    Layout.fillWidth: true
                    Rotulo { text: "Estatísticas"; titulo: true; font.pixelSize: 38; font.weight: Tema.fino }
                }
                EscolhaAno {
                    objectName: "anoEstatisticas"
                    anos: pagina.perpetua ? [] : (pagina.s.anos || [])      // os recordes não dependem do ano
                    atual: pagina.s.ano || ""
                    onEscolhido: function(a) { pagina.ano = a === pagina.s.este ? "" : a; if (!pagina.deAgora && pagina.aba === "fila") pagina.aba = "geral" }
                }
                Botao {
                    compacto: true; tipo: "contorno"; icone: "sparkles"; text: "Retrospectiva " + pagina.s.year
                    visible: pagina.s.hasData && !pagina.perpetua && (app.retrospectiveSeason || !pagina.deAgora)
                    dica: "Ver como foi o ano"
                    onClicked: Nav.go("retro", { ano: pagina.s.year })
                }
            }
            Abas {
                Layout.fillWidth: true
                atual: pagina.aba
                lista: [{ key: "geral", label: "Visão geral" }, { key: "jeito", label: "Seu jeito" }, { key: "generos", label: "Gêneros" },
                        { key: "consoles", label: "Consoles" }].concat(pagina.deAgora ? [{ key: "fila", label: "Fila" }] : [])
                       .concat([{ key: "infinitos", label: "Infinitos" }, { key: "perpetuas", label: "Perpétuas" }])
                onEscolhida: function(k) { pagina.aba = k }
            }

            // ---------------- Visão geral: quanto, quando, com o quê, o que achou e o que vem ----------------
            ColumnLayout {
                visible: pagina.aba === "geral"
                Layout.fillWidth: true
                Layout.topMargin: 20
                spacing: 52
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 14
                    Text {
                        objectName: "abertura"
                        Layout.fillWidth: true
                        text: pagina.acender(pagina.trecho("abertura").titulo || (pagina.s.hasData ? "Nada anotado em " + pagina.s.year + "." : "As suas estatísticas aparecem quando você adicionar o primeiro jogo."))
                        textFormat: Text.StyledText
                        color: Tema.muted
                        font.family: Tema.fonte; font.weight: Tema.fino
                        font.pixelSize: pagina.larga ? 52 : 36
                        lineHeight: 1.08
                        wrapMode: Text.WordWrap
                    }
                    Rotulo { visible: text !== ""; Layout.fillWidth: true; text: pagina.trecho("abertura").texto; color: Tema.text2; font.pixelSize: 19; wrapMode: Text.WordWrap; elide: Text.ElideNone }
                }
                Trecho {      // a passagem de ano: o que veio junto do ano que acabou
                    id: trechoPassagem
                    objectName: "passagem"
                    readonly property var d: pagina.trecho("passagem")
                    visible: !!d.jogos
                    titulo: d.titulo; texto: d.texto
                    Flow {
                        Layout.fillWidth: true
                        spacing: 20
                        Repeater {
                            model: trechoPassagem.d.jogos || []
                            Item {
                                id: veio
                                required property var modelData
                                width: 104; height: 176
                                Capa { width: 104; height: 146; raio: 4; url: veio.modelData.cover; nome: veio.modelData.name; corBase: Tema.surface3 }
                                Rotulo { y: 154; width: 104; text: veio.modelData.antes; fraco: true; font.pixelSize: 13 }
                                Clique { id: areaVeio; raio: 4; nome: "Abrir " + veio.modelData.name; onClicked: Nav.openGame(veio.modelData.id) }
                                Loader { active: areaVeio.containsMouse; sourceComponent: Component { Dica { parent: veio; visible: true; text: veio.modelData.name } } }
                            }
                        }
                    }
                }
                Trecho {
                    id: trechoMeses
                    readonly property var d: pagina.trecho("meses")
                    visible: d.meses.length > 0
                    largo: true
                    titulo: d.titulo; texto: d.texto
                    MesesCapas { Layout.fillWidth: true; meses: trechoMeses.d.meses; pico: trechoMeses.d.pico || 1 }
                }
                Trecho {
                    id: trechoTempo
                    readonly property var d: pagina.trecho("tempo")
                    visible: d.linhas.length > 0
                    titulo: d.titulo; texto: d.texto
                    TempoDosJogos { Layout.fillWidth: true; linhas: trechoTempo.d.linhas; estreito: trechoTempo.width < 700 }
                }
                Trecho {
                    id: trechoDepois
                    objectName: "posZeramento"
                    readonly property var d: pagina.trecho("posZeramento")
                    visible: d.linhas.length > 0
                    titulo: d.titulo; texto: d.texto
                    TempoDosJogos { Layout.fillWidth: true; linhas: trechoDepois.d.linhas; estreito: trechoDepois.width < 700 }
                }
                Trecho {
                    id: trechoNotas
                    readonly property var d: pagina.trecho("notas")
                    visible: d.titulo !== ""
                    titulo: d.titulo; texto: d.texto
                    Histograma { Layout.fillWidth: true; Layout.maximumWidth: 720; Layout.preferredHeight: 210; barras: pagina.s.scores; comuns: trechoNotas.d.comuns }
                    Rotulo { Layout.topMargin: 26; text: "As suas maiores notas"; fraco: true; font.pixelSize: 16 }
                    Flow {
                        Layout.fillWidth: true
                        spacing: 20
                        Repeater {
                            model: trechoNotas.d.melhores
                            Item {
                                id: melhor
                                required property var modelData
                                width: 104; height: 198
                                Capa { id: capaMelhor; width: 104; height: 146; raio: 4; url: melhor.modelData.cover; nome: melhor.modelData.name; corBase: Tema.surface3 }
                                Rotulo { y: 154; text: melhor.modelData.score; font.pixelSize: 20 }
                                Rotulo { y: 179; width: 104; text: melhor.modelData.scoreLabel; fraco: true; font.pixelSize: 13 }
                                Clique { id: areaMelhor; raio: 4; nome: "Abrir " + melhor.modelData.name; onClicked: Nav.openGame(melhor.modelData.id) }
                                Loader { active: areaMelhor.containsMouse; sourceComponent: Component { Dica { parent: melhor; visible: true; text: melhor.modelData.name } } }
                            }
                        }
                    }
                    Botao { Layout.leftMargin: -12; tipo: "fantasma"; compacto: true; icone: "heart"; text: "Os seus favoritos"; onClicked: Nav.go("favorites", {}) }
                }
                Trecho {
                    id: trechoAdiante
                    readonly property var d: pagina.trecho("adiante")
                    visible: d.partes.length > 0
                    titulo: d.titulo; texto: d.texto
                    BarraBiblioteca { Layout.fillWidth: true; partes: trechoAdiante.d.partes }
                    Botao { Layout.leftMargin: -12; visible: pagina.s.queue.backlog > 0; tipo: "fantasma"; compacto: true; icone: "arrow-right"; text: "Entender a fila"; onClicked: { pagina.aba = "fila"; rolagem.contentItem.contentY = 0 } }
                }
                // o que não cabe na história, mas é bom saber
                ColumnLayout {
                    visible: pagina.s.hasData
                    Layout.fillWidth: true
                    spacing: 28
                    Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Tema.line }
                    Flow {
                        Layout.fillWidth: true
                        spacing: 48
                        Repeater {
                            model: [
                                { r: "Último zerado", v: pagina.s.lastFinished ? pagina.s.lastFinished.name : "", e: pagina.s.lastFinished ? "em " + pagina.s.lastFinished.extra : "", id: pagina.s.lastFinished ? pagina.s.lastFinished.id : 0 },
                                { r: "Mais curto", v: pagina.s.shortest ? pagina.s.shortest.name : "", e: pagina.s.shortest ? pagina.s.shortest.extra : "", id: pagina.s.shortest ? pagina.s.shortest.id : 0 },
                                { r: "Com 100%", v: pagina.s.hundredCount > 0 ? pagina.plural(pagina.s.hundredCount, "jogo", "jogos") : "", e: "", id: 0 },
                                { r: "Em abandonados", v: (pagina.s.counts.dropped || 0) > 0 ? pagina.s.timeDropped : "", e: "em " + pagina.plural(pagina.s.counts.dropped || 0, "jogo", "jogos"), id: 0 },
                                { r: "Em rejogadas", v: pagina.s.replays > 0 ? pagina.s.timeReplays || "0h" : "", e: "em " + pagina.plural(pagina.s.replays || 0, "vez", "vezes"), id: 0 }
                            ].filter(function(f) { return !!f.v })
                            Item {
                                id: fato
                                required property var modelData
                                width: Math.min(260, linhasFato.implicitWidth); height: linhasFato.implicitHeight
                                Column {
                                    id: linhasFato
                                    spacing: 4
                                    Rotulo { text: fato.modelData.r; fraco: true; font.pixelSize: 14 }
                                    Rotulo { width: Math.min(implicitWidth, 260); text: fato.modelData.v; font.pixelSize: 18 }
                                    Rotulo { text: fato.modelData.e; fraco: true; font.pixelSize: 14 }
                                }
                                Clique { enabled: fato.modelData.id > 0; raio: 4; nome: "Abrir " + fato.modelData.v; onClicked: Nav.openGame(fato.modelData.id) }
                            }
                        }
                    }
                }
            }

            // ---------------- Seu jeito: hábitos que os dados mostram ----------------
            ColumnLayout {
                visible: pagina.aba === "jeito"
                Layout.fillWidth: true
                Layout.topMargin: 20
                spacing: 52
                Rotulo {
                    visible: !["comecoAoFim", "duracaoNota", "diaSemana", "abandono"].some(function(n) { return pagina.trecho(n).titulo !== "" })
                    fraco: true; text: pagina.s.year + " ainda tem poucos jogos zerados para mostrar o seu jeito de jogar."
                }
                Trecho {
                    visible: titulo !== ""
                    titulo: pagina.trecho("duracaoNota").titulo; texto: pagina.trecho("duracaoNota").texto
                    BarrasSimples { Layout.fillWidth: true; linhas: pagina.trecho("duracaoNota").linhas }
                }
                Trecho {
                    visible: titulo !== ""
                    titulo: pagina.trecho("comecoAoFim").titulo; texto: pagina.trecho("comecoAoFim").texto
                    BarrasSimples { Layout.fillWidth: true; linhas: pagina.trecho("comecoAoFim").linhas }
                }
                Trecho {
                    visible: titulo !== ""
                    titulo: pagina.trecho("diaSemana").titulo; texto: pagina.trecho("diaSemana").texto
                    Histograma { Layout.fillWidth: true; Layout.maximumWidth: 720; Layout.alignment: Qt.AlignLeft; Layout.preferredHeight: 210; barras: pagina.trecho("diaSemana").barras || []; comuns: pagina.trecho("diaSemana").comuns }
                }
                Trecho {
                    visible: titulo !== ""
                    titulo: pagina.trecho("abandono").titulo; texto: pagina.trecho("abandono").texto
                    Repeater {
                        model: pagina.trecho("abandono").linhas
                        Item {
                            id: largado
                            required property var modelData
                            Layout.fillWidth: true
                            implicitHeight: Math.max(66, motivo.implicitHeight + 34)
                            Capa { width: 42; height: 60; raio: 3; url: largado.modelData.jogo.cover; nome: ""; corBase: Tema.surface3 }
                            Rotulo { x: 62; width: parent.width - 62 - 110; text: largado.modelData.jogo.name; font.pixelSize: 16; color: areaLargado.containsMouse ? Tema.text : Tema.text2 }
                            Rotulo { anchors.right: parent.right; text: largado.modelData.tempo; fraco: true; font.pixelSize: 15 }
                            Rotulo { id: motivo; visible: text !== ""; x: 62; y: 26; width: parent.width - 62 - 110; text: largado.modelData.motivo ? "“" + largado.modelData.motivo + "”" : ""
                                     fraco: true; font.pixelSize: 15; lineHeight: 1.2; wrapMode: Text.WordWrap; maximumLineCount: 2 }
                            Clique { id: areaLargado; raio: 4; folga: 0; nome: "Abrir " + largado.modelData.jogo.name; onClicked: Nav.openGame(largado.modelData.jogo.id) }
                        }
                    }
                }
            }

            // ---------------- Gêneros ----------------
            ColumnLayout {
                visible: pagina.aba === "generos"
                Layout.fillWidth: true
                Layout.topMargin: 20
                spacing: 52
                Rotulo { visible: !pagina.trecho("generos").titulo; fraco: true; text: "Nenhum jogo zerado com gênero em " + pagina.s.year + "." }
                Trecho {
                    visible: titulo !== ""
                    titulo: pagina.trecho("generos").titulo; texto: pagina.trecho("generos").texto
                    TabelaBarras { Layout.fillWidth: true; linhas: pagina.trecho("generos").linhas; filtro: "genre"; onAbrir: function(a) { pagina.verNaBiblioteca(a) } }
                }
                Trecho {
                    id: porDentro
                    // só os gêneros em que há o que comparar
                    readonly property var lista: pagina.s.subsByGenre.filter(function(g) { return g.types.length > 1 })
                    visible: lista.length > 0
                    titulo: "Por dentro de cada gênero"
                    texto: "Os subgêneros dos jogos que você zerou."
                    GridLayout {
                        Layout.fillWidth: true
                        columns: width >= 700 ? 2 : 1
                        columnSpacing: 48
                        rowSpacing: 34
                        Repeater {
                            model: porDentro.lista
                            ColumnLayout {
                                id: grupo
                                required property var modelData
                                Layout.fillWidth: true
                                Layout.preferredWidth: 1
                                Layout.alignment: Qt.AlignTop
                                spacing: 6
                                Rotulo { Layout.bottomMargin: 4; text: grupo.modelData.genre; font.pixelSize: 18 }
                                Repeater {
                                    model: grupo.modelData.types
                                    RowLayout {
                                        id: tipo
                                        required property var modelData
                                        Layout.fillWidth: true
                                        spacing: 16
                                        Rotulo { Layout.preferredWidth: 170; wrapMode: Text.WordWrap; maximumLineCount: 2; text: tipo.modelData.label; fraco: true; font.pixelSize: 15 }
                                        BarraFina { Layout.fillWidth: true; folga: 36; pct: tipo.modelData.pct; valor: tipo.modelData.games; destaque: tipo.modelData.pct === 100 && grupo.modelData.types[1].pct < 100 }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // ---------------- Consoles e anos ----------------
            ColumnLayout {
                visible: pagina.aba === "consoles"
                Layout.fillWidth: true
                Layout.topMargin: 20
                spacing: 52
                Rotulo { visible: !pagina.trecho("consoles").titulo; fraco: true; text: "Nenhum jogo zerado com console em " + pagina.s.year + "." }
                Trecho {
                    visible: titulo !== ""
                    titulo: pagina.trecho("consoles").titulo; texto: pagina.trecho("consoles").texto
                    TabelaBarras { Layout.fillWidth: true; linhas: pagina.trecho("consoles").linhas; filtro: "console"; onAbrir: function(a) { pagina.verNaBiblioteca(a) } }
                }
                Trecho {
                    visible: titulo !== ""
                    titulo: pagina.trecho("dificuldade").titulo; texto: pagina.trecho("dificuldade").texto
                    BarrasSimples { Layout.fillWidth: true; linhas: pagina.trecho("dificuldade").linhas }
                }
            }

            // ---------------- Fila ----------------
            ColumnLayout {
                id: abaFila
                readonly property var d: pagina.trecho("fila")
                readonly property var saldo: d.saldo && d.saldo.titulo ? d.saldo : pagina.vazio
                readonly property var duracao: d.duracao && d.duracao.titulo ? d.duracao : pagina.vazio
                visible: pagina.aba === "fila"
                Layout.fillWidth: true
                Layout.topMargin: 20
                spacing: 52
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 14
                    Text {
                        Layout.fillWidth: true
                        text: pagina.acender(abaFila.d.titulo)
                        textFormat: Text.StyledText
                        color: Tema.muted
                        font.family: Tema.fonte; font.weight: Tema.fino
                        font.pixelSize: pagina.larga ? 44 : 32
                        lineHeight: 1.08
                        wrapMode: Text.WordWrap
                    }
                    Rotulo { visible: text !== ""; Layout.fillWidth: true; text: abaFila.d.texto; color: Tema.text2; font.pixelSize: 18; wrapMode: Text.WordWrap; elide: Text.ElideNone }
                    Botao { Layout.leftMargin: -12; visible: pagina.s.queue.backlog > 0; tipo: "fantasma"; compacto: true; icone: "list"; text: "Ver a fila na Biblioteca"; onClicked: Nav.openLibrary({ status: "backlog" }) }
                }
                Trecho {
                    visible: titulo !== ""
                    titulo: abaFila.saldo.titulo; texto: abaFila.saldo.texto
                    Row {
                        id: saldo
                        Layout.fillWidth: true
                        height: 190
                        Repeater {
                            model: pagina.s.queue.balance
                            Item {
                                id: mesSaldo
                                required property var modelData
                                width: saldo.width / Math.max(1, pagina.s.queue.balance.length)
                                height: saldo.height
                                Row {
                                    anchors.bottom: rotuloSaldo.top
                                    anchors.bottomMargin: 8
                                    spacing: 2
                                    Repeater {
                                        model: [{ n: mesSaldo.modelData["in"], cor: Tema.contexto }, { n: mesSaldo.modelData.out, cor: Tema.text }]
                                        Item {
                                            id: barraSaldo
                                            required property var modelData
                                            width: 24; height: 160
                                            Rectangle {
                                                id: corpoBarra
                                                anchors.bottom: parent.bottom
                                                width: parent.width
                                                height: barraSaldo.modelData.n > 0 ? Math.max(4, 132 * barraSaldo.modelData.n / Math.max(1, pagina.s.queue.balancePeak)) : 0
                                                topLeftRadius: Math.min(4, height / 2); topRightRadius: Math.min(4, height / 2)
                                                color: barraSaldo.modelData.cor
                                            }
                                            Rotulo { anchors.bottom: corpoBarra.top; anchors.bottomMargin: 3; anchors.horizontalCenter: parent.horizontalCenter
                                                     visible: barraSaldo.modelData.n > 0; text: barraSaldo.modelData.n; color: Tema.text2; font.pixelSize: 14 }
                                        }
                                    }
                                }
                                Rectangle { width: parent.width; height: 1; color: Tema.line2; anchors.bottom: rotuloSaldo.top; anchors.bottomMargin: 7 }
                                Rotulo { id: rotuloSaldo; anchors.bottom: parent.bottom; text: mesSaldo.modelData.label; color: mesSaldo.modelData["in"] + mesSaldo.modelData.out > 0 ? Tema.text2 : Tema.faint; font.pixelSize: 15 }
                            }
                        }
                    }
                    Row {
                        spacing: 24
                        Repeater {
                            model: [{ n: "Entraram", cor: Tema.contexto }, { n: "Saíram", cor: Tema.text }]
                            Row { required property var modelData; spacing: 8
                                  Rectangle { width: 10; height: 10; radius: 3; color: parent.modelData.cor; anchors.verticalCenter: parent.verticalCenter }
                                  Rotulo { text: parent.modelData.n; fraco: true; font.pixelSize: 14 } }
                        }
                    }
                }
                Trecho {
                    visible: titulo !== ""
                    titulo: abaFila.duracao.titulo; texto: abaFila.duracao.texto
                    BarrasSimples { visible: linhas.length > 0; Layout.fillWidth: true; linhas: abaFila.duracao.linhas }
                }
                Trecho {
                    visible: pagina.s.queue.oldest.length > 0
                    titulo: "Quem espera há mais tempo"
                    texto: "Que tal dar uma chance a um deles?"
                    Repeater {
                        model: pagina.s.queue.oldest
                        Item {
                            id: antigo
                            required property var modelData
                            Layout.fillWidth: true
                            implicitHeight: 52
                            RowLayout {
                                anchors.fill: parent
                                spacing: 16
                                Capa { Layout.preferredWidth: 36; Layout.preferredHeight: 50; raio: 3; url: antigo.modelData.cover; nome: ""; corBase: Tema.surface3 }
                                Rotulo { Layout.fillWidth: true; text: antigo.modelData.name; font.pixelSize: 16; color: areaAntigo.containsMouse ? Tema.text : Tema.text2 }
                                Rotulo { visible: antigo.modelData.console !== ""; text: antigo.modelData.console; fraco: true; font.pixelSize: 14 }
                                Rotulo { Layout.preferredWidth: 110; horizontalAlignment: Text.AlignRight; text: antigo.modelData.waiting; fraco: true; font.pixelSize: 15 }
                            }
                            Clique { id: areaAntigo; raio: 4; folga: 0; nome: "Abrir " + antigo.modelData.name; onClicked: Nav.openGame(antigo.modelData.id) }
                        }
                    }
                }
                Trecho {
                    visible: pagina.s.queue.consoles.length > 1
                    titulo: "Onde estão os jogos que esperam"
                    texto: "Contam os da fila e os desejados que têm console anotado."
                    BarrasSimples { Layout.fillWidth: true
                        linhas: pagina.s.queue.consoles.map(function(c) { return { nome: c.label, jogos: c.games, pct: c.pct, destaque: c.pct === 100 } }) }
                }
            }

            // ---------------- Infinitos: futebol, basquete e outros que não se zeram ----------------
            ColumnLayout {
                id: abaInfinitos
                objectName: "abaInfinitos"
                readonly property var d: pagina.trecho("infinitos")
                readonly property var meses: d.meses && d.meses.titulo ? d.meses : pagina.vazio
                readonly property var vezes: d.jogatinas && d.jogatinas.titulo ? d.jogatinas : pagina.vazio
                visible: pagina.aba === "infinitos"
                Layout.fillWidth: true
                Layout.topMargin: 20
                spacing: 52
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 14
                    Text {
                        Layout.fillWidth: true
                        text: pagina.acender(abaInfinitos.d.titulo || "Um lugar só para os jogos sem fim.")
                        textFormat: Text.StyledText
                        color: Tema.muted
                        font.family: Tema.fonte; font.weight: Tema.fino
                        font.pixelSize: pagina.larga ? 44 : 32
                        lineHeight: 1.08
                        wrapMode: Text.WordWrap
                    }
                    Rotulo { Layout.fillWidth: true; Layout.maximumWidth: 760; color: Tema.text2; font.pixelSize: 18; lineHeight: 1.2; wrapMode: Text.WordWrap; elide: Text.ElideNone
                             text: abaInfinitos.d.texto || "Futebol, basquete e outros que não dá para zerar. Abra a página do jogo, toque no lápis e escolha a situação Infinito: ele sai das contas dos zerados e ganha os números dele aqui." }
                    Botao { Layout.topMargin: 6; visible: !abaInfinitos.d.titulo && pagina.s.hasData; tipo: "contorno"; icone: "library-big"; text: "Escolher na Biblioteca"; onClicked: Nav.openLibrary({}) }
                }
                Trecho {
                    id: tempoInfinitos
                    readonly property var d: abaInfinitos.d.tempo || pagina.vazio
                    visible: d.linhas.length > 0
                    titulo: d.titulo; texto: d.texto
                    TempoDosJogos { Layout.fillWidth: true; linhas: tempoInfinitos.d.linhas; estreito: tempoInfinitos.width < 700 }
                }
                Trecho {
                    visible: titulo !== ""
                    titulo: abaInfinitos.meses.titulo; texto: abaInfinitos.meses.texto
                    BarrasSimples { Layout.fillWidth: true; larguraNome: 48; linhas: abaInfinitos.meses.linhas }
                }
                Trecho {
                    visible: titulo !== ""
                    titulo: abaInfinitos.vezes.titulo; texto: abaInfinitos.vezes.texto
                    Flow {
                        Layout.fillWidth: true
                        spacing: 48
                        Repeater {
                            model: abaInfinitos.vezes.fatos || []
                            Column {
                                id: fatoInfinito
                                required property var modelData
                                spacing: 4
                                Rotulo { text: fatoInfinito.modelData.nome; fraco: true; font.pixelSize: 14 }
                                Rotulo { text: fatoInfinito.modelData.valor; font.pixelSize: 26; font.weight: Tema.fino }
                                Rotulo { width: Math.min(implicitWidth, 260); text: fatoInfinito.modelData.extra; fraco: true; font.pixelSize: 14; wrapMode: Text.WordWrap; elide: Text.ElideNone }
                            }
                        }
                    }
                }
            }

            // ---------------- Estatísticas Perpétuas: recordes de todos os anos ----------------
            ColumnLayout {
                id: abaPerpetua
                objectName: "perpetuas"
                readonly property var d: pagina.trecho("perpetuas")
                visible: pagina.perpetua
                Layout.fillWidth: true
                Layout.topMargin: 20
                spacing: 52
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 14
                    Rotulo { text: "Estatísticas Perpétuas"; fraco: true; font.pixelSize: 19 }
                    Text {
                        Layout.fillWidth: true
                        text: pagina.acender(abaPerpetua.d.titulo || "Os seus recordes aparecem quando você adicionar o primeiro jogo.")
                        textFormat: Text.StyledText
                        color: Tema.muted
                        font.family: Tema.fonte; font.weight: Tema.fino
                        font.pixelSize: pagina.larga ? 44 : 32
                        lineHeight: 1.08
                        wrapMode: Text.WordWrap
                    }
                    Rotulo { visible: text !== ""; Layout.fillWidth: true; text: abaPerpetua.d.texto; color: Tema.text2; font.pixelSize: 18; wrapMode: Text.WordWrap; elide: Text.ElideNone }
                }
                Repeater {
                    model: abaPerpetua.d.grupos || []
                    ColumnLayout {
                        id: grupoRecordes
                        required property var modelData
                        Layout.fillWidth: true
                        spacing: 28
                        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Tema.line }
                        Rotulo { text: grupoRecordes.modelData.nome; font.pixelSize: 26; font.weight: Font.Normal }
                        GridLayout {
                            Layout.fillWidth: true
                            columns: width >= 900 ? 2 : 1
                            columnSpacing: 48
                            rowSpacing: 44
                            Repeater {
                                model: grupoRecordes.modelData.recordes
                                Recorde {
                                    required property var modelData
                                    objectName: "recorde"
                                    recorde: modelData
                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 1
                                    Layout.alignment: Qt.AlignTop
                                }
                            }
                        }
                    }
                }
                Trecho {
                    visible: titulo !== ""
                    titulo: pagina.trecho("anos").titulo; texto: pagina.trecho("anos").texto
                    TabelaBarras { Layout.fillWidth: true; linhas: pagina.trecho("anos").linhas }
                }
            }

            Item { Layout.preferredHeight: 60 }
        }
    }
}
