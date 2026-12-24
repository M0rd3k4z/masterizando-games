import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Ajustes: seus dados (cópias, lixeira, planilha), personalizar e o aplicativo.
Item {
    id: pagina
    property var info: app.settingsInfo()
    property var lixeira: app.trash()
    property string aba: Nav.params.aba || "dados"
    property bool avancado: Nav.params.abrir === "avancado"
    property bool listasAbertas: false
    property var previa: null
    property string restaurarDe: ""
    property string renomearTipo: "console"
    property var valores: []
    readonly property var ocultas: app.ui.hidden || []
    readonly property var atalhos: ApplicationWindow.window && ApplicationWindow.window.listaAtalhos ? ApplicationWindow.window.listaAtalhos : []

    function carregar() {
        info = app.settingsInfo()
        lixeira = app.trash()
        if (avancado) carregarValores()
    }
    function resposta(r) {
        if (r && r.error) { Nav.toast("error", r.error); return false }
        return !!r && !r.cancelled
    }
    // Renomear para um nome que outros jogos já usam junta os dois grupos.
    function jaExiste(valor, nome) {
        function chave(t) { return t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim().replace(/\s+/g, " ") }
        return valores.some(function(v) { return chave(v.value) === chave(nome) && chave(v.value) !== chave(valor.value) && v.genre === valor.genre })
    }
    function carregarValores() {
        var r = app.valueCounts(renomearTipo)
        valores = r && r.error ? [] : r
    }
    function alternarSecao(chave, mostrar) {
        var o = ocultas.filter(function(k) { return k !== chave })
        if (!mostrar) o.push(chave)
        resposta(app.setUi("hidden", o))
    }
    Component.onCompleted: carregar()
    Connections { target: app; function onDataChanged() { pagina.carregar() } }
    onAvancadoChanged: if (avancado) carregarValores()
    Keys.onEscapePressed: Nav.back()

    ScrollView {
        id: rolagem
        anchors.fill: parent
        contentWidth: availableWidth
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

        ColumnLayout {
            x: Math.max(Tema.margem, (rolagem.availableWidth - width) / 2)
            width: Math.min(rolagem.availableWidth - Tema.margem * 2, 1080)
            spacing: 20

            Item { Layout.preferredHeight: 2 }
            Rotulo { text: "Ajustes"; titulo: true; font.pixelSize: Tema.tTitulo; font.weight: Font.ExtraBold }
            Abas {
                Layout.fillWidth: true
                atual: pagina.aba
                lista: [{ key: "dados", label: "Seus dados" }, { key: "personalizar", label: "Personalizar" }, { key: "app", label: "O aplicativo" }]
                onEscolhida: function(k) { pagina.aba = k }
            }

            // ======================= Seus dados =======================
            ColumnLayout {
                visible: pagina.aba === "dados"
                Layout.fillWidth: true
                spacing: 20

                Painel {
                    Layout.fillWidth: true
                    titulo: "Cópia de segurança"
                    icone: "archive"
                    Rotulo {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        elide: Text.ElideNone
                        color: Tema.text2
                        text: "Guarda num arquivo .zip tudo o que é seu: jogos, notas, opiniões, favoritos, próximos, rejogadas, conquistas, selos de 100%, perfil e capas. "
                              + "O aplicativo restaura cópias feitas em qualquer versão, inclusive as antigas."
                    }
                    RowLayout {
                        spacing: 8
                        Icone { nome: pagina.info.zipOld ? "triangle-alert" : "circle-check"; cor: pagina.info.zipOld ? Tema.warn : Tema.ok; tamanho: 16 }
                        Rotulo { text: pagina.info.lastZip + (pagina.info.zipOld ? " Que tal fazer uma agora?" : ""); font.pixelSize: 14
                                 color: pagina.info.zipOld ? Tema.warn : Tema.text2 }
                    }
                    RowLayout {
                        spacing: 10
                        Botao {
                            text: "Fazer cópia de segurança (.zip)"
                            icone: "download"
                            tipo: "primario"
                            onClicked: { if (pagina.resposta(app.makeBackup())) pagina.carregar() }
                        }
                        Botao {
                            text: "Restaurar uma cópia"
                            icone: "upload"
                            onClicked: {
                                var caminho = app.chooseBackup()
                                if (!caminho) return
                                pagina.restaurarDe = caminho
                                restaurar.texto = "Arquivo: " + caminho.split("/").pop() + "\n\nA biblioteca atual (" + pagina.info.total
                                                  + " jogos) vai ser trocada pela da cópia. Antes disso, o aplicativo guarda a biblioteca atual inteira, com as capas, e você pode desfazer."
                                restaurar.open()
                            }
                        }
                    }
                    Rectangle { Layout.fillWidth: true; height: 1; color: Tema.line; Layout.topMargin: 4 }

                    // Cópia automática da semana
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 14
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Rotulo { text: "Cópia automática toda semana"; font.weight: Font.Bold }
                            Rotulo {
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap
                                elide: Text.ElideNone
                                fraco: true
                                font.pixelSize: 13
                                text: "Uma cópia .zip completa a cada " + pagina.info.autoEvery + " dias, numa pasta que você escolhe (outro HD, pen drive, pasta sincronizada). Ficam as últimas " + pagina.info.autoKeep + "."
                            }
                        }
                        Interruptor {
                            visible: pagina.info.autoDir !== ""
                            checked: pagina.info.autoOn
                            onToggled: { pagina.resposta(app.setAutoBackup(checked)); pagina.carregar() }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        Rectangle {
                            visible: pagina.info.autoDir !== ""
                            Layout.fillWidth: true
                            implicitHeight: 40
                            radius: 10
                            color: Tema.surface2
                            border.width: 1
                            border.color: Tema.line
                            Rotulo { anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12; verticalAlignment: Text.AlignVCenter
                                     text: pagina.info.autoDir; font.pixelSize: 14; elide: Text.ElideMiddle }
                        }
                        Botao { text: pagina.info.autoDir !== "" ? "Trocar a pasta" : "Escolher a pasta e ligar"; icone: "folder-open"
                                onClicked: { if (pagina.resposta(app.chooseAutoBackupFolder())) pagina.carregar() } }
                        Botao { visible: pagina.info.autoDir !== ""; tipo: "fantasma"; text: "Abrir"; onClicked: app.openFolder(pagina.info.autoDir) }
                        Item { visible: pagina.info.autoDir === ""; Layout.fillWidth: true }
                    }
                    Rotulo {
                        visible: text !== ""
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        elide: Text.ElideNone
                        font.pixelSize: 13
                        color: pagina.info.autoOn && !pagina.info.autoDirOk ? Tema.warn : Tema.muted
                        text: pagina.info.autoOn && !pagina.info.autoDirOk
                              ? "A pasta não está disponível agora (HD desligado?). A cópia sai na próxima vez que o aplicativo abrir com ela no lugar."
                              : (pagina.info.autoOn ? (pagina.info.autoLast || "A primeira cópia sai quando houver jogos na biblioteca.") : "")
                    }
                    Rectangle { Layout.fillWidth: true; height: 1; color: Tema.line; Layout.topMargin: 4 }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        Rotulo {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            elide: Text.ElideNone
                            fraco: true
                            font.pixelSize: 13
                            text: "Por garantia, o aplicativo também guarda sozinho uma cópia do banco por dia (as últimas 14) e antes de importar, de restaurar e de renomear em todos os jogos. " + (pagina.info.totalBackups === 1 ? "Há 1 guardada agora." : (pagina.info.totalBackups > 0 ? "Há " + pagina.info.totalBackups + " guardadas agora." : ""))
                        }
                        Botao { compacto: true; tipo: "fantasma"; text: "Abrir a pasta"; icone: "folder-open"; onClicked: app.openFolder(pagina.info.backupsDir) }
                    }
                }

                Painel {
                    Layout.fillWidth: true
                    titulo: "Removidos recentemente"
                    icone: "history"
                    Rotulo {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        elide: Text.ElideNone
                        fraco: true
                        font.pixelSize: 14
                        text: pagina.lixeira.length ? "Ficam aqui por " + pagina.info.trashDays + " dias, com nota, opinião, capa, rejogadas e os lugares nos favoritos e nos próximos."
                                                    : "Nenhum jogo removido nos últimos " + pagina.info.trashDays + " dias."
                    }
                    Repeater {
                        model: pagina.lixeira
                        RowLayout {
                            id: removido
                            required property var modelData
                            Layout.fillWidth: true
                            spacing: 12
                            Capa { Layout.preferredWidth: 32; Layout.preferredHeight: 48; raio: 5; url: removido.modelData.cover; nome: "" }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 0
                                Rotulo { text: removido.modelData.name; font.weight: Font.Bold; Layout.fillWidth: true }
                                Rotulo { text: "Removido em " + removido.modelData.when; fraco: true; font.pixelSize: 13 }
                            }
                            Botao {
                                compacto: true
                                text: "Devolver à biblioteca"
                                icone: "undo-2"
                                onClicked: { var r = app.runAction("undoDelete:" + removido.modelData.id); if (r.error) Nav.toast("error", r.error) }
                            }
                        }
                    }
                }

                Painel {
                    Layout.fillWidth: true
                    titulo: "Planilha do Excel"
                    icone: "file-spreadsheet"
                    Rotulo {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        elide: Text.ElideNone
                        color: Tema.text2
                        text: "Exporta a biblioteca no formato da planilha “Jogos Zerados”: zerados, abandonados, fila e desejos, rejogadas, painel e listas. Serve para conferir, imprimir ou guardar em outro formato."
                    }
                    Botao { text: "Exportar planilha (.xlsx)"; icone: "download"; onClicked: pagina.resposta(app.exportSheet()) }
                }

                // ---- Avançado ----
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 52
                    radius: Tema.raio
                    color: areaAvancado.containsMouse ? Tema.surface : "transparent"
                    border.width: 1
                    border.color: Tema.line
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 16
                        anchors.rightMargin: 14
                        spacing: 10
                        Icone { nome: "sliders-horizontal"; cor: Tema.muted; tamanho: 17 }
                        Rotulo { text: "Avançado"; font.weight: Font.Bold }
                        Rotulo { text: "Importar planilha, capas em lote e renomear valores"; fraco: true; font.pixelSize: 14; Layout.fillWidth: true }
                        Icone { nome: "chevron-down"; cor: Tema.muted; tamanho: 18; rotation: pagina.avancado ? 180 : 0 }
                    }
                    Clique { id: areaAvancado; nome: "Avançado: importar planilha, capas em lote e renomear valores"; raio: Tema.raioG; onClicked: pagina.avancado = !pagina.avancado }
                }

                Painel {
                    visible: pagina.avancado
                    Layout.fillWidth: true
                    titulo: "Importar planilha"
                    icone: "folder-input"
                    Rotulo {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        elide: Text.ElideNone
                        color: Tema.text2
                        text: "Lê as abas de jogos zerados, abandonados e da fila, as rejogadas, as listas de consoles, os favoritos, as conquistas e o recadinho. "
                              + "Antes de gravar, o aplicativo mostra uma prévia e guarda uma cópia do banco."
                    }
                    Interruptor {
                        id: planilhaManda
                        text: "A planilha manda: substituir os valores do aplicativo pelos da planilha"
                    }
                    Rotulo {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        elide: Text.ElideNone
                        fraco: true
                        font.pixelSize: 13
                        text: planilhaManda.checked
                              ? "Os valores da planilha substituem os do aplicativo. Células vazias nunca apagam nada, e capa e opinião nunca são apagadas."
                              : "Só os campos vazios no aplicativo são preenchidos, e a situação só avança (Jogando para Zerado). Capa e opinião nunca são apagadas."
                    }
                    Botao {
                        text: "Escolher a planilha (.xlsx)"
                        icone: "folder-input"
                        onClicked: {
                            var r = app.importPreview(planilhaManda.checked)
                            if (pagina.resposta(r)) { pagina.previa = r; janelaPrevia.open() }
                        }
                    }
                }

                Painel {
                    visible: pagina.avancado
                    Layout.fillWidth: true
                    titulo: "Capas em lote"
                    icone: "images"
                    Rotulo {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        elide: Text.ElideNone
                        color: Tema.text2
                        text: "Escolha várias imagens de uma vez. O nome de cada arquivo vira o nome do jogo (por exemplo, “Hollow Knight.jpg”): se o jogo já existe, a capa entra nele; se não existe, ele é criado na fila. "
                              + (pagina.info.noCover ? (pagina.info.noCover === 1 ? "1 jogo está sem capa agora." : pagina.info.noCover + " jogos estão sem capa agora.") : "Todos os jogos já têm capa.")
                    }
                    Interruptor { id: substituir; text: "Substituir as capas que já existem" }
                    Botao { text: "Escolher as imagens"; icone: "image-plus"; onClicked: pagina.resposta(app.bulkCovers(substituir.checked)) }
                }

                Painel {
                    visible: pagina.avancado
                    Layout.fillWidth: true
                    titulo: "Renomear em todos os jogos"
                    icone: "text-cursor-input"
                    Rotulo {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        elide: Text.ElideNone
                        color: Tema.text2
                        text: "Troca o nome de um console, gênero ou subgênero em todos os jogos que o usam e nas listas de sugestões. Se o nome novo já existir, os dois se juntam."
                    }
                    Segmentos {
                        compacto: true
                        atual: pagina.renomearTipo
                        opcoes: [{ key: "console", label: "Console" }, { key: "genre", label: "Gênero" }, { key: "subgenre", label: "Subgênero" }]
                        onEscolhido: function(k) { pagina.renomearTipo = k; pagina.carregarValores() }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        Lista {
                            id: listaValores
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            model: pagina.valores.map(function(v, i) { return { value: String(i), label: v.label + "  (" + v.count + (v.count === 1 ? " jogo)" : " jogos)") } })
                            onModelChanged: currentIndex = -1
                            displayText: currentIndex < 0 ? "Escolha o que renomear" : currentText
                        }
                        Icone { nome: "arrow-right"; cor: Tema.muted; tamanho: 18 }
                        Campo { id: novoNome; Layout.fillWidth: true; Layout.preferredWidth: 1; maximumLength: 60; placeholderText: "Nome novo" }
                        Botao {
                            text: "Renomear"
                            icone: "check"
                            enabled: listaValores.currentIndex >= 0 && novoNome.text.trim() !== ""
                            onClicked: {
                                var v = pagina.valores[listaValores.currentIndex]
                                renomear.texto = "“" + v.value + "” passa a se chamar “" + novoNome.text.trim() + "” em " + (v.count === 1 ? "1 jogo" : v.count + " jogos")
                                                 + "." + (pagina.jaExiste(v, novoNome.text) ? " Atenção: esse nome já é usado por outros jogos, e os dois grupos vão virar um só." : "")
                                                 + " Uma cópia do banco é guardada antes, e o aviso traz o botão “Desfazer”."
                                renomear.open()
                            }
                        }
                    }
                }
            }

            // ======================= Personalizar =======================
            ColumnLayout {
                visible: pagina.aba === "personalizar"
                Layout.fillWidth: true
                spacing: 20

                Painel {
                    Layout.fillWidth: true
                    titulo: "Aparência"
                    icone: "palette"
                    coluna.spacing: 18

                    // Tema
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 14
                        Repeater {
                            model: [{ key: "dark", label: "Escuro", icon: "moon", bg: Tema.acha(Tema.fundos, Tema.fundo).bg, fg: Tema.acha(Tema.fundos, Tema.fundo).surface2, tx: "#edf0f7" },
                                    { key: "light", label: "Claro", icon: "sun", bg: "#f2f4f9", fg: "#ffffff", tx: "#141a2b" },
                                    { key: "auto", label: "Igual ao sistema", icon: "monitor", bg: Tema.acha(Tema.fundos, Tema.fundo).bg, fg: "#f2f4f9", tx: "#8f98b2" }]
                            Rectangle {
                                id: tema
                                required property var modelData
                                readonly property bool marcado: app.ui.theme === modelData.key
                                Layout.fillWidth: true
                                Layout.preferredWidth: 1
                                implicitHeight: 138
                                radius: 14
                                color: Tema.surface2
                                border.width: marcado ? 2 : 1
                                border.color: marcado ? Tema.accent : (areaTema.containsMouse ? Tema.line2 : Tema.line)
                                ColumnLayout {
                                    anchors.fill: parent
                                    anchors.margins: 12
                                    spacing: 10
                                    Rectangle {
                                        Layout.fillWidth: true
                                        Layout.fillHeight: true
                                        radius: 9
                                        color: tema.modelData.bg
                                        border.width: 1
                                        border.color: Tema.line
                                        Rectangle { x: 10; y: 10; width: parent.width * .45; height: 8; radius: 4; color: tema.modelData.tx; opacity: .8 }
                                        Row {
                                            x: 10; y: 28; spacing: 6
                                            Repeater { model: 4; Rectangle { required property int index; width: 22; height: 32; radius: 4; color: index === 1 ? Tema.accent : tema.modelData.fg } }
                                        }
                                    }
                                    RowLayout {
                                        spacing: 8
                                        Icone { nome: tema.modelData.icon; cor: tema.marcado ? Tema.accent : Tema.text2; tamanho: 16 }
                                        Rotulo { text: tema.modelData.label; font.weight: tema.marcado ? Font.Bold : Font.Medium; Layout.fillWidth: true }
                                        Icone { visible: tema.marcado; nome: "circle-check"; cor: Tema.accent; tamanho: 16 }
                                    }
                                }
                                Clique { id: areaTema; nome: "Tema " + tema.modelData.label; marcavel: true; marcado: tema.marcado
                                            onClicked: pagina.resposta(app.setUi("theme", tema.modelData.key)) }
                            }
                        }
                    }

                    // Cor de destaque
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 16
                        ColumnLayout {
                            Layout.preferredWidth: 250
                            spacing: 0
                            Rotulo { text: "Cor de destaque"; font.weight: Font.Bold }
                            Rotulo { text: "Botões, abas e gráficos"; fraco: true; font.pixelSize: 13 }
                        }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 12
                            Repeater {
                                model: Tema.destaques
                                Rectangle {
                                    id: corDestaque
                                    required property var modelData
                                    readonly property bool marcada: app.ui.accent === modelData.key
                                    width: 38; height: 38; radius: 19
                                    color: "transparent"
                                    border.width: marcada ? 2 : 0
                                    border.color: Tema.text
                                    Rectangle { anchors.centerIn: parent; width: 28; height: 28; radius: 14; color: Tema.claro ? corDestaque.modelData.claro : corDestaque.modelData.escuro }
                                    Icone { visible: corDestaque.marcada; anchors.centerIn: parent; nome: "check"; cor: Tema.claro ? "#ffffff" : "#07121c"; tamanho: 15 }
                                    Clique { id: areaCor; nome: "Cor de destaque " + corDestaque.modelData.nome; raio: 19; marcavel: true; marcado: corDestaque.marcada
                                                onClicked: pagina.resposta(app.setUi("accent", corDestaque.modelData.key)) }
                                    Loader { active: areaCor.containsMouse; sourceComponent: Component { Dica { parent: corDestaque; visible: true; text: corDestaque.modelData.nome } } }
                                }
                            }
                        }
                    }

                    // Fundo do tema escuro
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 16
                        ColumnLayout {
                            Layout.preferredWidth: 250
                            spacing: 0
                            Rotulo { text: "Fundo do tema escuro"; font.weight: Font.Bold }
                            Rotulo { text: Tema.claro ? "Vale quando o tema escuro estiver ligado" : "O tom atrás de tudo"; fraco: true; font.pixelSize: 13 }
                        }
                        Row {
                            spacing: 10
                            Repeater {
                                model: Tema.fundos
                                Rectangle {
                                    id: fundo
                                    required property var modelData
                                    readonly property bool marcado: app.ui.fundo === modelData.key
                                    width: 112; height: 44; radius: 10
                                    color: modelData.bg
                                    border.width: marcado ? 2 : 1
                                    border.color: marcado ? Tema.accent : Tema.line2
                                    Rectangle { x: 8; y: 8; width: 28; height: 28; radius: 6; color: fundo.modelData.surface2 }
                                    Text { x: 44; anchors.verticalCenter: parent.verticalCenter; text: fundo.modelData.nome; color: fundo.modelData.text
                                           font.family: Tema.fonte; font.pixelSize: 13; font.weight: fundo.marcado ? Font.Bold : Font.Medium }
                                    Clique { nome: "Fundo " + fundo.modelData.nome; marcavel: true; marcado: fundo.marcado; onClicked: pagina.resposta(app.setUi("fundo", fundo.modelData.key)) }
                                }
                            }
                        }
                        Item { Layout.fillWidth: true }
                    }

                    // Tamanhos
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 16
                        ColumnLayout {
                            Layout.preferredWidth: 250
                            spacing: 0
                            Rotulo { text: "Capas da Biblioteca"; font.weight: Font.Bold }
                            Rotulo { text: "Quantas cabem em cada linha"; fraco: true; font.pixelSize: 13 }
                        }
                        Segmentos {
                            atual: app.ui.coverSize
                            opcoes: [{ key: "p", label: "Pequenas" }, { key: "m", label: "Médias" }, { key: "g", label: "Grandes" }]
                            onEscolhido: function(k) { pagina.resposta(app.setUi("coverSize", k)) }
                        }
                        Item { Layout.fillWidth: true }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 16
                        ColumnLayout {
                            Layout.preferredWidth: 250
                            spacing: 0
                            Rotulo { text: "Tamanho de tudo"; font.weight: Font.Bold }
                            Rotulo { text: "Letras e botões. Vale ao reabrir"; fraco: true; font.pixelSize: 13 }
                        }
                        Segmentos {
                            atual: app.ui.scale
                            // os tamanhos com que a janela ficaria maior que a tela ficam apagados
                            readonly property var cabem: app.scalesThatFit()
                            opcoes: [{ key: "1", label: "Normal" }, { key: "1.1", label: "110%" }, { key: "1.25", label: "125%" },
                                     { key: "1.5", label: "150%" }].map(function(o) {
                                if (cabem.indexOf(o.key) < 0) { o.desligado = true; o.dica = "Não cabe nesta tela" }
                                return o
                            })
                            onEscolhido: function(k) {
                                if (pagina.resposta(app.setUi("scale", k))) Nav.toast("info", "O tamanho novo vale a partir da próxima vez que você abrir o Backlog Local.")
                            }
                        }
                        Item { Layout.fillWidth: true }
                    }
                }

                Painel {
                    Layout.fillWidth: true
                    titulo: "Início"
                    icone: "house"
                    coluna.spacing: 18
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 16
                        ColumnLayout {
                            Layout.preferredWidth: 250
                            spacing: 0
                            Rotulo { text: "Ao abrir o aplicativo"; font.weight: Font.Bold }
                            Rotulo { text: "A primeira tela que aparece"; fraco: true; font.pixelSize: 13 }
                        }
                        Segmentos {
                            atual: app.ui.start
                            opcoes: [{ key: "home", label: "Início", icon: "house" }, { key: "library", label: "Biblioteca", icon: "library-big" }]
                            onEscolhido: function(k) { if (pagina.resposta(app.setUi("start", k))) Nav.inicio = k }
                        }
                        Item { Layout.fillWidth: true }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 16
                        ColumnLayout {
                            Layout.preferredWidth: 250
                            spacing: 0
                            Rotulo { text: "Perfil"; font.weight: Font.Bold }
                            Rotulo { text: "Nome, foto, recado e imagem da faixa"; fraco: true; font.pixelSize: 13 }
                        }
                        Botao { text: "Editar perfil"; icone: "user"; onClicked: perfil.abrir() }
                        Item { Layout.fillWidth: true }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 16
                        ColumnLayout {
                            Layout.preferredWidth: 250
                            spacing: 0
                            Rotulo { text: "Meta de " + pagina.info.year; font.weight: Font.Bold }
                            Rotulo { text: "Jogos para zerar no ano (vazio = sem meta)"; fraco: true; font.pixelSize: 13 }
                        }
                        Campo {
                            id: campoMeta
                            Layout.preferredWidth: 90
                            text: pagina.info.goal > 0 ? String(pagina.info.goal) : ""
                            placeholderText: "Ex.: 12"
                            validator: IntValidator { bottom: 0; top: 999 }
                            horizontalAlignment: TextInput.AlignHCenter
                            onAccepted: pagina.resposta(app.setGoal(text))
                        }
                        Botao { text: "Salvar meta"; icone: "target"; onClicked: pagina.resposta(app.setGoal(campoMeta.text)) }
                        Item { Layout.fillWidth: true }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        Rotulo { text: "O que aparece no Início"; font.weight: Font.Bold }
                        Rotulo { text: "O Início começa com quatro seções. Ligue as outras que quiser ver."; fraco: true; font.pixelSize: 14 }
                        GridLayout {
                            Layout.fillWidth: true
                            columns: Math.max(2, Math.floor(width / 300))
                            columnSpacing: 18
                            rowSpacing: 10
                            Repeater {
                                model: pagina.info.homeSections
                                Interruptor {
                                    id: secao
                                    required property var modelData
                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 1
                                    text: modelData.label
                                    checked: pagina.ocultas.indexOf(modelData.key) < 0
                                    onToggled: pagina.alternarSecao(modelData.key, checked)
                                }
                            }
                        }
                    }
                }

                Painel {
                    Layout.fillWidth: true
                    titulo: "Jornada"
                    icone: "calendar"
                    Rotulo {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        elide: Text.ElideNone
                        color: Tema.text2
                        text: "A data em que você começou a registrar os seus jogos. As Estatísticas contam os dias a partir dela, e a medalha Veterano também."
                    }
                    RowLayout {
                        spacing: 10
                        CampoData { id: jornada; Layout.preferredWidth: 320; text: pagina.info.journeyStart }
                        Botao { text: "Salvar data"; icone: "check"; onClicked: pagina.resposta(app.setJourney(jornada.text)) }
                    }
                }

                Painel {
                    Layout.fillWidth: true
                    titulo: "Listas de sugestões"
                    icone: "list"
                    Rotulo {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        elide: Text.ElideNone
                        color: Tema.text2
                        text: "As sugestões dos campos Console, Gênero e Subgênero. Um valor novo digitado num jogo entra na lista sozinho; aqui você arruma a ordem e tira o que não usa."
                    }
                    Botao { visible: !pagina.listasAbertas; text: "Editar as listas"; icone: "pen-line"; onClicked: pagina.listasAbertas = true }
                    Loader {
                        Layout.fillWidth: true
                        active: pagina.listasAbertas
                        visible: active
                        sourceComponent: ColumnLayout {
                            spacing: 14
                            Rotulo { text: "Um item por linha. Valores que já estão em jogos continuam aparecendo."; fraco: true; font.pixelSize: 13 }
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 16
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 1
                                    Layout.alignment: Qt.AlignTop
                                    Rotulo { text: "Consoles"; font.weight: Font.Bold }
                                    AreaTexto { id: consoles; Layout.fillWidth: true; alturaMinima: 260; text: pagina.info.consoles }
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 1
                                    Layout.alignment: Qt.AlignTop
                                    Rotulo { text: "Gêneros"; font.weight: Font.Bold }
                                    AreaTexto { id: generos; Layout.fillWidth: true; alturaMinima: 260; text: pagina.info.genres }
                                }
                            }
                            Rotulo { text: "Subgêneros de cada gênero"; font.weight: Font.Bold; Layout.topMargin: 6 }
                            GridLayout {
                                Layout.fillWidth: true
                                columns: 3
                                columnSpacing: 12
                                rowSpacing: 12
                                Repeater {
                                    id: tipos
                                    model: pagina.info.types
                                    ColumnLayout {
                                        id: tipo
                                        required property var modelData
                                        property alias valores: areaTipo.text
                                        Layout.fillWidth: true
                                        Layout.preferredWidth: 1
                                        Layout.alignment: Qt.AlignTop
                                        spacing: 4
                                        Rotulo { text: tipo.modelData.genre; fraco: true; font.pixelSize: 13; font.weight: Font.DemiBold }
                                        AreaTexto { id: areaTipo; Layout.fillWidth: true; alturaMinima: 110; text: tipo.modelData.values }
                                    }
                                }
                            }
                            RowLayout {
                                spacing: 10
                                Botao {
                                    text: "Salvar listas"
                                    icone: "check"
                                    tipo: "primario"
                                    onClicked: {
                                        var t = []
                                        for (var i = 0; i < tipos.count; ++i) {
                                            var item = tipos.itemAt(i)
                                            t.push({ genre: item.modelData.genre, values: item.valores })
                                        }
                                        pagina.resposta(app.saveLists(consoles.text, generos.text, t))
                                    }
                                }
                                Botao { text: "Voltar gêneros para a lista padrão"; tipo: "fantasma"; onClicked: padrao.open() }
                                Botao { text: "Fechar sem salvar"; tipo: "fantasma"; onClicked: pagina.listasAbertas = false }
                            }
                        }
                    }
                }
            }

            // ======================= O aplicativo =======================
            ColumnLayout {
                visible: pagina.aba === "app"
                Layout.fillWidth: true
                spacing: 20

                Painel {
                    Layout.fillWidth: true
                    titulo: "Onde ficam os seus dados"
                    icone: "folder-open"
                    Rotulo { Layout.fillWidth: true; wrapMode: Text.WordWrap; elide: Text.ElideNone; color: Tema.text2
                             text: "Jogos, capas e cópias automáticas ficam numa pasta separada do aplicativo. Trocar a versão do aplicativo não mexe nessa pasta." }
                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: 40
                        radius: 10
                        color: Tema.surface2
                        border.width: 1
                        border.color: Tema.line
                        TextEdit {
                            anchors.fill: parent
                            anchors.leftMargin: 12
                            verticalAlignment: TextEdit.AlignVCenter
                            text: pagina.info.dataDir
                            readOnly: true
                            selectByMouse: true
                            color: Tema.text
                            selectionColor: Tema.accent
                            selectedTextColor: Tema.accentInk
                            font.family: Tema.fonte
                            font.pixelSize: 14
                        }
                    }
                    Botao { text: "Abrir a pasta"; icone: "folder-open"; onClicked: app.openDataFolder() }
                }

                Painel {
                    Layout.fillWidth: true
                    titulo: "Menu de aplicativos"
                    icone: "monitor"
                    Rotulo {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        elide: Text.ElideNone
                        color: Tema.text2
                        text: !pagina.info.canIntegrate ? "Disponível quando o aplicativo é aberto pelo arquivo .AppImage."
                              : (pagina.info.menuInstalled ? "O Backlog Local está no menu de aplicativos. Se você mover o arquivo .AppImage, o atalho acompanha na próxima abertura."
                                                           : "Coloque o Backlog Local no menu de aplicativos, para abrir sem procurar o arquivo.")
                    }
                    Botao {
                        visible: pagina.info.canIntegrate
                        text: pagina.info.menuInstalled ? "Tirar do menu" : "Colocar no menu"
                        icone: pagina.info.menuInstalled ? "x" : "plus"
                        onClicked: { pagina.resposta(app.menuEntry(!pagina.info.menuInstalled)); pagina.carregar() }
                    }
                }

                Painel {
                    Layout.fillWidth: true
                    titulo: "Se a janela aparecer com defeito"
                    icone: "monitor"
                    Rotulo {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        elide: Text.ElideNone
                        color: Tema.text2
                        text: "Em placas de vídeo muito antigas ou com driver problemático, a janela pode piscar ou ficar em branco. O modo compatível desenha tudo sem usar a placa de vídeo. Vale a partir da próxima abertura."
                    }
                    Interruptor {
                        text: "Usar o modo compatível"
                        checked: pagina.info.softwareRender
                        onToggled: { pagina.resposta(app.setSoftwareRender(checked)); Nav.toast("info", "Vale a partir da próxima vez que você abrir o Backlog Local.") }
                    }
                }

                Painel {
                    Layout.fillWidth: true
                    titulo: "Atalhos de teclado"
                    icone: "keyboard"
                    Repeater {
                        model: pagina.atalhos
                        RowLayout {
                            id: atalho
                            required property var modelData
                            spacing: 12
                            Rectangle {
                                Layout.preferredWidth: 150; implicitHeight: 28; radius: 7; color: Tema.surface2; border.width: 1; border.color: Tema.line2
                                Text { anchors.centerIn: parent; text: atalho.modelData[0]; color: Tema.text; font.family: Tema.fonte; font.pixelSize: 13; font.weight: Font.Bold }
                            }
                            Rotulo { text: atalho.modelData[1]; color: Tema.text2; font.pixelSize: 14 }
                        }
                    }
                }

                Painel {
                    Layout.fillWidth: true
                    titulo: "Sobre"
                    icone: "info"
                    Rotulo { text: "Backlog Local " + pagina.info.version; font.weight: Font.Bold }
                    Rotulo { text: "Funciona 100% sem internet. Nada sai deste computador."; color: Tema.text2 }
                    Rotulo {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        elide: Text.ElideNone
                        fraco: true
                        font.pixelSize: 13
                        text: "Feito com Python e Qt (PySide6, licença LGPL-3.0, sem modificações). Fontes Figtree e Bricolage Grotesque (licença SIL OFL), "
                              + "ícones Lucide (licença ISC) e openpyxl (licença MIT). Os textos dessas licenças vêm dentro do aplicativo."
                    }
                }
            }
            Item { Layout.preferredHeight: 30 }
        }
    }

    Perfil { id: perfil }
    Confirmar {
        id: restaurar
        titulo: "Restaurar esta cópia?"
        sim: "Restaurar"
        onConfirmado: { if (pagina.resposta(app.restoreBackup(pagina.restaurarDe))) Nav.go(Nav.inicio, {}) }
    }
    Confirmar {
        id: padrao
        titulo: "Voltar os gêneros para a lista padrão?"
        texto: "As listas de gêneros e subgêneros voltam ao padrão. Os jogos não mudam, e os gêneros que eles usam continuam aparecendo."
        sim: "Voltar para o padrão"
        onConfirmado: { if (pagina.resposta(app.resetGenres())) pagina.listasAbertas = false }
    }
    Confirmar {
        id: renomear
        titulo: "Renomear em todos os jogos?"
        sim: "Renomear"
        onConfirmado: {
            var v = pagina.valores[listaValores.currentIndex]
            if (!v) return
            if (pagina.resposta(app.renameValue(pagina.renomearTipo, v.value, novoNome.text, v.genre))) { novoNome.text = ""; pagina.carregarValores() }
        }
    }

    // Prévia da importação
    Popup {
        id: janelaPrevia
        parent: Overlay.overlay
        anchors.centerIn: parent
        modal: true
        focus: true
        width: Math.min(720, (parent ? parent.width : 800) - 60)
        height: Math.min(640, (parent ? parent.height : 700) - 60)
        padding: 24
        closePolicy: Popup.CloseOnEscape
        Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, .55) }
        background: Rectangle { color: Tema.surface; radius: 18; border.width: 1; border.color: Tema.line2 }
        contentItem: ColumnLayout {
            spacing: 14
            Rotulo { text: "Prévia da importação"; titulo: true; font.pixelSize: 21; font.weight: Font.Bold }
            Rotulo {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                elide: Text.ElideNone
                fraco: true
                text: pagina.previa ? pagina.previa.file + (pagina.previa.overwrite ? ", com a planilha substituindo os valores do aplicativo" : "") + ". Nada foi gravado ainda." : ""
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 12
                Numero { Layout.fillWidth: true; implicitHeight: 96; legenda: "Jogos novos"; valor: pagina.previa ? pagina.previa["new"].length : 0 }
                Numero { Layout.fillWidth: true; implicitHeight: 96; legenda: "Atualizados"; valor: pagina.previa ? pagina.previa.updated.length : 0 }
                Numero { Layout.fillWidth: true; implicitHeight: 96; legenda: "Já estavam iguais"; valor: pagina.previa ? pagina.previa.unchanged : 0 }
            }
            ScrollView {
                id: rolagemPrevia
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                contentWidth: availableWidth
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                ColumnLayout {
                    width: rolagemPrevia.availableWidth
                    spacing: 6
                    Repeater {
                        model: pagina.previa ? pagina.previa.sheets.concat(pagina.previa.extras) : []
                        Rotulo { required property var modelData; text: "• " + modelData; Layout.fillWidth: true; wrapMode: Text.WordWrap; elide: Text.ElideNone; color: Tema.text2; font.pixelSize: 14 }
                    }
                    Rotulo { visible: !!pagina.previa && pagina.previa["new"].length > 0; text: "Jogos novos"; font.weight: Font.Bold; Layout.topMargin: 8 }
                    Rotulo { visible: !!pagina.previa && pagina.previa["new"].length > 0; Layout.fillWidth: true; wrapMode: Text.WordWrap; elide: Text.ElideNone; font.pixelSize: 14
                             text: pagina.previa ? pagina.previa["new"].join(", ") : "" }
                    Rotulo { visible: !!pagina.previa && pagina.previa.updated.length > 0; text: "Jogos atualizados"; font.weight: Font.Bold; Layout.topMargin: 8 }
                    Repeater {
                        model: pagina.previa ? pagina.previa.updated : []
                        Rotulo { required property var modelData; text: modelData; Layout.fillWidth: true; wrapMode: Text.WordWrap; elide: Text.ElideNone; font.pixelSize: 14; color: Tema.text2 }
                    }
                    Rotulo { visible: !!pagina.previa && pagina.previa.warnings.length > 0; text: "Avisos"; font.weight: Font.Bold; color: Tema.warn; Layout.topMargin: 8 }
                    Repeater {
                        model: pagina.previa ? pagina.previa.warnings : []
                        Rotulo { required property var modelData; text: modelData; Layout.fillWidth: true; wrapMode: Text.WordWrap; elide: Text.ElideNone; font.pixelSize: 14; color: Tema.warn }
                    }
                }
            }
            RowLayout {
                Rotulo { text: pagina.previa && pagina.previa.hasChanges ? "Uma cópia do banco é guardada antes." : "Não há nada novo para importar."
                         fraco: true; font.pixelSize: 13; Layout.fillWidth: true }
                Botao { text: "Cancelar"; tipo: "fantasma"; onClicked: janelaPrevia.close() }
                Botao {
                    text: "Confirmar importação"
                    tipo: "primario"
                    enabled: !!pagina.previa && pagina.previa.hasChanges
                    onClicked: {
                        var r = app.importConfirm(pagina.previa.token, pagina.previa.overwrite)
                        janelaPrevia.close()
                        if (pagina.resposta(r)) Nav.go("library", {})
                    }
                }
            }
        }
    }
}
