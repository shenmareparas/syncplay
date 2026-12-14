// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "SyncplayMac",
    platforms: [
        .macOS(.v15)
    ],
    products: [
        .executable(name: "SyncplayMac", targets: ["SyncplayMac"])
    ],
    targets: [
        .executableTarget(
            name: "SyncplayMac",
            path: "Sources/SyncplayMac"
        ),
        .testTarget(
            name: "SyncplayMacTests",
            dependencies: ["SyncplayMac"],
            path: "Tests/SyncplayMacTests"
        )
    ]
)
