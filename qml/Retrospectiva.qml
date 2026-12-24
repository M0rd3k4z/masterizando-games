import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Retrospectiva de um ano: o que você zerou, quanto jogou, os destaques, os meses e as suas opiniões.
Item {
    id: pagina
    property var r: ({ hasData: false, firstYear: false, year: "", prevYear: "", finished: 0, finishedPrev: 0, finishedDelta: 0, started: 0,
                       timeYear: "", timeGames: "", replays: 0, avg: "", avgLabel: "", scored: 0, hundred: 0, months: [],
                       busiestMonth: "", busiestMonthCount: 0, busiestMonthGames: 0, weekday: "", weekdayGames: 0, favConsole: "", favGenre: "",
                       best: null, top: [], longest: null, first: null, last: null, memories: [], gamesWithReview: 0 })
    property string ano: Nav.params.ano || ""
    readonly property bool larga: coluna.width >= 760

    function carregar() {
        var x = app.retrospective(ano)
        if (x.error) { Nav.toast("error", x.error); return }
        r = x
    }
    function plural(n, um, varios) { return n + " " + (n === 1 ? um : varios) }
    function mudaAno(delta) { Nav.go("retro", { ano: String(parseInt(r.year) + delta) }) }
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

            // Cabeçalho com a troca de ano
            RowLayout {
                Layout.fillWidth: true
                spacing: 12
                ColumnLayout {
                    spacing: 0
                    Layout.fillWidth: true
                    Rotulo { text: "Retrospectiva " + pagina.r.year; titulo: true; font.pixelSize: Tema.tTitulo; font.weight: Font.ExtraBold }
                    Rotulo { text: "O seu ano de jogos, de janeiro a dezembro"; fraco: true }
                }
                Botao { compacto: true; tipo: "fantasma"; text: "← " + (parseInt(pagina.r.year) - 1); visible: pagina.r.year !== ""
                        dica: "Ver o ano anterior"; onClicked: pagina.mudaAno(-1) }
                Botao { compacto: true; tipo: "fantasma"; text: (parseInt(pagina.r.year) + 1) + " →"
                        visible: pagina.r.year !== "" && parseInt(pagina.r.year) < new Date().getFullYear()
                        dica: "Ver o ano seguinte"; onClicked: pagina.mudaAno(1) }
            }

            // Sem dados no ano
            Painel {
                visible: pagina.r.year !== "" && !pagina.r.hasData
                Layout.fillWidth: true
                Rotulo { Layout.fillWidth: true; wrapMode: Text.WordWrap
                    text: "Ainda não há jogos registrados em " + pagina.r.year + ". Quando você começar, zerar, abandonar ou rejogar um jogo, ele aparece aqui." }
            }

            // Números
            GridLayout {
                visible: pagina.r.hasData
                Layout.fillWidth: true
                columns: pagina.larga ? 4 : 2
                columnSpacing: 12
                rowSpacing: 12
                Repeater {
                    model: [
                        { k: "zerados", big: String(pagina.r.finished), label: "jogos zerados",
                          sub: pagina.r.firstYear ? "Primeiro ano com registro"
                              : (pagina.r.finishedDelta > 0 ? "+" + pagina.r.finishedDelta + " que em " + pagina.r.prevYear
                              : (pagina.r.finishedDelta < 0 ? pagina.r.finishedDelta + " que em " + pagina.r.prevYear
                              : "Igual a " + pagina.r.prevYear)) },
                        { k: "horas", big: pagina.r.timeYear, label: "jogados no ano",
                          sub: pagina.r.replays > 0 ? "inclui " + pagina.plural(pagina.r.replays, "rejogada", "rejogadas") : "em jogos zerados e abandonados" },
                        { k: "nota", big: pagina.r.avg || "–", label: "nota média",
                          sub: pagina.r.avgLabel ? pagina.plural(pagina.r.scored, "jogo avaliado", "jogos avaliados") + " · " + pagina.r.avgLabel : "Ainda sem notas" },
                        { k: "comecados", big: String(pagina.r.started), label: "começados",
                          sub: pagina.r.hundred > 0 ? pagina.plural(pagina.r.hundred, "jogo com 100%", "jogos com 100%") : "Nenhum 100% neste ano" }
                    ]
                    delegate: Painel {
                        objectName: "numero"
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1      // todos com a mesma largura, seja qual for o texto
                        Layout.preferredHeight: 128
                        folga: 16
                        ColumnLayout {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            spacing: 2
                            Rotulo { text: modelData.big; font.pixelSize: 34; font.weight: Font.ExtraBold; titulo: true; color: Tema.accent }
                            Rotulo { text: modelData.label; font.pixelSize: 14; font.weight: Font.Bold }
                            Item { Layout.fillHeight: true }
                            Rotulo { text: modelData.sub; fraco: true; font.pixelSize: 12; Layout.fillWidth: true; wrapMode: Text.WordWrap }
                        }
                    }
                }
            }

            // Mapa do ano: zerados por mês
            Painel {
                visible: pagina.r.hasData
                Layout.fillWidth: true
                titulo: "Mapa do ano"
                icone: "chart-column"
                Rotulo {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    fraco: true
                    font.pixelSize: 13
                    text: pagina.r.busiestMonth
                          ? pagina.r.busiestMonthCount > 1
                          ? "Seus meses mais intensos foram " + pagina.r.busiestMonth + ", com " + pagina.plural(pagina.r.busiestMonthGames, "jogo zerado", "jogos zerados") + " em cada."
                          : "Seu mês mais intenso foi " + pagina.r.busiestMonth + ", com " + pagina.plural(pagina.r.busiestMonthGames, "jogo zerado", "jogos zerados") + "."
                          : "Nenhum jogo zerado neste ano ainda."
                }
                RowLayout {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 190
                    spacing: 6
                    Repeater {
                        model: pagina.r.months
                        delegate: ColumnLayout {
                            objectName: "mes"
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            Layout.fillHeight: true
                            spacing: 4
                            Rotulo {
                                Layout.alignment: Qt.AlignHCenter
                                text: modelData.games > 0 ? modelData.games : ""
                                font.pixelSize: 12; font.weight: Font.Bold
                                color: modelData.top ? Tema.accent : Tema.text2
                            }
                            Item {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                Rectangle {
                                    anchors.left: parent.left
                                    anchors.right: parent.right
                                    anchors.bottom: parent.bottom
                                    height: Math.max(modelData.games > 0 ? 6 : 2, parent.height * modelData.pct / 100)
                                    radius: 4
                                    color: modelData.games > 0 ? Tema.accent : Tema.surface3
                                    opacity: modelData.top ? 1 : (modelData.games > 0 ? 0.5 : 0.6)
                                    ToolTip.visible: barra.hovered
                                    ToolTip.text: modelData.games + " zerado(s) · " + (modelData.time || "sem horas")
                                    HoverHandler { id: barra }
                                }
                            }
                            Rotulo {
                                Layout.alignment: Qt.AlignHCenter
                                text: modelData.label
                                fraco: true
                                font.pixelSize: 12
                            }
                        }
                    }
                }
            }

            // Destaques
            GridLayout {
                visible: pagina.r.hasData
                Layout.fillWidth: true
                columns: pagina.larga ? 2 : 1
                columnSpacing: 16
                rowSpacing: 16

                Painel {
                    visible: pagina.r.best !== null
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignTop
                    titulo: "Melhor do ano"
                    icone: "star"
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 14
                        Capa {
                            Layout.preferredWidth: 96
                            Layout.preferredHeight: 138
                            Layout.alignment: Qt.AlignTop
                            url: pagina.r.best ? (pagina.r.best.cover || "") : ""
                            nome: pagina.r.best ? pagina.r.best.name : ""
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 4
                            Rotulo { text: pagina.r.best ? pagina.r.best.name : ""; titulo: true; font.pixelSize: 18; font.weight: Font.DemiBold; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                            Rotulo { text: pagina.r.best ? (pagina.r.best.score + " · " + pagina.r.best.extra) : ""; color: Tema.star; font.weight: Font.Bold }
                            Rotulo { text: pagina.r.best ? ("zerado em " + pagina.r.best.date + (pagina.r.best.time ? " · " + pagina.r.best.time : "")) : ""; fraco: true; font.pixelSize: 13; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        }
                    }
                }

                Painel {
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignTop
                    titulo: "Top 5 do ano"
                    icone: "trophy"
                    Repeater {
                        model: pagina.r.top
                        delegate: RowLayout {
                            Layout.fillWidth: true
                            spacing: 10
                            Rotulo { text: (index + 1) + "."; font.weight: Font.Bold; color: Tema.accent; Layout.preferredWidth: 22 }
                            Rotulo { text: modelData.name; Layout.fillWidth: true; elide: Text.ElideRight }
                            Rotulo { text: modelData.score; font.weight: Font.Bold; color: Tema.star }
                        }
                    }
                    Rotulo { visible: pagina.r.top.length === 0; text: "Nenhuma nota dada neste ano ainda."; fraco: true }
                }

                Painel {
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignTop
                    titulo: "Momentos"
                    icone: "flag"
                    Rotulo { visible: pagina.r.first !== null; Layout.fillWidth: true; wrapMode: Text.WordWrap
                        text: pagina.r.first ? "Primeiro zerado: " + pagina.r.first.name + " (" + pagina.r.first.date + ")" : "" }
                    Rotulo { visible: pagina.r.last !== null; Layout.fillWidth: true; wrapMode: Text.WordWrap
                        text: pagina.r.last ? "Último zerado: " + pagina.r.last.name + " (" + pagina.r.last.date + ")" : "" }
                    Rotulo { visible: pagina.r.longest !== null; Layout.fillWidth: true; wrapMode: Text.WordWrap
                        text: pagina.r.longest ? "O mais longo: " + pagina.r.longest.name + " (" + pagina.r.longest.time + ")" : "" }
                    Rotulo { visible: pagina.r.weekday !== ""; Layout.fillWidth: true; wrapMode: Text.WordWrap
                        text: "Você zerou mais jogos " + pagina.r.weekday + " (" + pagina.plural(pagina.r.weekdayGames, "jogo", "jogos") + ")." }
                    Rotulo { visible: pagina.r.favConsole !== ""; Layout.fillWidth: true; wrapMode: Text.WordWrap
                        text: "Console dos zerados: " + pagina.r.favConsole + "." }
                    Rotulo { visible: pagina.r.favGenre !== ""; Layout.fillWidth: true; wrapMode: Text.WordWrap
                        text: "Gênero que mais zerou: " + pagina.r.favGenre + "." }
                }

                // Memórias: as suas opiniões
                Painel {
                    visible: pagina.r.memories.length > 0
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignTop
                    Layout.columnSpan: pagina.larga ? 2 : 1
                    titulo: "Memórias"
                    icone: "pen-line"
                    Rotulo { Layout.fillWidth: true; fraco: true; font.pixelSize: 13
                        text: "Trechos das suas opiniões sobre os jogos que você zerou neste ano." }
                    Repeater {
                        model: pagina.r.memories
                        delegate: ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 4
                            Rotulo { text: "“" + modelData.text + (modelData.text.length >= 320 ? "…" : "") + "”"
                                     wrapMode: Text.WordWrap; Layout.fillWidth: true; font.pixelSize: 16; font.italic: true; lineHeight: 1.3 }
                            Rotulo { text: "— " + modelData.name + (modelData.score ? " · " + modelData.score : "")
                                     fraco: true; font.pixelSize: 13; Layout.fillWidth: true; elide: Text.ElideRight }
                        }
                    }
                }
            }

            Item { Layout.preferredHeight: 12 }
        }
    }
}
