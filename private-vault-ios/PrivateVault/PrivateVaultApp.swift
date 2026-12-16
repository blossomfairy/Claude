import SwiftUI
import UIKit

@main
struct PrivateVaultApp: App {
    var body: some Scene {
        WindowGroup {
            RootContainer()
                .ignoresSafeArea()
        }
    }
}

/// The whole interface is UIKit (needed for the secure-layer capture defence); SwiftUI only hosts it.
struct RootContainer: UIViewControllerRepresentable {
    func makeUIViewController(context: Context) -> RootViewController {
        return RootViewController()
    }

    func updateUIViewController(_ uiViewController: RootViewController, context: Context) {
    }
}
