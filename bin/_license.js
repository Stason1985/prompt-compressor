'use strict';
// Лицензия «Промпт-компрессора» на стороне клиента.
// Ключ берётся из переменной окружения SPRU_OPTIMIZER_LICENSE (приоритет),
// иначе — из файла ~/.prompt-compressor/license.json (путь меняется через
// SPRU_OPTIMIZER_LICENSE_FILE). Клиент сам подставляет заголовок
// X-License-Key — вручную передавать ключ не нужно.

const fs = require('fs');
const os = require('os');
const path = require('path');

const LICENSE_ENV = 'SPRU_OPTIMIZER_LICENSE';
const LICENSE_FILE_ENV = 'SPRU_OPTIMIZER_LICENSE_FILE';
const DEFAULT_DIR = path.join(os.homedir(), '.prompt-compressor');
const DEFAULT_FILE = path.join(DEFAULT_DIR, 'license.json');

const PAYMENT_URL = 'https://t.me/szhmi_zadachu_bot';
const BOT_URL = 'https://t.me/szhmi_zadachu_bot';
const BOT_COMMANDS = '/buy — купить пакет, /license — текущий ключ, /start — справка';

// Финальные тарифы: годовых и корпоративных нет.
const PLANS = {
  trial: { title: 'Пробный период', price: 'бесплатно', detail: '3 дня, 20 сжатий в сутки' },
  pack100: { title: 'Пакет 100', price: '100 ₽', detail: '100 сжатий, 7 дней' },
  pack300: { title: 'Пакет 300', price: '300 ₽', detail: '300 сжатий, 30 дней' }
};

function planTitle(plan) {
  if (!plan) return '';
  const key = String(plan).toLowerCase();
  if (PLANS[key]) return PLANS[key].title;
  const aliases = { month: 'pack300', week: 'pack100', pack250: 'pack250', free: 'trial' };
  if (aliases[key] && PLANS[aliases[key]]) return PLANS[aliases[key]].title;
  return String(plan);
}
const API_BASE = (process.env.SPRU_OPTIMIZER_API_URL || 'https://optimizator-api.spru.run').replace(/\/+$/, '');

const KEY_RE = /^PC-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$/;

function licenseFilePath() {
  const custom = (process.env[LICENSE_FILE_ENV] || '').trim();
  return custom ? path.resolve(custom) : DEFAULT_FILE;
}

function readLicenseFile() {
  try {
    const p = licenseFilePath();
    if (!fs.existsSync(p)) return null;
    const data = JSON.parse(fs.readFileSync(p, 'utf8'));
    const key = String(data.license_key || data.license || '').trim();
    if (!key) return null;
    return {
      key: key,
      plan: data.plan || data.plan_title || '',
      savedAt: data.saved_at || data.created_at || '',
      expiresAt: data.expires_at || '',
      source: 'file',
      path: p
    };
  } catch (e) {
    return null;
  }
}

// Приоритет: переменная окружения, потом файл.
function resolveLicense() {
  const env = String(process.env[LICENSE_ENV] || '').trim();
  if (env) return { key: env, plan: '', savedAt: '', expiresAt: '', source: 'env', path: licenseFilePath() };
  const file = readLicenseFile();
  if (file) return file;
  return null;
}

function isValidKeyFormat(key) {
  return KEY_RE.test(String(key || '').trim().toUpperCase());
}

function saveLicense(key, plan) {
  const clean = String(key || '').trim().toUpperCase();
  if (!isValidKeyFormat(clean)) {
    throw new Error('Ключ не похож на лицензию. Ожидается формат PC-XXXX-XXXX-XXXX (12 символов).');
  }
  const p = licenseFilePath();
  fs.mkdirSync(path.dirname(p), { recursive: true });
  const payload = {
    license_key: clean,
    license: clean,            // совместимость с серверным форматом
    plan: plan || '',
    saved_at: new Date().toISOString()
  };
  fs.writeFileSync(p, JSON.stringify(payload, null, 2) + '\n', { encoding: 'utf8', mode: 0o600 });
  fs.chmodSync(p, 0o600);
  return p;
}

function clearLicense() {
  const p = licenseFilePath();
  const existed = fs.existsSync(p);
  if (existed) fs.rmSync(p, { force: true });
  return { path: p, existed };
}

function maskKey(key) {
  const k = String(key || '');
  if (k.length <= 8) return k;
  return k.slice(0, 7) + '…' + k.slice(-4);
}

// Спросить сервер про план, остаток и срок. Любая ошибка — не помеха:
// клиент покажет то, что знает локально.
async function fetchBalance(key) {
  if (!key) return null;
  const tries = [
    { url: API_BASE + '/license/status', headers: { 'X-License-Key': key } },
    { url: API_BASE + '/balance', headers: { 'X-License-Key': key } },
    { url: API_BASE + '/license', headers: { 'X-License-Key': key } }
  ];
  for (const t of tries) {
    try {
      const res = await fetch(t.url, { method: 'GET', headers: t.headers });
      if (res.status !== 200) continue;
      const data = await res.json();
      if (data && (data.ok || data.plan || data.license)) return data;
    } catch (e) { /* следующий вариант */ }
  }
  return null;
}

function fmtDate(ts) {
  if (!ts) return '';
  const d = typeof ts === 'number' ? new Date(ts * 1000) : new Date(ts);
  if (isNaN(d.getTime())) return String(ts);
  return d.toISOString().slice(0, 10);
}

// Понятное человеку сообщение вместо «HTTP 402».
function paymentMessage(payload) {
  const p = payload || {};
  const reason = p.reason || p.error || 'license_required';
  const reasonText = {
    trial_expired: 'Закончился бесплатный пробный период (3 дня, 20 сжатий в сутки).',
    trial_limit_reached: 'Исчерпан дневной лимит пробного периода (20 сжатий в сутки).',
    pack_exhausted: 'Пакет сжатий исчерпан.',
    license_expired: 'Срок действия лицензии истёк.',
    license_revoked: 'Лицензия отозвана.',
    invalid_license: 'Ключ не распознан сервером.',
    license_required: 'Нужна лицензия.'
  }[reason] || ('Доступ закрыт: ' + reason + '.');
  const serverMsg = (p.message || p.detail || '').trim();

  const lines = [];
  lines.push('Промпт-компрессор: доступ закрыт — нужна лицензия.');
  lines.push('');
  lines.push('Что закончилось: ' + reasonText);
  if (serverMsg && serverMsg.indexOf('Промпт-компрессор') !== 0) lines.push('Сервер: ' + serverMsg);
  lines.push('');
  lines.push('Тарифы:');
  lines.push('  • Пробный период — бесплатно, 3 дня, 20 сжатий в сутки.');
  lines.push('  • Пакет 100 — 100 ₽ за 100 сжатий, 7 дней.');
  lines.push('  • Пакет 300 — 300 ₽ за 300 сжатий, 30 дней.');
  lines.push('');
  lines.push('Как купить: Telegram Stars прямо в боте ' + BOT_URL + ' (работает в любой стране).');
  lines.push('Для России — СБП по реквизитам вручную: ' + PAYMENT_URL);
  lines.push('Ключ выдаёт бот ' + BOT_URL + ' (' + BOT_COMMANDS + ').');
  lines.push('Формат ключа: PC-XXXX-XXXX-XXXX.');
  lines.push('');
  lines.push('Как применить ключ:');
  lines.push('  prompt-compressor --license PC-XXXX-XXXX-XXXX');
  lines.push('  или переменная окружения: export SPRU_OPTIMIZER_LICENSE=PC-XXXX-XXXX-XXXX');
  lines.push('  или файл: ' + licenseFilePath());
  return lines.join('\n');
}

module.exports = {
  LICENSE_ENV, LICENSE_FILE_ENV, DEFAULT_DIR, DEFAULT_FILE,
  PAYMENT_URL, BOT_URL, BOT_COMMANDS, API_BASE, PLANS, planTitle,
  licenseFilePath, readLicenseFile, resolveLicense, isValidKeyFormat,
  saveLicense, clearLicense, maskKey, fetchBalance, fmtDate, paymentMessage
};
