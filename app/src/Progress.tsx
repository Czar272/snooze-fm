import { useEffect, useState } from "react";
import { api, type Dia, type DiaSemana, type Semana } from "./api";
import { Icon } from "./Icon";

const fecha = (iso: string) => new Date(`${iso}T12:00:00`);
const iso = (d: Date) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const mover = (base: string, dias: number) => {
  const d = fecha(base);
  d.setDate(d.getDate() + dias);
  return iso(d);
};
const num = (n: number) => n.toLocaleString("en-US");

function rango(s: Semana) {
  const a = fecha(s.desde);
  const b = fecha(s.hasta);
  const mes = (d: Date) => d.toLocaleString("en-US", { month: "short" }).toUpperCase();
  return a.getMonth() === b.getMonth()
    ? `${mes(a)} ${a.getDate()}–${b.getDate()}`
    : `${mes(a)} ${a.getDate()} – ${mes(b)} ${b.getDate()}`;
}

/** Barras de lunes a domingo; la meta queda a 1/1.2 de la altura (línea punteada). */
function Barras({
  dias,
  valor,
  meta,
  clase = "",
  etiqueta,
}: {
  dias: DiaSemana[];
  valor: (d: DiaSemana) => number | null;
  meta: number;
  clase?: string;
  etiqueta: (v: number) => string;
}) {
  return (
    <div className={`bars ${clase}`}>
      {dias.map((d) => {
        const v = valor(d);
        const alto = v == null || !meta ? 0 : Math.min((v / meta) * 100, 120) / 1.2;
        return (
          <div className={`bar-column ${d.estado !== "pasado" ? "pending" : ""} ${d.estado === "hoy" ? "today" : ""}`} key={d.fecha}>
            <span className="bar-value">{v != null ? etiqueta(v) : ""}</span>
            <div className="bar-wrap">
              <div className="bar-goal" />
              <i style={{ height: `${alto}%` }} />
            </div>
            <span>{d.dia.charAt(0)}</span>
          </div>
        );
      })}
    </div>
  );
}

function MiniRing({ valor, meta, color, centro, titulo, nota }: { valor: number; meta: number; color: string; centro: string; titulo: string; nota: string }) {
  const p = meta ? Math.min(100, (valor / meta) * 100) : 0;
  return (
    <section className="mini-metric">
      <div className="mini-ring" style={{ background: `conic-gradient(${color} ${p}%, var(--ring-track) 0)` }}>
        <span>{centro}</span>
      </div>
      <span>{titulo}</span>
      <p>{nota}</p>
    </section>
  );
}

export function Progress({ hoy }: { hoy: Dia | null }) {
  const [ancla, setAncla] = useState<string | undefined>(undefined);
  const [semana, setSemana] = useState<Semana | null>(null);
  const [error, setError] = useState<string>();

  useEffect(() => {
    let vigente = true;
    setError(undefined);
    api
      .semana(ancla)
      .then((s) => vigente && setSemana(s))
      .catch((e) => vigente && setError(e instanceof Error ? e.message : "Couldn't load your week"));
    return () => {
      vigente = false;
    };
  }, [ancla]);

  if (error)
    return (
      <div className="screen soon">
        <h1>Off the air</h1>
        <p>{error}</p>
      </div>
    );
  if (!semana)
    return (
      <div className="screen center-screen">
        <p className="loading-dot">Loading your week…</p>
      </div>
    );

  const s = semana;
  const racha = hoy?.garmin?.racha_pasos;
  const pasados = s.dias.filter((d) => d.estado === "pasado");
  const kcalPct = s.kcal.meta ? Math.round((s.kcal.total / s.kcal.meta) * 100) : 0;
  const metaSueno = s.sueno.meta_horas ?? 8;

  return (
    <div className="screen">
      <header className="page-title week-nav">
        <div style={{ display: "block", padding: 0 }}>
          <span className="card-kicker">{rango(s)}</span>
          <h1>{s.en_curso ? "Your week" : "That week"}</h1>
        </div>
        <div>
          <button aria-label="Previous week" onClick={() => setAncla(mover(s.desde, -7))}>
            <Icon name="back" size={16} />
          </button>
          <button aria-label="Next week" disabled={s.en_curso} onClick={() => setAncla(mover(s.desde, 7))}>
            <Icon name="chevron" size={16} />
          </button>
        </div>
      </header>

      {s.en_curso && racha && racha.actual > 0 && (
        <section className="streak-card">
          <div className="streak-number">{racha.actual}</div>
          <div>
            <span>DAY STEP STREAK</span>
            <strong>{racha.actual >= racha.mejor_ultimos_60_dias ? "Your longest in 60 days" : `Best in 60 days: ${racha.mejor_ultimos_60_dias}`}</strong>
            <p>{num(racha.meta)}+ steps every day. Keep the rhythm going today.</p>
          </div>
          <div className="flame">↑</div>
        </section>
      )}

      <section className="metric-card steps-chart">
        <div className="metric-head">
          <div>
            <span className="card-kicker">DAILY STEPS</span>
            <h2>
              {s.pasos.promedio != null ? num(s.pasos.promedio) : "—"} <small>avg</small>
            </h2>
          </div>
          <div className="goal-key">
            <i /> {s.pasos.meta_diaria / 1000}k goal
          </div>
        </div>
        <Barras
          dias={s.dias}
          valor={(d) => d.pasos}
          meta={s.pasos.meta_diaria}
          etiqueta={(v) => (v >= 1000 ? `${Math.round(v / 100) / 10}k` : `${v}`)}
        />
        <p className="chart-note">
          You hit your goal <strong>{s.pasos.dias_meta} {s.pasos.dias_meta === 1 ? "day" : "days"}</strong>{" "}
          {s.en_curso ? "this week" : "that week"}
          {pasados.some((d) => !d.con_datos) ? " · some days have no watch data" : ""}.
        </p>
      </section>

      <section className="metric-card calories-card">
        <div className="metric-head">
          <div>
            <span className="card-kicker">WEEKLY CALORIES</span>
            <h2>{num(s.kcal.total)}</h2>
          </div>
          <span className="percent-pill">{kcalPct}%</span>
        </div>
        <div className="long-progress">
          <i style={{ width: `${Math.min(100, kcalPct)}%` }} />
        </div>
        <div className="metric-foot">
          <span>Goal: {num(s.kcal.meta)}</span>
          <strong>
            {s.kcal.cumplida
              ? "Goal reached"
              : s.en_curso && s.kcal.por_dia_restante
                ? `${num(s.kcal.por_dia_restante)} per day needed`
                : `${num(s.kcal.faltan)} short`}
          </strong>
        </div>
      </section>

      <div className="split-metrics">
        <MiniRing
          valor={s.ejercicio.total}
          meta={s.ejercicio.meta}
          color="#f0953f"
          centro={`${s.ejercicio.total}/${s.ejercicio.meta}`}
          titulo="EXERCISE DAYS"
          nota={s.ejercicio.cumplida ? "Goal reached" : `${s.ejercicio.faltan} more to goal`}
        />
        <MiniRing
          valor={s.intensidad.total}
          meta={s.intensidad.meta}
          color="#426a93"
          centro={`${s.intensidad.total}`}
          titulo="INTENSITY MIN"
          nota={s.intensidad.cumplida ? "Goal reached" : `${s.intensidad.faltan} to go`}
        />
      </div>

      <section className="metric-card">
        <div className="metric-head">
          <div>
            <span className="card-kicker">SLEEP</span>
            <h2>
              {s.sueno.promedio_horas != null ? `${s.sueno.promedio_horas.toFixed(1)}h` : "—"} <small>avg</small>
            </h2>
          </div>
          <div className="goal-key">
            <i /> {metaSueno}h goal
          </div>
        </div>
        <Barras dias={s.dias} valor={(d) => d.sueno_horas} meta={metaSueno} clase="sleep" etiqueta={(v) => v.toFixed(1)} />
        <p className="chart-note">
          {s.sueno.noches === 0 ? (
            "No nights tracked — wear your watch to bed to see your sleep here."
          ) : (
            <>
              <strong>
                {s.sueno.noches} {s.sueno.noches === 1 ? "night" : "nights"}
              </strong>{" "}
              tracked{s.sueno.promedio_puntaje != null ? ` · average score ${s.sueno.promedio_puntaje}` : ""}.
            </>
          )}
        </p>
      </section>

      <section className="goals-card">
        <div className="section-heading">
          <div>
            <span className="card-kicker">YOUR TARGETS</span>
            <h2>Weekly goals</h2>
          </div>
        </div>
        {[
          ["Daily steps", num(s.pasos.meta_diaria)],
          ["Weekly calories", num(s.kcal.meta)],
          ["Exercise days", `${s.ejercicio.meta} days`],
          ["Intensity", `${s.intensidad.meta} min`],
          ["Sleep", `${metaSueno} h`],
        ].map(([k, v]) => (
          <div className="goal-row" key={k}>
            <span>{k}</span>
            <strong>{v}</strong>
          </div>
        ))}
      </section>
    </div>
  );
}
