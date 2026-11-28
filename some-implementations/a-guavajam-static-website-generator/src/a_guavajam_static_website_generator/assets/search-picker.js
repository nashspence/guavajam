/**
 * SearchPicker — a dependency-free, light-DOM, adaptive searchable filter.
 * Requires HTMLDialogElement. Desktop uses the Popover API if supported.
 * Search provider returns one bounded page: {items,total,nextCursor,previousCursor}.
 * Item: {id: string|number, label: string, count?: number}.
 */
let sequence = 0;
const modalOwners = new Set();
let pageLock;
function lockPage(owner) {
  if (modalOwners.has(owner)) return;
  if (!modalOwners.size) {
    const root=document.documentElement, body=document.body;
    pageLock={x:scrollX,y:scrollY,root:root.getAttribute('style'),body:body.getAttribute('style')};
    root.style.scrollbarGutter='stable';root.style.overflow='hidden';root.style.overscrollBehavior='none';
    body.style.position='fixed';body.style.top=-pageLock.y+'px';body.style.left='0';body.style.right='0';
    body.style.width='100%';body.style.overscrollBehavior='none';
  }
  modalOwners.add(owner);
}
function unlockPage(owner) {
  if (!modalOwners.delete(owner) || modalOwners.size) return;
  const restore=(node,value)=>value===null?node.removeAttribute('style'):node.setAttribute('style',value);
  const saved=pageLock;pageLock=null;
  restore(document.documentElement,saved.root);restore(document.body,saved.body);
  window.scrollTo({left:saved.x,top:saved.y,behavior:'instant'});
}
function canScroll(target, panel, dx, dy) {
  const horizontal=Math.abs(dx)>Math.abs(dy), delta=horizontal?dx:dy;
  for (let node=target instanceof Element?target:target.parentElement;node;node=node.parentElement) {
    const css=getComputedStyle(node), extent=horizontal?node.scrollWidth-node.clientWidth:node.scrollHeight-node.clientHeight;
    const offset=horizontal?node.scrollLeft:node.scrollTop;
    if (/(auto|scroll)/.test(horizontal?css.overflowX:css.overflowY) && extent>1 &&
        (delta<0?offset>0:offset<extent-1)) return true;
    if (node===panel) break;
  }
  return false;
}
const artwork = name => document.querySelector('#guavajam-icon-' + name).innerHTML;
const icons = {down: '<span class="sp-down">' + artwork('chevron-right') + '</span>',
  close: artwork('x'), search: artwork('search'), check: '<span class="sp-check">' + artwork('check') + '</span>'};
const clamp = (value, min, max) => Math.max(min, Math.min(value, max));
const normalize = item => {
  if (!item || !['string', 'number'].includes(typeof item.id) || String(item.id) === '' || typeof item.label !== 'string' || !item.label.trim()) {
    throw new TypeError('Each picker item needs a nonempty id and label.');
  }
  return { id: String(item.id), label: item.label, ...(Number.isFinite(item.count) && item.count >= 0 ? {count: item.count} : {}) };
};
const copyItems = items => items.map(item => ({...item}));

// Adapted from the user-supplied SearchPicker interaction prototype.
export class SearchPicker {
  constructor(mount, options = {}) {
    if (!(mount instanceof HTMLElement)) throw new TypeError('SearchPicker needs an HTML mount element.');
    if (mount.childElementCount || mount.textContent.trim()) throw new Error('Use an empty mount element.');
    if (typeof options.search !== 'function') throw new TypeError('Provide a search function.');
    if (!window.HTMLDialogElement || !HTMLDialogElement.prototype.showModal) throw new Error('This browser does not support native dialogs.');
    this.mount = mount;
    this.options = {
      label: 'Tag', title: null, placeholder: 'Find a tag…', multiple: false, icon: 'list-filter',
      pageSize: 32, debounce: 180, focusSearch: true,
      mobileQuery: '(max-width: 640px), (pointer: coarse) and (max-width: 950px)',
      initialSelection: [], ...options
    };
    if (!Number.isInteger(this.options.pageSize) || this.options.pageSize < 1 || this.options.pageSize > 32) throw new RangeError('pageSize must be 1–32.');
    this.options.debounce = Math.max(0, Number(this.options.debounce) || 0);
    this.selected = new Map();
    this.items = []; this.selectedOffset = 0;
    this.nextCursor = this.previousCursor = this.cursor = null; this.total = 0;
    this.query = '';
    this.view = 'all';
    this.mode = null;
    this.controller = null;
    this.version = 0;
    this.pending = false;
    this.error = null;
    this.timer = null;
    this.composing = false;
    this.frame = 0;
    this.events = new AbortController();
    this.media = matchMedia(this.options.mobileQuery);
    let id;
    do { id = `sp-${++sequence}`; } while (document.getElementById(`${id}-panel`));
    this.id = id;
    this.build();
    this.setSelection(this.options.initialSelection, {emit: false});
    this.bind();
  }

  build() {
    const id = this.id;
    this.mount.classList.add('sp-root');
    // Only fixed, internal strings are interpolated here. Provider text is always assigned with textContent.
    this.mount.innerHTML = `
      <div class="sp-trigger-group">
        <button type="button" class="sp-trigger" aria-haspopup="dialog" aria-expanded="false" aria-controls="${id}-panel">
          ${artwork(this.options.icon)}<span class="sp-trigger-label"></span><span class="sp-trigger-value" hidden></span>${icons.down}
        </button>
        <button type="button" class="sp-clear" hidden>${icons.close}</button>
      </div>
      <dialog class="sp-panel" id="${id}-panel" aria-labelledby="${id}-title">
        <div class="sp-head">
          <div class="sp-titlebar"><h2 class="sp-title" id="${id}-title"></h2><button type="button" class="sp-close">${icons.close}</button></div>
          <label class="sp-sr" for="${id}-search"></label>
          <div class="sp-searchbox">${icons.search}<input class="sp-search" id="${id}-search" type="search" autocomplete="off" autocapitalize="none" spellcheck="false" enterkeyhint="search" aria-describedby="${id}-hint"></div>
          <p class="sp-sr" id="${id}-hint">Type to search. Use Tab or Down Arrow to reach the results.</p>
          <div class="sp-views" hidden><button class="sp-view sp-all" type="button" aria-pressed="true">${icons.check}<span>All</span></button><button class="sp-view sp-selected" type="button" aria-pressed="false">${icons.check}<span class="sp-selected-count">Selected (0)</span></button></div>
          <p class="sp-status" role="status" aria-atomic="true"></p>
        </div>
        <div class="sp-scroll">
          <ul class="sp-list" role="list" aria-label="Matching options"></ul>
          <button type="button" class="sp-retry" hidden>Retry</button>
          <nav class="sp-pages" aria-label="Option pages"><button type="button" class="sp-prev" aria-label="Previous options"></button><span class="sp-page-status"></span><button type="button" class="sp-next" aria-label="Next options"></button></nav>
        </div>
        <div class="sp-foot" hidden><span class="sp-foot-note"></span><button class="sp-done" type="button">${icons.check}<span>Done</span></button></div>
      </dialog>`;
    const $ = selector => this.mount.querySelector(selector);
    this.triggerGroup = $('.sp-trigger-group');
    this.trigger = $('.sp-trigger');
    this.triggerLabel = $('.sp-trigger-label');
    this.triggerValue = $('.sp-trigger-value');
    this.clearButton = $('.sp-clear');
    this.panel = $('.sp-panel');
    this.title = $('.sp-title');
    this.closeButton = $('.sp-close');
    this.input = $('.sp-search');
    this.views = $('.sp-views');
    this.allButton = $('.sp-all');
    this.selectedButton = $('.sp-selected');
    this.status = $('.sp-status');
    this.scroll = $('.sp-scroll');
    this.list = $('.sp-list');
    this.retryButton = $('.sp-retry');
    this.prevButton = $('.sp-prev'); this.nextButton = $('.sp-next'); this.pageStatus = $('.sp-page-status');
    this.prevButton.innerHTML = artwork('arrow-left'); this.nextButton.innerHTML = artwork('arrow-right');
    this.foot = $('.sp-foot');
    this.footNote = $('.sp-foot-note');
    this.doneButton = $('.sp-done');
    this.title.textContent = this.options.title || `Filter by ${this.options.label.toLocaleLowerCase()}`;
    this.triggerLabel.textContent = this.options.label;
    this.clearButton.setAttribute('aria-label', `Clear ${this.options.label.toLocaleLowerCase()} filter`);
    this.closeButton.setAttribute('aria-label', `Close ${this.title.textContent.toLocaleLowerCase()} picker`);
    this.input.placeholder = this.options.placeholder; this.input.maxLength = 128;
    $(`label[for="${id}-search"]`).textContent = `Search ${this.options.label.toLocaleLowerCase()} options`;
    this.views.hidden = this.foot.hidden = !this.options.multiple;
    if (this.options.focusSearch) this.input.autofocus = true;
    else this.closeButton.autofocus = true;
  }

  bind() {
    const on = (node, type, fn, opts = {}) => node?.addEventListener(type, fn, {...opts, signal: this.events.signal});
    on(this.trigger, 'click', event => { event.preventDefault(); this.mode ? this.close() : this.open(); });
    on(this.clearButton, 'click', () => { if (this.isOpen) this.close({restoreFocus: false}); this.clear(); this.trigger.focus({preventScroll: true}); });
    on(this.closeButton, 'click', () => this.close());
    on(this.doneButton, 'click', () => this.close());
    on(this.input, 'compositionstart', () => { this.composing = true; this.cancelRequest(); });
    on(this.input, 'compositionend', () => { this.composing = false; this.startQuery(); });
    on(this.input, 'input', event => { if (!this.composing && !event.isComposing) this.startQuery(); });
    on(this.allButton, 'click', () => this.switchView('all'));
    on(this.selectedButton, 'click', () => this.switchView('selected'));
    on(this.retryButton, 'click', () => { if (!this.pending && this.error) this.fetchPage(this.error.cursor, {focusNew: true}); });
    on(this.prevButton, 'click', () => { if (!this.pending && this.previousCursor !== null) this.fetchPage(this.previousCursor, {focusNew: true}); });
    on(this.nextButton, 'click', () => { if (!this.pending && this.nextCursor !== null) this.fetchPage(this.nextCursor, {focusNew: true}); });
    on(this.panel, 'keydown', event => this.keydown(event));
    let touch;
    on(document,'touchstart',event=>{
      touch=this.mode==='modal'&&event.touches.length===1?{x:event.touches[0].clientX,y:event.touches[0].clientY}:null;
    },{passive:true});
    on(document,'touchmove',event=>{
      if (this.mode!=='modal'||!touch||event.touches.length!==1) return;
      const point=event.touches[0],dx=touch.x-point.clientX,dy=touch.y-point.clientY;
      touch={x:point.clientX,y:point.clientY};
      // Preserve native caret interaction and multi-touch pinch zoom.
      if (event.target.closest?.('input,textarea,[contenteditable=true]')) return;
      if (!this.panel.contains(event.target)||!canScroll(event.target,this.panel,dx,dy)) event.preventDefault();
    },{passive:false});
    on(document,'wheel',event=>{
      if (this.mode==='modal'&&!event.ctrlKey&&
          (!this.panel.contains(event.target)||!canScroll(event.target,this.panel,event.deltaX,event.deltaY))) event.preventDefault();
    },{passive:false});
    on(this.panel, 'cancel', event => { event.preventDefault(); this.close(); });
    // Native Escape, outside-click dismissal, or another auto popover can hide the panel.
    on(this.panel, 'beforetoggle', event => {
      if (this.mode === 'popover' && event.newState === 'closed') this.finishClose();
    });
    on(this.panel, 'toggle', () => {
      // Fallback for implementations without a useful beforetoggle event.
      if (this.mode === 'popover' && !this.panel.matches(':popover-open')) this.finishClose();
    });
    // A nonmodal picker should not obscure focus when the user tabs to the rest of the page.
    on(document, 'focusin', event => {
      if (this.mode === 'popover' && !this.panel.contains(event.target) && !this.triggerGroup.contains(event.target)) this.close({restoreFocus: false});
    });
    on(this.panel, 'close', () => {
      if (this.mode === 'modal' && !this.panel.open) this.finishClose();
    });
    // One lifetime listener set; geometry updates only while this picker is open.
    on(window, 'resize', () => this.schedulePosition());
    on(window, 'scroll', () => this.schedulePosition(), {capture: true, passive: true});
    on(window.visualViewport, 'resize', () => this.schedulePosition());
    on(window.visualViewport, 'scroll', () => this.schedulePosition(), {passive: true});
  }

  get value() { return copyItems([...this.selected.values()]); }
  get isOpen() { return this.mode !== null; }

  setSelection(items, {emit = true} = {}) {
    if (!Array.isArray(items) || items.length > 64) throw new TypeError('Select at most 64 choices.');
    this.options.validate?.(items);
    const next = new Map();
    for (const raw of items) {
      const item = normalize(raw);
      if (!this.options.multiple && next.size && !next.has(item.id)) throw new RangeError('Single selection accepts one item.');
      next.set(item.id, item);
    }
    const changed = JSON.stringify(this.value) !== JSON.stringify([...next.values()]);
    this.selected = next;
    this.syncSelectionUI();
    if (this.isOpen && this.view === 'selected') this.renderSelected();
    if (changed && emit) this.emitChange();
  }

  clear() { this.setSelection([]); }

  emitChange() {
    this.mount.dispatchEvent(new CustomEvent('pickerchange', {bubbles: true, detail: {items: this.value, ids: [...this.selected.keys()]}}));
  }

  syncSelectionUI() {
    const n = this.selected.size;
    const label = this.options.label;
    const active = this.value;
    this.triggerGroup.toggleAttribute('data-active', n > 0);
    this.clearButton.hidden = n === 0 || this.options.clearable === false;
    this.triggerLabel.textContent = n && !this.options.multiple ? label + ': ' + active[0].label : label;
    this.triggerValue.hidden = n === 0 || !this.options.multiple;
    this.triggerValue.textContent = n && this.options.multiple ? '(' + n + ')' : '';
    this.trigger.title = n ? `${label}: ${active.map(item => item.label).join(', ')}` : (this.options.title || `Filter by ${label.toLocaleLowerCase()}`);
    this.trigger.setAttribute('aria-label', n ? (this.options.multiple ? `${label}, ${n} selected` : `${label}, ${active[0].label} selected`) : (this.options.title || `Filter by ${label.toLocaleLowerCase()}`));
    this.selectedButton.querySelector('.sp-selected-count').textContent = `Selected (${n})`;
    this.footNote.textContent = `${n} selected · applied immediately`;
    for (const row of this.list.querySelectorAll('.sp-option')) {
      const selected = this.selected.has(row.dataset.id);
      row.toggleAttribute('data-selected', selected);
      const check = row.querySelector('input[type=checkbox]');
      if (check) check.checked = selected;
      else {
        if (selected) row.setAttribute('aria-current', 'true'); else row.removeAttribute('aria-current');
        const icon = row.querySelector('.sp-check');
        if (icon) icon.toggleAttribute('hidden', !selected);
      }
    }
  }

  open() {
    if (this.isOpen) return;
    const popover = typeof this.panel.showPopover === 'function' && 'popover' in HTMLElement.prototype;
    const mobile = this.media.matches;
    this.mode = mobile || !popover ? 'modal' : 'popover';
    this.panel.dataset.mode = this.mode;
    this.panel.toggleAttribute('data-desktop-fallback', !mobile && !popover);
    this.view = 'all';
    this.query = '';
    this.input.value = '';
    this.composing = false;
    this.resetResults();
    this.updateViews();
    this.trigger.setAttribute('aria-expanded', 'true');
    if (this.mode === 'popover') {
      this.panel.setAttribute('popover', 'auto');
      // Declarative association is retained even in browsers that ignore the source option.
      this.trigger.setAttribute('popovertarget', this.panel.id);
      try { this.panel.showPopover({source: this.trigger}); }
      catch (error) {
        // Older implementations may not support the options dictionary.
        try { this.panel.showPopover(); } catch { this.finishClose(); throw error; }
      }
    } else {
      this.panel.removeAttribute('popover');
      this.trigger.removeAttribute('popovertarget');
      lockPage(this);
      try { this.panel.showModal(); } catch (error) { this.finishClose(); throw error; }
    }
    this.position();
    // Do not defer focus: iOS may only open the keyboard during the initiating user gesture.
    (this.options.focusSearch ? this.input : this.closeButton).focus({preventScroll: true});
    if (typeof ResizeObserver === 'function') {
      this.resizeObserver = new ResizeObserver(() => this.schedulePosition());
      this.resizeObserver.observe(this.trigger);
    }
    this.fetchPage(null);
  }

  close({restoreFocus = true} = {}) {
    const mode = this.mode;
    if (!mode) return;
    this.finishClose();
    if (mode === 'popover' && this.panel.matches(':popover-open')) this.panel.hidePopover();
    if (mode === 'modal' && this.panel.open) this.panel.close();
    if (restoreFocus && this.trigger.isConnected) this.trigger.focus({preventScroll: true});
  }

  finishClose() {
    this.mode = null;
    unlockPage(this);
    this.cancelRequest();
    this.trigger.setAttribute('aria-expanded', 'false');
    this.resizeObserver?.disconnect();
    this.resizeObserver = null;
    if (this.frame) cancelAnimationFrame(this.frame);
    this.frame = 0;
  }

  destroy() {
    this.close({restoreFocus: false});
    this.events.abort();
    this.mount.replaceChildren();
    this.mount.classList.remove('sp-root');
  }

  schedulePosition() {
    if (!this.mode || this.frame) return;
    this.frame = requestAnimationFrame(() => { this.frame = 0; if (this.mode) this.position(); });
  }

  position() {
    const vp = window.visualViewport;
    const layout = document.documentElement;
    const vw = Math.min(vp?.width ?? layout.clientWidth, layout.clientWidth);
    const vh = Math.min(vp?.height ?? layout.clientHeight, layout.clientHeight);
    // A dismissed keyboard can leave a stale visual-viewport offset on iOS.
    // Keep its visible rectangle inside the fixed-position layout viewport.
    const left = clamp(vp?.offsetLeft ?? 0, 0, Math.max(0, layout.clientWidth - vw));
    const top = clamp(vp?.offsetTop ?? 0, 0, Math.max(0, layout.clientHeight - vh));
    const rootFont = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
    const set = (name, value) => this.panel.style.setProperty(name, `${Math.round(value * 100) / 100}px`);
    if (this.mode === 'modal') {
      const fallback = this.panel.hasAttribute('data-desktop-fallback');
      const width = Math.max(1, Math.min(vw - 24, fallback ? 25 * rootFont : vw));
      const height = Math.max(1, Math.min(vh - 24, 35 * rootFont));
      set('--sp-vleft', left + (vw - width) / 2);
      set('--sp-vwidth', width);
      set('--sp-sheet-top', top + 12);
      set('--sp-sheet-center', top + vh / 2);
      set('--sp-sheet-height', height);
      this.panel.toggleAttribute('data-short', height < 16 * rootFont);
    } else {
      const gap = 8, margin = 12;
      const rect = this.triggerGroup.getBoundingClientRect();
      const width = Math.max(1, Math.min(23 * rootFont, vw - margin * 2));
      const below = Math.max(0, top + vh - rect.bottom - gap - margin);
      const above = Math.max(0, rect.top - top - gap - margin);
      const useBelow = below >= Math.min(26 * rootFont, vh / 2) || below >= above;
      const available = Math.max(1, useBelow ? below : above);
      const rtl = getComputedStyle(this.mount).direction === 'rtl';
      const anchorX = rtl
        ? (rect.right - width >= left + margin ? rect.right - width : rect.left)
        : (rect.left + width <= left + vw - margin ? rect.left : rect.right - width);
      set('--sp-vw', width);
      set('--sp-x', clamp(anchorX, left + margin, left + vw - width - margin));
      set('--sp-available', available);
      if (useBelow) {
        set('--sp-top', clamp(rect.bottom + gap, top + margin, top + vh - margin));
        this.panel.style.setProperty('--sp-bottom', 'auto');
      } else {
        this.panel.style.setProperty('--sp-top', 'auto');
        set('--sp-bottom', window.innerHeight - clamp(rect.top - gap, top + margin, top + vh - margin));
      }
      this.panel.toggleAttribute('data-short', available < 16 * rootFont);
    }
  }

  cancelRequest() {
    clearTimeout(this.timer);
    this.timer = null;
    this.version++;
    this.controller?.abort();
    this.controller = null;
    this.pending = false;
    this.list.removeAttribute('aria-busy');
  }

  resetResults() {
    this.cancelRequest();
    this.items = []; this.selectedOffset = 0;
    this.nextCursor = this.previousCursor = this.cursor = null; this.total = 0;
    this.error = null;
    this.list.replaceChildren();
    this.retryButton.hidden = true;
    this.retryButton.removeAttribute('aria-disabled');
    this.scroll.scrollTop = 0;
    this.status.textContent = '';
  }

  updateViews() {
    this.allButton.setAttribute('aria-pressed', String(this.view === 'all'));
    this.selectedButton.setAttribute('aria-pressed', String(this.view === 'selected'));
    this.allButton.querySelector('.sp-check').hidden=this.view!=='all';
    this.selectedButton.querySelector('.sp-check').hidden=this.view!=='selected';
    this.list.setAttribute('aria-label', this.view === 'all' ? 'Matching options' : 'Selected options');
  }

  startQuery() {
    if (!this.isOpen) return;
    this.query = this.input.value;
    this.resetResults();
    if (this.view === 'selected') { this.renderSelected(); return; }
    this.status.textContent = 'Searching…';
    this.timer = setTimeout(() => { this.timer = null; this.fetchPage(null); }, this.options.debounce);
  }

  switchView(view) {
    if (this.view === view || !this.isOpen) return;
    this.view = view;
    this.updateViews();
    this.query = this.input.value;
    this.resetResults();
    if (view === 'selected') this.renderSelected();
    else this.fetchPage(null);
  }

  async fetchPage(cursor = null, {focusNew = false} = {}) {
    if (!this.isOpen || this.pending) return;
    if (this.view === 'selected') { this.renderSelected({offset: typeof cursor === 'number' ? cursor : 0, focusNew}); return; }
    const version = ++this.version, controller = new AbortController();
    this.controller = controller; this.pending = true; this.error = null;
    this.list.setAttribute('aria-busy', 'true'); this.status.textContent = 'Searching…';
    for (const button of [this.prevButton, this.nextButton]) button.setAttribute('aria-disabled', 'true');
    const focused = document.activeElement;
    const current = () => this.isOpen && this.version === version && !controller.signal.aborted;
    try {
      const result = await this.options.search({query: this.query, cursor, limit: this.options.pageSize, signal: controller.signal});
      if (!current()) return;
      if (!result || !Array.isArray(result.items) || result.items.length > this.options.pageSize ||
          !Number.isSafeInteger(result.total) || result.total < 0) throw new TypeError('Invalid bounded option page');
      const items = result.items.map(normalize);
      if (new Set(items.map(item => item.id)).size !== items.length) throw new Error('Duplicate option identity');
      const moveFocus = focusNew && focused === document.activeElement &&
        [this.prevButton, this.nextButton, this.retryButton].includes(focused);
      this.cursor = cursor; this.items = items; this.total = result.total;
      this.nextCursor = result.nextCursor ?? null; this.previousCursor = result.previousCursor ?? null;
      this.list.replaceChildren(); const first = this.appendRows(items); this.finishPage();
      if (moveFocus) (first || this.input).focus();
    } catch (error) {
      if (!current()) return;
      this.pending = false; this.list.removeAttribute('aria-busy'); this.error = {cursor};
      this.status.textContent = 'Could not load options. Try again.';
      this.retryButton.hidden = false; this.retryButton.textContent = 'Retry';
      for (const button of [this.prevButton, this.nextButton]) button.setAttribute('aria-disabled', 'true');
      this.mount.dispatchEvent(new CustomEvent('pickererror', {bubbles: true, detail: {error, query: this.query}}));
    } finally { if (this.version === version) this.controller = null; }
  }

  finishPage() {
    this.pending = false; this.error = null; this.list.removeAttribute('aria-busy'); this.retryButton.hidden = true;
    this.prevButton.disabled = this.previousCursor === null; this.nextButton.disabled = this.nextCursor === null;
    for (const button of [this.prevButton, this.nextButton]) button.removeAttribute('aria-disabled');
    this.status.textContent = this.total ? this.total + (this.total === 1 ? ' choice' : ' choices') : 'No matching choices.';
    this.pageStatus.textContent = this.items.length + ' shown';
    this.syncSelectionUI();
  }

  renderSelected({offset = this.selectedOffset || 0, focusNew = false} = {}) {
    const oldFocus = this.list.contains(document.activeElement) ? document.activeElement : null;
    const oldId = oldFocus?.closest('.sp-option')?.dataset.id;
    const oldIndex = this.items.findIndex(item => item.id === oldId);
    const moveFocus = focusNew && [this.prevButton, this.nextButton].includes(document.activeElement);
    const query = this.query.toLowerCase();
    const matches = this.value.filter(item => item.label.toLowerCase().startsWith(query));
    offset = Math.min(offset, Math.max(0, Math.ceil(matches.length / this.options.pageSize) - 1) * this.options.pageSize);
    this.selectedOffset = offset; this.items = matches.slice(offset, offset + this.options.pageSize); this.total = matches.length;
    this.previousCursor = offset ? offset - this.options.pageSize : null;
    this.nextCursor = offset + this.items.length < matches.length ? offset + this.options.pageSize : null;
    this.list.replaceChildren(); const first = this.appendRows(this.items); this.finishPage();
    if (oldFocus) {
      const controls = this.optionControls(), same = this.items.findIndex(item => item.id === oldId);
      (controls[same >= 0 ? same : Math.min(oldIndex, controls.length - 1)] || this.input).focus();
    } else if (moveFocus) (first || this.input).focus();
  }

  appendRows(items) {
    const fragment = document.createDocumentFragment();
    let first = null;
    for (const item of items) {
      const li = document.createElement('li'); li.className = 'sp-item';
      const row = document.createElement(this.options.multiple ? 'label' : 'button');
      row.className = 'sp-option'; row.dataset.id = item.id;
      let control = row;
      if (this.options.multiple) {
        control = document.createElement('input'); control.type = 'checkbox';
        row.append(control);
        control.addEventListener('change', () => this.choose(item, control.checked));
      } else {
        row.type = 'button';
        row.addEventListener('click', () => this.choose(item, true));
      }
      const name = document.createElement('span'); name.className = 'sp-name'; name.textContent = item.label; name.title = item.label;
      row.append(name);
      if (item.count !== undefined) {
        const count = document.createElement('span'); count.className = 'sp-count'; count.textContent = new Intl.NumberFormat().format(item.count); count.setAttribute('aria-hidden', 'true');
        const spoken = document.createElement('span'); spoken.className = 'sp-sr'; spoken.textContent = `, ${count.textContent} ${item.count === 1 ? 'result' : 'results'}`;
        row.append(count, spoken);
      }
      if (!this.options.multiple) row.insertAdjacentHTML('beforeend', icons.check);
      li.append(row); fragment.append(li);
      if (!first) first = control;
    }
    this.list.append(fragment);
    return first;
  }

  choose(item, checked) {
    const next = this.options.multiple ? new Map(this.selected) : new Map();
    if (checked) next.set(item.id, item); else next.delete(item.id);
    try { this.setSelection([...next.values()], {emit: false}); }
    catch (error) { this.status.textContent = error.message; this.syncSelectionUI(); return; }
    if (!this.options.multiple) this.close();
    this.emitChange();
  }

  optionControls() { return [...this.list.querySelectorAll('button.sp-option, .sp-option input[type="checkbox"]')]; }
  focusLastOrSearch() { (this.optionControls().at(-1) || this.input).focus(); }

  keydown(event) {
    if (event.isComposing || this.composing || event.keyCode === 229) return;
    if (event.key === 'Escape') {
      event.preventDefault(); event.stopPropagation(); this.close(); return;
    }
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const controls = this.optionControls();
    const index = controls.indexOf(event.target);
    if (event.target === this.input) {
      if (['ArrowDown', 'ArrowUp', 'Enter'].includes(event.key)) {
        // Enter moves to results rather than implicitly selecting a filter or submitting a parent form.
        event.preventDefault();
        const target = event.key === 'ArrowUp' ? controls.at(-1) : controls[0];
        (target || (!this.retryButton.hidden ? this.retryButton : null))?.focus();
      }
      return;
    }
    if (index >= 0) {
      const target = event.key === 'ArrowDown' ? controls[index + 1] || (!this.retryButton.hidden ? this.retryButton : controls[index])
        : event.key === 'ArrowUp' ? controls[index - 1] || this.input
        : event.key === 'Home' ? controls[0] : event.key === 'End' ? controls.at(-1) : null;
      if (target) { event.preventDefault(); target.focus(); }
    } else if (event.target === this.retryButton && event.key === 'ArrowUp') {
      event.preventDefault(); this.focusLastOrSearch();
    }
  }
}
