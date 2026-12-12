# AGENTS.md

## What this repo is

- SDN/IoT security lab, **v0 demo implementation**: Open vSwitch on the host + Linux network namespaces + Docker services. Docs, comments and identifiers are mostly Spanish.
- `plan.md` describes the *aspirational* 7-wave/15-agent build, not the current tree. Trust the Makefile and scripts over the plan.
- **State 2026-12-12**: source-complete for everything that does not need a privileged host. All host-only verification is recorded in `reports/pending-external-machine.md` — nothing there has been executed in the dev container (no OVS/NET_ADMIN). Human gates G0–G5 are **assumed approved, not executed**; never claim otherwise. Malware stays OFF (`approvals/malware.yml`: `enabled: false`).
- `evidence-demo/` is demo evidence (`--demo`, rescaled windows) and is explicitly **not publishable**; publishable runs go to `evidence/` without `--demo`.

## Paths are repo-relative

- Scripts and tests derive the project root from their own file location (`ROOT = ...`), so the checkout can live anywhere. Run commands from the repo root and keep that pattern when adding new paths; avoid absolute paths to a developer's home.
- `docs/runbook*.md` use `$REPO` for the clone path. `bench/tests/sendtools.py` adds every `.venv/lib/python*/site-packages` directory (glob covers 3.12+) so the system `python3` inside namespaces can import the venv deps regardless of the Python version. The `verify/*.sh` gates likewise prefer `.venv/bin/python` when present.

## Setup and lab commands

- No `requirements.txt`, `pyproject.toml`, lockfile or CI-installed deps. `make ml-env` creates `.venv` + installs `scapy paho-mqtt numpy pyyaml pandas jsonschema pytest` (Debian/Ubuntu may need `apt install python3.12-venv` first). Works on Python 3.12; some code assumes 3.14 site-packages via the sendtools glob.
- `make host-check` requires a running Docker daemon, OVS, `iperf3`, `tcpreplay`, `nmap`, `tshark`, `flock` and the venv.
- Build the controller before starting the lab: `docker compose -f infra/docker-compose.yml build controller`.
- Lab lifecycle needs root: `sudo infra/lab.sh reset` (down + wipe `runs/lab` + up + mirror-on), then `sudo infra/lab.sh mirror-on`, `sudo -E infra/lab.sh egress-check`. Also `status|mirror-off|down|panic`. Use `sudo -E` to preserve env (`LAB_DEVICES=N`, default 20) and `make status` / `make panic` for shortcuts.
- `bash tools/smoke_lab.sh` must print `smoke-lab OK`: device→broker works, device→device is blocked, and a catalog scan produces an alert in `runs/lab/suricata/eve.json`.
- `make clock` checks time sync (measurements assume a synced host).
- Dev-only mini-lab (no OVS): `make dev-up` (docker-compose.dev.yml) + `bash dev/smoke.sh` ([HOST-ONLY]).

## Verification / tests

- Offline (no lab) — these are the dev-container gates:
  - `make test` → pytest `tests/contracts` + `tests/fakes` + `tests/controlplane` + compileall.
  - `make test-contracts` → devices contract + the 5 JSON-schema examples vs `contracts/*.schema.json`.
  - `make verify WP=<id>` → `verify/<id>.sh` source gates, one per plan task (48 total; source-only, end with `[HOST-ONLY]` command lists).
  - `make check-all` = test + test-contracts + verify X1/X2 + check-prereg + check-evidence.
- `make check-prereg` prints ~30 documented AVISOS by design: the 2026-12-12 re-freeze of `bench/plans/T*.yml` (estado `congelado`, `script_hash` = first 16 hex of sha256 of `bench/tests/Tnn.py`) postdates `evidence-demo/` CSVs; all drift is excused via `bench/plans/CHANGES/01.md`. Editing a test or plan without a CHANGES record still fails.
- `make check-evidence` enforces the 9-file schema + non-empty `raw/` for `evidence/`; `evidence-demo/` keeps its own schema. It skips when `evidence/` is absent (expected in dev).
- One benchmark: `.venv/bin/python -m bench.lib.harness T02` (full profile) or add `--demo`. Makefile shortcuts: `make bench T=T02`, `make demo T=T02`. Fast smoke: `BENCH_REPS=1`.
- Publishing guard: a test module declaring `MOCKS = [...]` is refused under `PUBLISH=1` (exit 1); `Ctx.metrica` marks `real=false` when mocks were used.
- Whole demo suite: `bash bench/run_all_demo.sh` (T00–T15 sequentially; long-running; logs in `runs/logs/`).
- After any run: `make check-prereg` and `make check-evidence`.
- `plan.md` mentions `make lease`, `make services-check`, `make smoke-response` — these now exist (`lease` = flock wrapper on `runs/lab/lease.lock`; `services-check`/`smoke-response` are [HOST-ONLY] scripts). `make test`/`ml-env`/`dev-up` exist too. The harness implements its own lease via `flock`; never run two suites concurrently.

## Architecture / entrypoints

- `infra/lab.sh` builds `br0` (OpenFlow13) with `fail_mode=secure` **intentionally** so installed flows survive controller failure (needed by T14); mirror port `mirhost` feeds Suricata (Docker `ids` profile); ufw rule `sdn-lab-v0` opens `10.20.0.0/24`. Namespaces have no default route by design (egress isolation). OVS is a host service, not a container. `infra/topology.yml` documents this; `infra/README-host.md` is the host setup guide.
- `controller/run.py` → os-ken 5.0 `AppManager.run_apps(["controller"])`; controller on `127.0.0.1:6653`, with REST mitigation API (`/mitigar`, `/stats/ports`, `/stats/flows` — see `contracts/openapi-controller.yaml`) and PortStats (OpenFlow multipart) counters. `contracts/devices.yml` is the source of truth for microsegmentation and spoofed-ARP rejection.
- `sensor/sensor.py --modo M0..M3 --duracion N [--ofstats|--solo-ofstats]`: reads `runs/lab/suricata/eve.json`, writes `runs/lab/decisions.jsonl`, serves metrics at `127.0.0.1:9100/metrics` (names: `alertas/eventos/decisiones/errores/fp`; `infra/observability/dashboard.json` + `fake_exporter.py` mirror them). `sensor/src/` holds shims mapping planned paths to these real modules.
- `attacks/attacks.py` with guard in `attacks/run.py`: targets must stay in `10.20.0.0/24`, rate capped at 5000 pps, each execution appends to `runs/lab/ground_truth.jsonl`. Variants in `attacks/variants/` (`reducida`/`lenta` factors); catalog in `attacks/catalog.md`. `attacks/malware/replay.py` replays a frozen PCAP **only** with `approvals/malware.yml` `enabled: true` + `signed_by` (default OFF, G2).
- `data/lab_v0.pcap` and `data/lab_v0/*.csv` are frozen synthetic v0 fixtures for `ml/train.py` / `ml/inference.py`. IoT-23 (CC BY 4.0) small tarball downloaded 2026-12-12 into `data/iot23/` (tarball gitignored; SHA-256 `44ee6b64…3e0` committed) — not yet extracted/used; CICIoT2023 NOT downloaded (requires personal registration; stopped per user instruction). See `data/README.md` + `DATASHEET.md`.
- `tests/fakes/fake_controller.py` is the in-process FakeController + deterministic EVE/flow/ofstats fixtures (seed 20261120) used by contract tests; it mirrors `controller/controller.py` semantics, not a network substitute.
- `evidence-demo/T*/` and `runs/` are generated artifacts, not hand-edited sources (`runs/` is gitignored for new files; historical tracked files remain). `summary.csv` is written only by the harness.

## Harness rules to preserve

- 10 reps per condition; `reset-lab` before each rep when a test sets `USA_LABORATORIO`; conditions shuffled from master seed `20261120`; warmup rows kept (`warmup=1`); failures kept as `estado=fallo` and retried separately.
- `Ctx.sh()` starts subprocesses in their own process group and kills the group on timeout — orphaned `nmap`/`iperf3` processes previously exhausted the host. Use it for new subprocess calls.
- Known issue: T02 warmup flows can consume the measurement window; `del-flows cookie=0x100` between phases is the fix. More symptom/remedy pairs are in `docs/runbook.md`.
- Clean-clone reproduction steps: `docs/runbook-demo.md` (also the T15 "agent with no context" runbook target). Evidence schema: `evidence-demo/README.md`.

## Where things are recorded

- Host-only work checklist: `reports/pending-external-machine.md` (master list; everything there is PENDIENTE).
- Per-task delivery reports: `reports/<id>.md` (source-delivery records, NOT verified-task claims); named reports `security-review.md`, `audit.md`, `controlplane.md`, `escala.md`, `feature_validation.md`, `latency.md`, `comparacion.md` cite demo CSVs and are headed `Estado: demo, no publicable`.
- Task cards: `wp/<id>.yml`; shared state: `PLAN.yml`; ownership: `CODEOWNERS`.
- Agent activity logs: `logs/agents/*.log` (stubs; real entries must be appended on the host and audited by REV-SEG in V2).
- Known repo hygiene note: `services/certs/server.key` is a disposable lab cert tracked since the initial commit — regenerate with `services/gen_certs.sh` on any public clone; never reuse in real deployments (see `reports/security-review.md` Hallazgo).
