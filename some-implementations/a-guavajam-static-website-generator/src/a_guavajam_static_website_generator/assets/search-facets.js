/* Shared picker adapters; filtering semantics stay with the search state. */
import {SearchPicker} from './search-picker.js';
import {loadFacetNode, optionProvider} from './search-options.js';
import {serializeMetadata} from './search-state.js';

const choice = value => ({id: JSON.stringify(value), label: value === '' ? '(empty string)' : value.trim() ? value : JSON.stringify(value)});
export async function attachFacets(form, descriptor, scope, state, onChange, signal) {
  const fields = form.querySelector('.guavajam-filter-fields');
  let loaded, identity;
  const live = new Set();
  signal.addEventListener('abort', () => { for (const item of live) item.destroy(); live.clear(); }, {once: true});
  form.addEventListener('guavajam-facets-hide', () => {
    for (const item of live) item.close({restoreFocus: false});
  }, {signal});
  async function root(requestSignal) {
    if (!loaded) {
      loaded = await loadFacetNode(descriptor, document.baseURI, requestSignal, {scope});
      identity = {scope, generation: loaded.value.generation, revision: loaded.value.revision};
      state.generation = identity.generation;
    }
    return loaded;
  }
  const provider = kind => async request => {
    const record = await root(request.signal);
    return optionProvider(record.value[kind], record.url, identity)(request);
  };
  function mount(parent) {
    const node = document.createElement('div'); parent.append(node); return node;
  }
  function picker(node, options) {
    const result = new SearchPicker(node, {pageSize: 32, ...options});
    live.add(result);
    return result;
  }

  if (scope === 'collection') {
    const row = form.querySelector('.guavajam-collection-pickers');
    signal.addEventListener('abort', () => {
      row.replaceChildren(); row.setAttribute('aria-busy', 'true');
    }, {once: true});
    for (const [name, label] of [['keyword', 'Tag'], ['subject', 'Subject']]) {
      const select = form.querySelector('select[name="' + name + '"]');
      const node = mount(row); node.dataset.picker = name;
      const control = picker(node, {label, title: 'Filter by ' + label.toLowerCase(),
        placeholder: 'Find ' + label.toLowerCase() + ' by prefix…', search: provider(name)});
      function sync() {
        const option = select.selectedOptions[0];
        control.setSelection(select.value ? [{id: JSON.stringify(select.value),
          label: option?.dataset.label || select.value}] : [], {emit: false});
      }
      control.mount.addEventListener('pickerchange', () => {
        const item = control.value[0], value = item ? JSON.parse(item.id) : '';
        if (item && ![...select.options].some(option => option.value === value)) {
          const option = document.createElement('option'); option.value = value;
          option.textContent = option.dataset.label = item.label; select.append(option);
        }
        select.value = value; onChange();
      }, {signal});
      form.addEventListener('guavajam-facets-change', sync, {signal}); sync();
    }
    row.removeAttribute('aria-busy');
    return;
  }

  const panel = document.createElement('fieldset'); panel.className = 'guavajam-metadata-filters';
  const legend = document.createElement('legend'); legend.textContent = 'Document metadata';
  const row = document.createElement('div'); row.className = 'guavajam-picker-fields guavajam-metadata-pickers';
  const selected = document.createElement('ul'); selected.className = 'guavajam-selected-filters guavajam-scrollline';
  selected.tabIndex = 0; selected.setAttribute('aria-label', 'Active document metadata filters');
  panel.append(legend, row, selected); fields.append(panel);
  const keysMount = mount(row), valuesMount = mount(row);
  keysMount.dataset.picker = 'metadata-key'; valuesMount.dataset.picker = 'metadata-value';
  const empty = document.createElement('button'); empty.type = 'button'; empty.disabled = true;
  empty.className = 'guavajam-picker-placeholder'; empty.textContent = 'Value';
  const arrow = document.createElement('span'); arrow.className = 'guavajam-choice-chevron';
  arrow.setAttribute('aria-hidden', 'true');
  arrow.append(document.querySelector('#guavajam-icon-chevron-right').content.cloneNode(true)); empty.append(arrow);
  valuesMount.append(empty);
  let keys = new Map(), chosen, valuesPicker;
  const keysProvider = provider('metadata');
  const fieldsPicker = picker(keysMount, {label: 'Field', title: 'Choose a metadata field',
    placeholder: 'Find field by prefix…', clearable: false,
    search: async request => {
      const result = await keysProvider(request);
      keys = new Map(result.items.map(item => [item.id, item]));
      return result;
    }});
  function nextMetadata(items) {
    const values = items.map(item => JSON.parse(item.id));
    const next = state.metadata.filter(item => item.key !== chosen.key);
    if (values.length) next.push({key: chosen.key, values});
    serializeMetadata(next);
    return next;
  }
  function sync() {
    const focused = selected.contains(document.activeElement) ? [...selected.querySelectorAll('button')].indexOf(document.activeElement) : -1;
    selected.replaceChildren();
    for (const item of state.metadata) for (const value of item.values) {
      const li = document.createElement('li'), remove = document.createElement('button');
      const label = item.key + ': ' + (value || '(empty string)');
      remove.type = 'button'; remove.className = 'guavajam-icon-control'; remove.setAttribute('aria-label', 'Remove ' + label); remove.title = 'Remove ' + label;
      remove.append(document.querySelector('#guavajam-icon-x').content.cloneNode(true));
      const text = document.createElement('span'); text.textContent = label; text.setAttribute('aria-hidden', 'true'); text.title = label;
      remove.addEventListener('click', () => {
        state.metadata = state.metadata.map(filter => filter === item ?
          {...item, values: item.values.filter(selected => selected !== value)} : filter).filter(item => item.values.length);
        sync(); onChange();
      }, {signal});
      li.append(remove, text); selected.append(li);
    }
    selected.hidden = !selected.childElementCount;
    if (valuesPicker) valuesPicker.setSelection((state.metadata.find(item => item.key === chosen.key)?.values || []).map(choice), {emit: false});
    if (focused >= 0) {
      const buttons = selected.querySelectorAll('button');
      (buttons[Math.min(focused, buttons.length - 1)] || valuesPicker?.trigger || fieldsPicker.trigger).focus();
    }
  }
  keysMount.addEventListener('pickerchange', () => {
    chosen = keys.get(fieldsPicker.value[0]?.id);
    if (valuesPicker) { valuesPicker.destroy(); live.delete(valuesPicker); } valuesMount.replaceChildren();
    if (!chosen) { valuesMount.append(empty); valuesPicker = undefined; return; }
    valuesPicker = picker(valuesMount, {label: 'Value', title: 'Filter by ' + chosen.key,
      placeholder: 'Find value by prefix…', multiple: true,
      initialSelection: (state.metadata.find(item => item.key === chosen.key)?.values || []).map(choice),
      search: request => optionProvider(chosen.values, loaded.url, identity)(request),
      validate: items => nextMetadata(items)});
  }, {signal});
  valuesMount.addEventListener('pickerchange', () => {
    state.metadata = nextMetadata(valuesPicker.value); sync(); onChange();
  }, {signal});
  form.addEventListener('guavajam-facets-change', sync, {signal});
  form.addEventListener('guavajam-metadata-change', sync, {signal});
  signal.addEventListener('abort', () => panel.remove(), {once: true});
  sync();
}
