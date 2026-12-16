import XCTest
@testable import SnoozeNucleo

final class CandadoTests: XCTestCase {
    func testSoloLaPrimeraVezPorFecha() {
        let suite = "snooze-candado-\(UUID().uuidString)"
        let defaults = UserDefaults(suiteName: suite)!
        defer { defaults.removePersistentDomain(forName: suite) }
        let candado = Candado(defaults: defaults)
        XCTAssertTrue(candado.tomar(fecha: "2026-12-17"))
        XCTAssertFalse(candado.tomar(fecha: "2026-12-17"))
        XCTAssertTrue(candado.tomar(fecha: "2026-12-18"))
    }
}
