import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Estatísticas: números da biblioteca, gêneros, consoles, a fila e as medalhas.
Item {
    id: pagina
    property var s: ({ hasData: true, counts: {}, total: 0, scores: [], difficulties: [], systems: [], genres: [], years: [], subsByGenre: [],
                       favGenres: [], favSubs: [], radar: [], medals: [], hundredCount: 0, scored: 0,
                       queue: { backlog: 0, wishlist: 0, someday: 0, high: 0, time: "", estimated: 0, missing: 0, bands: [], consoles: [],
                                pace: 0, paceMonths: 0, oldest: [], next: 0, queueMax: 5, balance: [], balanceIn: 0, balanceOut: 0, balancePeak: 1 } })
    property string aba: Nav.params.aba || "geral"
    readonly property bool larga: coluna.width >= 900
    readonly property int medalhasGanhas: s.medals.filter(function(m) { return m.tier > 0 }).length

    function carregar() {
        var r = app.stats()
        if (r.error) { Nav.toast("error", r.error); return }
        s = r
    }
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
            RowLayout {
                Layout.fillWidth: true
                spacing: 12
                ColumnLayout {
                    spacing: 0
                    Layout.fillWidth: true
                    Rotulo { text: "Estatísticas"; titulo: true; font.pixelSize: Tema.tTitulo; font.weight: Font.ExtraBold }
                    Rotulo { text: pagina.plural(pagina.s.total || 0, "jogo na biblioteca", "jogos na biblioteca"); fraco: true }
                }
                Botao {
                    compacto: true; tipo: "contorno"; icone: "sparkles"; text: "Retrospectiva " + pagina.s.year
                    visible: pagina.s.hasData
                    dica: "Ver como foi o ano"
                    onClicked: Nav.go("retro", {})
                }
            }
            Abas {
                Layout.fillWidth: true
                atual: pagina.aba
                lista: [{ key: "geral", label: "Visão geral" }, { key: "generos", label: "Gêneros" },
                        { key: "consoles", label: "Consoles e anos" }, { key: "fila", label: "Fila" }, { key: "medalhas", label: "Medalhas" }]
                onEscolhida: function(k) { pagina.aba = k }
            }

            // ---------------- Visão geral ----------------
            ColumnLayout {
                visible: pagina.aba === "geral"
                Layout.fillWidth: true
                spacing: 20
                GridLayout {
                    Layout.fillWidth: true
                    columns: Math.max(2, Math.floor(width / 230))
                    columnSpacing: 14
                    rowSpacing: 14
                    Numero { Layout.fillWidth: true; legenda: "Zerados"; icone: "circle-check"; corIcone: Tema.statusColor("played")
                             valor: pagina.s.counts.played || 0; detalhe: (pagina.s.finishedYear || 0) + " em " + (pagina.s.year || "") }
                    Numero { Layout.fillWidth: true; legenda: "Jogando agora"; icone: "circle-play"; corIcone: Tema.statusColor("playing")
                             valor: pagina.s.counts.playing || 0 }
                    Numero { Layout.fillWidth: true; legenda: "Na fila e desejados"; icone: "bookmark"; corIcone: Tema.statusColor("backlog")
                             valor: (pagina.s.counts.backlog || 0) + (pagina.s.counts.wishlist || 0)
                             detalhe: (pagina.s.counts.backlog || 0) + " na fila, " + (pagina.s.counts.wishlist || 0) + " desejados" }
                    Numero { Layout.fillWidth: true; legenda: "Abandonados"; icone: "circle-x"; corIcone: Tema.statusColor("dropped")
                             valor: pagina.s.counts.dropped || 0; detalhe: "Tempo: " + (pagina.s.timeDropped || "0h") }
                    Numero { Layout.fillWidth: true; legenda: "Nota média"; icone: "star"; corIcone: Tema.star
                             valor: pagina.s.avg || "—"; detalhe: pagina.s.avgLabel ? pagina.s.avgLabel + ", em " + pagina.plural(pagina.s.scored, "jogo", "jogos") : "" }
                    Numero { Layout.fillWidth: true; legenda: "Tempo jogado"; icone: "clock"; valor: pagina.s.timeAll || "0h"
                             detalhe: pagina.s.replays > 0 ? "Inclui " + pagina.s.timeReplays + " de rejogadas" : "Zerados e jogando: " + (pagina.s.timeSheet || "0h") }
                    Numero { Layout.fillWidth: true; legenda: "Jogos com 100%"; icone: "trophy"; dourado: true
                             valor: pagina.s.hundredCount || 0; detalhe: (pagina.s.hundredYear || 0) + " em " + (pagina.s.year || "") }
                    Numero { Layout.fillWidth: true; legenda: "Dias de jornada"; icone: "calendar"
                             valor: pagina.s.journeyDays >= 0 ? pagina.s.journeyDays : "—"
                             detalhe: pagina.s.journeyStart ? "Desde " + pagina.s.journeyStart + (pagina.s.journeySet ? "" : " (primeiro jogo)") : "Defina em Ajustes" }
                }

                GridLayout {
                    Layout.fillWidth: true
                    columns: pagina.larga ? 2 : 1
                    columnSpacing: 20
                    rowSpacing: 20
                    Painel {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.alignment: Qt.AlignTop
                        titulo: "Notas que você deu"
                        icone: "star"
                        Rotulo { visible: !pagina.s.scored; fraco: true; text: "Nenhum jogo com nota ainda." }
                        Histograma { visible: pagina.s.scored > 0; Layout.fillWidth: true; Layout.preferredHeight: 170; barras: pagina.s.scores }
                        Flow {
                            visible: pagina.s.scored > 0
                            Layout.fillWidth: true
                            spacing: 6
                            Repeater {
                                model: pagina.s.scores.filter(function(b) { return b.games > 0 }).reverse()
                                Rectangle {
                                    id: legenda
                                    required property var modelData
                                    height: 26
                                    width: textoLegenda.implicitWidth + 30
                                    radius: 13
                                    color: Tema.surface2
                                    Rectangle { x: 8; anchors.verticalCenter: parent.verticalCenter; width: 10; height: 10; radius: 5; color: legenda.modelData.color }
                                    Text { id: textoLegenda; x: 24; anchors.verticalCenter: parent.verticalCenter
                                           text: legenda.modelData.value + " " + legenda.modelData.label; color: Tema.text2; font.family: Tema.fonte; font.pixelSize: 12 }
                                }
                            }
                        }
                    }
                    Painel {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.alignment: Qt.AlignTop
                        titulo: "Destaques"
                        icone: "sparkles"
                        Repeater {
                            model: [
                                { r: "Último zerado", j: pagina.s.lastFinished }, { r: "Mais longo", j: pagina.s.longest }, { r: "Mais curto", j: pagina.s.shortest }
                            ]
                            RowLayout {
                                id: dest
                                required property var modelData
                                Layout.fillWidth: true
                                spacing: 12
                                Rotulo { text: dest.modelData.r; fraco: true; font.pixelSize: 14; Layout.preferredWidth: 110 }
                                Rotulo {
                                    text: dest.modelData.j ? dest.modelData.j.name : "—"
                                    font.weight: Font.Bold
                                    Layout.fillWidth: true
                                    color: dest.modelData.j ? Tema.text : Tema.muted
                                    MouseArea { anchors.fill: parent; enabled: !!dest.modelData.j; cursorShape: Qt.PointingHandCursor
                                                onClicked: Nav.openGame(dest.modelData.j.id) }
                                }
                                Rotulo { text: dest.modelData.j ? dest.modelData.j.extra : ""; fraco: true; font.pixelSize: 14 }
                            }
                        }
                        Rectangle { Layout.fillWidth: true; height: 1; color: Tema.line; Layout.topMargin: 4; Layout.bottomMargin: 4 }
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 10
                            Botao { text: "Diário"; icone: "notebook-text"; compacto: true; onClicked: Nav.go("diary", {}) }
                            Botao { text: "Resumo do ano"; icone: "calendar-days"; compacto: true; onClicked: Nav.go("diary", { aba: "ano" }) }
                            Botao { text: "Favoritos"; icone: "heart"; compacto: true; onClicked: Nav.go("favorites", {}) }
                        }
                    }
                }
            }

            // ---------------- Gêneros ----------------
            ColumnLayout {
                visible: pagina.aba === "generos"
                Layout.fillWidth: true
                spacing: 20
                Rotulo { text: "Contam só os jogos zerados."; fraco: true; font.pixelSize: 14 }
                GridLayout {
                    Layout.fillWidth: true
                    columns: pagina.larga ? 2 : 1
                    columnSpacing: 20
                    rowSpacing: 20
                    Painel {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 3
                        Layout.alignment: Qt.AlignTop
                        titulo: "Gêneros mais jogados"
                        icone: "chart-column"
                        Rotulo { visible: pagina.s.genres.length === 0; fraco: true; text: "Nenhum jogo zerado com gênero ainda." }
                        Repeater {
                            model: pagina.s.genres
                            Barra { required property var modelData; Layout.fillWidth: true; rotulo: modelData.label; pct: modelData.pct
                                    valor: modelData.games; extra: modelData.time }
                        }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 2
                        Layout.alignment: Qt.AlignTop
                        spacing: 20
                        Painel {
                            visible: pagina.s.radar.length >= 3
                            Layout.fillWidth: true
                            titulo: "O seu perfil"
                            icone: "radar"
                            Radar { Layout.fillWidth: true; Layout.preferredHeight: 250; eixos: pagina.s.radar }
                        }
                        Painel {
                            Layout.fillWidth: true
                            titulo: "Gêneros favoritos"
                            icone: "heart"
                            Rotulo { Layout.fillWidth: true; wrapMode: Text.WordWrap; elide: Text.ElideNone; fraco: true; font.pixelSize: 13
                                     text: "Maior nota média entre os gêneros com pelo menos 2 jogos com nota." }
                            Repeater {
                                model: pagina.s.favGenres
                                RowLayout {
                                    id: fg
                                    required property var modelData
                                    required property int index
                                    Layout.fillWidth: true
                                    Rotulo { text: (fg.index + 1) + "º"; fraco: true; Layout.preferredWidth: 28 }
                                    Rotulo { text: fg.modelData.label; font.weight: Font.Bold; Layout.fillWidth: true }
                                    Rotulo { text: "média " + fg.modelData.avg + " em " + fg.modelData.games + " jogos"; fraco: true; font.pixelSize: 13 }
                                }
                            }
                            Rotulo { visible: pagina.s.favSubs.length > 0; text: "Subgêneros favoritos"; font.weight: Font.Bold; Layout.topMargin: 10 }
                            Repeater {
                                model: pagina.s.favSubs
                                RowLayout {
                                    id: fs
                                    required property var modelData
                                    required property int index
                                    Layout.fillWidth: true
                                    Rotulo { text: (fs.index + 1) + "º"; fraco: true; Layout.preferredWidth: 28 }
                                    Rotulo { text: fs.modelData.label; Layout.fillWidth: true; font.pixelSize: 14 }
                                    Rotulo { text: fs.modelData.avg; fraco: true; font.pixelSize: 13 }
                                }
                            }
                        }
                    }
                }
                GridLayout {
                    Layout.fillWidth: true
                    columns: pagina.larga ? 2 : 1
                    columnSpacing: 20
                    rowSpacing: 20
                    Repeater {
                        model: pagina.s.subsByGenre
                        Painel {
                            id: painelSub
                            required property var modelData
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            Layout.alignment: Qt.AlignTop
                            titulo: modelData.genre + " (" + pagina.plural(modelData.games, "jogo", "jogos") + ")"
                            Repeater {
                                model: painelSub.modelData.types
                                Barra { required property var modelData; Layout.fillWidth: true; rotulo: modelData.label; pct: modelData.pct
                                        valor: modelData.games; larguraRotulo: 180 }
                            }
                        }
                    }
                }
            }

            // ---------------- Consoles e anos ----------------
            GridLayout {
                visible: pagina.aba === "consoles"
                Layout.fillWidth: true
                columns: pagina.larga ? 2 : 1
                columnSpacing: 20
                rowSpacing: 20
                Painel {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    Layout.alignment: Qt.AlignTop
                    Layout.rowSpan: pagina.larga ? 2 : 1
                    titulo: "Consoles (zerados)"
                    icone: "gamepad-2"
                    Rotulo { visible: pagina.s.systems.length === 0; fraco: true; text: "Nenhum jogo zerado com console ainda." }
                    Repeater {
                        model: pagina.s.systems
                        Barra { required property var modelData; Layout.fillWidth: true; rotulo: modelData.label; pct: modelData.pct
                                valor: modelData.games; extra: modelData.time; larguraRotulo: 130
                                cor: Tema.destacar(app.consoleColor(modelData.label) || Tema.accent) }
                    }
                }
                Painel {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    Layout.alignment: Qt.AlignTop
                    titulo: "Zerados por ano"
                    icone: "calendar"
                    Rotulo { visible: pagina.s.years.length === 0; fraco: true; text: "Nenhum jogo com data de término ainda." }
                    Repeater {
                        model: pagina.s.years
                        Barra { required property var modelData; Layout.fillWidth: true; rotulo: modelData.label; pct: modelData.pct
                                valor: modelData.games; extra: modelData.time; larguraRotulo: 70 }
                    }
                }
                Painel {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    Layout.alignment: Qt.AlignTop
                    titulo: "Dificuldade"
                    icone: "triangle-alert"
                    Repeater {
                        model: pagina.s.difficulties
                        Barra { required property var modelData; Layout.fillWidth: true; rotulo: modelData.value + " " + modelData.label
                                pct: modelData.pct; valor: modelData.games; cor: modelData.color; larguraRotulo: 150 }
                    }
                }
            }

            // ---------------- Fila ----------------
            ColumnLayout {
                visible: pagina.aba === "fila"
                Layout.fillWidth: true
                spacing: 20
                GridLayout {
                    Layout.fillWidth: true
                    columns: Math.max(2, Math.floor(width / 230))
                    columnSpacing: 14
                    rowSpacing: 14
                    Numero { Layout.fillWidth: true; legenda: "Na fila"; icone: "bookmark"; corIcone: Tema.statusColor("backlog")
                             valor: pagina.s.queue.backlog; detalhe: pagina.s.queue.next + " de " + pagina.s.queue.queueMax + " nos próximos" }
                    Numero { Layout.fillWidth: true; legenda: "Lista de desejos"; icone: "heart"; corIcone: Tema.statusColor("wishlist")
                             valor: pagina.s.queue.wishlist; detalhe: pagina.s.queue.high > 0 ? pagina.plural(pagina.s.queue.high, "jogo que você quer muito", "jogos que você quer muito") : "" }
                    Numero { Layout.fillWidth: true; legenda: "Tempo estimado da fila"; icone: "hourglass"
                             valor: pagina.s.queue.time || "—"
                             detalhe: pagina.s.queue.missing > 0 ? pagina.plural(pagina.s.queue.missing, "jogo sem estimativa", "jogos sem estimativa") : "Todos com estimativa" }
                    Numero { Layout.fillWidth: true; legenda: "No seu ritmo"; icone: "activity"
                             valor: pagina.s.queue.paceMonths > 0 ? (pagina.s.queue.paceMonths >= 24 ? Math.round(pagina.s.queue.paceMonths / 12) + " anos" : pagina.plural(pagina.s.queue.paceMonths, "mês", "meses")) : "—"
                             detalhe: pagina.s.queue.pace > 0 ? "Você zerou " + pagina.s.queue.pace + " nos últimos 12 meses" : "Sem jogos zerados no último ano" }
                }
                Rotulo {
                    visible: pagina.s.queue.someday > 0
                    Layout.fillWidth: true
                    fraco: true
                    font.pixelSize: 14
                    wrapMode: Text.WordWrap
                    elide: Text.ElideNone
                    text: pagina.plural(pagina.s.queue.someday, "jogo marcado", "jogos marcados") + " como “talvez um dia” " + (pagina.s.queue.someday === 1 ? "fica" : "ficam") + " fora destes números."
                }
                GridLayout {
                    Layout.fillWidth: true
                    columns: pagina.larga ? 2 : 1
                    columnSpacing: 20
                    rowSpacing: 20
                    Painel {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.alignment: Qt.AlignTop
                        titulo: "Entradas e saídas"
                        icone: "refresh-cw"
                        Rotulo {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            elide: Text.ElideNone
                            fraco: true
                            font.pixelSize: 13
                            text: "Quantos jogos entraram na fila e quantos saíram dela (começados, zerados ou abandonados) em cada mês. Conta a partir da versão 7.0."
                        }
                        Row {
                            id: saldo
                            Layout.fillWidth: true
                            Layout.topMargin: 6
                            height: 150
                            spacing: 14
                            Repeater {
                                model: pagina.s.queue.balance
                                Item {
                                    id: mesSaldo
                                    required property var modelData
                                    width: (saldo.width - (pagina.s.queue.balance.length - 1) * saldo.spacing) / Math.max(1, pagina.s.queue.balance.length)
                                    height: saldo.height
                                    readonly property real pico: Math.max(1, pagina.s.queue.balancePeak)
                                    Row {
                                        anchors.bottom: rotuloSaldo.top
                                        anchors.bottomMargin: 6
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        spacing: 4
                                        Repeater {
                                            model: [{ n: mesSaldo.modelData["in"], cor: Tema.statusColor("backlog") }, { n: mesSaldo.modelData.out, cor: Tema.ok }]
                                            Item {
                                                id: barraSaldo
                                                required property var modelData
                                                width: Math.min(26, (mesSaldo.width - 4) / 2)
                                                height: 112
                                                Rectangle {
                                                    id: corpoBarra
                                                    anchors.bottom: parent.bottom
                                                    width: parent.width
                                                    height: barraSaldo.modelData.n > 0 ? Math.max(5, 94 * barraSaldo.modelData.n / mesSaldo.pico) : 3
                                                    radius: 4
                                                    color: barraSaldo.modelData.n > 0 ? barraSaldo.modelData.cor : Tema.surface3
                                                }
                                                Text { anchors.bottom: corpoBarra.top; anchors.bottomMargin: 2; anchors.horizontalCenter: parent.horizontalCenter
                                                       visible: barraSaldo.modelData.n > 0; text: barraSaldo.modelData.n; color: Tema.text2
                                                       font.family: Tema.fonte; font.pixelSize: 11; font.weight: Font.Bold }
                                            }
                                        }
                                    }
                                    Text { id: rotuloSaldo; anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
                                           text: mesSaldo.modelData.label; color: Tema.muted; font.family: Tema.fonte; font.pixelSize: 12 }
                                }
                            }
                        }
                        RowLayout {
                            spacing: 18
                            Row { spacing: 6
                                  Rectangle { width: 10; height: 10; radius: 3; color: Tema.statusColor("backlog"); anchors.verticalCenter: parent.verticalCenter }
                                  Rotulo { text: "Entraram: " + pagina.s.queue.balanceIn; font.pixelSize: 13; color: Tema.text2 } }
                            Row { spacing: 6
                                  Rectangle { width: 10; height: 10; radius: 3; color: Tema.ok; anchors.verticalCenter: parent.verticalCenter }
                                  Rotulo { text: "Saíram: " + pagina.s.queue.balanceOut; font.pixelSize: 13; color: Tema.text2 } }
                        }
                    }
                    Painel {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.alignment: Qt.AlignTop
                        titulo: "Há mais tempo esperando"
                        icone: "hourglass"
                        Rotulo { visible: pagina.s.queue.oldest.length === 0; fraco: true; text: "A fila está vazia." }
                        Repeater {
                            model: pagina.s.queue.oldest
                            Rectangle {
                                id: antigo
                                required property var modelData
                                Layout.fillWidth: true
                                implicitHeight: 54
                                radius: 10
                                color: areaAntigo.containsMouse ? Tema.surface2 : "transparent"
                                MouseArea { id: areaAntigo; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Nav.openGame(antigo.modelData.id) }
                                RowLayout {
                                    anchors.fill: parent
                                    anchors.leftMargin: 6
                                    anchors.rightMargin: 8
                                    spacing: 12
                                    Capa { Layout.preferredWidth: 30; Layout.preferredHeight: 44; raio: 5; url: antigo.modelData.cover; nome: ""
                                           corBase: antigo.modelData.consoleColor || Tema.surface3 }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 0
                                        Rotulo { text: antigo.modelData.name; font.weight: Font.DemiBold; Layout.fillWidth: true }
                                        Rotulo { text: antigo.modelData.statusLabel + (antigo.modelData.console ? ", " + antigo.modelData.console : ""); fraco: true; font.pixelSize: 13; Layout.fillWidth: true }
                                    }
                                    Rotulo { text: antigo.modelData.waiting; fraco: true; font.pixelSize: 13 }
                                }
                            }
                        }
                        Botao { text: "Ver a fila na Biblioteca"; icone: "list"; compacto: true; onClicked: Nav.openLibrary({ status: "backlog" }) }
                    }
                    Painel {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.alignment: Qt.AlignTop
                        titulo: "Por duração estimada"
                        icone: "timer"
                        Repeater {
                            model: pagina.s.queue.bands
                            Barra { required property var modelData; Layout.fillWidth: true; rotulo: modelData.label; pct: modelData.pct
                                    valor: modelData.games; larguraRotulo: 190; cor: modelData.key === "none" ? Tema.muted : Tema.accent }
                        }
                    }
                    Painel {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.alignment: Qt.AlignTop
                        titulo: "Onde estão os jogos da fila"
                        icone: "gamepad-2"
                        Rotulo { visible: pagina.s.queue.consoles.length === 0; fraco: true; text: "Nenhum jogo da fila com console anotado." }
                        Repeater {
                            model: pagina.s.queue.consoles
                            Barra { required property var modelData; Layout.fillWidth: true; rotulo: modelData.label; pct: modelData.pct
                                    valor: modelData.games; larguraRotulo: 130; cor: Tema.destacar(app.consoleColor(modelData.label) || Tema.accent) }
                        }
                    }
                }
            }

            // ---------------- Medalhas ----------------
            ColumnLayout {
                visible: pagina.aba === "medalhas"
                Layout.fillWidth: true
                spacing: 18
                Rotulo {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    elide: Text.ElideNone
                    color: Tema.text2
                    text: "Você tem " + pagina.medalhasGanhas + " de " + pagina.s.medals.length + " medalhas. Cada uma tem três níveis (bronze, prata e ouro) e sobe sozinha conforme você registra os seus jogos."
                }
                GridLayout {
                    Layout.fillWidth: true
                    columns: Math.max(1, Math.floor(width / 380))
                    columnSpacing: 16
                    rowSpacing: 16
                    Repeater {
                        model: pagina.s.medals
                        Rectangle {
                            id: caixaMedalha
                            required property var modelData
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            implicitHeight: 96
                            radius: Tema.raioG
                            color: Tema.surface
                            border.width: 1
                            border.color: modelData.tier > 0 ? Tema.alfa(Tema.corMedalha(modelData.tier), .45) : Tema.line
                            Medalha { anchors.fill: parent; anchors.margins: 16; medalha: caixaMedalha.modelData }
                        }
                    }
                }
            }
            Item { Layout.preferredHeight: 30 }
        }
    }
}
