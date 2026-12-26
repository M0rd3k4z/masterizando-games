import QtQuick
import QtQuick.Layouts

// Coisas lado a lado no computador; uma embaixo da outra no celular. Usa-se como um RowLayout.
GridLayout {
    property int spacing: 12
    columns: Tema.celular ? 1 : 99
    columnSpacing: spacing
    rowSpacing: Tema.celular ? Math.min(spacing, 12) : 0
}
