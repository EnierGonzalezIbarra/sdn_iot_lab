#!/usr/bin/env bash
# Estado de sincronización de reloj (W0.3): se registra en env.json.
set -euo pipefail
if command -v timedatectl >/dev/null 2>&1; then
  ntp=$(timedatectl show -p NTPSynchronized --value 2>/dev/null || echo desconocido)
  tz=$(timedatectl show -p Timezone --value 2>/dev/null || echo desconocido)
  echo "ntp_sincronizado=$ntp zona=$tz"
else
  echo "ntp_sincronizado=desconocido (sin timedatectl)"
fi
