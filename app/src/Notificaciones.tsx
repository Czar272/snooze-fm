import { useEffect, useState } from "react";
import { api } from "./api";

type Estado = "cargando" | "sin-soporte" | "instalar" | "bloqueadas" | "apagadas" | "encendidas";

/** La llave pública VAPID (base64url) como bytes, para pushManager.subscribe. */
function bytes(b64: string) {
  const s = atob(b64.replace(/-/g, "+").replace(/_/g, "/") + "=".repeat((4 - (b64.length % 4)) % 4));
  return Uint8Array.from(s, (c) => c.charCodeAt(0));
}

const instalada = () =>
  matchMedia("(display-mode: standalone)").matches || (navigator as Navigator & { standalone?: boolean }).standalone === true;

/** Activar las notificaciones (la de calificar la canción) y mandar una de prueba. */
export function Notificaciones({ avisar }: { avisar: (t: string) => void }) {
  const [estado, setEstado] = useState<Estado>("cargando");
  const [ocupado, setOcupado] = useState(false);

  useEffect(() => {
    (async () => {
      if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) {
        // En el iPhone solo existen con la app abierta desde la pantalla de inicio.
        setEstado(instalada() ? "sin-soporte" : "instalar");
        return;
      }
      if (Notification.permission === "denied") return setEstado("bloqueadas");
      const reg = await navigator.serviceWorker.ready;
      const sub = await reg.pushManager.getSubscription();
      setEstado(sub && Notification.permission === "granted" ? "encendidas" : "apagadas");
    })().catch(() => setEstado("sin-soporte"));
  }, []);

  async function activar() {
    setOcupado(true);
    try {
      // Tiene que pedirse dentro del toque (iOS lo exige).
      const permiso = await Notification.requestPermission();
      if (permiso !== "granted") {
        setEstado(permiso === "denied" ? "bloqueadas" : "apagadas");
        return;
      }
      const { publica } = await api.notificaciones();
      const reg = await navigator.serviceWorker.ready;
      const sub =
        (await reg.pushManager.getSubscription()) ??
        (await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: bytes(publica) }));
      await api.suscribir(sub.toJSON());
      setEstado("encendidas");
      avisar("Notifications are on");
    } catch (e) {
      avisar(e instanceof Error ? e.message : "Couldn't turn on notifications");
    } finally {
      setOcupado(false);
    }
  }

  async function probar() {
    setOcupado(true);
    try {
      const r = await api.probarNotificacion();
      avisar(r.enviadas ? "Sent — check your notifications" : "No device got it. Try turning them on again.");
    } catch (e) {
      avisar(e instanceof Error ? e.message : "Couldn't send it");
    } finally {
      setOcupado(false);
    }
  }

  const texto: Record<Estado, string> = {
    cargando: "Checking…",
    "sin-soporte": "This browser can't receive notifications.",
    instalar: "Open Snooze FM from your Home Screen to turn on notifications.",
    bloqueadas: "Notifications are blocked. Turn them on in Settings › Notifications › Snooze FM.",
    apagadas: "Get a nudge to rate the song when it ends.",
    encendidas: "On. You'll get a nudge to rate the song when it ends.",
  };

  return (
    <section className="preference-card studio-notify">
      <span className="card-kicker">NOTIFICATIONS</span>
      <p>{texto[estado]}</p>
      {estado === "apagadas" && (
        <button className="listen-button" disabled={ocupado} onClick={activar}>
          Turn on
        </button>
      )}
      {estado === "encendidas" && (
        <button className="text-button rebuild-button" disabled={ocupado} onClick={probar}>
          Send a test
        </button>
      )}
    </section>
  );
}
