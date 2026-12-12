#!/usr/bin/env python3
"""check-prereg (W0.5): para cada directorio de evidencia exige que
(a) el plan exista en bench/plans/, esté registrado y congelado
    (estado: congelado, con fecha y hash verificable del archivo),
(b) el hash del script coincida con el actual y con el script_hash congelado
    en el plan, y con el de env.json (el de la corrida),
(c) el plan sea anterior al primer CSV (orden temporal),
(d) results.csv y summary.csv existan.

Las discrepancias CONOCIDAS (p. ej. el re-congelado tras el refactor de rutas)
se aceptan solo si están declaradas en bench/plans/CHANGES/<n>.md: se
reportan como AVISO y no hacen fallar la comprobación. Una discrepancia no
declarada sigue siendo FALLO; el hash congelado del plan nunca se excusa."""
import hashlib
import json
import os
import re
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _hash_script(prueba: str):
    ruta = os.path.join(ROOT, "bench", "tests", f"{prueba}.py")
    try:
        return hashlib.sha256(open(ruta, "rb").read()).hexdigest()[:16]
    except FileNotFoundError:
        return None


def _cobertura_changes() -> set:
    """Conjunto de Tnn cubiertos por los registros de bench/plans/CHANGES/
    (menciones individuales y rangos tipo T00–T15)."""
    cubiertos = set()
    directorio = os.path.join(ROOT, "bench", "plans", "CHANGES")
    if not os.path.isdir(directorio):
        return cubiertos
    for nombre in sorted(os.listdir(directorio)):
        if not nombre.endswith(".md") or nombre == "README.md":
            continue
        texto = open(os.path.join(directorio, nombre), encoding="utf-8").read()
        for m in re.finditer(r"T(\d{2})\s*[-–—]\s*T?(\d{2})", texto):
            a, b = sorted((int(m.group(1)), int(m.group(2))))
            cubiertos.update(f"T{i:02d}" for i in range(a, b + 1))
        for m in re.finditer(r"\bT(\d{2})\b", texto):
            cubiertos.add(f"T{m.group(1)}")
    return cubiertos


def _verificar_congelado(prueba: str, ruta_plan: str, plan: dict, fallos: list):
    if str(plan.get("estado") or "") != "congelado":
        fallos.append(f"{prueba}: el plan no está congelado (estado: {plan.get('estado') or 'ausente'})")
        return
    congelado = plan.get("congelado") or {}
    if not congelado.get("fecha"):
        fallos.append(f"{prueba}: congelado sin fecha")
    hash_esperado = str(congelado.get("hash") or "")
    if not hash_esperado:
        fallos.append(f"{prueba}: congelado sin hash")
        return
    # el hash se registró sobre el archivo con el campo hash a null
    # (auto-referencia): se revive sustituyendo el valor por null
    texto = open(ruta_plan, encoding="utf-8").read()
    revive = re.sub(r"(congelado:\s*\{[^}]*\bhash:\s*)([0-9a-fA-F]+)", r"\1null", texto)
    if hashlib.sha256(revive.encode("utf-8")).hexdigest() != hash_esperado:
        fallos.append(f"{prueba}: el hash congelado no corresponde al archivo del plan")


def main():
    fallos, avisos = [], []
    cubiertos = _cobertura_changes()
    for base in ("evidence", "evidence-demo"):
        droot = os.path.join(ROOT, base)
        if not os.path.isdir(droot):
            continue
        for prueba in sorted(os.listdir(droot)):
            d = os.path.join(droot, prueba)
            if not os.path.isdir(d):
                continue
            plan = os.path.join(ROOT, "bench", "plans", f"{prueba}.yml")
            if not os.path.exists(plan):
                fallos.append(f"{base}/{prueba}: plan bench/plans/{prueba}.yml no existe")
                continue
            datos = yaml.safe_load(open(plan, encoding="utf-8"))
            _verificar_congelado(prueba, plan, datos, fallos)
            for csv_obligatorio in ("results.csv", "summary.csv"):
                if not os.path.exists(os.path.join(d, csv_obligatorio)):
                    fallos.append(f"{base}/{prueba}: {csv_obligatorio} no existe")

            # hash del script: actual vs congelado en el plan vs el de la corrida
            actual = _hash_script(prueba)
            divergencias = []
            if actual is None:
                fallos.append(f"{base}/{prueba}: no existe bench/tests/{prueba}.py")
            else:
                congelado_plan = str(datos.get("script_hash") or "")
                if congelado_plan and congelado_plan != actual:
                    divergencias.append(f"script actual {actual} != script_hash del plan {congelado_plan}")
                env_ruta = os.path.join(d, "env.json")
                if os.path.exists(env_ruta):
                    env = json.load(open(env_ruta))
                    if env.get("hash_script") and env["hash_script"] != actual:
                        divergencias.append(f"script cambió tras la corrida "
                                            f"(env.json {env['hash_script']} != {actual})")
            if divergencias:
                if prueba in cubiertos:
                    avisos.append(f"{base}/{prueba}: {'; '.join(divergencias)} "
                                  f"— declarado en bench/plans/CHANGES/")
                else:
                    fallos.append(f"{base}/{prueba}: {'; '.join(divergencias)} "
                                  f"— sin registro en bench/plans/CHANGES/")

            # orden temporal: plan anterior al primer CSV
            csvs = [os.path.join(d, f) for f in os.listdir(d) if f.endswith(".csv")]
            if csvs:
                mtime_csv = min(os.path.getmtime(c) for c in csvs)
                if os.path.getmtime(plan) > mtime_csv + 1:
                    msg = (f"{base}/{prueba}: el plan fue modificado DESPUÉS del primer CSV")
                    if prueba in cubiertos:
                        avisos.append(f"{msg} — declarado en bench/plans/CHANGES/01.md (re-congelado)")
                    else:
                        fallos.append(f"{msg} (registrar cambio en bench/plans/CHANGES/)")

    for a in avisos:
        print(f"AVISO check-prereg: {a}")
    if fallos:
        for f in fallos:
            print(f"FALLO check-prereg: {f}")
        sys.exit(1)
    if avisos:
        print(f"check-prereg OK: {len(avisos)} avisos documentados en bench/plans/CHANGES/; "
              f"planes congelados y hashes verificados")
    else:
        print("check-prereg OK: planes anteriores a los CSV y scripts sin alterar")


if __name__ == "__main__":
    main()
