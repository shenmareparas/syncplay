import AppKit
import SwiftUI

@available(macOS 26.0, *)
struct SettingsView: View {
    @AppStorage("serverAddress") private var serverAddress = "syncplay.pl:8995"
    @AppStorage("username") private var username = ""
    @AppStorage("defaultRoom") private var defaultRoom = ""
    @AppStorage("playerPath") private var playerPath = "/Applications/IINA.app/Contents/MacOS/iina-cli"
    @AppStorage("enableSharedPlaylists") private var enableSharedPlaylists = true
    @AppStorage("pauseOnLeave") private var pauseOnLeave = false
    @AppStorage("unpauseIfAlreadyReady") private var unpauseIfAlreadyReady = false
    @AppStorage("slowOnDesync") private var slowOnDesync = true
    @AppStorage("rewindOnDesync") private var rewindOnDesync = true
    @AppStorage("chatInputEnabled") private var chatInputEnabled = true
    @AppStorage("showOSD") private var showOSD = true
    @AppStorage("filenamePrivacyMode") private var filenamePrivacyMode = "SendRaw"

    var body: some View {
        TabView {
            Form {
                Section("Connection") {
                    HStack {
                        TextField("Server Address", text: $serverAddress)
                        Menu {
                            ForEach(["syncplay.pl:8995", "syncplay.pl:8996", "syncplay.pl:8997", "syncplay.pl:8998", "syncplay.pl:8999"], id: \.self) { server in
                                Button(server) {
                                    serverAddress = server
                                }
                            }
                        } label: {
                            Image(systemName: "chevron.up.chevron.down")
                        }
                        .menuStyle(.borderlessButton)
                        .menuIndicator(.hidden)
                        .fixedSize()
                    }
                    TextField("Username", text: $username)
                    TextField("Default Room", text: $defaultRoom)
                }
                Section("Media Player") {
                    HStack {
                        TextField("Player Path", text: $playerPath)
                        Button("Browse…") {
                            let panel = NSOpenPanel()
                            panel.canChooseFiles = true
                            panel.canChooseDirectories = false
                            panel.allowsMultipleSelection = false
                            if panel.runModal() == .OK, let url = panel.url {
                                playerPath = url.path
                            }
                        }
                        .buttonStyle(.glass)
                    }
                    Toggle("Enable Shared Playlists", isOn: $enableSharedPlaylists)
                }
            }
            .formStyle(.grouped)
            .tabItem {
                Label("General", systemImage: "gearshape")
            }

            Form {
                Section("Play / Pause") {
                    Toggle("Pause when a user leaves", isOn: $pauseOnLeave)
                    Toggle("Unpause if already ready", isOn: $unpauseIfAlreadyReady)
                }
                Section("Sync") {
                    Toggle("Slow down on desync", isOn: $slowOnDesync)
                    Toggle("Rewind on major desync", isOn: $rewindOnDesync)
                }
            }
            .formStyle(.grouped)
            .tabItem {
                Label("Playback & Sync", systemImage: "arrow.triangle.2.circlepath")
            }

            Form {
                Section("Chat & OSD") {
                    Toggle("Enable chat input", isOn: $chatInputEnabled)
                    Toggle("Show player OSD messages", isOn: $showOSD)
                }
                Section("Privacy") {
                    Picker("Filename Privacy", selection: $filenamePrivacyMode) {
                        Text("Send Raw").tag("SendRaw")
                        Text("Send Hashed").tag("SendHashed")
                        Text("Do Not Send").tag("DoNotSend")
                    }
                }
            }
            .formStyle(.grouped)
            .tabItem {
                Label("Chat & Privacy", systemImage: "hand.raised")
            }
        }
        .frame(width: 520, height: 360)
    }
}
