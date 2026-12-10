'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const request = require('supertest');
const { createApp } = require('../src/app');

/** Фейковий fetch, що записує виклики і повертає заданий відповідь. */
function fakeFetch(status = 200, body = '[]') {
  const calls = [];
  const fn = async (url, init = {}) => {
    calls.push({ url, init });
    return { ok: status < 400, status, text: async () => body };
  };
  fn.calls = calls;
  return fn;
}

const failingFetch = async () => {
  throw new Error('ECONNREFUSED');
};

test('GET /health -> ok', async () => {
  const app = createApp({ apiUrl: 'http://api', fetchImpl: fakeFetch() });
  const res = await request(app).get('/health');
  assert.equal(res.status, 200);
  assert.deepEqual(res.body, { status: 'ok' });
});

test('GET /ready -> 503 коли notes-api недоступний', async () => {
  const app = createApp({ apiUrl: 'http://api', fetchImpl: failingFetch });
  const res = await request(app).get('/ready');
  assert.equal(res.status, 503);
});

test('GET /info показує конфігурацію', async () => {
  const app = createApp({
    apiUrl: 'http://api',
    fetchImpl: fakeFetch(),
    config: { version: '1.1.0', env: 'prod', greeting: 'Привіт' },
  });
  const res = await request(app).get('/info');
  assert.equal(res.body.version, '1.1.0');
  assert.equal(res.body.greeting, 'Привіт');
  assert.ok(res.body.hostname);
});

test('GET /api/notes проксіює запит', async () => {
  const f = fakeFetch(200, '[{"id":1}]');
  const app = createApp({ apiUrl: 'http://api:8000', fetchImpl: f });
  const res = await request(app).get('/api/notes');
  assert.equal(res.status, 200);
  assert.deepEqual(res.body, [{ id: 1 }]);
  assert.equal(f.calls[0].url, 'http://api:8000/notes');
});

test('POST /api/notes передає тіло', async () => {
  const f = fakeFetch(201, '{"id":2,"title":"x"}');
  const app = createApp({ apiUrl: 'http://api', fetchImpl: f });
  const res = await request(app).post('/api/notes').send({ title: 'x' });
  assert.equal(res.status, 201);
  assert.equal(f.calls[0].init.method, 'POST');
  assert.deepEqual(JSON.parse(f.calls[0].init.body), { title: 'x' });
});

test('DELETE /api/notes/:id без тіла, 204 без контенту', async () => {
  const f = fakeFetch(204, '');
  const app = createApp({ apiUrl: 'http://api', fetchImpl: f });
  const res = await request(app).delete('/api/notes/5');
  assert.equal(res.status, 204);
  assert.equal(f.calls[0].url, 'http://api/notes/5');
  assert.equal(f.calls[0].init.body, undefined);
});

test('невідомий шлях не проксіюється', async () => {
  const f = fakeFetch();
  const app = createApp({ apiUrl: 'http://api', fetchImpl: f });
  const res = await request(app).get('/api/admin');
  assert.equal(res.status, 404);
  assert.equal(f.calls.length, 0);
});

test('502 коли notes-api недоступний', async () => {
  const app = createApp({ apiUrl: 'http://api', fetchImpl: failingFetch });
  const res = await request(app).get('/api/notes');
  assert.equal(res.status, 502);
});
