const express = require('express');

const TEMATICAS = new Set(['salud', 'educacion']);
const DEFAULT_LIMIT = 20;
const MAX_LIMIT = 100;
const DEFAULT_TIMEOUT_MS = 110_000;

class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

function validarAuditoria(body) {
  if (body === null || typeof body !== 'object' || Array.isArray(body)) {
    throw new HttpError(400, 'Envíe un objeto JSON con url y tematica');
  }

  const url = typeof body.url === 'string' ? body.url.trim() : '';
  if (!url || url.length > 2048) {
    throw new HttpError(400, 'url debe ser una URL HTTP o HTTPS válida');
  }
  try {
    const parsed = new URL(url);
    if (!['http:', 'https:'].includes(parsed.protocol) || !parsed.hostname ||
        parsed.username || parsed.password) {
      throw new Error('URL no permitida');
    }
  } catch {
    throw new HttpError(400, 'url debe ser una URL HTTP o HTTPS válida');
  }

  const tematica = typeof body.tematica === 'string' ? body.tematica.trim() : '';
  if (!TEMATICAS.has(tematica)) {
    throw new HttpError(400, 'tematica debe ser salud o educacion');
  }

  return { url, tematica };
}

function validarLimit(value) {
  if (value === undefined) return DEFAULT_LIMIT;
  if (typeof value !== 'string' || !/^[1-9]\d*$/.test(value)) {
    throw new HttpError(400, `limit debe ser un entero entre 1 y ${MAX_LIMIT}`);
  }
  const limit = Number(value);
  if (!Number.isSafeInteger(limit) || limit > MAX_LIMIT) {
    throw new HttpError(400, `limit debe ser un entero entre 1 y ${MAX_LIMIT}`);
  }
  return limit;
}

function createApp({
  agentesUrl = process.env.AGENTES_URL || 'http://agentes:8000',
  timeoutMs = DEFAULT_TIMEOUT_MS,
  fetchImpl = fetch
} = {}) {
  const baseUrl = new URL(agentesUrl);
  if (!['http:', 'https:'].includes(baseUrl.protocol)) {
    throw new Error('AGENTES_URL debe comenzar con http:// o https://');
  }

  async function solicitar(path, options = {}) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      const response = await fetchImpl(new URL(path, baseUrl), {
        method: options.method || 'GET',
        headers: {
          Accept: 'application/json',
          ...(options.body === undefined ? {} : { 'Content-Type': 'application/json' })
        },
        body: options.body === undefined ? undefined : JSON.stringify(options.body),
        signal: controller.signal
      });

      let payload;
      try {
        payload = await response.json();
      } catch {
        throw new HttpError(502, 'El servicio de agentes devolvió una respuesta inválida');
      }
      if (payload === null || typeof payload !== 'object' || Array.isArray(payload)) {
        throw new HttpError(502, 'El servicio de agentes devolvió una respuesta inválida');
      }

      if (!response.ok && !options.health) {
        const message = typeof payload.error === 'string' && payload.error.trim()
          ? payload.error
          : 'El servicio de agentes no pudo completar la solicitud';
        throw new HttpError(response.status, message);
      }
      return { status: response.status, payload };
    } catch (error) {
      if (error instanceof HttpError) throw error;
      if (controller.signal.aborted) {
        throw new HttpError(504, 'Tiempo de espera agotado al consultar los agentes');
      }
      throw new HttpError(502, 'No se pudo conectar con el servicio de agentes');
    } finally {
      clearTimeout(timer);
    }
  }

  const app = express();
  app.disable('x-powered-by');
  app.use(express.json({ limit: '16kb' }));

  app.post('/api/auditar', async (req, res) => {
    const body = validarAuditoria(req.body);
    const result = await solicitar('/auditar', { method: 'POST', body });
    res.status(result.status).json(result.payload);
  });

  app.get('/api/auditorias', async (req, res) => {
    const limit = validarLimit(req.query.limit);
    const result = await solicitar(`/auditorias?limit=${limit}`);
    res.status(result.status).json(result.payload);
  });

  app.get('/api/auditorias/:id', async (req, res) => {
    const id = req.params.id;
    if (typeof id !== 'string' || !id.trim() || id.length > 128) {
      throw new HttpError(400, 'id de auditoría inválido');
    }
    const result = await solicitar(`/auditorias/${encodeURIComponent(id)}`);
    res.status(result.status).json(result.payload);
  });

  app.get('/api/salud', async (req, res) => {
    const result = await solicitar('/salud', { health: true });
    res.status(result.status).json(result.payload);
  });

  app.use((req, res) => {
    res.status(404).json({ error: 'Ruta no encontrada' });
  });

  app.use((error, req, res, next) => {
    if (error instanceof HttpError) {
      return res.status(error.status).json({ error: error.message });
    }
    if (error instanceof SyntaxError && error.status === 400 && 'body' in error) {
      return res.status(400).json({ error: 'JSON inválido' });
    }
    if (error.status === 413) {
      return res.status(413).json({ error: 'El cuerpo de la solicitud es demasiado grande' });
    }
    console.error('Error inesperado en la API:', error);
    return res.status(500).json({ error: 'Error interno de la API' });
  });

  return app;
}

module.exports = { createApp };
