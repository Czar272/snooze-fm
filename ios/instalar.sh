#!/usr/bin/env bash
# Compila la app de iOS "Snooze FM" (Capacitor) y la instala en el iPhone.
#
#   ios/instalar.sh            compila e instala
#   ios/instalar.sh --renovar  borra antes los perfiles de aprovisionamiento
#                              (la cuenta gratis firma por 7 días; recompilar
#                              sin borrarlos no renueva) y al final imprime
#                              la nueva fecha de caducidad.
#
# Antes, si cambió la web o capacitor.config.ts: `npx cap sync ios` en app/
# con CAP_SERVER_URL exportada.
set -euo pipefail

UDID="00008140-000E28192242801C"
EQUIPO="LQT4436XRU"
RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROYECTO="$RAIZ/app/ios/App/App.xcodeproj"
DERIVED="$RAIZ/app/ios/App/build/DerivedData"
APP="$DERIVED/Build/Products/Debug-iphoneos/App.app"
PERFILES="$HOME/Library/Developer/Xcode/UserData/Provisioning Profiles"

renovar=0
for arg in "$@"; do
  case "$arg" in
    --renovar) renovar=1 ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    *) echo "Opción desconocida: $arg (usa --renovar o nada)" >&2; exit 2 ;;
  esac
done

# 1. El iPhone tiene que estar conectado y disponible antes de compilar.
linea="$(xcrun devicectl list devices 2>/dev/null | grep -F "$UDID" || true)"
if [[ -z "$linea" ]]; then
  echo "ERROR: no encuentro el iPhone ($UDID) en 'xcrun devicectl list devices'." >&2
  echo "Conéctalo por cable o a la misma red, desbloquéalo y confía en esta Mac." >&2
  exit 1
fi
if grep -qiE "unavailable|disconnected" <<<"$linea"; then
  echo "ERROR: el iPhone ($UDID) aparece pero no está disponible:" >&2
  echo "  $linea" >&2
  echo "Desbloquéalo y revisa que esté conectado (cable o misma red Wi-Fi)." >&2
  exit 1
fi

# 2. --renovar: sin perfiles viejos, Xcode pide uno nuevo de 7 días.
if (( renovar )); then
  echo "Borrando perfiles de aprovisionamiento en: $PERFILES"
  mkdir -p "$PERFILES"
  find "$PERFILES" -mindepth 1 -maxdepth 1 -type f -delete
fi

# 3. Compilar para el iPhone.
xcodebuild \
  -project "$PROYECTO" \
  -scheme App \
  -configuration Debug \
  -destination "id=$UDID" \
  -derivedDataPath "$DERIVED" \
  -allowProvisioningUpdates \
  DEVELOPMENT_TEAM="$EQUIPO" \
  build

# 4. Instalar.
xcrun devicectl device install app --device "$UDID" "$APP"

# 5. --renovar: fecha de caducidad de la firma nueva.
if (( renovar )); then
  caduca="$(security cms -D -i "$APP/embedded.mobileprovision" 2>/dev/null \
    | plutil -extract ExpirationDate raw -)"
  echo "ExpirationDate: $caduca"
fi
