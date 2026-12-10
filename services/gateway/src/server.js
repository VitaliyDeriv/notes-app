'use strict';

const { createApp } = require('./app');

const port = Number(process.env.PORT || 3000);
const app = createApp({
  apiUrl: process.env.NOTES_API_URL || 'http://localhost:8000',
  config: {
    version: process.env.APP_VERSION,
    env: process.env.APP_ENV,
    greeting: process.env.GREETING,
  },
});

const server = app.listen(port, () => {
  console.log(`gateway listening on :${port}`);
});

// Коректне завершення під час rolling update у Kubernetes
for (const signal of ['SIGTERM', 'SIGINT']) {
  process.on(signal, () => {
    console.log(`${signal} received, shutting down`);
    server.close(() => process.exit(0));
  });
}
