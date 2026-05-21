import UIKit

class ViewController: UIViewController {
    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .systemBackground

        let stack = UIStackView()
        stack.axis = .vertical
        stack.alignment = .center
        stack.spacing = 12
        stack.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            stack.centerYAnchor.constraint(equalTo: view.centerYAnchor),
            stack.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 32),
            stack.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -32),
        ])

        let title = UILabel()
        title.text = "GM ☀️"
        title.font = .systemFont(ofSize: 48, weight: .bold)
        stack.addArrangedSubview(title)

        let subtitle = UILabel()
        subtitle.text = "To enable the keyboard:\nSettings → General → Keyboard → Keyboards → Add New Keyboard… → GM"
        subtitle.numberOfLines = 0
        subtitle.textAlignment = .center
        subtitle.font = .systemFont(ofSize: 15)
        subtitle.textColor = .secondaryLabel
        stack.addArrangedSubview(subtitle)
    }
}
