import assert from 'node:assert/strict';
const escaped = value => value.replace(/[.*+?^{}()|[\]\\$]/g,'\\$&');
export const picker = (page, name) => page.locator('[data-picker="' + name + '"]');
export async function openPicker(page, name) {
  const root = picker(page,name);
  if (!await root.locator('.sp-panel').isVisible()) await root.locator('.sp-trigger').click();
  return root;
}
export async function facetOptions(page, name) {
  const root = await openPicker(page,name);
  await root.locator('.sp-option').first().waitFor();
  const choices = await root.locator('.sp-option').evaluateAll(rows => rows.map(row => ({
    key:JSON.parse(row.dataset.id),label:row.querySelector('.sp-name').textContent
  })));
  await root.locator('.sp-close').click();
  return choices;
}
export async function selectFacet(page, name, label) {
  const root = await openPicker(page,name);
  await root.locator('.sp-search').fill(label.slice(0,128));
  const row = root.locator('.sp-option').filter({has:page.locator('.sp-name').filter({hasText:new RegExp('^'+escaped(label)+'$')})});
  await row.click();
  assert(!await root.locator('.sp-panel').isVisible());
}
export async function clearFacet(page, name) { await picker(page,name).locator('.sp-clear').click(); }
export async function metadataField(page, key) { await selectFacet(page,'metadata-key',key); }
export async function metadataValue(page, literal) {
  const root = await openPicker(page,'metadata-value');
  await root.locator('.sp-search').fill(literal.slice(0,128));
  const row = root.locator('.sp-option').filter({has:page.locator('.sp-name').filter({hasText:new RegExp('^'+escaped(literal||'(empty string)')+'$')})});
  await row.locator('input').check();
  await root.locator('.sp-done').click();
}
