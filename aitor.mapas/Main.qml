import QtQuick
import qs.Commons as Commons
import qs.Ui
BarWidget {
  id: root
  moduleName: "aitor.mapas"
  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight
  Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }
  WidgetButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    foreground: Commons.Color.accent
    text: "󰆌"
    tooltipText: strings.t("hint")
    onPressed: function(mouseButton) {
      if (mouseButton === Qt.LeftButton) root.bar.run("/usr/bin/python3 ~/.local/share/atlas-aereo/mapas.py next")
      if (mouseButton === Qt.RightButton) root.bar.run("/usr/bin/python3 ~/.local/share/atlas-aereo/mapas.py menu")
    }
  }
}