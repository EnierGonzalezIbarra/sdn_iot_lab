// T04: latencia HTTP contra el servidor del laboratorio (50 VU, ventana por perfil).
// El arnés ejecuta este script en docker grafana/k6 y convierte la salida al esquema CSV.
import http from 'k6/http';
import { sleep } from 'k6';

export const options = JSON.parse(__ENV.OPCIONES || '{"vus": 50, "duration": "20s"}');

export default function () {
  const res = http.get('http://10.20.0.200:8080/download.bin', { timeout: '10s' });
  if (res.status >= 500) sleep(0.1);
}
