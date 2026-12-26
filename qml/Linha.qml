import QtQuick
import QtQuick.Layouts

// Coisas lado a lado. Usa-se como um RowLayout, com a ordem mudável por Layout.column.
GridLayout {
    property int spacing: 12
    columns: 99
    columnSpacing: spacing
    rowSpacing: 0
}
