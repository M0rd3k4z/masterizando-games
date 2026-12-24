pragma Singleton
import QtQuick

// Cores e medidas do app. A pessoa escolhe em Ajustes › Personalizar: tema (escuro, claro
// ou igual ao sistema), fundo do tema escuro, cor de destaque e tamanho das capas.
QtObject {
    id: t
    // definidos pela janela (Main.qml) a partir dos Ajustes
    property string modo: "dark"
    property string destaque: "azul"
    property string fundo: "noite"
    property string capas: "m"
    readonly property bool claro: modo === "light"
        || (modo === "auto" && Qt.styleHints.colorScheme === Qt.ColorScheme.Light)

    readonly property var fundos: [
        { key: "noite", nome: "Noite", bg: "#131826", bgDeep: "#0e121d", surface: "#1a2032", surface2: "#222941", surface3: "#2b3350",
          line: "#2a3250", line2: "#3a4466", text: "#edf0f7", text2: "#bcc3d6", muted: "#959eb6", faint: "#8790a9", apagado: "#636d8a" },
        { key: "grafite", nome: "Grafite", bg: "#17181b", bgDeep: "#101113", surface: "#1f2125", surface2: "#282a2f", surface3: "#33363c",
          line: "#303339", line2: "#454952", text: "#eef0f3", text2: "#c3c7cf", muted: "#9ca0ab", faint: "#8c919c", apagado: "#6a6f7b" },
        { key: "preto", nome: "Preto", bg: "#08080a", bgDeep: "#000000", surface: "#121215", surface2: "#1a1a1f", surface3: "#25252c",
          line: "#222228", line2: "#36363f", text: "#f0f0f3", text2: "#c4c4cc", muted: "#9696a2", faint: "#81818e", apagado: "#686874" }
    ]
    readonly property var paletaClara: ({ bg: "#f2f4f9", bgDeep: "#e6eaf3", surface: "#ffffff", surface2: "#eef1f7", surface3: "#e3e8f1",
        line: "#dce1ec", line2: "#c6cedf", text: "#141a2b", text2: "#3b455e", muted: "#5d6680", faint: "#646d87", apagado: "#8c94aa" })
    readonly property var destaques: [
        { key: "azul", nome: "Azul", escuro: "#2fb6f0", claro: "#0a8fd1" },
        { key: "turquesa", nome: "Turquesa", escuro: "#2dd4bf", claro: "#0c8f85" },
        { key: "verde", nome: "Verde", escuro: "#4ade80", claro: "#15924a" },
        { key: "dourado", nome: "Dourado", escuro: "#f2c14e", claro: "#a8770f" },
        { key: "laranja", nome: "Laranja", escuro: "#ff9f45", claro: "#cf6a0a" },
        { key: "vermelho", nome: "Vermelho", escuro: "#ff6b6b", claro: "#d63a3a" },
        { key: "rosa", nome: "Rosa", escuro: "#ff7ab8", claro: "#d6337f" },
        { key: "roxo", nome: "Roxo", escuro: "#b18cff", claro: "#7c4dde" }
    ]
    function acha(lista, chave) {
        for (var i = 0; i < lista.length; ++i) if (lista[i].key === chave) return lista[i]
        return lista[0]
    }
    readonly property var p: claro ? paletaClara : acha(fundos, fundo)
    readonly property var d: acha(destaques, destaque)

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
    readonly property color accent: claro ? d.claro : d.escuro
    readonly property color accentStrong: claro ? Qt.darker(accent, 1.16) : Qt.lighter(accent, 1.16)
    readonly property color accentInk: claro ? "#ffffff" : "#07121c"
    readonly property color accentSoft: alfa(accent, claro ? .11 : .14)
    readonly property color danger: claro ? "#d6334a" : "#ff6b78"
    readonly property color dangerSoft: claro ? Qt.rgba(214/255, 51/255, 74/255, .09) : Qt.rgba(1, 107/255, 120/255, .12)
    readonly property color ok: claro ? "#16a34a" : "#4ade80"
    readonly property color warn: claro ? "#b7791f" : "#f5b84b"
    // dourado do 100%
    readonly property color goldHi: "#fff1bf"
    readonly property color gold: "#f2c14e"
    readonly property color goldLo: "#c98f2a"
    readonly property color goldInk: "#3a2604"
    readonly property color goldText: claro ? "#a06d12" : "#f2c14e"
    // estrelas
    readonly property color star: claro ? "#f5a524" : "#ffc247"
    readonly property color starEmpty: claro ? "#d3d9e6" : Qt.lighter(p.surface3, 1.25)
    readonly property color goty: "#00b0f0"
    readonly property color shadow: claro ? Qt.rgba(20/255, 26/255, 43/255, .10) : Qt.rgba(0, 0, 0, .45)

    function alfa(c, a) { return Qt.rgba(c.r, c.g, c.b, a) }
    // Garante que uma cor (de console, por exemplo) apareça sobre o fundo dos painéis.
    function destacar(cor: color): color {
        var fundo = 0.2126 * surface.r + 0.7152 * surface.g + 0.0722 * surface.b
        var l = 0.2126 * cor.r + 0.7152 * cor.g + 0.0722 * cor.b
        if (Math.abs(l - fundo) >= 0.1) return cor
        return claro ? Qt.darker(cor, 1.7) : Qt.tint(cor, Qt.rgba(1, 1, 1, .34))
    }

    function statusColor(s) {
        switch (s) {
        case "played": return claro ? "#16a34a" : "#4ade80"
        case "playing": return claro ? "#0a8fd1" : "#2fb6f0"
        case "dropped": return claro ? "#e11d48" : "#ff6b78"
        case "backlog": return claro ? "#6b7a99" : "#94a3c0"
        case "wishlist": return claro ? "#8b5cf6" : "#c79bff"
        }
        return muted
    }
    // medalhas: 0 = ainda não ganhou, 1 bronze, 2 prata, 3 ouro
    function corMedalha(nivel) {
        switch (nivel) {
        case 1: return claro ? "#b06a35" : "#d9925c"
        case 2: return claro ? "#7d8799" : "#c3cad6"
        case 3: return goldText
        }
        return faint
    }
    // mapa de atividade: 0 (nada) a 4 (muita coisa no dia)
    function corAtividade(nivel) {
        if (nivel <= 0) return surface2
        return alfa(accent, [0, .28, .5, .75, 1][Math.min(nivel, 4)])
    }

    // tipografia
    readonly property string fonte: "Figtree"
    readonly property string fonteTitulo: "Bricolage Grotesque"
    readonly property int tTexto: 15
    readonly property int tPequeno: 13
    readonly property int tMinimo: 12
    readonly property int tSubtitulo: 18
    readonly property int tTitulo: 30

    // medidas
    readonly property int raioP: 8
    readonly property int raio: 12
    readonly property int raioG: 18
    readonly property int margem: 28
    readonly property int larguraMax: 1280
    // largura mínima de cada capa na grade da Biblioteca (P, M ou G)
    readonly property int larguraCapa: capas === "p" ? 158 : (capas === "g" ? 248 : 200)
}
