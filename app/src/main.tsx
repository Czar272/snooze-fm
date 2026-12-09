import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./index.css";

// iOS ignora user-scalable=no: el pellizco para hacer zoom se bloquea aquí.
for (const evento of ["gesturestart", "gesturechange", "gestureend"]) {
  document.addEventListener(evento, (e) => e.preventDefault(), { passive: false });
}

// Service worker solo para las notificaciones push (no guarda caché).
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
