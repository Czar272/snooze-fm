// swift-tools-version:6.0
import PackageDescription

let package = Package(
    name: "SnoozeNucleo",
    platforms: [.iOS("26.0"), .macOS("15.0")],
    products: [
        .library(name: "SnoozeNucleo", targets: ["SnoozeNucleo"]),
    ],
    targets: [
        .target(name: "SnoozeNucleo"),
        .testTarget(name: "SnoozeNucleoTests", dependencies: ["SnoozeNucleo"]),
    ]
)
