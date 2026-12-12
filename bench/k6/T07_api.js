// T07: latencia de la API REST de mitigación (1 VU, iteraciones por acción).
// Cada iteración aplica una acción y la limpia con restablecer para no acumular reglas.
import http from 'k6/http';
import { sleep } from 'k6';

export const options = JSON.parse(__ENV.OPCIONES || '{"vus": 1, "iterations": 15}');
const ACCIONES = (typeof __ENV.ACCIONES === 'string' && __ENV.ACCIONES !== '')
  ? JSON.parse(__ENV.ACCIONES)
  : ['cuarentena', 'tasa', 'redireccion', 'bloqueo', 'restablecer'];

export default function () {
  const accion = ACCIONES[__ITER % ACCIONES.length];
  const url = 'http://127.0.0.1:8081/mitigar';
  const cuerpo = JSON.stringify({
    accion: accion,
    objetivo_ip: '10.20.0.90',
    timeout_s: 10,
  });
  const res = http.post(url, cuerpo, { headers: { 'Content-Type': 'application/json' }, timeout: '15s' });
  if (res.status >= 500) {
    sleep(1);
  }
}
