import { useEffect, useRef, useState } from "react";
import { api } from "./api";
import { Icon } from "./Icon";

type Fase = "listo" | "confirmar" | "trabajando";

const ESPERA_MS = 15000;
const MAXIMO_MS = 25 * 60 * 1000;

/** Regenerar el programa de hoy (parte A + B) con los datos de este momento. Tarda unos
 *  3 minutos: se consulta el estado de la corrida en GitHub hasta que termina. */
export function Rehacer({ avisar, listo }: { avisar: (t: string) => void; listo: () => void }) {
  const [fase, setFase] = useState<Fase>("listo");
  const temporizador = useRef<number | undefined>(undefined);

  useEffect(() => () => window.clearTimeout(temporizador.current), []);

  function esperar(desde: number) {
    temporizador.current = window.setTimeout(async () => {
      try {
        const { corrida } = await api.estadoRehacer();
        // La corrida nueva puede tardar unos segundos en aparecer.
        const nueva = corrida && Date.parse(corrida.creada) >= desde - 60000;
        if (nueva && corrida.estado === "completed") {
          setFase("listo");
          if (corrida.resultado === "success") {
            avisar("Your new show is ready");
            listo();
          } else avisar("The rebuild failed — check your email");
          return;
        }
      } catch {
        /* se reintenta */
      }
      if (Date.now() - desde > MAXIMO_MS) {
        setFase("listo");
        avisar("Still rebuilding — check back later");
      } else esperar(desde);
    }, ESPERA_MS);
  }

  async function lanzar() {
    setFase("trabajando");
    try {
      await api.rehacer();
      esperar(Date.now());
    } catch (e) {
      setFase("listo");
      avisar(e instanceof Error ? e.message : "Couldn't start the rebuild");
    }
  }

  return (
    <section className="rebuild-card">
      <div>
        <span className="card-kicker">STUDIO</span>
        <p>
          {fase === "trabajando"
            ? "Rebuilding today's show with fresh data… about 3 minutes."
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
  );
}
