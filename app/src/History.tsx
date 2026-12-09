import { useEffect, useState } from "react";
import { api, type Dia, type ResumenDia, type Voto } from "./api";
import { Icon } from "./Icon";
import { Today } from "./Today";

const fecha = (iso: string) => new Date(`${iso}T12:00:00`);
const mes = (iso: string) => fecha(iso).toLocaleString("en-US", { month: "long", year: "numeric" });

const VOTO_ICONO: Record<Voto, { icono: string; texto: string }> = {
  down: { icono: "thumbDown", texto: "Disliked" },
  up: { icono: "thumbUp", texto: "Liked" },
  favorita: { icono: "heart", texto: "Favorite" },
};

function Fila({ d, abrir }: { d: ResumenDia; abrir: () => void }) {
  const f = fecha(d.fecha);
  const voto = d.cancion?.voto ? VOTO_ICONO[d.cancion.voto] : null;
  const extra = [
    d.sueno_horas != null ? `${d.sueno_horas}h sleep` : null,
    d.palabra,
    d.efemeride?.anio ? `On this day ${d.efemeride.anio}` : null,
  ].filter(Boolean);
  return (
    <button className="history-row" onClick={abrir}>
      <div className="history-date">
        <span>{String(f.getDate()).padStart(2, "0")}</span>
        <small>{f.toLocaleString("en-US", { weekday: "short" }).toUpperCase()}</small>
      </div>
      <div className="history-copy">
        <strong>{d.cancion?.titulo ?? "No song"}</strong>
        <span>{d.cancion?.artista ?? ""}</span>
        {extra.length > 0 && <small>{extra.join(" · ")}</small>}
      </div>
      {voto && (
        <span className={`history-vote ${d.cancion?.voto}`} aria-label={voto.texto}>
          <Icon name={voto.icono} size={15} />
        </span>
      )}
      <Icon name="chevron" size={15} />
    </button>
  );
}

function Detalle({
  fecha: f,
  volver,
  avisar,
  escuchar,
  alVotar,
}: {
  fecha: string;
  volver: () => void;
  avisar: (t: string) => void;
  escuchar: (d: Dia) => void;
  alVotar: (v: Voto | undefined) => void;
}) {
  const [dia, setDia] = useState<Dia | null>(null);
  const [error, setError] = useState<string>();

  useEffect(() => {
    window.scrollTo(0, 0);
    api.dia(f).then(setDia, (e) => setError(e instanceof Error ? e.message : "Couldn't load that day"));
  }, [f]);

  return (
    <div>
      <div className="screen history-bar">
        <button className="back-button" onClick={volver}>
          <Icon name="back" size={16} /> History
        </button>
        {dia && (dia.audios.parte_a || dia.audios.parte_b) && (
          <button className="listen-button" onClick={() => escuchar(dia)}>
            <Icon name="play" size={14} /> Play this show
          </button>
        )}
      </div>
      {error && (
        <div className="screen soon">
          <p>{error}</p>
        </div>
      )}
      {!dia && !error && (
        <div className="screen soon">
          <p className="loading-dot">Rewinding…</p>
        </div>
      )}
      {dia && <Today dia={dia} avisar={avisar} pasado alVotar={alVotar} />}
    </div>
  );
}

export function History({ avisar, escuchar }: { avisar: (t: string) => void; escuchar: (d: Dia) => void }) {
  const [dias, setDias] = useState<ResumenDia[]>([]);
  const [antes, setAntes] = useState<string | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string>();
  const [abierto, setAbierto] = useState<string | null>(null);

  async function cargar(hasta?: string) {
    setCargando(true);
    setError(undefined);
    try {
      // Fichas sin programa (p. ej. solo con la parte B fallida) dejan páginas vacías: se saltan.
      let r = await api.historial(hasta);
      const nuevos = [...r.dias];
      while (nuevos.length === 0 && r.antes) {
        r = await api.historial(r.antes);
        nuevos.push(...r.dias);
      }
      setDias((ds) => (hasta ? [...ds, ...nuevos] : nuevos));
      setAntes(r.antes);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setCargando(false);
    }
  }

  useEffect(() => {
    cargar();
  }, []);

  if (abierto)
    return (
      <Detalle
        fecha={abierto}
        volver={() => setAbierto(null)}
        avisar={avisar}
        escuchar={escuchar}
        alVotar={(v) =>
          setDias((ds) =>
            ds.map((d) => (d.fecha === abierto && d.cancion ? { ...d, cancion: { ...d.cancion, voto: v } } : d)),
          )
        }
      />
    );

  // Agrupado por mes.
  const grupos: { mes: string; dias: ResumenDia[] }[] = [];
  for (const d of dias) {
    const m = mes(d.fecha);
    if (grupos.at(-1)?.mes !== m) grupos.push({ mes: m, dias: [] });
    grupos.at(-1)!.dias.push(d);
  }
  const favoritas = dias.filter((d) => d.cancion?.voto === "favorita").length;

  return (
    <div className="screen history-screen">
      <header className="page-title">
        <span>LAST 90 DAYS</span>
        <h1>History</h1>
      </header>

      {dias.length > 0 && (
        <p className="history-summary">
          {dias.length} {dias.length === 1 ? "show" : "shows"}
          {favoritas ? ` · ${favoritas} ${favoritas === 1 ? "favorite" : "favorites"}` : ""}. Tap a day to replay it or
          change your rating.
        </p>
      )}

      {grupos.map((g) => (
        <section key={g.mes} className="history-group">
          <span className="card-kicker">{g.mes.toUpperCase()}</span>
          <div className="history-list">
            {g.dias.map((d) => (
              <Fila key={d.fecha} d={d} abrir={() => setAbierto(d.fecha)} />
            ))}
          </div>
        </section>
      ))}

      {!cargando && !error && dias.length === 0 && !antes && (
        <div className="soon">
          <p>No shows yet. Your first one airs tomorrow morning.</p>
        </div>
      )}
      {error && <p className="error-line">{error}</p>}
      {cargando && <p className="loading-dot history-more">Rewinding…</p>}
      {!cargando && antes && (
        <button className="text-button history-more" onClick={() => cargar(antes)}>
          Earlier shows <Icon name="chevron" size={15} />
        </button>
      )}
    </div>
  );
}
