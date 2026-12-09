import { useEffect, useState } from "react";
import { api, type Estudio, type ParteEstudio } from "./api";
import { Icon } from "./Icon";
import { Notificaciones } from "./Notificaciones";
import { Rehacer } from "./Rehacer";

const NOMBRES: Record<string, string> = {
  "parte-a": "Night show",
  "parte-b": "Morning show",
  rehacer: "Rebuild",
};

const dinero = (n: number) => (n < 0.01 && n > 0 ? "<$0.01" : `$${n.toFixed(2)}`);

function hora(iso?: string | null) {
  if (!iso) return "—";
  return new Date(iso).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" });
}

function hace(iso?: string | null) {
  if (!iso) return "";
  const min = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
  if (min < 60) return `${Math.max(min, 1)} min ago`;
  const h = Math.round(min / 60);
  if (h < 36) return `${h} h ago`;
  return `${Math.round(h / 24)} days ago`;
}

function Parte({ titulo, p, b }: { titulo: string; p: ParteEstudio | null; b?: boolean }) {
  if (!p)
    return (
      <div className="studio-part pending">
        <span>{titulo}</span>
        <strong>Not yet</strong>
      </div>
    );
  return (
    <div className="studio-part">
      <span>{titulo}</span>
      <strong>{p.generada ? hora(p.generada) : "Ready"}</strong>
      <small>
        {/* Las fichas de antes del 2026-12-10 no guardaban la hora ni quién la lanzó. */}
        {p.origen_texto ?? "No details for this one"}
        {p.segundos != null ? ` · took ${p.segundos}s` : ""}
      </small>
      {b && p.sueno_disponible != null && (
        <small className={p.sueno_disponible ? "ok" : "warn"}>{p.sueno_disponible ? "Sleep synced" : "Sleep not synced"}</small>
      )}
      {p.respaldo_guion && <small className="warn">Backup script</small>}
    </div>
  );
}

/** Studio: el estado del sistema. Cómo salió el programa, avisos, costos y corridas. */
export function Studio({ avisar }: { avisar: (t: string) => void }) {
  const [e, setE] = useState<Estudio | null>(null);
  const [error, setError] = useState<string>();

  useEffect(() => {
    api
      .estudio()
      .then(setE)
      .catch((x) => setError(x instanceof Error ? x.message : "Couldn't load the studio"));
  }, []);

  if (error)
    return (
      <div className="screen center-screen">
        <h1>Off the air</h1>
        <p>{error}</p>
      </div>
    );
  if (!e)
    return (
      <div className="screen center-screen">
        <p className="loading-dot">Checking the studio…</p>
      </div>
    );

  const errores = e.avisos.filter((a) => a.nivel === "error").length;
  const revisar = e.avisos.filter((a) => a.nivel !== "info").length;
  const notas = e.avisos.length - revisar;
  const estado = errores ? "error" : revisar ? "aviso" : "ok";
  const m = e.costos.mes;
  const gratis = m.caracteres_gratis ? Math.min(100, (m.caracteres / m.caracteres_gratis) * 100) : 0;

  return (
    <div className="screen studio-screen">
      <header className="page-title">
        <span>BEHIND THE MIC</span>
        <h1>Studio</h1>
      </header>

      <section className={`studio-hero ${estado}`}>
        <span className="studio-dot" />
        <div>
          <strong>{estado === "ok" ? "All systems on air" : estado === "error" ? "Needs a look" : "Mostly fine"}</strong>
          <p>
            {revisar
              ? `${revisar} thing${revisar > 1 ? "s" : ""} to check today.`
              : notas
                ? `Everything went out fine. ${notas} note${notas > 1 ? "s" : ""} below.`
                : "Last night's show and this morning went out without a hitch."}
          </p>
        </div>
      </section>

      {e.avisos.length > 0 && (
        <ul className="studio-alerts">
          {e.avisos.map((a, i) => (
            <li key={i} className={a.nivel}>
              {a.texto}
            </li>
          ))}
        </ul>
      )}

      <Notificaciones avisar={avisar} />

      <section className="preference-card">
        <span className="card-kicker">TODAY'S SHOW</span>
        <div className="studio-parts">
          <Parte titulo="Night part" p={e.noche.parte_a} />
          <Parte titulo="Morning part" p={e.noche.parte_b} b />
        </div>
      </section>

      <section className="preference-card">
        <span className="card-kicker">COST · ESTIMATED</span>
        <div className="studio-costs">
          <div>
            <strong>{dinero(e.costos.hoy.total)}</strong>
            <span>today</span>
            <small>
              Claude {dinero(e.costos.hoy.claude)} · voice {dinero(e.costos.hoy.voz)}
            </small>
          </div>
          <div>
            <strong>{dinero(m.total)}</strong>
            <span>
              this month · {m.dias} {m.dias === 1 ? "show" : "shows"}
            </span>
            <small>
              Claude {dinero(m.claude)} · voice {dinero(m.voz)}
            </small>
          </div>
        </div>
        <div className="studio-free">
          <span>
            Free voice characters: {m.caracteres.toLocaleString("en-US")} of {m.caracteres_gratis.toLocaleString("en-US")}
          </span>
          <i>
            <b style={{ width: `${gratis}%` }} />
          </i>
        </div>
      </section>

      <section className="preference-card">
        <span className="card-kicker">RECENT RUNS</span>
        {e.corridas === null ? (
          <p className="prefs-note">GitHub isn't connected, so runs can't be shown.</p>
        ) : (
          <ul className="studio-runs">
            {e.corridas.slice(0, 8).map((c) => (
              <li key={c.url}>
                <span className={`run-dot ${c.estado !== "completed" ? "running" : c.resultado === "success" ? "ok" : "fail"}`} />
                <div>
                  <strong>{NOMBRES[c.nombre] ?? c.nombre}</strong>
                  <small>
                    {c.estado !== "completed" ? "Running…" : c.resultado === "success" ? "OK" : "With warnings"} · {hace(c.creada)}
                  </small>
                </div>
                <a href={c.url} target="_blank" rel="noreferrer" aria-label="Open in GitHub">
                  <Icon name="chevron" size={15} />
                </a>
              </li>
            ))}
          </ul>
        )}
      </section>

      {e.podcast && (
        <section className="preference-card studio-notify">
          <span className="card-kicker">PRIVATE PODCAST</span>
          <p>
            Every show as a podcast episode. In Apple Podcasts: Library › ••• › Follow a Show by URL, and paste this
            link. Keep it to yourself: anyone with it can listen.
          </p>
          <button
            className="text-button rebuild-button"
            onClick={() =>
              navigator.clipboard.writeText(e.podcast!).then(
                () => avisar("Feed link copied"),
                () => avisar("Couldn't copy it"),
              )
            }
          >
            Copy feed link
          </button>
        </section>
      )}

      <section className="preference-card studio-garmin">
        <span className="card-kicker">GARMIN SESSION</span>
        <p>{e.garmin_renovado ? `Renewed ${hace(e.garmin_renovado)}.` : "No session found."}</p>
      </section>

      <Rehacer avisar={avisar} />
    </div>
  );
}
