import { useEffect, useRef, useState } from "react";
import { api, type Preferencias, type Prefs } from "./api";
import { Icon } from "./Icon";

type Alcance = "manana" | "siempre";

const SUGERENCIAS = ["Movies", "Tech", "Science", "History", "Philosophy", "Marvel", "Space", "Music", "Sports", "Food"];
const MAX_TEMAS = 8;

const iguales = (a: Prefs, b: Prefs) =>
  a.voz === b.voz &&
  a.copiloto === b.copiloto &&
  a.actitud === b.actitud &&
  a.intensidad === b.intensidad && (a.cancion ?? "") === (b.cancion ?? "") && a.temas.join("|") === b.temas.join("|");

const vacias = (p: Prefs) =>
  !p.voz && !p.copiloto && !p.actitud && !p.intensidad && !p.temas.length && !p.cancion;
const VACIAS: Prefs = { voz: null, copiloto: null, actitud: null, intensidad: null, temas: [], cancion: null };

/** Quién conduce el próximo programa, en palabras. */
function quienes(p: Prefs) {
  // Las dos apagadas (mañana una, siempre la otra): gana la de mañana, como en el servidor.
  const copiloto = p.voz === "off" && p.copiloto === "off" ? null : p.copiloto;
  const host = p.voz === "off" ? null : (p.voz ?? "The day's host");
  const co = copiloto === "off" ? null : (copiloto ?? "the day's co-host");
  if (host && co) return `${host} and ${co} host the show`;
  return `${host ?? (co === "the day's co-host" ? "The day's co-host" : co)} hosts solo`;
}

/** Lo que de verdad suena en el próximo programa: lo de "solo mañana" encima de "siempre". */
function vigentes(p: Preferencias): Prefs {
  return {
    voz: p.manana.voz || p.siempre.voz,
    copiloto: p.manana.copiloto || p.siempre.copiloto,
    actitud: p.manana.actitud || p.siempre.actitud,
    intensidad: p.manana.intensidad || p.siempre.intensidad,
    temas: p.manana.temas.length ? p.manana.temas : p.siempre.temas,
    cancion: p.manana.cancion || p.siempre.cancion,
  };
}

function nombreDelDia(fecha: string) {
  const d = new Date(`${fecha}T12:00:00`);
  return d.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" });
}

/** Preferencias del programa: voz, temas y pedido de canción, solo para el próximo
 *  programa o para siempre. */
export function Preferences({ avisar }: { avisar: (t: string) => void }) {
  const [datos, setDatos] = useState<Preferencias | null>(null);
  const [error, setError] = useState<string>();
  const [alcance, setAlcance] = useState<Alcance>("manana");
  const [borrador, setBorrador] = useState<Prefs>(VACIAS);
  const [tema, setTema] = useState("");
  const [guardando, setGuardando] = useState(false);
  // Muestra de voz que suena (una a la vez); se detiene al salir de la pantalla.
  const muestra = useRef<HTMLAudioElement | null>(null);
  const [oyendo, setOyendo] = useState<string | null>(null);
  useEffect(() => () => muestra.current?.pause(), []);

  function escuchar(voz: string, url?: string) {
    if (!url) return;
    if (!muestra.current) muestra.current = new Audio();
    const a = muestra.current;
    if (oyendo === voz) {
      a.pause();
      setOyendo(null);
      return;
    }
    a.src = url;
    a.onended = () => setOyendo(null);
    a.play().then(
      () => setOyendo(voz),
      () => {
        setOyendo(null);
        avisar("Couldn't play the sample");
      },
    );
  }

  useEffect(() => {
    api
      .preferencias()
      .then((p) => {
        setDatos(p);
        setBorrador(p.manana);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Couldn't load your preferences"));
  }, []);

  if (error)
    return (
      <div className="screen center-screen">
        <h1>Off the air</h1>
        <p>{error}</p>
      </div>
    );
  if (!datos)
    return (
      <div className="screen center-screen">
        <p className="loading-dot">Tuning in…</p>
      </div>
    );

  const guardadas = datos[alcance];
  const cambio = !iguales(borrador, guardadas);
  const ahora = vigentes(datos);
  const manana = nombreDelDia(datos.proximo);

  function cambiarAlcance(a: Alcance) {
    setAlcance(a);
    setBorrador(datos![a]);
    setTema("");
  }

  function agregar(t: string) {
    const limpio = t.trim().replace(/\s+/g, " ").slice(0, 80);
    if (!limpio || borrador.temas.length >= MAX_TEMAS) return;
    if (borrador.temas.some((x) => x.toLowerCase() === limpio.toLowerCase())) return;
    setBorrador({ ...borrador, temas: [...borrador.temas, limpio] });
    setTema("");
  }

  async function guardar(p: Prefs) {
    setGuardando(true);
    try {
      const r = await api.guardarPreferencias(alcance, p);
      setDatos(r);
      setBorrador(r[alcance]);
      avisar(vacias(p) ? "Cleared" : alcance === "manana" ? `Saved for ${manana}` : "Saved for every show");
    } catch (e) {
      avisar(e instanceof Error ? e.message : "Couldn't save");
    } finally {
      setGuardando(false);
    }
  }

  return (
    <div className="screen prefs-screen">
      <header className="page-title">
        <span>YOUR SHOW</span>
        <h1>Preferences</h1>
      </header>

      <div className="prefs-scope" role="tablist" aria-label="When it applies">
        <button role="tab" aria-selected={alcance === "manana"} className={alcance === "manana" ? "on" : ""} onClick={() => cambiarAlcance("manana")}>
          Just tomorrow
          <small>{manana}</small>
        </button>
        <button role="tab" aria-selected={alcance === "siempre"} className={alcance === "siempre" ? "on" : ""} onClick={() => cambiarAlcance("siempre")}>
          Always
          <small>Every show</small>
        </button>
      </div>
      <p className="prefs-hint">
        {alcance === "manana"
          ? "Only for the next show. Anything you leave empty uses your Always settings."
          : "Your default for every show, until you change it."}
      </p>

      {(
        [
          ["voz", "HOST VOICE", datos.voces],
          ["copiloto", "CO-HOST VOICE", datos.copilotos],
        ] as const
      ).map(([campo, titulo, lista]) => {
        const otro = campo === "voz" ? "copiloto" : "voz";
        const valor = borrador[campo];
        const elegir = (v: string | null) => {
          // Las dos apagadas no: el programa necesita al menos una voz.
          if (v === "off" && borrador[otro] === "off") return avisar("At least one voice has to stay on");
          setBorrador({ ...borrador, [campo]: v });
        };
        return (
          <section key={campo} className="preference-card">
            <span className="card-kicker">{titulo}</span>
            <div className="prefs-chips">
              <button className={!valor ? "on" : ""} onClick={() => elegir(null)}>
                {alcance === "manana" ? "As usual" : "Rotate daily"}
              </button>
              <button className={valor === "off" ? "on off" : "off"} onClick={() => elegir("off")}>
                Off
              </button>
              {lista.map((v) => (
                <span key={v} className={`voice-chip${valor === v ? " on" : ""}${oyendo === v ? " playing" : ""}`}>
                  <button className="voice-name" onClick={() => elegir(v)} aria-pressed={valor === v}>
                    {v}
                  </button>
                  {datos.muestras?.[v] && (
                    <button
                      className="voice-play"
                      onClick={() => escuchar(v, datos.muestras?.[v])}
                      aria-label={oyendo === v ? `Stop ${v}'s sample` : `Hear ${v}`}
                    >
                      <Icon name={oyendo === v ? "pause" : "play"} size={13} strokeWidth={2.4} />
                    </button>
                  )}
                </span>
              ))}
            </div>
          </section>
        );
      })}
      <p className="prefs-hint">Both on: a two-host show. Turn one off for a solo show.</p>

      <section className="preference-card">
        <span className="card-kicker">ATTITUDE</span>
        <p className="prefs-note">How they treat you.</p>
        <div className="prefs-chips">
          <button className={!borrador.actitud ? "on" : ""} onClick={() => setBorrador({ ...borrador, actitud: null })}>
            {alcance === "manana" ? "As usual" : `Default · ${datos.actitudes[datos.estilo_por_defecto.actitud]}`}
          </button>
          {Object.entries(datos.actitudes).map(([clave, nombre]) => (
            <button key={clave} className={borrador.actitud === clave ? "on" : ""} onClick={() => setBorrador({ ...borrador, actitud: clave })}>
              {nombre}
            </button>
          ))}
        </div>
      </section>

      <section className="preference-card">
        <span className="card-kicker">JOKE INTENSITY</span>
        <p className="prefs-note">At you, at each other and out into the world. Tap ▶ to hear a joke at that level.</p>
        <div className="intensity">
          <div className="intensity-bars" role="radiogroup" aria-label="Joke intensity">
            {Object.entries(datos.niveles).map(([n, nombre]) => {
              const nivel = Number(n);
              const actual = borrador.intensidad ?? datos.estilo_por_defecto.intensidad;
              return (
                <button
                  key={n}
                  role="radio"
                  aria-checked={actual === nivel}
                  aria-label={nombre}
                  className={`${nivel <= actual ? "lit" : ""}${borrador.intensidad == null ? " default" : ""}`}
                  style={{ height: `${12 + nivel * 7}px` }}
                  onClick={() => setBorrador({ ...borrador, intensidad: nivel })}
                />
              );
            })}
          </div>
          <div className="intensity-label">
            <strong>{datos.niveles[String(borrador.intensidad ?? datos.estilo_por_defecto.intensidad)]}</strong>
            <span>{borrador.intensidad == null ? (alcance === "manana" ? "as usual" : "default") : `level ${borrador.intensidad} of ${Object.keys(datos.niveles).length}`}</span>
          </div>
          <button
            className={`intensity-play${oyendo === "chiste" ? " playing" : ""}`}
            aria-label={oyendo === "chiste" ? "Stop the joke" : "Hear a joke at this level"}
            onClick={() => {
              const nivel = String(borrador.intensidad ?? datos.estilo_por_defecto.intensidad);
              const lista = datos.chistes?.[nivel] ?? [];
              escuchar("chiste", lista[Math.floor(Math.random() * lista.length)]);
            }}
          >
            <Icon name={oyendo === "chiste" ? "pause" : "play"} size={16} strokeWidth={2.4} />
          </button>
        </div>
        {borrador.intensidad != null && (
          <button className="text-button" onClick={() => setBorrador({ ...borrador, intensidad: null })}>
            {alcance === "manana" ? "Back to as usual" : "Back to default"}
          </button>
        )}
      </section>

      <section className="preference-card">
        <span className="card-kicker">TOPICS YOU ENJOY</span>
        <p className="prefs-note">A nudge, not a rule: the host leans toward these for On this day, the word and small talk.</p>
        {borrador.temas.length > 0 && (
          <div className="prefs-chips">
            {borrador.temas.map((t) => (
              <button key={t} className="on removable" onClick={() => setBorrador({ ...borrador, temas: borrador.temas.filter((x) => x !== t) })} aria-label={`Remove ${t}`}>
                {t} <span aria-hidden>×</span>
              </button>
            ))}
          </div>
        )}
        <form
          className="prefs-input"
          onSubmit={(e) => {
            e.preventDefault();
            agregar(tema);
          }}
        >
          <input
            value={tema}
            maxLength={80}
            placeholder={borrador.temas.length >= MAX_TEMAS ? "That's the maximum (8)" : "Add a topic"}
            disabled={borrador.temas.length >= MAX_TEMAS}
            onChange={(e) => setTema(e.target.value)}
          />
          <button type="submit" disabled={!tema.trim()} aria-label="Add topic">
            <Icon name="arrow" size={17} />
          </button>
        </form>
        <div className="prefs-chips suggestions">
          {SUGERENCIAS.filter((s) => !borrador.temas.some((t) => t.toLowerCase() === s.toLowerCase())).map((s) => (
            <button key={s} onClick={() => agregar(s)}>
              + {s}
            </button>
          ))}
        </div>
      </section>

      <section className="preference-card">
        <span className="card-kicker">SONG REQUEST</span>
        <p className="prefs-note">An artist, a song or a mood: "Tame Impala", "Mr. Blue Sky" or "something chill".</p>
        <div className="prefs-input">
          <input
            value={borrador.cancion ?? ""}
            maxLength={80}
            placeholder="What do you want to wake up to?"
            onChange={(e) => setBorrador({ ...borrador, cancion: e.target.value || null })}
          />
        </div>
      </section>

      <div className="prefs-actions">
        {!vacias(guardadas) && (
          <button className="text-button" disabled={guardando} onClick={() => guardar(VACIAS)}>
            Clear {alcance === "manana" ? "tomorrow" : "defaults"}
          </button>
        )}
        <button className="listen-button prefs-save" disabled={!cambio || guardando} onClick={() => guardar(borrador)}>
          {guardando ? "Saving…" : "Save"}
        </button>
      </div>

      <section className="prefs-summary">
        <span className="card-kicker">ON {manana.toUpperCase()}</span>
        <p>
          {quienes(ahora)}
          {ahora.temas.length ? `, leaning toward ${ahora.temas.join(", ")}` : ""}
          {ahora.cancion ? `, and tries to play "${ahora.cancion}".` : "."}
          <br />
          <span className="prefs-note">
            {datos.actitudes[ahora.actitud ?? datos.estilo_por_defecto.actitud]} ·{" "}
            {datos.niveles[String(ahora.intensidad ?? datos.estilo_por_defecto.intensidad)]} jokes
          </span>
        </p>
      </section>
    </div>
  );
}
