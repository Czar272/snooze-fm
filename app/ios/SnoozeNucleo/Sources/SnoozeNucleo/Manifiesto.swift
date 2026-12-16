import Foundation

/// Canción del día tal como la publica el manifiesto (hoy.json).
public struct CancionManifiesto: Decodable, Equatable, Sendable {
    public var titulo: String
    public var artista: String
    public var appleID: String?
    public var duracionS: Double?

    public init(titulo: String, artista: String, appleID: String? = nil, duracionS: Double? = nil) {
        self.titulo = titulo
        self.artista = artista
        self.appleID = appleID
        self.duracionS = duracionS
    }

    enum CodingKeys: String, CodingKey {
        case titulo, artista
        case appleID = "apple_id"
        case duracionS = "duracion_s"
    }
}

/// Manifiesto del día (hoy.json). Las claves desconocidas se ignoran.
public struct Manifiesto: Decodable, Equatable, Sendable {
    public var fecha: String?
    public var parteA: URL?
    public var parteB: URL?
    public var salida: URL?
    public var parteBFecha: String?
    public var duracionA: Double?
    public var cancion: CancionManifiesto?

    public init(
        fecha: String? = nil, parteA: URL? = nil, parteB: URL? = nil, salida: URL? = nil,
        parteBFecha: String? = nil, duracionA: Double? = nil, cancion: CancionManifiesto? = nil
    ) {
        self.fecha = fecha
        self.parteA = parteA
        self.parteB = parteB
        self.salida = salida
        self.parteBFecha = parteBFecha
        self.duracionA = duracionA
        self.cancion = cancion
    }

    enum CodingKeys: String, CodingKey {
        case fecha, salida, cancion
        case parteA = "parte_a"
        case parteB = "parte_b"
        case parteBFecha = "parte_b_fecha"
        case duracionA = "duracion_a"
    }
}
