import SwiftUI

@main
@available(macOS 26.0, *)
struct SyncplayMacApp: App {
    @State private var bridge = SyncplayBridge()

    var body: some Scene {
        WindowGroup {
            MainWindowView(bridge: bridge)
                .frame(minWidth: 780, minHeight: 500)
        }
        .windowToolbarStyle(.unified)
        .commands {
            CommandMenu("Playback") {
                Button("Play") { bridge.play() }
                Button("Pause") { bridge.pause() }
                Divider()
                Button("Undo Last Seek") { bridge.undoSeek() }
            }
            CommandMenu("Playlist") {
                Button("Shuffle Remaining") { bridge.shufflePlaylist(entire: false) }
                Button("Shuffle Entire Playlist") { bridge.shufflePlaylist(entire: true) }
                Button("Undo Last Change") { bridge.undoPlaylist() }
            }
        }

        Settings {
            SettingsView()
        }
    }
}
