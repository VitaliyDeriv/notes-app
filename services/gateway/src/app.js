'use strict';

const express = require('express');
const os = require('node:os');
const path = require('node:path');

/**
 * Створює Express-застосунок gateway.
 * @param {object} opts
 * @param {string} opts.apiUrl   базова адреса notes-api
 * @param {Function} [opts.fetchImpl] реалізація fetch (підміняється у тестах)
 * @param {object} [opts.config] значення, що показуються на /info
 */
function createApp({ apiUrl, fetchImpl = globalThis.fetch, config = {} }) {
  const app = express();
  app.use(express.json({ limit: '100kb' }));
  app.use(express.static(path.join(__dirname, '..', 'public')));

  app.get('/health', (_req, res) => res.json({ status: 'ok' }));

  app.get('/ready', async (_req, res) => {
    try {
      const r = await fetchImpl(`${apiUrl}/health`);
      if (!r.ok) throw new Error(`upstream ${r.status}`);
      res.json({ status: 'ready' });
    } catch (err) {
      res.status(503).json({ status: 'upstream unavailable', error: err.message });
    }
  });

  app.get('/info', (_req, res) => {
    res.json({
      service: 'gateway',
      version: config.version || 'dev',
      env: config.env || 'dev',
      greeting: config.greeting || '',
      hostname: os.hostname(),
      apiUrl,
    });
  });

  // Проксі до notes-api: /api/<шлях> -> <apiUrl>/<шлях>
  app.all(/^\/api\/(notes(?:\/\d+)?|info)$/, async (req, res) => {
    const target = `${apiUrl}/${req.params[0]}`;
    try {
      const init = { method: req.method, headers: { 'content-type': 'application/json' } };
      if (!['GET', 'HEAD', 'DELETE'].includes(req.method)) {
        init.body = JSON.stringify(req.body ?? {});
      }
      const upstream = await fetchImpl(target, init);
      const text = await upstream.text();
      res.status(upstream.status);
      if (text) res.type('application/json').send(text);
      else res.end();
    } catch (err) {
      res.status(502).json({ error: 'notes-api unavailable', detail: err.message });
    }
  });

  return app;
}

module.exports = { createApp };
