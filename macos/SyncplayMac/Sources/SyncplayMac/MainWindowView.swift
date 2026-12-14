import AppKit
import SwiftUI

enum SidebarSection: Hashable {
    case chat
    case playlist
    case rooms
}

@available(macOS 26.0, *)
struct MainWindowView: View {
    @Bindable var bridge: SyncplayBridge
    @State private var selection: SidebarSection? = .chat
    @State private var showsControlsPopover: Bool = false
    @State private var chatInput: String = ""
    @State private var showRoomPopover: Bool = false
    @State private var roomInput: String = ""
    @State private var roomSearchText: String = ""
    @State private var showsStreamURLSheet: Bool = false
    @State private var showsSeekSheet: Bool = false

    var body: some View {
        NavigationSplitView {
            List(selection: $selection) {
                Section("Session") {
                    Label {
                        Text("Chat & Activity")
                    } icon: {
                        Image(systemName: "bubble.left.and.bubble.right")
                            .foregroundStyle(.tint)
                    }
                    .tag(SidebarSection.chat)

                    Label {
                        Text("Shared Playlist")
                    } icon: {
                        Image(systemName: "list.bullet.rectangle")
                            .foregroundStyle(.tint)
                    }
                    .badge(bridge.playlist.count)
                    .tag(SidebarSection.playlist)

                    Label {
                        Text("Rooms")
                    } icon: {
                        Image(systemName: "door.left.hand.open")
                            .foregroundStyle(.tint)
                    }
                    .badge(bridge.rooms.count)
                    .tag(SidebarSection.rooms)
                }

                if !bridge.usersInCurrentRoom().isEmpty {
                    Section("In \(bridge.roomName) (\(bridge.usersInCurrentRoom().count))") {
                        ForEach(bridge.usersInCurrentRoom()) { user in
                            HStack(spacing: 8) {
                                Image(systemName: user.ready ? "checkmark.circle.fill" : "circle")
                                    .foregroundStyle(user.ready ? .green : .secondary)
                                VStack(alignment: .leading, spacing: 2) {
                                    HStack(spacing: 4) {
                                        Text(user.username)
                                            .fontWeight(.medium)
                                        if user.isController == true {
                                            Image(systemName: "key.fill")
                                                .font(.caption2)
                                                .foregroundStyle(.secondary)
                                        }
                                    }
                                    if let file = user.file {
                                        Text(file)
                                            .font(.caption)
                                            .foregroundStyle(.secondary)
                                            .lineLimit(1)
                                    }
                                }
                            }
                        }
                    }
                }
            }
            .listStyle(.sidebar)
            .safeAreaInset(edge: .bottom) {
                HStack(spacing: 10) {
                    Circle()
                        .fill(bridge.isConnected ? Color.accentColor.opacity(0.25) : Color.secondary.opacity(0.2))
                        .frame(width: 28, height: 28)
                        .overlay {
                            Image(systemName: "person.fill")
                                .font(.caption)
                                .foregroundStyle(bridge.isConnected ? Color.accentColor : Color.secondary)
                        }
                    VStack(alignment: .leading, spacing: 1) {
                        Text(bridge.roomName)
                            .font(.subheadline.weight(.medium))
                            .lineLimit(1)
                        Text(bridge.isConnected ? "Connected" : "Offline")
                            .font(.caption2)
                            .foregroundStyle(.secondary)
                    }
                    Spacer()
                }
                .padding(.horizontal, 14)
                .padding(.vertical, 10)
            }
            .navigationSplitViewColumnWidth(min: 220, ideal: 250)
        } detail: {
            Group {
                switch selection {
                case .playlist:
                    playlistDetailView
                case .rooms:
                    roomsDetailView
                default:
                    chatDetailView
                }
            }
            .toolbar {
                ToolbarItemGroup(placement: .primaryAction) {
                    Button {
                        pickMediaFile { path in
                            bridge.openFile(path)
                        }
                    } label: {
                        Label("Open Media", systemImage: "folder.badge.plus")
                            .labelStyle(.titleAndIcon)
                    }
                    .help("Open a local media file")

                    Button {
                        roomInput = bridge.roomName
                        showRoomPopover.toggle()
                    } label: {
                        Label("Room", systemImage: "door.left.hand.open")
                            .labelStyle(.titleAndIcon)
                    }
                    .help("Switch or join a room")
                    .popover(isPresented: $showRoomPopover) {
                        VStack(alignment: .leading, spacing: 10) {
                            Text("Join Room")
                                .font(.headline)
                            TextField("Room name", text: $roomInput)
                                .textFieldStyle(.roundedBorder)
                                .frame(width: 220)
                                .onSubmit(joinEnteredRoom)
                            HStack {
                                Spacer()
                                Button("Join", action: joinEnteredRoom)
                                    .buttonStyle(.borderedProminent)
                            }
                        }
                        .padding()
                    }
                }

                ToolbarSpacer(.fixed, placement: .primaryAction)

                ToolbarItem(placement: .primaryAction) {
                    Button {
                        bridge.toggleReady()
                    } label: {
                        Label(
                            bridge.isReady ? "Ready" : "Not Ready",
                            systemImage: bridge.isReady ? "checkmark.circle.fill" : "circle"
                        )
                        .labelStyle(.titleAndIcon)
                    }
                    .tint(bridge.isReady ? .green : .secondary)
                    .help("Toggle your readiness state")
                }

                ToolbarSpacer(.fixed, placement: .primaryAction)

                ToolbarItem(placement: .primaryAction) {
                    Button {
                        showsControlsPopover.toggle()
                    } label: {
                        Label("Controls", systemImage: "slider.horizontal.3")
                            .labelStyle(.titleAndIcon)
                    }
                    .help("Show playback and media controls")
                    .popover(isPresented: $showsControlsPopover) {
                        inspectorView
                            .frame(width: 260)
                            .padding()
                    }
                }
            }
        }
        .navigationTitle(bridge.roomName)
        .onAppear {
            let repoRoot = "/Users/parasshenmare/Developer/other_projects/syncplay"
            bridge.start(repoRoot: repoRoot)
        }
        .sheet(isPresented: $showsStreamURLSheet) {
            StreamURLSheetView { url in
                bridge.openURL(url)
            }
        }
        .sheet(isPresented: $showsSeekSheet) {
            SeekSheetView { seconds in
                bridge.seek(seconds: seconds)
            }
        }
    }

    private var chatDetailView: some View {
        VStack(spacing: 0) {
            if bridge.messages.isEmpty {
                ContentUnavailableView(
                    "No Messages Yet",
                    systemImage: "bubble.left.and.bubble.right",
                    description: Text("Send a message or join a room to start chatting.")
                )
                .frame(maxWidth: .infinity, maxHeight: .infinity)
            } else {
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 8) {
                        ForEach(bridge.messages) { msg in
                            Text(msg.text)
                                .font(.callout)
                                .foregroundStyle(msg.isMotd ? .secondary : .primary)
                                .textSelection(.enabled)
                        }
                    }
                    .padding()
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
            }

            HStack(spacing: 10) {
                TextField("Send a message…", text: $chatInput)
                    .textFieldStyle(.plain)
                    .padding(.horizontal, 14)
                    .padding(.vertical, 9)
                    .glassEffect(.regular, in: .capsule)
                    .onSubmit(sendCurrentChat)

                Button(action: sendCurrentChat) {
                    Image(systemName: "arrow.up")
                        .font(.system(size: 13, weight: .semibold))
                        .frame(width: 28, height: 28)
                }
                .buttonStyle(.glass)
                .buttonBorderShape(.circle)
                .disabled(chatInput.trimmingCharacters(in: .whitespaces).isEmpty)
                .help("Send message")
            }
            .padding(.horizontal, 16)
            .padding(.bottom, 12)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }

    private var playlistDetailView: some View {
        Group {
            if bridge.playlist.isEmpty {
                ContentUnavailableView(
                    "Playlist is Empty",
                    systemImage: "list.bullet.rectangle",
                    description: Text("Add media files to share with everyone in the room.")
                )
            } else {
                List {
                    ForEach(Array(bridge.playlist.enumerated()), id: \.offset) { index, item in
                        HStack {
                            Image(systemName: item == bridge.currentPlaylistItem ? "play.fill" : "film")
                                .foregroundStyle(item == bridge.currentPlaylistItem ? Color.accentColor : Color.secondary)
                            Text(item)
                                .lineLimit(1)
                            Spacer()
                            Button("Play") {
                                bridge.selectPlaylistItem(at: index)
                            }
                            .buttonStyle(.borderless)
                            Button(role: .destructive) {
                                bridge.removeFromPlaylist(at: index)
                            } label: {
                                Image(systemName: "trash")
                            }
                            .buttonStyle(.borderless)
                        }
                        .contextMenu {
                            Button("Play") { bridge.selectPlaylistItem(at: index) }
                            Button("Shuffle Remaining") { bridge.shufflePlaylist(entire: false) }
                            Button("Shuffle Entire Playlist") { bridge.shufflePlaylist(entire: true) }
                            Button("Undo Last Change") { bridge.undoPlaylist() }
                            Divider()
                            Button("Remove", role: .destructive) { bridge.removeFromPlaylist(at: index) }
                        }
                    }
                }
            }
        }
        .safeAreaInset(edge: .bottom) {
            HStack {
                Spacer()
                Button {
                    pickMediaFile { path in
                        bridge.addToPlaylist(path)
                    }
                } label: {
                    Label("Add to Playlist", systemImage: "plus")
                }
                .buttonStyle(.glass)
                Spacer()
            }
            .padding(.horizontal, 16)
            .padding(.bottom, 12)
        }
    }

    private var roomsDetailView: some View {
        let filtered = bridge.rooms.filter {
            roomSearchText.isEmpty || $0.localizedCaseInsensitiveContains(roomSearchText)
        }
        return List(filtered, id: \.self) { room in
            HStack {
                Label(room, systemImage: room == bridge.roomName ? "checkmark.circle.fill" : "door.left.hand.open")
                Spacer()
                Button("Join") {
                    bridge.setRoom(room)
                }
                .buttonStyle(.borderless)
                .disabled(room == bridge.roomName)
            }
        }
        .searchable(text: $roomSearchText, prompt: "Filter rooms")
    }

    private var inspectorView: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Playback")
                .font(.caption.weight(.semibold))
                .foregroundStyle(.secondary)

            HStack(spacing: 8) {
                Button("Play", systemImage: "play.fill") { bridge.play() }
                    .buttonStyle(.glass)
                Button("Pause", systemImage: "pause.fill") { bridge.pause() }
                    .buttonStyle(.glass)
            }

            HStack(spacing: 8) {
                Button("Seek…", systemImage: "clock") { showsSeekSheet = true }
                    .buttonStyle(.glass)
                Button("Undo Seek", systemImage: "arrow.uturn.backward") { bridge.undoSeek() }
                    .buttonStyle(.glass)
            }

            Divider()

            Text("Media")
                .font(.caption.weight(.semibold))
                .foregroundStyle(.secondary)

            VStack(alignment: .leading, spacing: 8) {
                Button("Open File…", systemImage: "folder.badge.plus") {
                    pickMediaFile { bridge.openFile($0) }
                }
                .buttonStyle(.glass)

                Button("Open Stream URL…", systemImage: "globe") {
                    showsStreamURLSheet = true
                }
                .buttonStyle(.glass)
            }
        }
    }

    private func sendCurrentChat() {
        guard !chatInput.trimmingCharacters(in: .whitespaces).isEmpty else { return }
        bridge.sendChat(chatInput)
        chatInput = ""
    }

    private func joinEnteredRoom() {
        let trimmed = roomInput.trimmingCharacters(in: .whitespaces)
        guard !trimmed.isEmpty else { return }
        bridge.setRoom(trimmed)
        showRoomPopover = false
    }

    private func pickMediaFile(completion: @escaping (String) -> Void) {
        let panel = NSOpenPanel()
        panel.canChooseFiles = true
        panel.canChooseDirectories = false
        panel.allowsMultipleSelection = false
        if panel.runModal() == .OK, let url = panel.url {
            completion(url.path)
        }
    }
}
