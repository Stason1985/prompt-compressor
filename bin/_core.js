'use strict';
// Общий код CLI: связь с публичным MCP, установка файлов, правка конфигов клиентов.
// Только стандартная библиотека Node (fetch — с Node 18).

const fs = require('fs');
const os = require('os');
const path = require('path');
const lic = require('./_license.js');

const MCP_URL = process.env.SPRU_OPTIMIZER_MCP_URL || 'https://optimizator-mcp.spru.run/mcp';
const INSTALL_DIR = path.join(os.homedir(), '.prompt-compressor');
const PKG_ROOT = path.resolve(__dirname, '..');

const CLIENTS = ['claude-code', 'claude-desktop', 'cursor', 'vscode', 'windsurf', 'continue'];

const CLIENT_PATHS = {
  'claude-code': () => path.join(os.homedir(), '.mcp.json'),
  'claude-desktop': () => {
    const home = os.homedir();
    if (process.platform === 'darwin') return path.join(home, 'Library', 'Application Support', 'Claude', 'claude_desktop_config.json');
    if (process.platform === 'win32') return path.join(home, 'AppData', 'Roaming', 'Claude', 'claude_desktop_config.json');
    return path.join(home, '.config', 'Claude', 'claude_desktop_config.json');
  },
  'cursor': () => path.join(os.homedir(), '.cursor', 'mcp.json'),
  'vscode': () => path.join(os.homedir(), '.vscode', 'mcp.json'),
  'windsurf': () => path.join(os.homedir(), '.codeium', 'windsurf', 'mcp_config.json'),
  'continue': () => path.join(os.homedir(), '.continue', 'config.json')
};

const SAMPLE_TASK =
  'Сделай, пожалуйста, разбор вот этого большого задания и по нему подготовь лендинг для нового ' +
  'жилого комплекса в Ялте, а потом телеграм-канал, а потом бота для лидов, а потом расчёт бюджета, ' +
  'а потом сроки и риски, и в конце отдельно посчитай лиды с авито и по каждому лиду составь краткое КП, ' +
  'всё вместе, потом будем поддерживать';

function log(msg) { console.log(msg); }

async function mcpPost(payload, session) {
  const license = lic.resolveLicense();
  const extra = {};
  if (license && license.key) extra['X-License-Key'] = license.key;
  if (session) extra['Mcp-Session-Id'] = session;
  // SSE-транспорт принимает ключ в query-параметре license_key.
  let url = MCP_URL;
  if (license && license.key && /\/sse(\?|$)/.test(url)) {
    url += (url.indexOf('?') === -1 ? '?' : '&') + 'license_key=' + encodeURIComponent(license.key);
  }
  const res = await fetch(url, {
    method: 'POST',
    headers: Object.assign(
      { 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream' },
      extra
    ),
    body: JSON.stringify(payload)
  });
  const raw = await res.text();
  if (res.status === 402) {
    let body = {};
    try { body = JSON.parse(raw); } catch (e) { body = { message: raw }; }
    const err = new Error('license_required');
    err.code = 'license_required';
    err.status = 402;
    err.payload = body;
    throw err;
  }
  const sid = res.headers.get('mcp-session-id') || session;
  let body = raw;
  if (raw.startsWith('event:') || /^data:/m.test(raw)) {
    body = raw.split('\n').filter((l) => l.startsWith('data:')).map((l) => l.slice(5).trim()).join('\n');
  }
  let parsed = null;
  try { parsed = JSON.parse(body); } catch (e) { parsed = null; }
  if (parsed && (parsed.error === 'license_required' || parsed.license_required === true ||
      (parsed.payload && parsed.payload.error === 'license_required'))) {
    const err = new Error('license_required');
    err.code = 'license_required';
    err.status = 402;
    err.payload = parsed.payload || parsed;
    throw err;
  }
  if (parsed) return [parsed, sid];
  return [{}, sid];
}

// Реальный вызов публичного MCP-сервера: spru_squeeze.
async function checkMcp(task, level) {
  const [, sid] = await mcpPost({
    jsonrpc: '2.0', id: 1, method: 'initialize',
    params: {
      protocolVersion: '2025-06-18', capabilities: {},
      clientInfo: { name: 'prompt-compressor-cli', version: require('../package.json').version }
    }
  });
  await mcpPost({ jsonrpc: '2.0', method: 'notifications/initialized', params: {} }, sid);
  const [res] = await mcpPost({
    jsonrpc: '2.0', id: 2, method: 'tools/call',
    params: { name: 'spru_squeeze', arguments: { task: task, level: level || 'medium' } }
  }, sid);
  const result = (res && res.result) || {};
  let data = result.structuredContent || {};
  if (!data || Object.keys(data).length === 0) {
    for (const block of result.content || []) {
      if (block.type === 'text') {
        try { data = JSON.parse(block.text); } catch (e) { data = { body: block.text }; }
      }
    }
  }
  const body = data.body || data.command || '';
  let saving = data.saving_pct;
  if (saving === undefined || saving === null) saving = data.savings_pct || data.economy_pct;
  const missing = (data.safety && data.safety.missing_facts) || [];
  return { body, saving, missing };
}

function copyTree(src, dest) {
  fs.mkdirSync(dest, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const s = path.join(src, entry.name);
    const d = path.join(dest, entry.name);
    if (entry.isDirectory()) copyTree(s, d);
    else fs.copyFileSync(s, d);
  }
}

function installFiles(dest) {
  const src = path.join(PKG_ROOT, 'files');
  copyTree(src, dest);
  return dest;
}

function writeClientConfig(client, dest) {
  const cfgPath = path.join(dest, 'configs', 'mcp-config.json');
  const block = JSON.parse(fs.readFileSync(cfgPath, 'utf8')).mcpServers['prompt-compressor'];
  const target = CLIENT_PATHS[client]();
  fs.mkdirSync(path.dirname(target), { recursive: true });
  let data = {};
  if (fs.existsSync(target)) {
    try { data = JSON.parse(fs.readFileSync(target, 'utf8')); } catch (e) { data = {}; }
  }
  if (!data.mcpServers) data.mcpServers = {};
  data.mcpServers['prompt-compressor'] = block;
  if (fs.existsSync(target)) fs.copyFileSync(target, target + '.bak');
  fs.writeFileSync(target, JSON.stringify(data, null, 2) + '\n', 'utf8');
  return target;
}

module.exports = { mcpPost, MCP_URL, INSTALL_DIR, PKG_ROOT, CLIENTS, CLIENT_PATHS, SAMPLE_TASK, log, checkMcp, installFiles, writeClientConfig };
