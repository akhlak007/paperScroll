const endpoint = process.argv[2] ?? 'http://127.0.0.1:9222/json';
const tabs = await fetch(endpoint).then((response) => response.json());
const tab = tabs.find((item) => item.type === 'page' && item.url.includes('127.0.0.1:8765'));
if (!tab) throw new Error('PaperScroll Chrome page not found.');

const socket = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((resolve) => socket.addEventListener('open', resolve, {once: true}));
const expression = `new Promise(resolve => {
  const durations = [];
  let last = null;
  function step(time) {
    if (last !== null) durations.push(time - last);
    last = time;
    if (durations.length < 180) return requestAnimationFrame(step);
    const sorted = [...durations].sort((a, b) => a - b);
    resolve({
      samples: durations.length,
      average_ms: durations.reduce((a, b) => a + b, 0) / durations.length,
      p50_ms: sorted[Math.floor(sorted.length * .50)],
      p95_ms: sorted[Math.floor(sorted.length * .95)],
      max_ms: sorted.at(-1),
      over_20ms: durations.filter((value) => value > 20).length,
    });
  }
  requestAnimationFrame(step);
})`;
socket.send(JSON.stringify({
  id: 1,
  method: 'Runtime.evaluate',
  params: {expression, awaitPromise: true, returnByValue: true},
}));

const result = await new Promise((resolve, reject) => {
  const timeout = setTimeout(() => reject(new Error('Frame probe timed out.')), 15000);
  socket.addEventListener('message', (event) => {
    const message = JSON.parse(event.data);
    if (message.id !== 1) return;
    clearTimeout(timeout);
    if (message.result?.exceptionDetails) reject(new Error(message.result.exceptionDetails.text));
    else resolve(message.result.result.value);
  });
});
socket.close();
console.log(JSON.stringify(result));
