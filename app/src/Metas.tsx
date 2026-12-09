import { useEffect, useState } from "react";
import { api, type Metas } from "./api";

const num = (n: number) => n.toLocaleString("en-US");

type Fila = {
  clave: keyof Metas;
  nombre: string;
  unidad: string;
  min: number;
  max: number;
  paso: number;
  garmin?: string; // texto de "lo que diga Garmin"
};

const FILAS: Fila[] = [
  { clave: "pasos_diaria", nombre: "Daily steps", unidad: "", min: 1000, max: 50000, paso: 500 },
  { clave: "calorias_semanal", nombre: "Weekly calories", unidad: "kcal", min: 5000, max: 60000, paso: 500 },
  { clave: "ejercicio_dias", nombre: "Exercise days", unidad: "days", min: 1, max: 7, paso: 1 },
  { clave: "intensidad_semanal", nombre: "Intensity", unidad: "min", min: 10, max: 1500, paso: 10, garmin: "Garmin's goal" },
  { clave: "sueno_horas", nombre: "Sleep", unidad: "h", min: 4, max: 12, paso: 0.25, garmin: "Garmin's sleep need" },
];

/** Las metas, con edición. `vigentesGarmin` = el valor que Garmin da hoy a las automáticas. */
export function MetasCard({
  vigentesGarmin,
  guardadas,
}: {
  vigentesGarmin: { intensidad_semanal: number; sueno_horas: number | null };
  guardadas: () => void;
}) {
  const [metas, setMetas] = useState<Metas | null>(null);
  const [borrador, setBorrador] = useState<Record<string, string>>({});
  const [auto, setAuto] = useState<Record<string, boolean>>({});
  const [editando, setEditando] = useState(false);
  const [estado, setEstado] = useState<string>();

  useEffect(() => {
    api.metas().then((r) => setMetas(r.metas)).catch(() => setEstado("Couldn't load your goals"));
  }, []);

  if (!metas) return null;

  function empezar() {
    const b: Record<string, string> = {};
    const a: Record<string, boolean> = {};
    for (const f of FILAS) {
      const v = metas![f.clave];
      a[f.clave] = v === "garmin";
      b[f.clave] = v === "garmin" ? String(f.clave === "sueno_horas" ? vigentesGarmin.sueno_horas ?? 8 : vigentesGarmin.intensidad_semanal) : String(v);
    }
    setBorrador(b);
    setAuto(a);
    setEstado(undefined);
    setEditando(true);
  }

  async function guardar() {
    const cambios: Record<string, number | "garmin"> = {};
    for (const f of FILAS) {
      const nuevo = f.garmin && auto[f.clave] ? "garmin" : Number(borrador[f.clave]);
      if (nuevo !== "garmin" && (!Number.isFinite(nuevo) || nuevo < f.min || nuevo > f.max)) {
        setEstado(`${f.nombre}: between ${num(f.min)} and ${num(f.max)}`);
        return;
      }
      if (nuevo !== metas![f.clave]) cambios[f.clave] = nuevo;
    }
    if (!Object.keys(cambios).length) return setEditando(false);
    setEstado("Saving…");
    try {
      const r = await api.guardarMetas(cambios as Partial<Metas>);
      setMetas(r.metas);
      setEditando(false);
      setEstado("Saved — tomorrow's show uses your new goals");
      guardadas();
    } catch (e) {
      setEstado(e instanceof Error ? e.message : "Couldn't save");
    }
  }

  const mostrar = (f: Fila) => {
    const v = metas[f.clave];
    if (v === "garmin") {
      const hoy = f.clave === "sueno_horas" ? vigentesGarmin.sueno_horas : vigentesGarmin.intensidad_semanal;
      return `Auto${hoy != null ? ` · ${hoy} ${f.unidad}` : ""}`;
    }
    return `${num(v)}${f.unidad ? ` ${f.unidad}` : ""}`;
  };

  return (
    <section className="goals-card">
      <div className="section-heading">
        <div>
          <span className="card-kicker">YOUR TARGETS</span>
          <h2>Weekly goals</h2>
        </div>
        {editando ? (
          <div style={{ display: "flex", gap: 6 }}>
            <button className="edit-button ghost" onClick={() => setEditando(false)}>Cancel</button>
            <button className="edit-button" onClick={guardar}>Save</button>
          </div>
        ) : (
          <button className="edit-button" onClick={empezar}>Edit</button>
        )}
      </div>
      {FILAS.map((f) => (
        <div className="goal-row" key={f.clave}>
          <span>
            {f.nombre}
            {editando && f.garmin && (
              <label className="auto-toggle">
                <input
                  type="checkbox"
                  checked={!!auto[f.clave]}
                  onChange={(e) => setAuto({ ...auto, [f.clave]: e.target.checked })}
                />
                Use {f.garmin}
              </label>
            )}
          </span>
          {editando && !(f.garmin && auto[f.clave]) ? (
            <input
              inputMode="decimal"
              type="number"
              min={f.min}
              max={f.max}
              step={f.paso}
              value={borrador[f.clave]}
              onChange={(e) => setBorrador({ ...borrador, [f.clave]: e.target.value })}
            />
          ) : (
            <strong>{mostrar(f)}</strong>
          )}
        </div>
      ))}
      {estado && <p className="goals-status">{estado}</p>}
    </section>
  );
}
