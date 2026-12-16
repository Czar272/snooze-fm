import XCTest
@testable import SnoozeNucleo

func manifiesto(fecha: String, parteA: String, duracionA: Double, appleID: String) -> Manifiesto {
    Manifiesto(
        fecha: fecha,
        parteA: URL(string: parteA),
        duracionA: duracionA,
        cancion: CancionManifiesto(titulo: "T", artista: "A", appleID: appleID, duracionS: 200)
    )
}

final class PlanTests: XCTestCase {
    func testSinRedUsaLaGuardadaDeHoyYSaltaLaB() {
        let g = AGuardada(fecha: "2026-12-17", archivo: URL(fileURLWithPath: "/a.mp3"), duracion: 150)
        XCTAssertEqual(planDeManana(hoy: "2026-12-17", guardada: g, vivo: nil),
                       PlanManana(a: .guardada(g.archivo), esperarB: false, appleID: nil))
    }
    func testGuardadaViejaNoSuena() {
        let g = AGuardada(fecha: "2026-12-16", archivo: URL(fileURLWithPath: "/a.mp3"), duracion: 150)
        XCTAssertEqual(planDeManana(hoy: "2026-12-17", guardada: g, vivo: nil),
                       PlanManana(a: .ninguna, esperarB: false, appleID: nil))
    }
    func testElVivoMandaSiDiceOtraA() {  // Rebuild o reintento después de la descarga
        let g = AGuardada(fecha: "2026-12-17", archivo: URL(fileURLWithPath: "/vieja.mp3"), duracion: 150)
        let vivo = manifiesto(fecha: "2026-12-17", parteA: "https://b/2026-12-17/parte_a.mp3", duracionA: 171, appleID: "692624266")
        XCTAssertEqual(planDeManana(hoy: "2026-12-17", guardada: g, vivo: vivo),
                       PlanManana(a: .remota(URL(string: "https://b/2026-12-17/parte_a.mp3")!), esperarB: true, appleID: "692624266"))
    }
    func testGuardadaYVivoCoincidenDentroDeUnSegundoGanaLaGuardada() {
        let g = AGuardada(fecha: "2026-12-17", archivo: URL(fileURLWithPath: "/a.mp3"), duracion: 150)
        let vivo = manifiesto(fecha: "2026-12-17", parteA: "https://b/p.mp3", duracionA: 150.8, appleID: "7")
        XCTAssertEqual(planDeManana(hoy: "2026-12-17", guardada: g, vivo: vivo),
                       PlanManana(a: .guardada(g.archivo), esperarB: true, appleID: "7"))
    }
    func testManifiestoDeAyerNoDaCancionNiA() {
        let vivo = manifiesto(fecha: "2026-12-16", parteA: "https://b/p.mp3", duracionA: 150, appleID: "1")
        XCTAssertEqual(planDeManana(hoy: "2026-12-17", guardada: nil, vivo: vivo),
                       PlanManana(a: .ninguna, esperarB: true, appleID: nil))
    }
    func testHoyEnGuatemalaCambiaALas6UTC() {
        XCTAssertEqual(hoyEnGuatemala(ISO8601DateFormatter().date(from: "2026-12-17T05:59:00Z")!), "2026-12-16")
        XCTAssertEqual(hoyEnGuatemala(ISO8601DateFormatter().date(from: "2026-12-17T06:00:00Z")!), "2026-12-17")
    }
    func testDecodificaSnakeCaseEIgnoraClavesDesconocidas() throws {
        let json = """
        {"fecha":"2026-12-17","parte_a":"https://b/a.mp3","parte_b":null,"salida":"https://b/s.mp3",
         "parte_b_fecha":"2026-12-17","duracion_a":171.2,"linea_a":[{"tema":"x","inicio":0}],
         "cancion":{"titulo":"T","artista":"A","apple_id":"42","duracion_s":201.5,"url":"https://y"}}
        """.data(using: .utf8)!
        let m = try JSONDecoder().decode(Manifiesto.self, from: json)
        XCTAssertEqual(m.fecha, "2026-12-17")
        XCTAssertEqual(m.parteA, URL(string: "https://b/a.mp3"))
        XCTAssertNil(m.parteB)
        XCTAssertEqual(m.salida, URL(string: "https://b/s.mp3"))
        XCTAssertEqual(m.parteBFecha, "2026-12-17")
        XCTAssertEqual(m.duracionA, 171.2)
        XCTAssertEqual(m.cancion?.appleID, "42")
        XCTAssertEqual(m.cancion?.duracionS, 201.5)
    }
}
