import { useCallback, useEffect, useState } from "react";
import { api, SinAutorizacion, token, type Dia } from "./api";
import { Icon, Wave } from "./Icon";
import { History } from "./History";
import { Preferences } from "./Preferences";
import { Progress } from "./Progress";
import { Studio } from "./Studio";
import { Expandido, usePrograma } from "./Reproductor";
import { mmss, Today } from "./Today";

type Tab = "today" | "progress" | "history" | "preferences" | "studio";

const tabs: { id: Tab; label: string; icon: string }[] = [
  { id: "today", label: "Today", icon: "sun" },
  { id: "progress", label: "Progress", icon: "chart" },
  { id: "history", label: "History", icon: "clock" },
  { id: "preferences", label: "Preferences", icon: "sliders" },
  { id: "studio", label: "Studio", icon: "radio" },
];

function useOscuro() {
  const consulta = "(prefers-color-scheme: dark)";
  const [oscuro, setOscuro] = useState(() => matchMedia(consulta).matches);
  useEffect(() => {
    const m = matchMedia(consulta);
    const cambio = () => setOscuro(m.matches);
    m.addEventListener("change", cambio);
    return () => m.removeEventListener("change", cambio);
  }, []);
  return oscuro;
}

function PantallaToken({ error, listo }: { error?: string; listo: () => void }) {
  const [valor, setValor] = useState("");
  return (
    <div className="screen center-screen">
      <div className="brand-mark">
        <span>S</span>
        <Wave />
      </div>
      <h1>Snooze FM</h1>
      <p>Paste your personal access token once. It stays on this device.</p>
      {error && <p className="error-line">{error}</p>}
      <form
        className="token-form"
        onSubmit={(e) => {
          e.preventDefault();
          if (!valor.trim()) return;
          token.guardar(valor);
          listo();
        }}
      >
        <input
          type="password"
          autoComplete="off"
          placeholder="Access token"
          value={valor}
          onChange={(e) => setValor(e.target.value)}
        />
        <button type="submit">Go</button>
      </form>
    </div>
  );
}

export default function App() {
  // Enlaces de las notificaciones: ?calificar=AAAA-MM-DD abre los votos de la canción de
  // hoy; ?tab=studio abre esa pestaña. Se leen una vez y se limpian de la dirección.
  const [enlace] = useState(() => {
    const p = new URLSearchParams(location.search);
    if (p.size) history.replaceState(null, "", location.pathname);
    const t = p.get("tab");
    return { calificar: p.has("calificar"), tab: tabs.some((x) => x.id === t) ? (t as Tab) : null };
  });
  const [tab, setTab] = useState<Tab>(enlace.tab ?? "today");
  const oscuro = useOscuro();
  const [dia, setDia] = useState<Dia | null>(null);
  const [estado, setEstado] = useState<"cargando" | "token" | "error" | "listo">(
    token.leer() ? "cargando" : "token",
  );
  const [error, setError] = useState<string>();
  const [aviso, setAviso] = useState<string>();
  // Lo que suena en el reproductor: el programa de hoy, o uno del historial.
  const [escucha, setEscucha] = useState<Dia | null>(null);
  const enReproductor = escucha ?? dia;
  const programa = usePrograma(enReproductor, escucha !== null, () => setEscucha(null));
  const [abierto, setAbierto] = useState(false); // el reproductor a pantalla completa
  const escuchar = (d: Dia) => {
    if (enReproductor && d.fecha === enReproductor.fecha) programa.desdeElInicio();
    else setEscucha(d);
  };

  const cargar = useCallback(async () => {
    setEstado("cargando");
    try {
      setDia(await api.hoy());
      setEstado("listo");
    } catch (e) {
      if (e instanceof SinAutorizacion) {
        token.borrar();
        setError("That token didn't work. Try again.");
        setEstado("token");
      } else {
        setError(e instanceof Error ? e.message : "Something went wrong");
        setEstado("error");
      }
    }
  }, []);

  useEffect(() => {
    if (estado === "cargando") cargar();
    // Al volver a la app (p. ej. por la mañana), refrescar.
    const visible = () => document.visibilityState === "visible" && token.leer() && cargar();
    document.addEventListener("visibilitychange", visible);
    return () => document.removeEventListener("visibilitychange", visible);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!enlace.calificar || !dia) return;
    const t = setTimeout(() => {
      const votos = document.querySelector(".song-card .ratings");
      votos?.scrollIntoView({ behavior: "smooth", block: "center" });
      votos?.classList.add("nudge");
      setTimeout(() => votos?.classList.remove("nudge"), 2600);
    }, 400);
    return () => clearTimeout(t);
  }, [enlace.calificar, dia]);

  const avisar = (t: string) => {
    setAviso(t);
    setTimeout(() => setAviso(undefined), 2200);
  };

  let contenido;
  if (estado === "token") contenido = <PantallaToken error={error} listo={cargar} />;
  else if (estado === "cargando" && !dia)
    contenido = (
      <div className="screen center-screen">
        <p className="loading-dot">Tuning in…</p>
      </div>
    );
  else if (estado === "error" && !dia)
    contenido = (
      <div className="screen center-screen">
        <h1>Off the air</h1>
        <p>{error}</p>
        <button className="text-button" onClick={cargar}>
          Try again <Icon name="chevron" size={15} />
        </button>
      </div>
    );
  else if (tab === "today" && dia) contenido = <Today dia={dia} avisar={avisar} />;
  else if (tab === "progress") contenido = <Progress hoy={dia} />;
  else if (tab === "history") contenido = <History avisar={avisar} escuchar={escuchar} />;
  else if (tab === "preferences") contenido = <Preferences avisar={avisar} />;
  else if (tab === "studio") contenido = <Studio avisar={avisar} />;
  else
    contenido = (
      <div className="screen soon">
        <span className="card-kicker">COMING SOON</span>
        <h1>{tabs.find((t) => t.id === tab)?.label}</h1>
        <p>This part of the studio is still being built.</p>
      </div>
    );

  const dentro = estado !== "token";
  const delPasado = escucha !== null && escucha.fecha !== dia?.fecha;
  const fechaReproductor = enReproductor ? new Date(`${enReproductor.fecha}T12:00:00`) : null;
  const nombreDia = fechaReproductor
    ? delPasado
      ? fechaReproductor.toLocaleDateString("en-US", { month: "short", day: "numeric" })
      : fechaReproductor.toLocaleDateString("en-US", { weekday: "long" })
    : "";

  return (
    <div className={`app ${oscuro ? "dark" : ""}`}>
      {/* Franja sólida bajo la hora y la batería: sin ella, en la app de la pantalla de
          inicio el contenido pasa por debajo y el iPhone lo muestra borroso. */}
      <div className="status-shield" aria-hidden />
      <div className="ambient ambient-one" />
      <div className="ambient ambient-two" />
      <main>{contenido}</main>

      {dentro && enReproductor && programa.hay && (
        <div className="mini-player">
          <button className="mini-cover" onClick={() => setAbierto(true)} aria-label="Open player">
            <Wave dark />
          </button>
          <button className="mini-meta" onClick={() => setAbierto(true)}>
            <span>
              {programa.sonando ? "NOW PLAYING" : delPasado ? "FROM THE ARCHIVE" : "TODAY'S SHOW"}
              {programa.restante != null ? ` · ${mmss(programa.restante)} ${programa.sonando ? "LEFT" : ""}` : ""}
            </span>
            <strong>{nombreDia}&apos;s show</strong>
          </button>
          <Wave />
          <button className="round-play" onClick={programa.alternar} aria-label={programa.sonando ? "Pause" : "Play"}>
            <Icon name={programa.sonando ? "pause" : "play"} size={19} />
          </button>
        </div>
      )}
      {dentro && enReproductor && programa.hay && abierto && (
        <Expandido dia={enReproductor} p={programa} titulo={`${nombreDia}'s show`} cerrar={() => setAbierto(false)} />
      )}

      {dentro && (
        <nav className="tab-bar" aria-label="Main navigation">
          {tabs.map((item) => (
            <button key={item.id} className={tab === item.id ? "active" : ""} onClick={() => setTab(item.id)}>
              <Icon name={item.icon} size={21} />
              <span>{item.label}</span>
            </button>
          ))}
        </nav>
      )}
      {aviso && <div className="toast">{aviso}</div>}
    </div>
  );
}
