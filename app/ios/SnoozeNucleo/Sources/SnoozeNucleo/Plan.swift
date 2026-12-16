import Foundation

/// Fecha de hoy (yyyy-MM-dd) en America/Guatemala.
public func hoyEnGuatemala(_ ahora: Date = .now) -> String {
    var calendario = Calendar(identifier: .gregorian)
    calendario.timeZone = TimeZone(identifier: "America/Guatemala")!
    let c = calendario.dateComponents([.year, .month, .day], from: ahora)
    return String(format: "%04d-%02d-%02d", c.year!, c.month!, c.day!)
}

/// La parte A descargada la noche anterior.
public struct AGuardada: Equatable, Sendable {
    public var fecha: String
    public var archivo: URL
    public var duracion: Double

    public init(fecha: String, archivo: URL, duracion: Double) {
        self.fecha = fecha
        self.archivo = archivo
        self.duracion = duracion
    }
}

public enum FuenteA: Equatable, Sendable {
    case guardada(URL)
    case remota(URL)
    case ninguna
}

public struct PlanManana: Equatable, Sendable {
    public var a: FuenteA
    public var esperarB: Bool
    public var appleID: String?

    public init(a: FuenteA, esperarB: Bool, appleID: String?) {
        self.a = a
        self.esperarB = esperarB
        self.appleID = appleID
    }
}

/// Decide qué reproducir. Nunca suena nada cuya fecha no sea hoy.
public func planDeManana(hoy: String, guardada: AGuardada?, vivo: Manifiesto?) -> PlanManana {
    // Un manifiesto de otro día no aporta ni A ni canción.
    let vivoDeHoy = (vivo?.fecha == hoy) ? vivo : nil
    let guardadaDeHoy = (guardada?.fecha == hoy) ? guardada : nil

    let a: FuenteA
    if let g = guardadaDeHoy {
        if let remota = vivoDeHoy?.parteA {
            // Con la A de hoy en el manifiesto, la guardada solo gana si coincide (±1 s).
            if let d = vivoDeHoy?.duracionA, abs(d - g.duracion) <= 1 {
                a = .guardada(g.archivo)
            } else {
                a = .remota(remota)
            }
        } else {
            a = .guardada(g.archivo)
        }
    } else if let remota = vivoDeHoy?.parteA {
        a = .remota(remota)
    } else {
        a = .ninguna
    }

    return PlanManana(a: a, esperarB: vivo != nil, appleID: vivoDeHoy?.cancion?.appleID)
}
