import { useEffect, useRef, useState } from "react";
import { api } from "./api";
import { Icon } from "./Icon";

type Fase = "listo" | "confirmar" | "trabajando";
type Final = "exito" | "fallo" | null;

const ESPERA_MS = 15000;
const MAXIMO_MS = 25 * 60 * 1000;
// Se guarda cuándo empezó: si el teléfono suspende la app o se cierra, al volver se sigue esperando.
const CLAVE = "snooze-rehacer-desde";

/** Regenerar el programa de hoy (parte A + B) con los datos de este momento. Tarda unos
 *  minutos: se consulta el estado de la corrida en GitHub hasta que termina, y al final un
 *  aviso pide confirmación y recarga la app para ver el programa nuevo. */
export function Rehacer({ avisar }: { avisar: (t: string) => void }) {
  const [fase, setFase] = useState<Fase>(() => (localStorage.getItem(CLAVE) ? "trabajando" : "listo"));
  const [final, setFinal] = useState<Final>(null);
  const temporizador = useRef<number | undefined>(undefined);

  async function revisar() {
    const desde = Number(localStorage.getItem(CLAVE));
    if (!desde) return;
    window.clearTimeout(temporizador.current);
    try {
      const { corrida } = await api.estadoRehacer();
      // La corrida nueva puede tardar unos segundos en aparecer.
      const nueva = corrida && Date.parse(corrida.creada) >= desde - 60000;
      if (nueva && corrida.estado === "completed") {
        localStorage.removeItem(CLAVE);
        setFase("listo");
        setFinal(corrida.resultado === "success" ? "exito" : "fallo");
        return;
      }
    } catch {
      /* se reintenta */
    }
    if (Date.now() - desde > MAXIMO_MS) {
      localStorage.removeItem(CLAVE);
      setFase("listo");
      avisar("Still rebuilding — check back later");
    } else temporizador.current = window.setTimeout(revisar, ESPERA_MS);
  }

  useEffect(() => {
    if (localStorage.getItem(CLAVE)) revisar();
    // En el iPhone los temporizadores se pausan con la app en segundo plano: al volver, revisar ya.
    const alVolver = () => document.visibilityState === "visible" && revisar();
    document.addEventListener("visibilitychange", alVolver);
    return () => {
      document.removeEventListener("visibilitychange", alVolver);
      window.clearTimeout(temporizador.current);
    };
  }, []);

  async function lanzar() {
    setFase("trabajando");
    try {
      await api.rehacer();
      localStorage.setItem(CLAVE, String(Date.now()));
      temporizador.current = window.setTimeout(revisar, ESPERA_MS);
    } catch (e) {
      setFase("listo");
      avisar(e instanceof Error ? e.message : "Couldn't start the rebuild");
    }
  }

  return (
    <>
      <section className="rebuild-card">
        <div>
          <span className="card-kicker">STUDIO</span>
          <p>
            {fase === "trabajando"
              ? "Rebuilding today's show with fresh data… about 3 minutes. You can leave the app."
              : "Synced your watch or fixed something? Rebuild today's show with the latest data."}
          </p>
        </div>
        {fase === "listo" && (
          <button className="text-button rebuild-button" onClick={() => setFase("confirmar")}>
            Rebuild <Icon name="chevron" size={15} />
          </button>
        )}
        {fase === "confirmar" && (
          <div className="rebuild-confirm">
            <button className="text-button" onClick={() => setFase("listo")}>
              Cancel
            </button>
            <button className="listen-button" onClick={lanzar}>
              Rebuild now
            </button>
          </div>
        )}
        {fase === "trabajando" && <span className="loading-dot">On it</span>}
      </section>
      {final && (
        <div className="modal-backdrop" role="presentation">
          <div className="modal" role="alertdialog" aria-modal="true" aria-labelledby="rebuild-title">
            <span className="card-kicker">STUDIO</span>
            <h2 id="rebuild-title">{final === "exito" ? "Your new show is ready" : "The rebuild failed"}</h2>
            <p>
              {final === "exito"
                ? "Today's show was rebuilt with the latest data. Tap OK to reload the app and hear it."
                : "Nothing changed: today's show is still the previous one. Check your email for the details."}
            </p>
            <button
              className="listen-button modal-ok"
              autoFocus
              onClick={() => (final === "exito" ? window.location.reload() : setFinal(null))}
            >
              OK
            </button>
          </div>
        </div>
      )}
    </>
  );
}
