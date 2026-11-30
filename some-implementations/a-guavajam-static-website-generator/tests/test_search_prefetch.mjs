import assert from 'node:assert/strict';
import {createHash, randomBytes} from 'node:crypto';
import {gzipSync} from 'node:zlib';
import {createServer} from 'node:http';
import {once} from 'node:events';
import {test} from 'node:test';
import {prepareSearchDownload, preparedResponse} from '../src/a_guavajam_static_website_generator/assets/search-prefetch.js';
import {SEARCH_BUDGETS} from '../src/a_guavajam_static_website_generator/assets/search-limits.js';

const source = randomBytes(128 * 1024), compressed = gzipSync(source);
const digest = createHash('sha256').update(compressed).digest('hex');
const descriptor = {database: '/passages.' + digest + '.sqlite.gz', encoding: 'gzip',
  databaseSize: source.length, transferSize: compressed.length, transferSha256: digest};
const baseURL = 'https://example.test/';
const opts = {baseURL, connection: {}, fetcher: async () => new Response(compressed)};

test('only small ordinary immutable same-origin gzip artifacts are prepared', async () => {
  let calls = 0;
  const options = {...opts, fetcher: async () => { calls++; return new Response(compressed); }};
  for (const [scope, d, extra] of [
    ['history', descriptor, {}], ['passages', {...descriptor, encoding: 'sqlite-chunks'}, {}],
    ['passages', {...descriptor, transferSize: SEARCH_BUDGETS.speculativeTransfer + 1}, {}],
    ['passages', {...descriptor, transferSize: NaN}, {}],
    ['passages', {...descriptor, database: 'https://other.test' + descriptor.database}, {}],
    ['passages', {...descriptor, database: descriptor.database + '?x=1'}, {}],
    ['passages', {...descriptor, transferSha256: '0'.repeat(64)}, {}],
    ['passages', descriptor, {connection: {saveData: true}}],
    ['passages', descriptor, {connection: {effectiveType: '2g'}}]
  ]) assert.equal(prepareSearchDownload(scope, d, {...options, ...extra}), undefined);
  assert.equal(calls, 0);
  for (const [scope, stem] of [['collection', 'index'], ['versions', 'versions'], ['documents', 'documents'], ['passages', 'passages']]) {
    const prepared = prepareSearchDownload(scope, {...descriptor, database: '/' + stem + '.' + digest + '.sqlite.gz'}, options);
    assert(prepared);
    assert.deepEqual(Buffer.from(await prepared.take()), compressed);
    assert.equal(await prepared.take(), undefined);
  }
  assert.equal(calls, 4);
});

test('failed, unexpected, truncated and oversized speculative responses fall back silently', async () => {
  for (const fetcher of [
    async () => { throw new Error('offline'); },
    async () => new Response(null, {status: 503}),
    async () => new Response(compressed.subarray(0, -1)),
    async () => new Response(Buffer.concat([compressed, Buffer.from([0])])),
    async () => new Response(compressed, {headers: {'content-length': '2'}}),
    async () => new Response(source, {headers: {'content-encoding': 'gzip'}}),
    async () => new Response(Buffer.alloc(compressed.length))
  ]) assert.equal(await prepareSearchDownload('passages', descriptor, {...opts, fetcher}).take(), undefined);
});

test('scope/page cancellation discards both pending and completed preparations', async () => {
  let aborted = false;
  const pending = prepareSearchDownload('passages', descriptor, {...opts,
    fetcher: (_, {signal}) => new Promise((resolve, reject) => signal.addEventListener('abort', () => {aborted = true; reject(signal.reason);}, {once: true}))});
  const take = pending.take(); pending.cancel();
  assert.equal(await take, undefined); assert(aborted);
  const finished = prepareSearchDownload('passages', descriptor, opts);
  await new Promise(resolve => setTimeout(resolve, 20)); finished.cancel();
  assert.equal(await finished.take(), undefined);
});

test('one bounded real HTTP transfer is adopted by an overlapping or later activation without cache', async t => {
  let requests = 0, bytes = 0;
  const server = createServer(async (req, res) => {
    requests++;
    res.writeHead(200, {'Content-Length': compressed.length, 'Cache-Control': 'no-store'});
    for (let i = 0; i < compressed.length; i += 16384) {
      await new Promise(resolve => setTimeout(resolve, 20));
      const chunk = compressed.subarray(i, i + 16384); bytes += chunk.length; res.write(chunk);
    }
    res.end();
  });
  server.listen(0, '127.0.0.1'); await once(server, 'listening');
  t.after(() => { server.closeAllConnections(); server.close(); });
  const local = 'http://127.0.0.1:' + server.address().port + '/';
  for (const delay of [0, 60, 250]) {
    const before = requests, beforeBytes = bytes;
    const prepared = prepareSearchDownload('passages', descriptor, {baseURL: local, connection: {}});
    await new Promise(resolve => setTimeout(resolve, delay));
    const start = performance.now();
    const buffer = await prepared.take();
    const received = structuredClone(buffer, {transfer: [buffer]});
    assert.equal(buffer.byteLength, 0, 'transfer relinquishes ownership');
    const response = preparedResponse(received, descriptor);
    assert.deepEqual(Buffer.from(await new Response(response.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()), source);
    assert.equal(requests - before, 1); assert.equal(bytes - beforeBytes, compressed.length);
    t.diagnostic('activation after ' + delay + 'ms: ' + Math.round(performance.now()-start) + 'ms remaining, ' + (bytes-beforeBytes) + ' response bytes, one GET');
  }
});

test('prepared response is one bounded compressed stream, not a retry or a decoded buffer', async () => {
  const bytes = Uint8Array.from(compressed).buffer;
  const response = preparedResponse(bytes, descriptor);
  assert.equal(Number(response.headers.get('content-length')), bytes.byteLength);
  const reader = response.body.getReader();
  let offset = 0;
  while (true) {
    const {done, value} = await reader.read();
    if (done) break;
    assert.equal(value.buffer, bytes, 'the adapter does not copy the transferred buffer');
    assert.equal(value.byteOffset, offset);
    assert(value.byteLength <= 64 * 1024);
    offset += value.byteLength;
  }
  assert.equal(offset, bytes.byteLength);
  for (const options of [{...descriptor, retry: true}, {...descriptor, encoding: 'sqlite-chunks'},
      {...descriptor, transferSize: bytes.byteLength + 1}])
    assert.throws(() => preparedResponse(bytes, options), /Invalid prepared/);
  assert.throws(() => preparedResponse(new ArrayBuffer(SEARCH_BUDGETS.speculativeTransfer + 1),
    {...descriptor, transferSize: SEARCH_BUDGETS.speculativeTransfer + 1}), /Invalid prepared/);
  assert.equal(preparedResponse(undefined, descriptor), undefined);
});

test('a stalled speculative request has a finite inactivity lifetime', async t => {
  t.mock.timers.enable({apis: ['setTimeout']});
  let aborted = false;
  const prepared = prepareSearchDownload('passages', descriptor, {...opts,
    fetcher: (_, {signal}) => new Promise((resolve, reject) => signal.addEventListener('abort', () => {
      aborted = true; reject(signal.reason);
    }, {once: true}))});
  t.mock.timers.tick(SEARCH_BUDGETS.speculativeIdleMilliseconds);
  assert.equal(await prepared.take(), undefined); assert(aborted);
  aborted = false;
  const adopted = prepareSearchDownload('passages', descriptor, {...opts,
    fetcher: (_, {signal}) => new Promise((resolve, reject) => signal.addEventListener('abort', () => {
      aborted = true; reject(signal.reason);
    }, {once: true}))});
  const take = adopted.take(); t.mock.timers.tick(SEARCH_BUDGETS.speculativeIdleMilliseconds);
  assert(!aborted, 'an activated search owns its normal cancellation lifetime');
  adopted.cancel(); assert.equal(await take, undefined); assert(aborted);
});

test('the 32 MiB compressed bound is inclusive, with no speculative fetch beyond it', async () => {
  const limit = SEARCH_BUDGETS.speculativeTransfer;
  assert.equal(limit, 32 * 1024 ** 2);
  // Eligibility and byte-bound witness; authenticity is checked by the
  // existing loader, not by speculative retrieval.
  const bytes = new Uint8Array(limit);
  bytes.set([0x1f, 0x8b]);
  let calls = 0;
  const options = {...opts, fetcher: async () => { calls++; return new Response(bytes); }};
  const candidate = {...descriptor, transferSize: limit};
  assert.equal(prepareSearchDownload('passages', {...candidate, transferSize: limit + 1}, options), undefined);
  assert.equal(calls, 0);
  const result = await prepareSearchDownload('passages', candidate, options).take();
  assert.equal(result.byteLength, limit);
  assert.equal(calls, 1);
  const stream = preparedResponse(result, candidate).body.getReader();
  let total = 0;
  while (true) {
    const {done, value} = await stream.read();
    if (done) break;
    assert.equal(value.buffer, result);
    assert(value.byteLength <= 64 * 1024);
    total += value.byteLength;
  }
  assert.equal(total, limit);
});

test('continuous nonempty progress survives multiple idle intervals before activation', async t => {
  t.mock.timers.enable({apis: ['setTimeout']});
  const idle = SEARCH_BUDGETS.speculativeIdleMilliseconds;
  let stream, signal;
  const prepared = prepareSearchDownload('passages', descriptor, {...opts, fetcher: async (_, options) => {
    signal = options.signal;
    return new Response(new ReadableStream({start(controller) { stream = controller; }}));
  }});
  const flush = () => new Promise(resolve => setImmediate(resolve));
  await flush();
  const third = Math.floor(compressed.length / 3);
  for (const chunk of [compressed.subarray(0, third), compressed.subarray(third, 2 * third), compressed.subarray(2 * third)]) {
    t.mock.timers.tick(idle - 1);
    stream.enqueue(chunk);
    await flush();
    assert(!signal.aborted);
  }
  stream.close(); await flush();
  t.mock.timers.tick(idle * 2);
  assert(!signal.aborted, 'completion disarms the watchdog');
  assert.deepEqual(Buffer.from(await prepared.take()), compressed);
});

test('a partial body stalls after its last nonempty chunk; empty chunks cannot extend its budget', async t => {
  t.mock.timers.enable({apis: ['setTimeout']});
  const idle = SEARCH_BUDGETS.speculativeIdleMilliseconds;
  let stream, signal, canceled = false;
  const prepared = prepareSearchDownload('passages', descriptor, {...opts, fetcher: async (_, options) => {
    signal = options.signal;
    return new Response(new ReadableStream({start(controller) { stream = controller; }, cancel() { canceled = true; }}));
  }});
  const flush = () => new Promise(resolve => setImmediate(resolve));
  await flush();
  t.mock.timers.tick(idle - 1);
  stream.enqueue(compressed.subarray(0, 2)); await flush();
  t.mock.timers.tick(idle - 1);
  assert(!signal.aborted, 'body progress reset the idle interval');
  stream.enqueue(new Uint8Array(0)); await flush();
  t.mock.timers.tick(1); await flush();
  assert(signal.aborted); assert(canceled, 'the stalled body reader is released');
  assert.equal(await prepared.take(), undefined);
});
