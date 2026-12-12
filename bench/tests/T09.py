"""T09: fidelidad de características — K-S por campo entre el extractor v0
(=NFStream en el laboratorio completo, con cuantización declarada del IAT) y la
referencia tshark. 10 remuestreos de 10 000 flujos con semillas distintas."""
import os
import statistics
import subprocess
import sys

sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "data"))
USA_LABORATORIO = False

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PCAP = os.path.join(ROOT, "data/lab_v0.pcap")
CAMPOS = ["duracion_s", "bytes", "paquetes", "iat_medio_ms", "syn_rate"]


def _flujos_extraidos(ctx):
    import features
    return features.extraer(PCAP, iat_quant_ms=1.0)


def _flujos_referencia(ctx):
    import reference_tshark
    return reference_tshark.extraer(PCAP)


def run(ctx):
    fuente = ctx.perfil("fuente", "sintetico")
    n_resample = ctx.perfil("n_resample", 10000)
    ext = _flujos_extraidos(ctx)
    ref = _flujos_referencia(ctx)
    # alineación por clave de flujo (5-tupla): solo campos comunes a ambos extractores
    idx_ext = {(f["src_ip"], f["dst_ip"], f["proto"], f["sport"], f["dport"]): f for f in ext}
    pares = []
    for f in ref:
        k = (f["src_ip"], f["dst_ip"], f["proto"], f["sport"], f["dport"])
        if k in idx_ext:
            pares.append((idx_ext[k], f))
    if len(pares) < 100:
        raise RuntimeError(f"alineación insuficiente: {len(pares)} flujos comunes")
    ctx.metrica("n_flujos", len(pares), "conteo", condicion="alineacion")

    for campo in ctx.condiciones(CAMPOS):
        ctx.condicion_actual = campo
        ctx.medir()
        vals_ext = [float(a[campo]) for a, _ in pares]
        vals_ref = [float(b[campo]) for _, b in pares]
        for k in range(1, 11):
            import random
            rng = random.Random(20261120 * 10 + k)
            sub_e = [rng.choice(vals_ext) for _ in range(n_resample)]
            sub_r = [rng.choice(vals_ref) for _ in range(n_resample)]
            d, p = _ks(sub_e, sub_r)
            ctx.metrica("D_ks", round(d, 6), "adimensional", notas=f"remuestreo={k}")
            ctx.metrica("p_ks", round(p, 6), "adimensional", notas=f"remuestreo={k}")
            ctx.raw("ks", [{"campo": campo, "remuestreo": k, "D": d}])


def _ks(a, b):
    """Estadístico K-S bilateral con manejo correcto de empates."""
    xs = sorted(a)
    ys = sorted(b)
    na, nb = len(xs), len(ys)
    i = j = 0
    d = 0.0
    while i < na or j < nb:
        if i < na and (j >= nb or xs[i] <= ys[j]):
            v = xs[i]
        else:
            v = ys[j]
        while i < na and xs[i] <= v:
            i += 1
        while j < nb and ys[j] <= v:
            j += 1
        d = max(d, abs(i / na - j / nb))
    n_eff = na * nb / (na + nb)
    lam = (n_eff ** 0.5 + 0.12 + 0.11 / n_eff ** 0.5) * d
    p = max(0.0, min(1.0, 2.0 * sum(
        ((-1) ** (k - 1)) * pow(2.718281828459045, -2 * k * k * lam * lam)
        for k in range(1, 101))))
    return d, p


def evaluar(ctx):
    v = {}
    for campo in CAMPOS:
        vals = [r["valor"] for r in ctx.rows if r["metrica"] == "D_ks"
                and r["condicion"] == campo and r["estado"] == "ok"]
        if vals:
            import statistics
            med = statistics.median(vals)
            v[f"D_ks mediana < 0,1 en {campo}"] = True if med < 0.1 else f"mediana={med:.4f}"
    return v
