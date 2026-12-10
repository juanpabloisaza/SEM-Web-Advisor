const assert = require('node:assert/strict');
const http = require('node:http');
const { test } = require('node:test');
const { createApp } = require('../src/app');

async function listen(server) {
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  return `http://127.0.0.1:${server.address().port}`;
}

async function close(server) {
  server.closeAllConnections();
  await new Promise((resolve) => server.close(resolve));
}

async function setup(t, handler, options = {}) {
  const requests = [];
  const upstream = http.createServer(async (req, res) => {
    const chunks = [];
    for await (const chunk of req) chunks.push(chunk);
    const body = Buffer.concat(chunks).toString();
    requests.push({ method: req.method, path: req.url, body });
    await handler(req, res, body);
  });
  const agentesUrl = await listen(upstream);
  const gateway = http.createServer(createApp({ agentesUrl, ...options }));
  const gatewayUrl = await listen(gateway);
  t.after(async () => {
    await close(gateway);
    await close(upstream);
  });
  return { requests, gatewayUrl };
}

function json(res, status, body) {
  res.writeHead(status, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify(body));
}

test('POST /api/auditar valida y reenvía al agente; conserva HTTP 201', async (t) => {
  const { requests, gatewayUrl } = await setup(t, (req, res, body) => {
    assert.equal(req.method, 'POST');
    assert.equal(req.url, '/auditar');
    assert.deepEqual(JSON.parse(body), {
      url: 'https://example.org/salud', tematica: 'salud'
    });
    json(res, 201, { id: 'aud-1', tematica: 'salud' });
  });

  const response = await fetch(`${gatewayUrl}/api/auditar`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: ' https://example.org/salud ', tematica: ' salud ' })
  });
  assert.equal(response.status, 201);
  assert.deepEqual(await response.json(), { id: 'aud-1', tematica: 'salud' });
  assert.equal(requests.length, 1);
});

test('rechaza URL, temática y JSON inválidos sin llamar al agente', async (t) => {
  const { requests, gatewayUrl } = await setup(t, () => {
    throw new Error('No debe llamarse al servicio de agentes');
  });
  for (const body of [
    { url: 'ftp://example.org', tematica: 'salud' },
    { url: 'https://example.org', tematica: 'desconocida' },
    { url: 'https://user:secret@example.org', tematica: 'salud' },
    { url: 'https://example.org' }
  ]) {
    const response = await fetch(`${gatewayUrl}/api/auditar`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    });
    assert.equal(response.status, 400);
    assert.ok((await response.json()).error);
  }

  const malformed = await fetch(`${gatewayUrl}/api/auditar`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: '{'
  });
  assert.equal(malformed.status, 400);
  assert.deepEqual(await malformed.json(), { error: 'JSON inválido' });
  assert.equal(requests.length, 0);
});

test('GET /api/auditorias reenvía limit y conserva el contrato de lista', async (t) => {
  const { requests, gatewayUrl } = await setup(t, (req, res) => {
    const limit = Number(new URL(req.url, 'http://agentes').searchParams.get('limit'));
    json(res, 200, { auditorias: [{ id: 'aud-1' }], total: 1, limit });
  });

  for (const [query, expected] of [['', 20], ['?limit=7', 7]]) {
    const response = await fetch(`${gatewayUrl}/api/auditorias${query}`);
    assert.equal(response.status, 200);
    assert.deepEqual(await response.json(), {
      auditorias: [{ id: 'aud-1' }], total: 1, limit: expected
    });
  }
  assert.deepEqual(requests.map((request) => request.path), [
    '/auditorias?limit=20', '/auditorias?limit=7'
  ]);

  const invalid = await fetch(`${gatewayUrl}/api/auditorias?limit=101`);
  assert.equal(invalid.status, 400);
  assert.equal(requests.length, 2);
});

test('detalle, 404 del agente y salud se reflejan con estados correctos', async (t) => {
  const { gatewayUrl } = await setup(t, (req, res) => {
    if (req.url === '/auditorias/aud-1') {
      return json(res, 200, { id: 'aud-1', url: 'https://example.org' });
    }
    if (req.url === '/salud') {
      return json(res, 503, { listo: false, mongodb: false });
    }
    return json(res, 404, { error: 'Auditoría no encontrada' });
  });

  const found = await fetch(`${gatewayUrl}/api/auditorias/aud-1`);
  assert.equal(found.status, 200);
  assert.deepEqual(await found.json(), { id: 'aud-1', url: 'https://example.org' });

  const missing = await fetch(`${gatewayUrl}/api/auditorias/no-existe`);
  assert.equal(missing.status, 404);
  assert.deepEqual(await missing.json(), { error: 'Auditoría no encontrada' });

  const health = await fetch(`${gatewayUrl}/api/salud`);
  assert.equal(health.status, 503);
  assert.deepEqual(await health.json(), { listo: false, mongodb: false });
});

test('los fallos del agente son JSON limpio y un timeout produce HTTP 504', async (t) => {
  const { gatewayUrl } = await setup(t, (req, res) => {
    if (req.url === '/auditorias?limit=20') {
      return json(res, 503, { error: 'MongoDB no está disponible' });
    }
    // La petición queda pendiente hasta que el gateway agota su plazo.
  }, { timeoutMs: 40 });

  const unavailable = await fetch(`${gatewayUrl}/api/auditorias`);
  assert.equal(unavailable.status, 503);
  assert.deepEqual(await unavailable.json(), { error: 'MongoDB no está disponible' });

  const timedOut = await fetch(`${gatewayUrl}/api/auditar`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: 'https://example.org', tematica: 'educacion' })
  });
  assert.equal(timedOut.status, 504);
  assert.deepEqual(await timedOut.json(), {
    error: 'Tiempo de espera agotado al consultar los agentes'
  });
});
