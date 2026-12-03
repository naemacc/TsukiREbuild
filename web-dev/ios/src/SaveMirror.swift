import Foundation

/// A copy of localStorage kept outside WebKit's own storage.
final class SaveMirror: @unchecked Sendable {
    static let shared = SaveMirror()

    private let queue = DispatchQueue(label: "tsuki.save-mirror")
    private let url: URL

    private init() {
        let fm = FileManager.default
        let dir = fm.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("SaveBackup", isDirectory: true)
        try? fm.createDirectory(at: dir, withIntermediateDirectories: true)
        url = dir.appendingPathComponent("localstorage.json")
    }

    /// JSON text of a {key: value} object, or nil if no valid snapshot exists.
    func read() -> String? {
        queue.sync {
            for candidate in [url, url.appendingPathExtension("prev")] {
                guard let data = try? Data(contentsOf: candidate),
                      let object = try? JSONSerialization.jsonObject(with: data) as? [String: String],
                      !object.isEmpty,
                      let text = String(data: data, encoding: .utf8) else { continue }
                return text
            }
            return nil
        }
    }

    func write(_ text: String) {
        queue.async {
            guard let data = text.data(using: .utf8),
                  let object = try? JSONSerialization.jsonObject(with: data) as? [String: String],
                  !object.isEmpty else { return }

            let fm = FileManager.default
            let previous = self.url.appendingPathExtension("prev")
            try? fm.removeItem(at: previous)
            if fm.fileExists(atPath: self.url.path) {
                try? fm.copyItem(at: self.url, to: previous)
            }
            try? data.write(to: self.url, options: .atomic)
        }
    }
}
