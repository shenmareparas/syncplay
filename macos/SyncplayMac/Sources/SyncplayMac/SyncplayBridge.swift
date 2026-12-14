import Foundation
import Observation

struct SyncplayUserItem: Identifiable, Codable, Hashable {
    var id: String { username }
    let username: String
    let room: String
    let ready: Bool
    let isController: Bool?
    let file: String?
    let duration: Double?
}

struct SyncplayMessageItem: Identifiable {
    let id = UUID()
    let text: String
    let isMotd: Bool
}

struct DiscoveredPlayer: Identifiable, Codable, Hashable {
    var id: String { path }
    let name: String
    let path: String
}

@MainActor
@Observable
final class SyncplayBridge {
    var roomName: String = "Lobby"
    var isReady: Bool = false
    var users: [SyncplayUserItem] = []
    var playlist: [String] = []
    var currentPlaylistItem: String?
    var messages: [SyncplayMessageItem] = []
    var isConnected: Bool = false
    var discoveredPlayers: [DiscoveredPlayer] = []
    var publicServers: [String] = [
        "syncplay.pl:8995",
        "syncplay.pl:8996",
        "syncplay.pl:8997",
        "syncplay.pl:8998",
        "syncplay.pl:8999",
    ]

    private var process: Process?
    private var stdinPipe: Pipe?

    var rooms: [String] {
        let set = Set(users.map(\.room).filter { !$0.isEmpty } + [roomName])
        return set.sorted()
    }

    func usersInCurrentRoom() -> [SyncplayUserItem] {
        users.filter { $0.room == roomName || $0.room.isEmpty }
    }

    func start(repoRoot: String) {
        guard process == nil else { return }
        let proc = Process()
        proc.executableURL = URL(fileURLWithPath: "\(repoRoot)/.venv/bin/python")
        proc.arguments = ["syncplayClient.py", "--no-gui"]
        proc.currentDirectoryURL = URL(fileURLWithPath: repoRoot)
        var env = ProcessInfo.processInfo.environment
        env["SYNCPLAY_JSON_BRIDGE"] = "1"
        proc.environment = env

        let inPipe = Pipe()
        let outPipe = Pipe()
        proc.standardInput = inPipe
        proc.standardOutput = outPipe

        outPipe.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            guard !data.isEmpty, let text = String(data: data, encoding: .utf8) else { return }
            for line in text.split(separator: "\n") {
                Task { @MainActor in
                    self?.handleEventLine(String(line))
                }
            }
        }

        do {
            try proc.run()
            self.process = proc
            self.stdinPipe = inPipe
            self.isConnected = true
        } catch {
            self.messages.append(SyncplayMessageItem(text: "Failed to start Syncplay core: \(error.localizedDescription)", isMotd: false))
        }
    }

    func stop() {
        sendCommand(action: "disconnect", payload: [:])
        process?.terminate()
        process = nil
        stdinPipe = nil
        isConnected = false
    }

    func sendChat(_ text: String) {
        sendCommand(action: "send_chat", payload: ["text": text])
    }

    func toggleReady() {
        isReady.toggle()
        sendCommand(action: "set_ready", payload: ["ready": isReady])
    }

    func setRoom(_ room: String) {
        sendCommand(action: "set_room", payload: ["room": room])
    }

    func openFile(_ path: String) {
        sendCommand(action: "open_file", payload: ["path": path])
    }

    func openURL(_ url: String) {
        sendCommand(action: "open_url", payload: ["url": url])
    }

    func play() { sendCommand(action: "play", payload: [:]) }
    func pause() { sendCommand(action: "pause", payload: [:]) }
    func seek(seconds: Double) { sendCommand(action: "seek", payload: ["seconds": seconds]) }
    func undoSeek() { sendCommand(action: "undo_seek", payload: [:]) }

    func addToPlaylist(_ path: String) {
        sendCommand(action: "playlist_add", payload: ["path": path])
    }

    func removeFromPlaylist(at index: Int) {
        sendCommand(action: "playlist_remove", payload: ["index": index])
    }

    func selectPlaylistItem(at index: Int) {
        sendCommand(action: "playlist_select", payload: ["index": index])
    }

    func shufflePlaylist(entire: Bool) {
        sendCommand(action: "playlist_shuffle", payload: ["entire": entire])
    }

    func undoPlaylist() {
        sendCommand(action: "playlist_undo", payload: [:])
    }

    private func sendCommand(action: String, payload: [String: Any]) {
        guard let stdinPipe, process?.isRunning == true else { return }
        let obj: [String: Any] = ["action": action, "payload": payload]
        guard let data = try? JSONSerialization.data(withJSONObject: obj),
              var line = String(data: data, encoding: .utf8) else { return }
        line.append("\n")
        if let bytes = line.data(using: .utf8) {
            try? stdinPipe.fileHandleForWriting.write(contentsOf: bytes)
        }
    }

    private func handleEventLine(_ line: String) {
        guard let data = line.data(using: .utf8),
              let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let type = json["type"] as? String,
              let payload = json["payload"] as? [String: Any] else { return }

        switch type {
        case "message":
            let text = payload["text"] as? String ?? ""
            let isMotd = payload["isMotd"] as? Bool ?? false
            messages.append(SyncplayMessageItem(text: text, isMotd: isMotd))
        case "room_updated":
            roomName = payload["room"] as? String ?? roomName
        case "userlist_updated":
            if let rawUsers = payload["users"] as? [[String: Any]],
               let usersData = try? JSONSerialization.data(withJSONObject: rawUsers),
               let decoded = try? JSONDecoder().decode([SyncplayUserItem].self, from: usersData) {
                users = decoded
            }
        case "playlist_updated":
            playlist = payload["items"] as? [String] ?? []
            currentPlaylistItem = payload["current"] as? String
        case "players_listed":
            if let rawPlayers = payload["players"] as? [[String: Any]],
               let playersData = try? JSONSerialization.data(withJSONObject: rawPlayers),
               let decoded = try? JSONDecoder().decode([DiscoveredPlayer].self, from: playersData) {
                discoveredPlayers = decoded
            }
        case "public_servers_listed":
            if let servers = payload["servers"] as? [String], !servers.isEmpty {
                publicServers = servers
            }
        default:
            break
        }
    }
}
