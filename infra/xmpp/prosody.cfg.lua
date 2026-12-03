-- Red interna del taller. STARTTLS con certificado local.
daemonize = false
pidfile = "/var/run/prosody/prosody.pid"
data_path = "/var/lib/prosody"
interfaces = { "0.0.0.0" }
c2s_ports = { 5222 }
s2s_ports = { }
c2s_require_encryption = true
c2s_stanza_size_limit = 8 * 1024 * 1024
authentication = "internal_hashed"
allow_registration = false
modules_enabled = { "roster"; "saslauth"; "tls"; "disco"; "ping"; }
ssl = {
    key = "/var/lib/prosody/certs/localhost.key";
    certificate = "/var/lib/prosody/certs/localhost.crt";
}
log = { info = "*console"; error = "*console"; }
VirtualHost "localhost"
