#!/usr/bin/env node
'use strict';
// Локальный stdio-MCP-прокси «Промпт-компрессора».
//   npx -y --package prompt-compressor-spru prompt-compressor-spru-mcp
// Работает как обычный MCP-сервер на stdio и проксирует вызовы инструментов
// на публичный MCP-эндпоинт. Лицензионный ключ подставляется автоматически:
// переменная окружения SPRU_OPTIMIZER_LICENSE (приоритет) или файл
// ~/.prompt-compressor/license.json (путь меняется через
// SPRU_OPTIMIZER_LICENSE_FILE). Только стандартная библиотека Node 18+.

const core = require('./_core.js');
const lic = require('./_license.js');

const VERSION = require('../package.json').version;
const PROTOCOL = '2025-06-18';

let buffer = '';
let session = null;
let pending = 0;
let queue = Promise.resolve();

function send(obj) {
  process.stdout.write(JSON.stringify(obj) + '\n');
}

function sendError(id, code, message) {
  send({ jsonrpc: '2.0', id: id === undefined ? null : id, error: { code, message } });
}

// Ответ сервера о закрытом доступе превращаем в понятный текст с тарифами.
function licenseErrorResult(payload) {
  return { content: [{ type: 'text', text: lic.paymentMessage(payload) }], isError: true };
}

async function remote(method, params, id) {
  const [res, sid] = await core.mcpPost({ jsonrpc: '2.0', id: id === undefined ? 1 : id, method, params: params || {} }, session);
  if (sid) session = sid;
  return res;
}

async function handle(msg) {
  const { id, method, params } = msg;
  if (!method) return;

  if (method === 'initialize') {
    try {
      const res = await remote('initialize', params || {
        protocolVersion: PROTOCOL, capabilities: {},
        clientInfo: { name: 'prompt-compressor-stdio', version: VERSION }
      }, id);
      const result = res && res.result ? res.result : {
        protocolVersion: PROTOCOL,
        capabilities: { tools: {} },
        serverInfo: { name: 'prompt-compressor', version: VERSION }
      };
      send({ jsonrpc: '2.0', id: id === undefined ? null : id, result });
    } catch (e) {
      send({ jsonrpc: '2.0', id: id === undefined ? null : id, result: {
        protocolVersion: PROTOCOL,
        capabilities: { tools: {} },
        serverInfo: { name: 'prompt-compressor', version: VERSION },
        instructions: lic.paymentMessage(e && e.payload)
      } });
    }
    return;
  }

  if (method === 'notifications/initialized') {
    try { await remote('notifications/initialized', {}); } catch (e) { /* уведомление, ошибки не критичны */ }
    return;
  }
  if (method === 'notifications/cancelled') return;
  if (method === 'ping') { send({ jsonrpc: '2.0', id: id === undefined ? null : id, result: {} }); return; }

  if (method === 'tools/list' || method === 'tools/call') {
    try {
      const res = await remote(method, params, id);
      if (res && res.result) { send({ jsonrpc: '2.0', id: id === undefined ? null : id, result: res.result }); return; }
      if (res && res.error) { send({ jsonrpc: '2.0', id: id === undefined ? null : id, error: res.error }); return; }
      send({ jsonrpc: '2.0', id: id === undefined ? null : id, result:
        method === 'tools/list' ? { tools: [] } : { content: [{ type: 'text', text: 'Пустой ответ сервера.' }] } });
    } catch (e) {
      if (e && e.code === 'license_required') {
        send({ jsonrpc: '2.0', id: id === undefined ? null : id, result: licenseErrorResult(e.payload) });
        return;
      }
      sendError(id, -32603, 'MCP недоступен: ' + (e && e.message ? e.message : e));
    }
    return;
  }

  if (id !== undefined) sendError(id, -32601, 'Метод не поддерживается: ' + method);
}

process.stdin.setEncoding('utf8');
process.stdin.on('data', (chunk) => {
  buffer += chunk;
  let idx;
  while ((idx = buffer.indexOf('\n')) !== -1) {
    const line = buffer.slice(0, idx).trim();
    buffer = buffer.slice(idx + 1);
    if (!line) continue;
    let msg;
    try { msg = JSON.parse(line); } catch (e) { continue; }
    pending += 1;
    queue = queue.then(() => Promise.resolve(handle(msg)).catch((e) => {
      if (msg && msg.id !== undefined) sendError(msg.id, -32603, 'Ошибка: ' + (e && e.message ? e.message : e));
    })).then(() => { pending -= 1; });
  }
});
process.stdin.on('end', () => {
  const wait = () => (pending > 0 ? setTimeout(wait, 50) : process.exit(0));
  wait();
});
