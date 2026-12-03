#!/bin/sh
set -eu
: "${XMPP_PASSWORD:=sem-web-pruebas}"
mkdir -p /var/lib/prosody/certs /var/run/prosody
if [ ! -f /var/lib/prosody/certs/localhost.key ]; then
    openssl req -new -x509 -nodes -newkey rsa:2048 -days 3650 \
        -subj /CN=localhost -addext subjectAltName=DNS:localhost \
        -keyout /var/lib/prosody/certs/localhost.key \
        -out /var/lib/prosody/certs/localhost.crt
fi
chown -R prosody:prosody /var/lib/prosody /var/run/prosody
for usuario in coordinador semantico diseno; do
    if [ ! -f "/var/lib/prosody/localhost/accounts/$usuario.dat" ]; then
        prosodyctl --config /etc/prosody/prosody.cfg.lua register "$usuario" localhost "$XMPP_PASSWORD"
    fi
done
exec runuser -u prosody -- prosody -F --config /etc/prosody/prosody.cfg.lua
