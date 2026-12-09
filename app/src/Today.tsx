import { useState } from "react";
import { api, type Dia, type Evento, type Voto } from "./api";
import { Icon, Wave } from "./Icon";

const fecha = (iso: string) => new Date(`${iso}T12:00:00`);
const pct = (valor: number | null | undefined, meta: number) =>
  valor == null || !meta ? 0 : Math.min(100, Math.round((valor / meta) * 100));
const miles = (n: number) => (n >= 1000 ? `${Math.round(n / 100) / 10}k` : `${n}`);
export const mmss = (s: number) => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;

function Ring({ value, label, detail, color }: { value: number; label: string; detail: string; color: string }) {
  return (
    <div className="ring-stat">
      <div
        className="ring"
        style={{ background: `conic-gradient(${color} ${value * 3.6}deg, var(--ring-track) 0deg)` }}
      >
        <div className="ring-core">{value}%</div>
      </div>
      <strong>{label}</strong>
      <span>{detail}</span>
    </div>
  );
}

const VOTOS: { voto: Voto; icono: string; texto: string }[] = [
  { voto: "down", icono: "thumbDown", texto: "Dislike" },
  { voto: "up", icono: "thumbUp", texto: "Like" },
  { voto: "favorita", icono: "heart", texto: "Favorite" },
];

function Portada({ c }: { c: NonNullable<Dia["cancion"]> }) {
  const [falla, setFalla] = useState(false);
  if (c.portada && !falla) {
    return (
      <div className="album-art cover">
        {/* La miniatura de video (canciones viejas) trae franjas negras: se recorta. */}
        <img
          src={c.portada}
          alt=""
          className={c.portada.includes("i.ytimg.com") ? "video" : undefined}
          onError={() => setFalla(true)}
        />
      </div>
    );
  }
  return (
    <div className="album-art">
      <div className="sun-disc" />
      <div className="album-type">{c.artista}</div>
      <Wave dark />
    </div>
  );
}

function SongCard({ dia, avisar, alVotar }: { dia: Dia; avisar: (t: string) => void; alVotar?: (v: Voto | undefined) => void }) {
  const c = dia.cancion!;
  const [voto, setVoto] = useState<Voto | undefined>(c.voto);
  const [enviando, setEnviando] = useState(false);
  const [animado, setAnimado] = useState<Voto | undefined>(undefined); // solo al tocar, no al cargar

  // Tocar el voto elegido lo quita (vuelve a "sin voto": rotación normal).
  async function votar(elegido: Voto) {
    const antes = voto;
    const v = voto === elegido ? undefined : elegido;
    setVoto(v);
    setAnimado(v);
    setEnviando(true);
    try {
      await api.calificar(v ?? "ninguno", dia.fecha);
      alVotar?.(v);
      avisar(
        v === "down"
          ? "Got it — it won't play again"
          : v === "favorita"
            ? "Favorite — you'll hear it twice as often"
            : v === "up"
              ? "Liked — it'll come back a bit more often"
              : "Rating removed",
      );
    } catch {
      setVoto(antes);
      avisar("Couldn't save your rating");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <section className="song-card">
      <Portada c={c} />
      <div className="song-copy">
        <span className="card-kicker">SONG OF THE DAY</span>
        <h2>{c.titulo}</h2>
        <p className="artist">{c.artista}</p>
        {c.por_que && (
          <p className="why">
            <span>Why this one?</span> {c.por_que}
          </p>
        )}
      </div>
      <a className="song-play" href={c.url} target="_blank" rel="noreferrer" aria-label={`Play ${c.titulo}`}>
        <Icon name="play" size={24} />
      </a>
      <div className="ratings" aria-label="Rate this song">
        {VOTOS.map((o) => (
          <button
            key={o.voto}
            disabled={enviando}
            onClick={() => votar(o.voto)}
            className={`vote-${o.voto}${voto === o.voto ? " selected" : ""}${animado === o.voto ? " pop" : ""}`}
            aria-pressed={voto === o.voto}
            aria-label={o.texto}
            title={o.texto}
          >
            <span className="vote-icon">
              <Icon name={o.icono} size={23} />
            </span>
            {o.voto === "favorita" && <span className="vote-burst" aria-hidden />}
          </button>
        ))}
      </div>
    </section>
  );
}

function SleepCard({ dia }: { dia: Dia }) {
  const s = dia.sueno;
  if (!s) return null;
  if (!s.disponible) {
    return (
      <section className="sleep-card">
        <span className="card-kicker">LAST NIGHT</span>
        <div className="sleep-top">
          <div>
            <h2 style={{ fontSize: 28 }}>Not synced yet</h2>
            <p>of your {s.meta_horas}h goal</p>
          </div>
        </div>
        <div className="tip" style={{ marginTop: 18 }}>
          {dia.conclusion_sueno || "Open Garmin Connect to load last night's sleep."}
        </div>
      </section>
    );
  }
  const h = Math.floor((s.minutos ?? 0) / 60);
  const m = (s.minutos ?? 0) % 60;
  return (
    <section className="sleep-card">
      <div className="sleep-top">
        <div>
          <span className="card-kicker">
            LAST NIGHT
            {(dia.racha_sueno?.actual ?? 0) >= 2 && (
              <span className="sleep-streak"> · {dia.racha_sueno!.actual}-NIGHT STREAK</span>
            )}
          </span>
          <h2>
            {h}
            <span>h</span> {m}
            <span>m</span>
          </h2>
          <p>of your {s.meta_horas}h goal</p>
        </div>
        {s.puntaje != null && (
          <div className="sleep-score">
            <span>{s.puntaje}</span>
            <small>SCORE</small>
          </div>
        )}
      </div>
      {(s.se_durmio || s.desperto) && (
        <div className="sleep-timeline">
          <div>
            <Icon name="moon" size={16} /> {s.se_durmio ?? "—"}
          </div>
          <div className="timeline">
            <i />
          </div>
          <div>
            <Icon name="sun" size={16} /> {s.desperto ?? "—"}
          </div>
        </div>
      )}
      {dia.conclusion_sueno && <p className="sleep-top" style={{ fontSize: 11, margin: "0 0 12px" }}>{dia.conclusion_sueno}</p>}
      {dia.consejo && (
        <div className="tip">
          <span>Tonight</span> {dia.consejo}
        </div>
      )}
    </section>
  );
}

function hora(e: Evento) {
  return e.todo_el_dia ? "All day" : e.inicio ?? "";
}

function AgendaCard({ dia }: { dia: Dia }) {
  const cal = dia.calendario;
  if (!cal) return null;
  const siguiente = cal.proximos[0];
  return (
    <section className="agenda-card">
      <span className="card-kicker">TODAY'S AGENDA</span>
      <h2>{cal.hoy.length ? `${cal.hoy.length} on your calendar` : "A clear day"}</h2>
      {cal.hoy.length === 0 && <p className="agenda-empty">Nothing on your calendar today.</p>}
      {cal.hoy.map((e, i) => (
        <div className="agenda-row" key={i}>
          <time>{hora(e)}</time>
          <div>
            {e.titulo}
            <small>
              {[e.fin && !e.todo_el_dia ? `until ${e.fin}` : null, e.lugar, e.calendario].filter(Boolean).join(" · ")}
            </small>
          </div>
        </div>
      ))}
      {siguiente && (
        <p className="agenda-next">
          Next: <strong>{siguiente.titulo}</strong> · {siguiente.dia_semana} {siguiente.todo_el_dia ? "" : siguiente.inicio}
          {cal.proximos.length > 1 ? ` · +${cal.proximos.length - 1} more this week` : ""}
        </p>
      )}
    </section>
  );
}

function Goals({ dia }: { dia: Dia }) {
  const g = dia.garmin;
  if (!g) return null;
  const { ayer, semana, racha_pasos: racha } = g;
  return (
    <section className="section-block">
      <div className="section-heading">
        <div>
          <span className="card-kicker">YESTERDAY & THIS WEEK</span>
          <h2>{racha && racha.actual >= 2 ? `${racha.actual}-day step streak` : "Your goals"}</h2>
        </div>
      </div>
      <div className="rings-grid">
        <Ring
          value={pct(ayer.pasos, ayer.meta_pasos)}
          label="Steps"
          detail={ayer.pasos == null ? "no data" : `${ayer.pasos.toLocaleString("en-US")} / ${miles(ayer.meta_pasos)}`}
          color="#e95d3f"
        />
        <Ring
          value={pct(semana.kcal.total, semana.kcal.meta)}
          label="Calories"
          detail={`${miles(semana.kcal.total)} / ${miles(semana.kcal.meta)}`}
          color="#eea33b"
        />
        <Ring
          value={pct(semana.dias_ejercicio.total, semana.dias_ejercicio.meta)}
          label="Exercise"
          detail={`${semana.dias_ejercicio.total} / ${semana.dias_ejercicio.meta} days`}
          color="#596e67"
        />
        <Ring
          value={pct(semana.minutos_intensidad.total, semana.minutos_intensidad.meta)}
          label="Intensity"
          detail={`${semana.minutos_intensidad.total} / ${semana.minutos_intensidad.meta} min`}
          color="#3e6796"
        />
      </div>
    </section>
  );
}

const capital = (t: string) => t.charAt(0).toUpperCase() + t.slice(1);

function WeatherCard({ dia }: { dia: Dia }) {
  const c = dia.clima;
  if (!c) return null;
  const b = c.bloques;
  const resumen = b.manana?.cielo ?? b.tarde?.cielo ?? "";
  const despejado = /clear/i.test(resumen);
  const lluvia = Object.values(b).some((x) => x?.lluvia_probable);
  const slots: [string, typeof b.manana][] = [
    ["Morning", b.manana],
    ["Afternoon", b.tarde],
    ["Evening", b.noche],
  ];
  return (
    <section className="weather-card">
      <div className="weather-current">
        <div className="weather-icon">
          <Icon name={despejado && !lluvia ? "sun" : "cloud"} size={28} />
        </div>
        <div>
          <span>{lluvia ? "Rain likely today" : resumen}</span>
          <strong>
            {c.temp_min}–{c.temp_max}°C
          </strong>
        </div>
      </div>
      <div className="weather-slots">
        {slots.map(([nombre, x]) => (
          <div key={nombre}>
            <span>{nombre}</span>
            <b>{x ? `${x.temp_max}°` : "—"}</b>
            <small>{x ? (x.lluvia_probable ? `Rain ${x.prob_lluvia}%` : capital(x.cielo)) : ""}</small>
          </div>
        ))}
      </div>
      {dia.ejercicio && (
        <p className="weather-move">
          {dia.ejercicio.interior ? (
            <>Rain all day: move indoors today.</>
          ) : (
            <>
              Best time to move: <strong>{dia.ejercicio.hora}</strong>
              {dia.ejercicio.alternativa ? ` or ${dia.ejercicio.alternativa}` : ""}
              {dia.ejercicio.motivos?.length ? ` · ${dia.ejercicio.motivos.slice(0, 3).join(", ")}` : ""}
            </>
          )}
        </p>
      )}
    </section>
  );
}

function WordCard({ dia }: { dia: Dia }) {
  const p = dia.palabra;
  if (!p) return null;
  return (
    <section className="word-card">
      <span className="card-kicker">WORD OF THE DAY</span>
      <h2>{p.palabra}</h2>
      <p className="pronunciation">{[p.pronunciacion, p.categoria].filter(Boolean).join(" · ")}</p>
      {p.definicion && <p className="definition">{capital(p.definicion)}.</p>}
      {p.enlace && (
        <a href={p.enlace} target="_blank" rel="noreferrer">
          Merriam-Webster <Icon name="arrow" size={13} />
        </a>
      )}
      <div className="word-sun" />
    </section>
  );
}

function StoryCard({ dia }: { dia: Dia }) {
  const e = dia.efemeride;
  if (!e) return null;
  const d = fecha(dia.fecha);
  return (
    <section className="story-card">
      <div className="story-date">
        <span>{String(d.getDate()).padStart(2, "0")}</span>
        <small>{d.toLocaleString("en-US", { month: "short" }).toUpperCase()}</small>
      </div>
      <div>
        <span className="card-kicker">ON THIS DAY · {e.anio}</span>
        {e.tema && <h2>{e.tema}</h2>}
        <p>{e.texto}</p>
        {e.enlace && (
          <a href={e.enlace} target="_blank" rel="noreferrer">
            Read on Wikipedia <Icon name="arrow" size={15} />
          </a>
        )}
      </div>
    </section>
  );
}

export function Today({
  dia,
  avisar,
  pasado = false,
  alVotar,
}: {
  dia: Dia;
  avisar: (t: string) => void;
  /** Un programa del historial: sin el encabezado de la marca y "AIRED" en lugar de "ON AIR". */
  pasado?: boolean;
  alVotar?: (v: Voto | undefined) => void;
}) {
  const d = fecha(dia.fecha);
  const etiqueta = d
    .toLocaleDateString("en-US", { weekday: "long", month: "short", day: "numeric" })
    .toUpperCase();
  const edicion = dia.edicion === "monday" ? "MONDAY RECAP · " : dia.edicion === "sunday" ? "SUNDAY EDITION · " : "";
  return (
    <div className="screen today-screen">
      {!pasado && (
        <header className="on-air-header">
          <div className="brand-mark" aria-label="Snooze FM">
            <span>S</span>
            <Wave />
          </div>
          <div className="avatar" style={{ display: "grid", placeItems: "center" }} aria-hidden="true">
            C
          </div>
        </header>
      )}

      <div className={`broadcast-title ${pasado ? "aired" : ""}`}>
        <div className="live-line">
          <i /> {edicion}
          {pasado ? "AIRED" : "ON AIR"} · {etiqueta}
        </div>
        <h1>
          Good morning,
          <br />
          Cesar.
        </h1>
        {dia.voz && (
          <p>
            {dia.copiloto ? (
              <>
                With your hosts, <strong>{dia.voz}</strong> & <strong>{dia.copiloto}</strong>
              </>
            ) : (
              <>
                With your host, <strong>{dia.voz}</strong>
              </>
            )}
          </p>
        )}
      </div>

      {dia.cancion && <SongCard key={dia.fecha} dia={dia} avisar={avisar} alVotar={alVotar} />}
      <SleepCard dia={dia} />
      <AgendaCard dia={dia} />
      <Goals dia={dia} />
      <WeatherCard dia={dia} />
      <WordCard dia={dia} />
      <StoryCard dia={dia} />
      {dia.dato_curioso && (
        <section className="fact-card">
          <span>JUST FOR FUN</span>
          <p>{dia.dato_curioso}</p>
          <div className="spark">✦</div>
        </section>
      )}

    </div>
  );
}
