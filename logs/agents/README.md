# Registros de agentes (`logs/agents/`)

El plan exige que cada agente deje `logs/agents/<agente>.log` con los comandos que ejecuta y que REV-SEG los revise. Los archivos `.log` de este repositorio se crean vacíos de actividad real: la sesión actual solo produjo trabajo de fuente/configuración en el entorno de desarrollo. Las órdenes de laboratorio (sudo, OVS, netns, benchmarks) **no se ejecutaron aquí** y están listadas en `reports/pending-external-machine.md`.

Cada agente debe anexar a su archivo, en el host dedicado: fecha UTC, comando exacto, código de salida y salida relevante. No borrar entradas: REV-SEG las audita en V2.
