FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends prosody openssl ca-certificates tini \
    && rm -rf /var/lib/apt/lists/*
COPY prosody.cfg.lua /etc/prosody/prosody.cfg.lua
COPY entrada.sh /entrada.sh
RUN chmod +x /entrada.sh
EXPOSE 5222
ENTRYPOINT ["/usr/bin/tini", "--", "/entrada.sh"]
