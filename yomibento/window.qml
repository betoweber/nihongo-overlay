// The app's window on KDE Plasma. Elsewhere a browser shows the same pages.
import QtQuick
import QtWebEngine

Window {
    id: panel
    readonly property string base: "http://127.0.0.1:" + Qt.application.arguments[Qt.application.arguments.length - 1]
    title: "Yomibento Study"
    width: 900; height: 1000
    minimumWidth: 360; minimumHeight: 400
    visible: true
    color: "#14161c"
    onClosing: Qt.quit()

    WebEngineView {
        anchors.fill: parent
        backgroundColor: "#14161c"
        url: panel.base + "/"
        // For the copy buttons; the page is ours alone.
        settings.javascriptCanAccessClipboard: true
        profile.onDownloadRequested: download => download.accept()
        onNewWindowRequested: request => Qt.openUrlExternally(request.requestedUrl)
    }
}
