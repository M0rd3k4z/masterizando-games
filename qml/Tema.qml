pragma Singleton
import QtQuick

// Cores, letras e medidas do app. O visual é um só: fundo preto, texto creme e coral só para o que está acontecendo agora.
QtObject {
    id: t
    // definidos pela janela (Main.qml) a partir dos Ajustes
    property string capas: "m"
    property real larguraJanela: 1320

    readonly property var p: ({ bg: "#000000", bgDeep: "#000000", surface: "#050505", surface2: "#0f0e0d", surface3: "#2b2926", line: "#2b2926", line2: "#5a5650", text: "#f4efe4", text2: "#e2dccf", muted: "#b8b2a6", faint: "#a8a296", apagado: "#5a5650" })

    // fundo e superfícies
    readonly property color bg: p.bg
    readonly property color bgDeep: p.bgDeep
    readonly property color surface: p.surface
    readonly property color surface2: p.surface2
    readonly property color surface3: p.surface3
    readonly property color line: p.line
    readonly property color line2: p.line2
    // texto
    readonly property color text: p.text
    readonly property color text2: p.text2
    readonly property color muted: p.muted
    readonly property color faint: p.faint
    readonly property color apagado: p.apagado      // só para o que está desligado
    // destaque e avisos
    readonly property color accent: "#f4efe4"
    // o coral é só para o que está acontecendo agora: o jogo em andamento, o cronômetro e o botão que cuida dele
    readonly property color agora: "#ff7a66"
    readonly property color agoraInk: "#1c0805"
    readonly property color accentStrong: Qt.lighter(accent, 1.12)
    readonly property color accentInk: "#000000"
    readonly property color accentSoft: alfa(accent, .14)
    readonly property color titulo: "#f4efe4"        // títulos das seções
    readonly property color principal: "#f4efe4"      // o botão mais importante da tela
    readonly property color principalInk: "#000000"
    readonly property color dado: "#f4efe4"           // números e barras de progresso
    readonly property color contexto: "#7d776c"      // num gráfico, o que só acompanha o que está em destaque
    readonly property color danger: "#e5677a"
    readonly property color dangerSoft: alfa(danger, .14)
    readonly property color ok: "#f4efe4"
    readonly property color warn: "#e3bd76"
    // dourado do 100%
    readonly property color goldHi: "#f4efe4"
    readonly property color gold: "#000000"
    readonly property color goldLo: "#c98f2a"
    readonly property color goldInk: "#f4efe4"
    readonly property color goldText: "#f4efe4"
    // ícone de nota
    readonly property color star: "#f4efe4"

    function alfa(c, a) { return Qt.rgba(c.r, c.g, c.b, a) }
    // Garante que uma cor (de console, por exemplo) apareça sobre o fundo dos painéis.
    function destacar(cor: color): color {
        var fundo = 0.2126 * surface.r + 0.7152 * surface.g + 0.0722 * surface.b
        var l = 0.2126 * cor.r + 0.7152 * cor.g + 0.0722 * cor.b
        if (Math.abs(l - fundo) >= 0.1) return cor
        return Qt.tint(cor, Qt.rgba(1, 1, 1, .34))
    }

    function statusColor(s) {
        switch (s) {
        case "played": return "#f4efe4"
        case "playing": return "#ff7a66"
        case "dropped": return "#6e6960"
        case "backlog": return "#a8a296"
        case "wishlist": return "#a8a296"
        case "endless": return "#cfc8b8"
        }
        return muted
    }
    // mapa de atividade: 0 (nada) a 4 (muita coisa no dia)
    function corAtividade(nivel) {
        if (nivel <= 0) return surface2
        return alfa(accent, [0, .28, .5, .75, 1][Math.min(nivel, 4)])
    }

    readonly property int fino: Font.Light      // nomes grandes
    // os tamanhos pequenos passam por px(), que os aumenta um pouco: letra fina em fundo preto cansa
    readonly property string fonte: "Adwaita Sans MG"
    readonly property string fonteTitulo: "Adwaita Sans MG"
    readonly property var eixosTitulo: ({})
    function px(n) {
        return Math.round(n * (n >= 20 ? 1.02 : 1.1))
    }
    // no fundo preto, a mesma letra parece mais grossa: cada peso desce um degrau
    function peso(w) { return w <= Font.Medium ? Font.Normal : (w === Font.DemiBold ? Font.Medium : Font.DemiBold) }
    readonly property int tTexto: px(15)
    readonly property int tTitulo: px(30)

    // medidas
    readonly property int raio: 12
    readonly property int raioG: 18
    readonly property int margem: 28
    readonly property int larguraMax: 1280
    // largura mínima de cada capa na grade da Biblioteca (P, M ou G)
    readonly property int larguraCapa: capas === "p" ? 158 : capas === "g" ? 248 : 200
}
