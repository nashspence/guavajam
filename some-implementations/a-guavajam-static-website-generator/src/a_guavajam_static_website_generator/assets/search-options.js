/* Verified static prefix discovery. Picker presentation never owns corpus data. */
import {sha256} from './search-hash.js';

const NODE_LIMIT = 1024 * 1024, DEPTH_LIMIT = 16;
const order = (a, b) => {
  const left = Array.from(a, char => char.codePointAt(0)), right = Array.from(b, char => char.codePointAt(0));
  for (let n = 0; n < Math.min(left.length, right.length); n++) if (left[n] !== right[n]) return left[n] - right[n];
  return left.length - right.length;
};

export async function loadFacetNode(descriptor, base, signal, identity) {
  const url = new URL(descriptor?.url, base);
  if (url.origin !== location.origin || url.username || url.password || url.search || url.hash ||
      !/^[a-f0-9]{64}$/.test(descriptor?.sha256 || '') ||
      !Number.isSafeInteger(descriptor.size) || descriptor.size < 1 || descriptor.size > NODE_LIMIT)
    throw new Error('Invalid filter option descriptor');
  const response = await fetch(url, {signal, cache: 'force-cache', mode: 'same-origin', redirect: 'error'});
  if (!response.ok || !response.body) throw new Error('Cannot load filter options');
  const reader = response.body.getReader(), bytes = new Uint8Array(descriptor.size);
  let size = 0;
  try {
    while (true) {
      const {done, value} = await reader.read();
      if (done) break;
      if (size + value.length > bytes.length) throw new Error('Filter option response exceeds its declared size');
      bytes.set(value, size); size += value.length;
    }
    if (size !== bytes.length || sha256(bytes) !== descriptor.sha256) throw new Error('Filter option integrity differs');
  } catch (error) { await reader.cancel(error).catch(() => {}); throw error; }
  finally { reader.releaseLock(); }
  const value = JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(bytes));
  if (value.schema !== 'guavajam.search-facets.v1' || value.scope !== identity.scope ||
      identity.generation && value.generation !== identity.generation ||
      identity.revision !== undefined && value.revision !== identity.revision)
    throw new Error('Filter option generation or scope differs');
  if (value.items || value.children) {
    if (value.items && (!Array.isArray(value.items) || value.items.length > 32) ||
        value.children && (!Array.isArray(value.children) || !value.children.length || value.children.length > 32))
      throw new Error('Invalid filter option page');
    const count = value.items ? value.items.length : value.children.reduce((sum, child) => {
      if (!Number.isSafeInteger(child.count) || child.count < 0) throw new Error('Invalid option count');
      return sum + child.count;
    }, 0);
    if (!Number.isSafeInteger(descriptor.count) || descriptor.count !== count)
      throw new Error('Filter option count differs');
  }
  return {value, url};
}

// Cursors retain one bounded tree path. Neither the provider nor the picker
// accumulates previously visited pages or a complete in-memory choice catalog.
export function optionProvider(root, base, identity) {
  return async ({query, cursor, limit, signal}) => {
    if (limit !== 32 || query.length > 128) throw new Error('Invalid option request');
    const prefix = query.toLowerCase();
    if (cursor && cursor.prefix !== prefix) throw new Error('Option cursor query differs');
    let bytes = 0, reads = 0;
    async function read(descriptor, url) {
      bytes += descriptor.size;
      if (++reads > 64 || bytes > 32 * NODE_LIMIT) throw new Error('Option request exceeds its bounded read budget');
      return loadFacetNode(descriptor, url, signal, identity);
    }
    const intersects = child => !prefix || child.first.startsWith(prefix) || child.last.startsWith(prefix) ||
      order(child.first, prefix) <= 0 && order(child.last, prefix) >= 0;
    async function seek(descriptor, url, trail = [], last = false) {
      for (let depth = trail.length; depth < DEPTH_LIMIT; depth++) {
        const loaded = await read(descriptor, url);
        if (loaded.value.items) return {items: loaded.value.items.filter(item => item.order.startsWith(prefix)), trail};
        const children = loaded.value.children;
        const choices = children.map((child, index) => intersects(child) ? index : -1).filter(index => index >= 0);
        if (!choices.length) return {items: [], trail: []};
        const index = last ? choices.at(-1) : choices[0];
        trail = [...trail, {children, index, url: loaded.url.href}];
        descriptor = children[index]; url = loaded.url;
      }
      throw new Error('Filter options exceed the tree-depth budget');
    }
    function neighbor(trail, direction) {
      trail = trail.map(level => ({...level}));
      while (trail.length) {
        const last = trail.at(-1);
        for (let index = last.index + direction; index >= 0 && index < last.children.length; index += direction) {
          if (!intersects(last.children[index])) continue;
          last.index = index;
          return {prefix, descriptor: last.children[index], base: last.url, trail, last: direction < 0};
        }
        trail.pop();
      }
      return null;
    }
    async function count(descriptor, url, depth = 0) {
      if (depth >= DEPTH_LIMIT) throw new Error('Filter options exceed the tree-depth budget');
      const loaded = await read(descriptor, url);
      if (loaded.value.items) return loaded.value.items.filter(item => item.order.startsWith(prefix)).length;
      let total = 0;
      for (const child of loaded.value.children) {
        if (child.first.startsWith(prefix) && child.last.startsWith(prefix)) total += child.count;
        else if (intersects(child)) total += await count(child, loaded.url, depth + 1);
      }
      return total;
    }
    const result = await seek(cursor?.descriptor || root, cursor?.base || base, cursor?.trail || [], cursor?.last || false);
    const total = prefix ? await count(root, base) : root.count;
    const items = result.items.map(item => {
      if (typeof item.key !== 'string' || typeof item.name !== 'string' || !Number.isSafeInteger(item.total) || item.total < 0)
        throw new Error('Invalid literal filter option');
      return {...item, id: JSON.stringify(item.key), label: item.name === '' ? '(empty string)' : item.name.trim() ? item.name : JSON.stringify(item.name), count: item.total};
    });
    return {items, total, nextCursor: items.length ? neighbor(result.trail, 1) : null,
      previousCursor: items.length ? neighbor(result.trail, -1) : null};
  };
}
