import { useEffect, useRef, useState, type ReactNode } from "react";
import type { Dia } from "./api";
import { Icon, Wave } from "./Icon";

type Pista = "parte_a" | "parte_b" | "salida";
export type Tema = "saludo" | "clima" | "agenda" | "metas" | "efemeride" | "palabra" | "cierre" | "sueno" | "cancion";

const ORDEN: Pista[] = ["parte_a", "parte_b", "salida"];

const reloj = (s: number) => {
  const t = Math.max(0, Math.floor(s));
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`;
};

/** El programa como en la mañana: parte A → parte B → cierre (sin la canción).
 *  `alCargar` = empezar a sonar en cuanto cambia el día (al elegir uno del historial). */
export function usePrograma(dia: Dia | null, alCargar = false, alTerminar?: () => void) {
  const audio = useRef<HTMLAudioElement | null>(null);
  const pendiente = useRef<number | null>(null); // segundo al que saltar cuando cargue la pista
  const [pista, setPista] = useState(0);
  const [sonando, setSonando] = useState(false);
  const [duraciones, setDuraciones] = useState<number[]>([]);
  const [actual, setActual] = useState(0);
  const nombres = dia ? ORDEN.filter((n) => dia.audios[n]) : [];
  const pistas = nombres.map((n) => dia!.audios[n]!);
  const clave = pistas.join("|");

  useEffect(() => {
    setPista(0);
    setSonando(alCargar);
    setActual(0);
    setDuraciones([]);
    // Duración total: se leen los metadatos de cada audio.
    pistas.forEach((url, i) => {
      const a = new Audio();
      a.preload = "metadata";
      a.src = url;
      a.onloadedmetadata = () =>
        setDuraciones((d) => {
          const n = [...d];
          n[i] = a.duration;
          return n;
        });
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clave]);

  useEffect(() => {
    if (!audio.current) audio.current = new Audio();
    const a = audio.current;
    a.ontimeupdate = () => setActual(a.currentTime);
    a.onloadedmetadata = () => {
      if (pendiente.current != null) {
        a.currentTime = pendiente.current;
        pendiente.current = null;
      }
    };
    a.onended = () => {
      if (pista + 1 < pistas.length) setPista(pista + 1);
      else {
        setSonando(false);
        setPista(0);
        setActual(0);
        alTerminar?.();
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pista, clave]);

  useEffect(() => {
    const a = audio.current;
    if (!a || !pistas[pista]) return;
    if (a.src !== pistas[pista]) {
      a.src = pistas[pista];
      setActual(pendiente.current ?? 0);
    }
    if (sonando) a.play().catch(() => setSonando(false));
    else a.pause();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pista, sonando, clave]);

  const inicioDe = (i: number) => duraciones.slice(0, i).reduce((s, d) => s + (d || 0), 0);
  const total = duraciones.reduce((s, d) => s + (d || 0), 0);
  const transcurrido = inicioDe(pista) + actual;

  /** Ir a un segundo del programa completo (cruza de una pista a otra). */
  function ir(segundo: number) {
    let i = 0;
    while (i < pistas.length - 1 && segundo >= inicioDe(i + 1)) i++;
    const dentro = Math.max(0, segundo - inicioDe(i));
    if (i === pista && audio.current) {
      audio.current.currentTime = dentro;
      setActual(dentro);
    } else {
      pendiente.current = dentro;
      setPista(i);
    }
  }

  return {
    hay: pistas.length > 0,
    sonando,
    alternar: () => setSonando((s) => !s),
    desdeElInicio: () => {
      ir(0);
      setSonando(true);
    },
    ir,
    saltar: (delta: number) => ir(Math.min(Math.max(0, transcurrido + delta), Math.max(0, total - 0.5))),
    /** Qué pista suena y en qué segundo de ella (para saber el tema). */
    pista: nombres[pista] as Pista | undefined,
    enPista: actual,
    inicioDe: (n: Pista) => (nombres.includes(n) ? inicioDe(nombres.indexOf(n)) : null),
    transcurrido,
    restante: total ? Math.max(0, total - transcurrido) : null,
    total: total || null,
  };
}

export type Programa = ReturnType<typeof usePrograma>;

/** La línea de tiempo de una pista: [{tema, inicio}]. La A solo la tiene desde el
 *  2026-12-10 (antes no se sabía dónde empezaba cada tema). */
function lineaDe(dia: Dia, pista: Pista): { tema: Tema; inicio: number }[] | null {
  if (pista === "salida") {
    const l = dia.linea?.salida;  // desde el 2026-12-11 la canción entra a mitad del sueño
    return l?.length ? (l as { tema: Tema; inicio: number }[]) : [{ tema: "cancion", inicio: 0 }];
  }
  const l = dia.linea?.[pista];
  if (l?.length) return l as { tema: Tema; inicio: number }[];
  // Sin línea: la B es solo el sueño, salvo que traiga dentro la A del respaldo de la mañana.
  return pista === "parte_b" && dia.audios.parte_a ? [{ tema: "sueno", inicio: 0 }] : null;
}

function temaEn(dia: Dia, pista: Pista | undefined, segundo: number): Tema | null {
  if (!pista) return null;
  const linea = lineaDe(dia, pista);
  if (!linea) return null;
  let tema = linea[0].tema;
  for (const s of linea) if (segundo >= s.inicio) tema = s.tema;
  return tema;
}

/** Los capítulos del programa completo, para saltar a un tema. */
function capitulos(dia: Dia, p: Programa): { tema: Tema; inicio: number }[] {
  const lista: { tema: Tema; inicio: number }[] = [];
  for (const n of ORDEN) {
    const base = p.inicioDe(n);
    const linea = base != null ? lineaDe(dia, n) : null;
    if (base == null || !linea) continue;
    for (const s of linea) if (s.tema !== "cierre") lista.push({ tema: s.tema, inicio: base + s.inicio });
  }
  return lista;
}

const NOMBRE: Record<Tema, string> = {
  saludo: "Hello",
  clima: "Weather",
  agenda: "Agenda",
  metas: "Goals",
  efemeride: "On this day",
  palabra: "Word",
  cierre: "Up next",
  sueno: "Sleep",
  cancion: "Song",
};

function Tarjeta({ tema, kicker, children, className = "" }: { tema: string; kicker: string; children: ReactNode; className?: string }) {
  return (
    <div className={`np-card np-${tema} ${className}`}>
      <span className="np-kicker">{kicker}</span>
      {children}
    </div>
  );
}

function Portada({ dia }: { dia: Dia }) {
  return (
    <div className="np-card np-portada">
      <div className="np-sun" />
      <span className="np-kicker">SNOOZE FM</span>
      <strong>{new Date(`${dia.fecha}T12:00:00`).toLocaleDateString("en-US", { weekday: "long" })}</strong>
      <Wave />
    </div>
  );
}

function TarjetaDeTema({ dia, tema }: { dia: Dia; tema: Tema | null }) {
  const f = new Date(`${dia.fecha}T12:00:00`);
  const g = dia.garmin;
  switch (tema) {
    case "saludo":
      return (
        <Tarjeta tema="saludo" kicker="GOOD MORNING">
          <strong className="np-big">{f.toLocaleDateString("en-US", { weekday: "long" })}</strong>
          <p>{f.toLocaleDateString("en-US", { month: "long", day: "numeric" })}</p>
          {dia.voz && (
            <p className="np-soft">
              {dia.copiloto ? `With ${dia.voz} & ${dia.copiloto}` : `With your host, ${dia.voz}`}
            </p>
          )}
        </Tarjeta>
      );
    case "clima": {
      const c = dia.clima;
      if (!c) break;
      const bloques = [
        ["Morning", c.bloques.manana],
        ["Afternoon", c.bloques.tarde],
        ["Evening", c.bloques.noche],
      ] as const;
      return (
        <Tarjeta tema="clima" kicker="WEATHER · GUATEMALA CITY">
          {dia.ejercicio?.hora && <p className="np-soft np-move">Best time to move: {dia.ejercicio.hora}</p>}
          <strong className="np-big">
            {Math.round(c.temp_min)}° – {Math.round(c.temp_max)}°
          </strong>
          <div className="np-rows">
            {bloques.map(([nombre, b]) =>
              b ? (
                <div key={nombre}>
                  <span>{nombre}</span>
                  <span>{b.cielo}</span>
                  <span>{b.lluvia_probable ? `☂ ${b.prob_lluvia}%` : `${Math.round(b.temp_max)}°`}</span>
                </div>
              ) : null,
            )}
          </div>
        </Tarjeta>
      );
    }
    case "agenda": {
      const hoy = dia.calendario?.hoy ?? [];
      return (
        <Tarjeta tema="agenda" kicker="TODAY'S AGENDA">
          {hoy.length ? (
            <div className="np-rows">
              {hoy.slice(0, 4).map((e, i) => (
                <div key={i}>
                  <span>{e.todo_el_dia ? "All day" : e.inicio}</span>
                  <span>{e.titulo}</span>
                </div>
              ))}
            </div>
          ) : (
            <>
              <strong className="np-big">A clear day</strong>
              <p className="np-soft">Nothing on your calendar today.</p>
            </>
          )}
        </Tarjeta>
      );
    }
    case "metas":
      if (!g) break;
      return (
        <Tarjeta tema="metas" kicker="YESTERDAY & THIS WEEK">
          <strong className="np-big">{g.ayer.pasos != null ? g.ayer.pasos.toLocaleString("en-US") : "—"}</strong>
          <p>steps of {g.ayer.meta_pasos.toLocaleString("en-US")}</p>
          <div className="np-bars">
            {(
              [
                ["Calories", g.semana.kcal],
                ["Exercise days", g.semana.dias_ejercicio],
                ["Intensity min", g.semana.minutos_intensidad],
              ] as const
            ).map(([nombre, a]) => (
              <div key={nombre}>
                <span>{nombre}</span>
                <i>
                  <b style={{ width: `${Math.min(100, (a.total / (a.meta || 1)) * 100)}%` }} />
                </i>
              </div>
            ))}
          </div>
        </Tarjeta>
      );
    case "efemeride":
      if (!dia.efemeride) break;
      return (
        <Tarjeta tema="efemeride" kicker="ON THIS DAY">
          <strong className="np-big">{dia.efemeride.anio}</strong>
          <p>{dia.efemeride.texto}</p>
        </Tarjeta>
      );
    case "palabra":
      if (!dia.palabra) break;
      return (
        <Tarjeta tema="palabra" kicker="WORD OF THE DAY">
          <strong className="np-big np-word">{dia.palabra.palabra}</strong>
          {dia.palabra.pronunciacion && <p className="np-soft">{dia.palabra.pronunciacion}</p>}
          {dia.palabra.definicion && <p>{dia.palabra.definicion}</p>}
        </Tarjeta>
      );
    case "cierre":
      return (
        <Tarjeta tema="cierre" kicker="UP NEXT">
          <Icon name="moon" size={44} strokeWidth={1.4} />
          <strong className="np-big">How you slept</strong>
        </Tarjeta>
      );
    case "sueno": {
      const s = dia.sueno;
      return (
        <Tarjeta tema="sueno" kicker="LAST NIGHT">
          {s?.disponible ? (
            <>
              <strong className="np-big">
                {/* `minutos` es el total de la noche */}
                {Math.floor((s.minutos ?? (s.horas ?? 0) * 60) / 60)}h {Math.round(s.minutos ?? (s.horas ?? 0) * 60) % 60}m
              </strong>
              <p>of your {s.meta_horas}h goal{s.puntaje != null ? ` · score ${s.puntaje}` : ""}</p>
            </>
          ) : (
            <strong className="np-big">Not synced yet</strong>
          )}
          {dia.conclusion_sueno && <p className="np-soft">{dia.conclusion_sueno}</p>}
        </Tarjeta>
      );
    }
    case "cancion": {
      const c = dia.cancion;
      if (!c) break;
      return (
        <div className="np-card np-cancion">
          {c.portada ? <img src={c.portada} alt="" className={c.portada.includes("i.ytimg.com") ? "video" : undefined} /> : <Wave />}
        </div>
      );
    }
  }
  return <Portada dia={dia} />;
}

/** El reproductor a pantalla completa, al estilo de Apple Music: en lugar de la portada,
 *  la tarjeta de lo que la locutora está contando en ese momento. */
export function Expandido({ dia, p, titulo, cerrar }: { dia: Dia; p: Programa; titulo: string; cerrar: () => void }) {
  const tema = temaEn(dia, p.pista, p.enPista);
  const caps = capitulos(dia, p);
  const [arrastre, setArrastre] = useState<number | null>(null);
  // Cerrar: deslizar hacia abajo (la hoja sigue al dedo) o el botón; primero la animación.
  const [bajada, setBajada] = useState(0);
  const [saliendo, setSaliendo] = useState(false);
  const inicioToque = useRef<number | null>(null);
  const hoja = useRef<HTMLDivElement>(null);
  const salir = () => {
    if (saliendo) return;
    setSaliendo(true);
    setTimeout(cerrar, matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 420);
  };
  const t = arrastre ?? p.transcurrido;
  const cancion = tema === "cancion" ? dia.cancion : undefined;

  useEffect(() => {
    const esc = (e: KeyboardEvent) => e.key === "Escape" && salir();
    addEventListener("keydown", esc);
    return () => removeEventListener("keydown", esc);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [saliendo]);

  return (
    <div
      ref={hoja}
      className={`now-playing${saliendo ? " saliendo" : ""}${bajada ? " arrastrando" : ""}`}
      role="dialog"
      aria-modal="true"
      aria-label="Now playing"
      style={{ ["--bajada" as string]: `${bajada}px` }}
      onTouchStart={(e) => {
        // Solo desde arriba del todo: si no, el gesto es para desplazar el contenido.
        inicioToque.current = (hoja.current?.scrollTop ?? 0) <= 0 ? e.touches[0].clientY : null;
      }}
      onTouchMove={(e) => {
        if (inicioToque.current == null || e.target instanceof HTMLInputElement) return;
        setBajada(Math.max(0, e.touches[0].clientY - inicioToque.current));
      }}
      onTouchEnd={() => {
        // Como en Apple Music: si se bajó lo suficiente, se cierra; si no, vuelve a su lugar.
        if (bajada > 120) salir();
        else setBajada(0);
        inicioToque.current = null;
      }}
    >
      <button className="np-grabber" onClick={salir} aria-label="Close player">
        <span />
      </button>

      <div className="np-stage">
        <div key={tema ?? "portada"} className="np-swap">
          <TarjetaDeTema dia={dia} tema={tema} />
        </div>
      </div>

      <div className="np-info">
        <div>
          <strong>{cancion ? cancion.titulo : titulo}</strong>
          <span>{cancion ? cancion.artista : `Snooze FM${dia.voz ? ` · ${dia.voz}${dia.copiloto ? ` & ${dia.copiloto}` : ""}` : ""}`}</span>
        </div>
        {cancion && (
          <a className="np-yt" href={cancion.url} target="_blank" rel="noreferrer">
            Open in YouTube Music
          </a>
        )}
      </div>

      <div className="np-progress">
        <input
          type="range"
          min={0}
          max={p.total ?? 0}
          step={0.5}
          value={Math.min(t, p.total ?? 0)}
          aria-label="Position"
          onChange={(e) => setArrastre(Number(e.target.value))}
          onPointerUp={() => {
            if (arrastre != null) p.ir(arrastre);
            setArrastre(null);
          }}
          onKeyUp={() => {
            if (arrastre != null) p.ir(arrastre);
            setArrastre(null);
          }}
          style={{ ["--avance" as string]: `${p.total ? (t / p.total) * 100 : 0}%` }}
        />
        <div className="np-times">
          <span>{reloj(t)}</span>
          <span>-{reloj((p.total ?? 0) - t)}</span>
        </div>
      </div>

      <div className="np-controls">
        <button onClick={() => p.saltar(-15)} aria-label="Back 15 seconds">
          <Icon name="back15" size={30} strokeWidth={1.6} />
        </button>
        <button className="np-play" onClick={p.alternar} aria-label={p.sonando ? "Pause" : "Play"}>
          <Icon name={p.sonando ? "pause" : "play"} size={40} strokeWidth={2.4} />
        </button>
        <button onClick={() => p.saltar(15)} aria-label="Forward 15 seconds">
          <Icon name="fwd15" size={30} strokeWidth={1.6} />
        </button>
      </div>

      {caps.length > 1 && (
        <div className="np-chapters" aria-label="Chapters">
          {caps.map((c) => (
            <button key={`${c.tema}-${c.inicio}`} className={c.tema === tema ? "on" : ""} onClick={() => p.ir(c.inicio)}>
              {NOMBRE[c.tema]}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
