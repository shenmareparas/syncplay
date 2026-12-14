import Testing
@testable import SyncplayMac

@MainActor
@Test func bridgeComputesRoomsAndCurrentRoomUsers() {
    let bridge = SyncplayBridge()
    bridge.roomName = "MovieNight"
    bridge.users = [
        SyncplayUserItem(username: "Alice", room: "MovieNight", ready: true, isController: true, file: "film.mkv", duration: 120.0),
        SyncplayUserItem(username: "Bob", room: "Lobby", ready: false, isController: false, file: nil, duration: nil),
    ]

    #expect(bridge.rooms == ["Lobby", "MovieNight"])
    #expect(bridge.usersInCurrentRoom().map(\.username) == ["Alice"])
}
