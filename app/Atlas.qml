import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
PanelWindow {
    id: root
    anchors { left: true; right: true; top: true; bottom: true }
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.layer: WlrLayer.Bottom
    WlrLayershell.namespace: "atlas-vivo"
    color: "transparent"
    mask: Region {}
    Image {
        id: old
        anchors.fill: parent
        fillMode: Image.PreserveAspectCrop
        cache: false
        opacity: 0
    }
    NumberAnimation {
        id: fade; target: old; property: "opacity"; to: 0; duration: 850
        easing.type: Easing.InOutSine
        onFinished: old.source = ""
    }
    property var info: ({})
    Rectangle {
        id: card
        visible: !!root.info.title
        anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 26
        width: Math.min(405,parent.width-52); height: stack.height+28
        radius: 13; color: root.info.bg || '#101820'
        Rectangle { width:3; height:parent.height-32; x:14;y:16;radius:2;color:label.color }
        Column {
            id: stack; x:29;y:14;width:parent.width-45;spacing:6
            Text { id:label; width:parent.width; text:root.info.title||''; color:root.info.accent||'white';font.bold:true;font.pixelSize:15;textFormat:Text.PlainText;wrapMode:Text.Wrap }
            Text { width:parent.width;text:root.info.details||'';color:label.color;font.pixelSize:13;font.bold:true;textFormat:Text.PlainText;wrapMode:Text.Wrap }
            Text { width:parent.width;text:root.info.fact||'';color:root.info.fg||'white';font.pixelSize:14;textFormat:Text.PlainText;wrapMode:Text.Wrap }
        }
        Behavior on opacity { NumberAnimation { duration: 200 } }
    }
    Process {
        id: updateClock; property bool again:false; onRunningChanged: if(!running && again){again=false;running=true} command: ["/usr/bin/python3", Qt.resolvedUrl("hora.py").toString().slice(7)]
        running: true
        stdout: SplitParser {onRead: data => {root.info=JSON.parse(data);if(!safety.running)card.opacity=1}}
    }
    Timer {
        id: tick; running: true; interval: 60100 - Date.now()%60000
        onTriggered: { if(updateClock.running)updateClock.again=true;else updateClock.running=true; interval=60100-Date.now()%60000; restart() }
    }
    Timer { id: safety; interval: 30000; onTriggered: root.release() }
    Timer { id: settle; interval: 250; onTriggered: root.release() }
    function release() { safety.stop(); fade.start(); if(updateClock.running)updateClock.again=true;else updateClock.running=true;  }
    IpcHandler {
        target: "atlas"
        function hold(path: string): void {
            settle.stop(); fade.stop(); old.source="file://"+path; old.opacity=1; card.opacity=0; safety.restart()
        }
        function finish(): void { settle.restart() }
        function refresh(): void { if(updateClock.running)updateClock.again=true;else updateClock.running=true }
        function status(): string { return label.text+" "+root.info.details+" / "+old.status+" / "+old.opacity }
    }
}