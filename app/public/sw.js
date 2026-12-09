// Service worker de Snooze FM: solo notificaciones push (no guarda nada en caché, así
// cada versión nueva de la app llega sin trabas).
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));

self.addEventListener("push", (e) => {
  let d = {};
  try {
    d = e.data ? e.data.json() : {};
  } catch {
    d = { cuerpo: e.data && e.data.text() };
  }
  e.waitUntil(
    self.registration.showNotification(d.titulo || "Snooze FM", {
      body: d.cuerpo || "",
      icon: "/icono-192.png",
      badge: "/icono-192.png",
      data: { url: d.url || "/" },
    }),
  );
});

// Tocar la notificación abre la app (o la trae al frente) en la dirección que trae.
self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  const url = new URL(e.notification.data?.url || "/", self.location.origin).href;
  e.waitUntil(
    (async () => {
      const abiertas = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
      for (const c of abiertas) {
        if ("navigate" in c) {
          await c.navigate(url);
          return c.focus();
        }
      }
      return self.clients.openWindow(url);
    })(),
  );
});
