import UIKit

/// Hosts its `contentView` inside the secure rendering layer of a UITextField with
/// isSecureTextEntry = true. iOS leaves that layer out of screenshots, screen recordings and
/// mirroring, so anything placed in `contentView` shows up blank in captures.
///
/// This relies on UITextField's internal view hierarchy (not a public contract). If the internal
/// canvas view cannot be found, `isSecured` is false and the content is hosted in a plain view;
/// the app then still hides content while the screen is being recorded or mirrored.
final class SecureContainerView: UIView {
    /// Kept alive for as long as the container exists; the secure canvas belongs to it.
    private let field: UITextField
    let contentView: UIView
    let isSecured: Bool

    override init(frame: CGRect) {
        let f = UITextField(frame: CGRect(x: 0, y: 0, width: 10, height: 10))
        f.isSecureTextEntry = true
        f.isUserInteractionEnabled = false
        f.layoutIfNeeded()
        let canvas = f.subviews.first(where: { String(describing: type(of: $0)).contains("CanvasView") })
        let host: UIView
        if let canvas = canvas {
            for sub in canvas.subviews { sub.removeFromSuperview() }
            canvas.removeFromSuperview()
            canvas.isUserInteractionEnabled = true
            canvas.translatesAutoresizingMaskIntoConstraints = true
            host = canvas
        } else {
            host = UIView()
        }
        field = f
        contentView = host
        isSecured = (canvas != nil)
        super.init(frame: frame)
        host.frame = bounds
        host.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        host.backgroundColor = .clear
        addSubview(host)
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) is not used")
    }

    override func layoutSubviews() {
        super.layoutSubviews()
        contentView.frame = bounds
    }
}
