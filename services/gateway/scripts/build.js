'use strict';

// "Збірка" для Node-сервісу без транспіляції: синтаксична перевірка всіх
// модулів і складання артефакту dist/ (код + статика + package.json).
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');

const root = path.join(__dirname, '..');
const dist = path.join(root, 'dist');

for (const file of fs.readdirSync(path.join(root, 'src'))) {
  if (file.endsWith('.js')) {
    execFileSync(process.execPath, ['--check', path.join(root, 'src', file)], { stdio: 'inherit' });
  }
}

fs.rmSync(dist, { recursive: true, force: true });
fs.mkdirSync(dist);
for (const item of ['src', 'public', 'package.json', 'package-lock.json']) {
  fs.cpSync(path.join(root, item), path.join(dist, item), { recursive: true });
}
console.log('build ok -> dist/');
