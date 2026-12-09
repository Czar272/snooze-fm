import { useCallback, useEffect, useRef, useState } from "react";
import { api, SinAutorizacion, token, type Dia } from "./api";
import { Icon, Wave } from "./Icon";
import { History } from "./History";
import { Progress } from "./Progress";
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

/** El programa como en la mañana: parte A → parte B → cierre (sin la canción).
 *  `alCargar` = empezar a sonar en cuanto cambia el día (al elegir uno del historial). */
function usePrograma(dia: Dia | null, alCargar = false, alTerminar?: () => void) {
  const audio = useRef<HTMLAudioElement | null>(null);
  const [pista, setPista] = useState(0);
  const [sonando, setSonando] = useState(false);
  const [duraciones, setDuraciones] = useState<number[]>([]);
  const [actual, setActual] = useState(0);
  const pistas = dia ? [dia.audios.parte_a, dia.audios.parte_b, dia.audios.salida].filter((u): u is string => !!u) : [];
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
    if (a.src !== pistas[pista]) a.src = pistas[pista];
    if (sonando) a.play().catch(() => setSonando(false));
    else a.pause();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pista, sonando, clave]);

  const total = duraciones.reduce((s, d) => s + (d || 0), 0);
  const transcurrido = duraciones.slice(0, pista).reduce((s, d) => s + (d || 0), 0) + actual;
  return {
    hay: pistas.length > 0,
    sonando,
    alternar: () => setSonando((s) => !s),
    desdeElInicio: () => {
      if (audio.current) audio.current.currentTime = 0;
      setActual(0);
      if (pista === 0 && audio.current) audio.current.play().catch(() => setSonando(false));
      setPista(0);
      setSonando(true);
    },
    restante: total ? Math.max(0, total - transcurrido) : null,
    total: total || null,
  };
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
  const [tab, setTab] = useState<Tab>("today");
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
  else if (tab === "today" && dia) contenido = <Today dia={dia} avisar={avisar} recargar={cargar} />;
  else if (tab === "progress") contenido = <Progress hoy={dia} />;
  else if (tab === "history") contenido = <History avisar={avisar} escuchar={escuchar} />;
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
      <div className="ambient ambient-one" />
      <div className="ambient ambient-two" />
      <main>{contenido}</main>

      {dentro && enReproductor && programa.hay && (
        <div className="mini-player">
          <div className="mini-cover">
            <Wave dark />
          </div>
          <button className="mini-meta" onClick={programa.alternar}>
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
