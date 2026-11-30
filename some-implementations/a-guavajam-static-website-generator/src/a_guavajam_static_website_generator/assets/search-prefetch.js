/* Optional, bounded preparation of an ordinary immutable search artifact.
 * No SQLite, decompression, persistent application cache or UI is involved.
 */
import {SEARCH_BUDGETS} from './search-limits.js';

const STEM = Object.freeze({collection: 'index', versions: 'versions', documents: 'documents', passages: 'passages'});

async function retrieve(url, size, signal, fetcher, progress) {
  const response = await fetcher(url, {signal, priority: 'low', cache: 'force-cache',
    mode: 'same-origin', redirect: 'error'});
  const length = response.headers.get('content-length');
  const encoding = response.headers.get('content-encoding');
  // Fetch may already have decompressed a host-encoded response. Leave those
  // and other unexpected representations to the normal verified loader.
  if (signal.aborted || !response.ok || !response.body || (length !== null && Number(length) !== size) ||
      (encoding && encoding !== 'identity')) {
    await response.body?.cancel(); return;
  }
  progress();
  const reader = response.body.getReader();
  const abortReader = () => { void reader.cancel().catch(() => {}); };
  signal.addEventListener('abort', abortReader, {once: true});
  const bytes = new Uint8Array(size);
  let offset = 0;
  try {
    while (true) {
      const {done, value} = await reader.read();
      if (signal.aborted) return;
      if (done) break;
      if (value.byteLength > size - offset) return;
      bytes.set(value, offset); offset += value.byteLength;
      if (value.byteLength) progress();
    }
    if (offset === size && bytes[0] === 0x1f && bytes[1] === 0x8b && !signal.aborted)
      return bytes.buffer;
  } finally {
    signal.removeEventListener('abort', abortReader);
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}

export function prepareSearchDownload(scope, descriptor, {
  baseURL = document.baseURI, connection = globalThis.navigator?.connection,
  fetcher = globalThis.fetch
} = {}) {
  if (!Object.hasOwn(STEM, scope) || descriptor.encoding !== 'gzip' || connection?.saveData ||
      ['slow-2g', '2g'].includes(connection?.effectiveType) ||
      !Number.isSafeInteger(descriptor.transferSize) || descriptor.transferSize < 2 ||
      descriptor.transferSize > SEARCH_BUDGETS.speculativeTransfer ||
      !Number.isSafeInteger(descriptor.databaseSize) || descriptor.databaseSize <= 0 ||
      descriptor.databaseSize > 256 * 1024 ** 2 ||
      !/^[a-f0-9]{64}$/.test(descriptor.transferSha256)) return;
  let url, base;
  try { base = new URL(baseURL); url = new URL(descriptor.database, base); } catch { return; }
  if (url.origin !== base.origin || !['http:', 'https:'].includes(url.protocol) ||
      url.username || url.password || url.search || url.hash ||
      !url.pathname.endsWith('/' + STEM[scope] + '.' + descriptor.transferSha256 + '.sqlite.gz')) return;
  const controller = new AbortController();
  let timer, taken = false;
  // Bound inactivity, not total transfer time: a healthy large download
  // may take longer than the idle interval. Empty chunks are not progress.
  function progress() {
    clearTimeout(timer);
    if (!taken && !controller.signal.aborted)
      timer = setTimeout(() => controller.abort(), SEARCH_BUDGETS.speculativeIdleMilliseconds);
  }
  progress();
  let pending = retrieve(url, descriptor.transferSize, controller.signal, fetcher, progress)
    .catch(() => undefined).finally(() => clearTimeout(timer));
  return {
    async take() {
      if (taken || controller.signal.aborted) return;
      taken = true;
      // An explicit activation now owns the transfer and its cancel control.
      clearTimeout(timer);
      const bytes = await pending; pending = undefined;
      return controller.signal.aborted ? undefined : bytes;
    },
    cancel() { clearTimeout(timer); controller.abort(); pending = undefined; }
  };
}

// Adapt the transferred compressed bytes to the same streaming verification
// path as a network response. Do not allocate/copy a decoded JS buffer.
export function preparedResponse(bytes, {encoding, transferSize, retry}) {
  if (bytes === undefined) return;
  if (retry || encoding !== 'gzip' || !(bytes instanceof ArrayBuffer) ||
      bytes.byteLength !== transferSize || transferSize < 2 ||
      transferSize > SEARCH_BUDGETS.speculativeTransfer)
    throw new Error('Invalid prepared search response');
  // Feed bounded zero-copy views into the decoder instead of handing it
  // an entire large compressed artifact as one chunk.
  let offset = 0;
  return new Response(new ReadableStream({pull(controller) {
    const size = Math.min(64 * 1024, bytes.byteLength - offset);
    controller.enqueue(new Uint8Array(bytes, offset, size)); offset += size;
    if (offset === bytes.byteLength) controller.close();
  }}), {headers: {'Content-Length': String(transferSize)}});
}
