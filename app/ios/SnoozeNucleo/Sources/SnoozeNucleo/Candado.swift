import Foundation

/// Candado de una vez al día: evita el doble disparo (Snooze y luego Stop, dos toques).
public final class Candado: @unchecked Sendable {
    private let defaults: UserDefaults
    private let lock = NSLock()
    private let clave = "snooze.candado.fecha"

    public init(defaults: UserDefaults) {
        self.defaults = defaults
    }

    /// true solo la primera vez por fecha.
    public func tomar(fecha: String) -> Bool {
        lock.lock()
        defer { lock.unlock() }
        if defaults.string(forKey: clave) == fecha { return false }
        defaults.set(fecha, forKey: clave)
        return true
    }
}
