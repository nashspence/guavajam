/* Optional, bounded preparation of an ordinary immutable search artifact.
 * No SQLite, decompression, persistent application cache or UI is involved.
 */
import {SEARCH_BUDGETS} from './search-limits.js';

const STEM = Object.freeze({collection: 'index', versions: 'versions', documents: 'documents', passages: 'passages'});

async function retrieve(url, size, signal, fetcher) {
  const response = await fetcher(url, {signal, priority: 'low', cache: 'force-cache',
    mode: 'same-origin', redirect: 'error'});
  const length = response.headers.get('content-length');
  const encoding = response.headers.get('content-encoding');
  // Fetch may already have decompressed a host-encoded response. Leave those
  // and other unexpected representations to the normal verified loader.
  if (!response.ok || !response.body || (length !== null && Number(length) !== size) ||
      (encoding && encoding !== 'identity')) {
    await response.body?.cancel(); return;
  }
  const reader = response.body.getReader();
  const bytes = new Uint8Array(size);
  let offset = 0;
  try {
    while (true) {
      const {done, value} = await reader.read();
      if (done) break;
      if (value.byteLength > size - offset) return;
      bytes.set(value, offset); offset += value.byteLength;
    }
    if (offset === size && bytes[0] === 0x1f && bytes[1] === 0x8b && !signal.aborted)
      return bytes.buffer;
  } finally {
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
  const timer = setTimeout(() => controller.abort(), SEARCH_BUDGETS.speculativeMilliseconds);
  let pending = retrieve(url, descriptor.transferSize, controller.signal, fetcher)
    .catch(() => undefined).finally(() => clearTimeout(timer));
  let taken = false;
  return {
    async take() {
      if (taken) return;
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
  return new Response(new ReadableStream({start(controller) {
    controller.enqueue(new Uint8Array(bytes)); controller.close();
  }}), {headers: {'Content-Length': String(transferSize)}});
}
