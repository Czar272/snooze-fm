import type { CapacitorConfig } from "@capacitor/cli";

// La URL de Cloud Run no va en el repo: sale de CAP_SERVER_URL (.env) al
// sincronizar (`npx cap sync ios`). Vite no lee este archivo.
const url = process.env.CAP_SERVER_URL;
if (!url) {
  throw new Error(
    "Falta CAP_SERVER_URL: expórtala desde el .env antes de `npx cap sync ios` " +
      "(es la URL de Cloud Run que carga la app de iOS).",
  );
}

const config: CapacitorConfig = {
  appId: "fm.snooze.app",
  appName: "Snooze FM",
  webDir: "dist",
  server: {
    url,
    errorPath: "sin-red.html",
  },
  ios: {
    contentInset: "always",
  },
  // La app exige iOS 26 (AlarmKit, SnoozeNucleo): CapApp-SPM sale con
  // `.iOS(.v26)`, que necesita swift-tools 6.2 o más.
  experimental: {
    ios: { spm: { swiftToolsVersion: "6.2" } },
  },
};

export default config;
