import {writeFile} from 'node:fs/promises';

const endpoint = process.argv[2] ?? 'http://127.0.0.1:9223/json';
const pdfPath = process.argv[3];
const screenshotPath = process.argv[4];
if (!pdfPath || !screenshotPath) {
  throw new Error('Usage: node phase3_browser_probe.mjs <endpoint> <pdf> <screenshot>');
}

const tabs = await fetch(endpoint).then((response) => response.json());
const tab = tabs.find((item) => item.type === 'page');
if (!tab) throw new Error('Chrome page not found.');

const socket = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((resolve) => socket.addEventListener('open', resolve, {once: true}));
let nextId = 1;
const pending = new Map();
const eventWaiters = new Map();
socket.addEventListener('message', (event) => {
  const message = JSON.parse(event.data);
  if (message.id && pending.has(message.id)) {
    const {resolve, reject} = pending.get(message.id);
    pending.delete(message.id);
    message.error ? reject(new Error(message.error.message)) : resolve(message.result);
    return;
  }
  const waiters = eventWaiters.get(message.method) ?? [];
  eventWaiters.delete(message.method);
  for (const resolve of waiters) resolve(message.params);
});

function send(method, params = {}) {
  const id = nextId++;
  socket.send(JSON.stringify({id, method, params}));
  return new Promise((resolve, reject) => pending.set(id, {resolve, reject}));
}

function event(method, timeoutMs = 15000) {
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => reject(new Error(`${method} timed out`)), timeoutMs);
    const wrapped = (value) => {
      clearTimeout(timeout);
      resolve(value);
    };
    eventWaiters.set(method, [...(eventWaiters.get(method) ?? []), wrapped]);
  });
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
await send('Page.enable');
await send('DOM.enable');
await send('Accessibility.enable');
await send('Page.navigate', {url: 'http://127.0.0.1:8765/#/create'});
await sleep(3500);

async function axNodes() {
  return (await send('Accessibility.getFullAXTree')).nodes ?? [];
}

function accessibleName(node) {
  return node.name?.value ?? '';
}

async function clickNamed(name) {
  const nodes = await axNodes();
  const node = nodes.find((item) => accessibleName(item) === name);
  if (!node?.backendDOMNodeId) {
    const names = nodes.map(accessibleName).filter(Boolean).slice(0, 100);
    throw new Error(`Accessible control not found: ${name}; visible=${JSON.stringify(names)}`);
  }
  const box = await send('DOM.getBoxModel', {backendNodeId: node.backendDOMNodeId});
  const quad = box.model.border;
  const x = (quad[0] + quad[2] + quad[4] + quad[6]) / 4;
  const y = (quad[1] + quad[3] + quad[5] + quad[7]) / 4;
  await send('Input.dispatchMouseEvent', {type: 'mousePressed', x, y, button: 'left', clickCount: 1});
  await send('Input.dispatchMouseEvent', {type: 'mouseReleased', x, y, button: 'left', clickCount: 1});
}

await send('Page.setInterceptFileChooserDialog', {enabled: true});
const initialNames = (await axNodes()).map(accessibleName);
if (initialNames.includes('Enable accessibility')) {
  await send('Runtime.evaluate', {
    expression: `document.querySelector('[aria-label="Enable accessibility"]')?.click()`,
  });
  await sleep(1000);
}
const chooser = event('Page.fileChooserOpened');
await clickNamed('Choose PDF');
const chooserInfo = await chooser;
await send('DOM.setFileInputFiles', {
  files: [pdfPath],
  backendNodeId: chooserInfo.backendNodeId,
});
await sleep(1000);
await clickNamed('Generate Private Reel');

let terminalText = '';
const deadline = Date.now() + 60000;
while (Date.now() < deadline) {
  const names = (await axNodes()).map(accessibleName).filter(Boolean);
  terminalText = names.join('\n');
  if (/failed|validation errors|generation failed/i.test(terminalText)) break;
  await sleep(500);
}

const shot = await send('Page.captureScreenshot', {format: 'png', fromSurface: true});
await writeFile(screenshotPath, Buffer.from(shot.data, 'base64'));
socket.close();
console.log(JSON.stringify({
  uploaded_file: pdfPath,
  screenshot: screenshotPath,
  observed_failure: /failed|validation errors|generation failed/i.test(terminalText),
  visible_text: terminalText.slice(0, 6000),
}, null, 2));
