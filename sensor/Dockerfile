# Imagen de Suricata v0: Debian estable + paquete suricata (fallback si la
# imagen de terceros no está disponible). Config y reglas se montan por volumen.
FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends suricata jq \
    && rm -rf /var/lib/apt/lists/*
CMD ["suricata"]
