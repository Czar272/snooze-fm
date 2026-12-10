// Cliente de la API del centro de control (mismo origen: /api). El token personal se
// pega una vez y queda en este dispositivo.

const CLAVE_TOKEN = "snooze-fm-token";

export const token = {
  leer: () => localStorage.getItem(CLAVE_TOKEN),
  guardar: (t: string) => localStorage.setItem(CLAVE_TOKEN, t.trim()),
  borrar: () => localStorage.removeItem(CLAVE_TOKEN),
};

export class SinAutorizacion extends Error {}

async function pedir<T>(ruta: string, init: RequestInit = {}): Promise<T> {
  const r = await fetch(ruta, {
    ...init,
    headers: {
      ...(init.headers || {}),
      Authorization: `Bearer ${token.leer() ?? ""}`,
      ...(init.body ? { "Content-Type": "application/json" } : {}),
    },
  });
  if (r.status === 401) throw new SinAutorizacion();
  if (!r.ok) {
    const detalle = await r.json().catch(() => ({}));
    throw new Error(detalle.detail || `Error ${r.status}`);
  }
  return r.json();
}

export type Voto = "down" | "up" | "favorita";

export interface Cancion {
  id: string;
  titulo: string;
  artista: string;
  url: string;
  duracion_s?: number;
  portada?: string;
  por_que?: string;
  voto?: Voto;
}

export interface Sueno {
  disponible: boolean;
  meta_horas: number;
  horas?: number;
  minutos?: number;
  puntaje?: number | null;
  se_durmio?: string | null;
  desperto?: string | null;
}

export interface Avance {
  total: number;
  meta: number;
  faltan: number;
  cumplida: boolean;
  por_dia_restante?: number;
}

export interface Garmin {
  ayer: { fecha: string; sin_datos: boolean; pasos: number | null; meta_pasos: number };
  semana: {
    kcal: Avance;
    dias_ejercicio: Avance;
    minutos_intensidad: Avance;
    dias_restantes: number;
  };
  racha_pasos?: { actual: number; mejor_ultimos_60_dias: number; meta: number };
}

export interface Bloque {
  cielo: string;
  temp_min: number;
  temp_max: number;
  prob_lluvia: number;
  lluvia_probable: boolean;
}

export interface Clima {
  temp_min: number;
  temp_max: number;
  bloques: { manana?: Bloque; tarde?: Bloque; noche?: Bloque };
}

export interface Evento {
  dia: string;
  dia_semana: string;
  inicio: string | null;
  fin: string | null;
  todo_el_dia: boolean;
  titulo: string;
  lugar: string | null;
  calendario: string;
}

export interface Dia {
  fecha: string;
  edicion?: string;
  voz?: string;
  /** El co-locutor (programas a dos voces, desde el 2026-12-10). */
  copiloto?: string;
  audios: { parte_a?: string; parte_b?: string; salida?: string };
  cancion?: Cancion;
  /** Dónde empieza cada tema dentro de cada audio (segundos). */
  linea?: {
    parte_a?: { tema: string; inicio: number }[];
    parte_b?: { tema: string; inicio: number }[];
    salida?: { tema: string; inicio: number }[];
  };
  guion?: { parte_a?: string; parte_b?: string };
  sueno?: Sueno;
  /** Noches seguidas durmiendo lo necesario (contando anoche). */
  racha_sueno?: { actual: number; anoche_cumplida: boolean | null; previa: number | null };
  conclusion_sueno?: string;
  consejo?: string;
  garmin?: Garmin;
  clima?: Clima;
  /** El mejor momento de hoy para moverse afuera (clima + calendario). */
  ejercicio?: { interior: boolean; hora?: string; alternativa?: string; temp?: number; motivos?: string[] };
  calendario?: { hoy: Evento[]; proximos: Evento[] };
  palabra?: {
    palabra: string;
    pronunciacion?: string;
    categoria?: string;
    definicion?: string;
    enlace?: string;
  };
  efemeride?: { anio: number; texto: string; tema?: string; enlace?: string };
  dato_curioso?: string;
  errores?: string[];
}

export interface DiaSemana {
  fecha: string;
  dia: string;
  estado: "pasado" | "hoy" | "futuro";
  con_datos: boolean;
  pasos: number | null;
  kcal: number | null;
  intensidad: number | null;
  ejercicio: boolean;
  sueno_horas: number | null;
  sueno_puntaje: number | null;
  meta_sueno: number | null;
}

export interface Semana {
  desde: string;
  hasta: string;
  en_curso: boolean;
  dias_restantes: number;
  dias: DiaSemana[];
  pasos: { meta_diaria: number; promedio: number | null; dias_meta: number };
  kcal: Avance;
  ejercicio: Avance;
  intensidad: Avance;
  sueno: { promedio_horas: number | null; promedio_puntaje: number | null; meta_horas: number | null; noches: number };
}

export interface Metas {
  pasos_diaria: number;
  calorias_semanal: number;
  ejercicio_dias: number;
  intensidad_semanal: number | "garmin";
  sueno_horas: number | "garmin";
}

export interface ResumenDia {
  fecha: string;
  edicion?: string;
  cancion?: { id?: string; titulo?: string; artista?: string; url?: string; voto?: Voto };
  sueno_horas?: number;
  palabra?: string;
  efemeride?: { anio?: number; tema?: string };
  con_audio?: boolean;
}

export interface Corrida {
  estado: "queued" | "in_progress" | "completed" | string;
  resultado: "success" | "failure" | "cancelled" | string | null;
  creada: string;
  actualizada: string;
}

export interface Prefs {
  /** null = la rotación; "off" = sin esa voz (el programa sale a una sola). */
  voz: string | null;
  copiloto: string | null;
  actitud: string | null;
  /** 1 Clean … 6 After Dark; null = la de siempre. */
  intensidad: number | null;
  temas: string[];
  cancion: string | null;
}

export interface Preferencias {
  siempre: Prefs;
  manana: Prefs;
  /** Fecha del próximo programa: a la que va "solo mañana". */
  proximo: string;
  voces: string[];
  copilotos: string[];
  actitudes: Record<string, string>;
  niveles: Record<string, string>;
  estilo_por_defecto: { actitud: string; intensidad: number };
  /** Chistes de muestra (URLs) por nivel de intensidad. */
  chistes?: Record<string, string[]>;
  /** URL de la muestra de cada voz. */
  muestras?: Record<string, string>;
}

export interface ParteEstudio {
  generada?: string | null;
  origen?: string | null;
  origen_texto?: string | null;
  segundos?: number | null;
  avisos: string[];
  respaldo_guion: boolean;
  sueno_disponible?: boolean | null;
}

export interface Estudio {
  fecha: string;
  noche: { parte_a: ParteEstudio | null; parte_b: ParteEstudio | null };
  costos: {
    hoy: { claude: number; voz: number; total: number; caracteres: number };
    mes: { claude: number; voz: number; total: number; dias: number; caracteres: number; caracteres_gratis: number };
  };
  corridas: { nombre: string; evento: string; estado: string; resultado: string | null; creada: string; url: string }[] | null;
  garmin_renovado: string | null;
  /** Feed RSS privado (Apple Podcasts › Seguir un programa por URL). */
  podcast?: string;
  avisos: { nivel: "error" | "aviso" | "info"; texto: string }[];
}

export const api = {
  notificaciones: () => pedir<{ publica: string; suscripciones: number }>("/api/notificaciones"),
  suscribir: (s: PushSubscriptionJSON) =>
    pedir<{ suscripciones: number }>("/api/notificaciones/suscripcion", { method: "POST", body: JSON.stringify(s) }),
  probarNotificacion: () =>
    pedir<{ enviadas: number; fallidas: number }>("/api/notificaciones/prueba", { method: "POST" }),
  estudio: () => pedir<Estudio>("/api/estudio"),
  preferencias: () => pedir<Preferencias>("/api/preferencias"),
  guardarPreferencias: (alcance: "siempre" | "manana", p: Prefs) =>
    pedir<Preferencias>("/api/preferencias", { method: "PUT", body: JSON.stringify({ alcance, ...p }) }),
  rehacer: () => pedir<{ lanzada: string }>("/api/rehacer", { method: "POST" }),
  estadoRehacer: () => pedir<{ corrida: Corrida | null }>("/api/rehacer"),
  dia: (fecha: string) => pedir<Dia>(`/api/dia/${fecha}`),
  historial: (hasta?: string) =>
    pedir<{ dias: ResumenDia[]; antes: string | null }>(`/api/historial${hasta ? `?hasta=${hasta}` : ""}`),
  metas: () => pedir<{ metas: Metas; de_fabrica: Metas }>("/api/metas"),
  guardarMetas: (cambios: Partial<Metas>) =>
    pedir<{ metas: Metas }>("/api/metas", { method: "PUT", body: JSON.stringify(cambios) }),
  hoy: () => pedir<Dia>("/api/hoy"),
  semana: (fecha?: string) => pedir<Semana>(`/api/semana${fecha ? `?fecha=${fecha}` : ""}`),
  /** "ninguno" quita el voto: la canción vuelve a la rotación normal. */
  calificar: (voto: Voto | "ninguno", fecha: string) =>
    pedir<{ voto: Voto | "ninguno" }>("/api/calificar", {
      method: "POST",
      body: JSON.stringify({ voto, fecha }),
    }),
};
