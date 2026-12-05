/* Progressive enhancement: every work remains reachable when JavaScript/WASM fails. */
const form = document.querySelector('#guavajam-search');
if (form) (async () => {
  const {readMetadataURL, writeMetadataURL, serializeMetadata, createTypingGate} = await import(
    new URL('search-state.js', new URL(form.dataset.worker, document.baseURI)));
  const work = form.dataset.scope !== 'collection';
  const provisional = form.dataset.preview === 'true';
  const versionLabel = position => provisional ? 'Draft' : 'v' + (position + 1);
  let scope = form.dataset.scope, generation, workerEpoch = 0, routingController;
  const results = document.querySelector('#guavajam-search-results');
  const fallback = document.querySelector('#guavajam-static-section') || document.querySelector('#guavajam-static-list');
  const summary = document.querySelector('#guavajam-search-status');
  const input = form.querySelector('input[name="q"]');
  const keyword = form.querySelector('select[name="keyword"]');
  const subject = form.querySelector('select[name="subject"]');
  const sort = form.querySelector('select[name="sort"]');
  const kind = form.querySelector('[name="kind"]');
  const edition = form.querySelector('[name="edition"]');
  const documentFilter = form.querySelector('[name="document"]');
  const supportingFilter = form.querySelector('[name="supporting"]');
  const disclosure = document.querySelector('#guavajam-index-search');
  const toggle = document.querySelector('#guavajam-search-toggle');
  const spinner = document.querySelector('#guavajam-search-spinner');
  const progressStatus = document.querySelector('#guavajam-search-progress-status');
  let highlights = new Map();
  const facetOrder = new WeakMap();
  let facetPosition;
  // Later input takes precedence over the position of an earlier facet tap.
  const releaseFacetPosition = () => { if (facetPosition) facetPosition.cancelled = true; };
  for (const name of ['pointerdown', 'touchstart', 'wheel', 'keydown'])
    window.addEventListener(name, releaseFacetPosition, {capture: true, passive: true});
  window.addEventListener('resize', releaseFacetPosition, {passive: true});
  const listing = document.querySelector('#guavajam-search-listing');
  const directory = form.dataset.directory || '';
  const dedicated = directory === 'passages';
  const databaseDownload = document.querySelector('#guavajam-search-download');
  const nativeHref = databaseDownload?.getAttribute('href');
  const divider = document.querySelector('.guavajam-list-divider');
  // A non-JS page never exposes an unusable search form. JavaScript reveals
  // only the heading icon; a deliberate search initializes its selected corpus.
  const reload = document.createElement('button');
  reload.id = 'guavajam-search-reload';
  reload.type = 'button';
  reload.textContent = 'Reload page';
  reload.hidden = true;
  reload.addEventListener('click', () => location.reload());
  disclosure.prepend(reload);
  const back = document.querySelector('#guavajam-search-prev');
  const next = document.querySelector('#guavajam-search-next');
  const pageLabel = document.querySelector('#guavajam-search-page');
  const pagination = pageLabel.closest('nav');
  const worksHeading = document.querySelector('#guavajam-works-heading');
  // The result list follows the revealed controls. Focus it after paging so
  // Tab continues into results rather than returning to the query form.
  results.tabIndex = -1;
  if (worksHeading) results.setAttribute('aria-labelledby', worksHeading.id);
  const staticStatus = summary.textContent;
  const failure = document.createElement('p');
  failure.id = 'guavajam-search-message'; failure.className = 'guavajam-search-help';
  failure.setAttribute('role', 'status'); failure.hidden = true; disclosure.append(failure);
  let activeQuery, queuedQuery;
  let worker, ready = false, loading = false, initialized = false, page = 1, sequence = 0, attempts = 0;
  let executed = false, preparation;
  const typing = createTypingGate(() => {
    if (ready && executed && scope !== 'history') request(navigationMethod);
  });
  const initial = new URL(document.URL).searchParams;

  function settled() {
    spinner.hidden = true;
    progressStatus.textContent = '';
    failure.hidden = true;
    form.removeAttribute('aria-busy');
    if (document.activeElement === cancelButton) input.focus();
    cancelButton.hidden = true;
  }

  function unavailable() {
    cancelPreparation();
    facetPosition = undefined;
    const focused = document.activeElement;
    const lostFocus = document.hasFocus() && (results.contains(focused) || pagination.contains(focused) ||
      fallback?.contains(focused) && focused.matches('button.guavajam-facet-type'));
    typing.compose(false);
    ready = false;
    loading = false;
    settled();
    worker?.terminate(); worker = undefined; workerEpoch++; routingController?.abort();
    activeQuery = queuedQuery = undefined;
    disclosure.hidden = false; toggle.setAttribute('aria-expanded', 'true');
    if (listing) listing.hidden = false;
    summary.textContent = staticStatus;
    failure.hidden = false;
    failure.textContent = 'Search is incomplete. Download the database or retry to run it again.';
    retryButton.hidden = false;
    reload.hidden = false;
    if (fallback) fallback.hidden = false;
    if (dedicated) divider.hidden = true;
    results.hidden = true;
    results.removeAttribute('aria-busy');
    back.disabled = next.disabled = true;
    pageLabel.textContent = '';
    pagination.hidden = true;
    if (lostFocus) toggle.focus();
  }

  function option(select, item) {
    const node = document.createElement('option');
    node.value = item.key;
    node.textContent = `${item.name} (${item.total})`;
    node.dataset.generated = 'true'; node.dataset.label = item.name;
    select.append(node);
  }

  function facetButton(kind, key, label, field = '') {
    const facet = document.createElement('span');
    facet.className = 'guavajam-facet guavajam-' + (kind === 'keyword' ? 'tag' : kind === 'subject' ? 'subject' : 'metadata');
    facet.dataset.facet = kind; facet.dataset.value = key;
    const button = document.createElement('button');
    button.type = 'button'; button.className = 'guavajam-facet-type';
    button.dataset.facet = kind; button.dataset.value = key;
    if (kind === 'metadata') facet.dataset.field = button.dataset.field = field;
    button.setAttribute('aria-pressed', 'false');
    button.textContent = kind === 'metadata' ? field : kind === 'keyword' ? 'Tag' : 'Subject';
    button.setAttribute('aria-label', 'Filter by ' + button.textContent + ': ' + label);
    facet.title = button.textContent + ': ' + label;
    const value = document.createElement('span'); value.className = 'guavajam-facet-value'; appendText(value, label);
    facet.append(button, document.createTextNode(' '), value);
    return facet;
  }

  function promoteStaticFacets() {
    for (const span of (fallback?.querySelectorAll('span.guavajam-facet[data-facet][data-value]') || [])) {
      if (span.querySelector('button')) continue;
      const type = span.dataset.facet;
      if (!['keyword', 'subject', 'metadata'].includes(type)) continue;
      const label = span.querySelector('.guavajam-facet-value').textContent;
      span.replaceWith(facetButton(type, span.dataset.value, label, span.dataset.field));
    }
    updateFacetSelection();
  }

  function facetSelection(event) {
    const button = event.target.closest('button.guavajam-facet-type[data-facet][data-value]');
    if (!button) return;
    const record = button.closest('article')?.querySelector('h3 a[href]')?.href;
    const position = event.detail > 0 && record ? {record, kind: button.dataset.facet,
      field: button.dataset.field || '', value: button.dataset.value,
      top: button.getBoundingClientRect().top, source: button} : undefined;
    if (button.dataset.facet === 'metadata') {
      const next = facetState.metadata.map(item => ({key: item.key, values: [...item.values]}));
      let filter = next.find(item => item.key === button.dataset.field);
      if (!filter) { filter = {key: button.dataset.field, values: []}; next.push(filter); }
      const value = button.dataset.value;
      filter.values = filter.values.includes(value) ? filter.values.filter(item => item !== value) : [...filter.values, value];
      const selected = next.filter(item => item.values.length);
      try { serializeMetadata(selected); }
      catch (error) {
        disclosure.hidden = false; toggle.setAttribute('aria-expanded', 'true');
        failure.textContent = error.message; failure.hidden = false; return;
      }
      facetState.metadata = selected;
      form.dispatchEvent(new Event('guavajam-metadata-change'));
    } else {
      const select = button.dataset.facet === 'keyword' ? keyword : subject;
      if (!select) return;
      if (![...select.options].some(option => option.value === button.dataset.value))
        option(select, {key: button.dataset.value, name: button.closest('.guavajam-facet').querySelector('.guavajam-facet-value').textContent, total: 1});
      select.value = select.value === button.dataset.value ? '' : button.dataset.value;
    }
    facetPosition = position;
    updateFacetSelection(); alignFacetPosition(button, position); execute();
  }
  fallback?.addEventListener('click', facetSelection);
  results.addEventListener('click', facetSelection);

  function alignFacetPosition(node, position = facetPosition) {
    if (!position || position.cancelled || !node?.isConnected || !node.getClientRects().length) return;
    const delta = node.getBoundingClientRect().top - position.top;
    // The browser naturally clamps this to the new document's scroll range.
    if (Math.abs(delta) > .5) window.scrollBy({top: delta, left: 0, behavior: 'instant'});
  }

  function updateFacetSelection() {
    for (const button of document.querySelectorAll('button.guavajam-facet-type')) {
      const selected = button.dataset.facet === 'metadata' ?
        facetState.metadata.some(item => item.key === button.dataset.field && item.values.includes(button.dataset.value)) :
        (button.dataset.facet === 'keyword' ? keyword : subject)?.value === button.dataset.value;
      button.setAttribute('aria-pressed', String(selected));
    }
    // Keep the original order within each group, including after deselection.
    // Move DOM nodes so keyboard and reading order match the visible lane.
    for (const line of document.querySelectorAll('.guavajam-facets')) {
      const nodes = [...line.children], focused = document.activeElement;
      nodes.forEach((node, index) => { if (!facetOrder.has(node)) facetOrder.set(node, index); });
      const selected = node => !!node.querySelector('button[aria-pressed="true"]');
      const ordered = [...nodes].sort((a, b) => Number(selected(b)) - Number(selected(a)) || facetOrder.get(a) - facetOrder.get(b));
      if (ordered.some((node, index) => node !== nodes[index])) {
        ordered.forEach((node, index) => { if (line.children[index] !== node) line.insertBefore(node, line.children[index]); });
        if (line.contains(focused)) focused.focus({preventScroll: true});
        line.scrollLeft = 0;
      }
    }
    form.dispatchEvent(new Event('guavajam-facets-change'));
  }

  function documentFacets(fields) {
    const line = document.createElement('p');
    line.className = 'guavajam-facets guavajam-scrollline'; line.tabIndex = 0;
    line.setAttribute('aria-label', 'Document metadata');
    for (const [field, value] of fields) {
      const values = Array.isArray(value) ? value : [value];
      for (const literal of values) line.append(facetButton('metadata', literal, literal || '(empty string)', field));
      if (!values.length) {
        const chip = document.createElement('span'); chip.className = 'guavajam-facet'; chip.title = field + ': []';
        const name = document.createElement('span'); name.className = 'guavajam-facet-type'; name.textContent = field;
        const text = document.createElement('span'); text.className = 'guavajam-facet-value'; text.textContent = '[]';
        chip.append(name, document.createTextNode(' '), text); line.append(chip);
      }
    }
    return line;
  }

  function workURL(value) {
    return new URL(value, new URL(form.dataset.root || './', document.baseURI)).href;
  }

  // A collection's paged HTML lives under page/N.html, while SQLite URLs
  // remain relative to the collection root. Preserve root-page link shapes.
  function collectionURL(value) {
    return (form.dataset.root || '') + value;
  }

  function recordLink(href, label, iconName = 'history') {
    const a = document.createElement('a');
    a.className = 'guavajam-record-link';
    a.href = href;
    a.setAttribute('aria-label', label);
    a.title = label;
    a.append(document.querySelector('#guavajam-icon-' + iconName).content.cloneNode(true));
    return a;
  }

  function appendMarked(target, marked) {
    let buffer = '', matching = false;
    const flush = () => {
      if (!buffer) return;
      if (matching) { const mark = document.createElement('mark'); mark.textContent = buffer; target.append(mark); }
      else target.append(document.createTextNode(buffer));
      buffer = '';
    };
    for (const char of marked) {
      if (char === '\uE000') { flush(); matching = true; }
      else if (char === '\uE001') { flush(); matching = false; }
      else buffer += char;
    }
    flush();
  }

  function appendText(target, value) {
    const text = String(value), marked = highlights.get(text);
    // Literal marker characters in source text must remain literal too.
    if (marked && marked.replace(/[\uE000\uE001]/g, '') === text) appendMarked(target, marked);
    else target.append(document.createTextNode(text));
  }

  function captionLink(href, text, highlight = true) {
    const wrapper = document.createElement('span');
    wrapper.className = 'guavajam-icon-label';
    const link = document.createElement('a');
    link.href = href; link.className = 'guavajam-icon-control';
    link.setAttribute('aria-label', text); link.title = text;
    link.append(document.querySelector('#guavajam-icon-link').content.cloneNode(true));
    const caption = document.createElement('span'); caption.className = 'guavajam-link-label';
    caption.setAttribute('aria-hidden', 'true');
    if (highlight) appendText(caption, text);
    else caption.textContent = text;
    wrapper.append(link, caption);
    return wrapper;
  }

  function matchedExcerpt(row) {
    // FTS5 snippet() surrounds matched source tokens with private-use markers.
    // Never insert database text as HTML; create native marked text nodes.
    // Long source tokens can push the first native FTS marker beyond 320
    // characters. Center the bounded window on that marker, never on a new
    // JavaScript word search. Keep Unicode code points intact.
    const text = String(row.excerpt), first = text.indexOf('\uE000');
    if (first < 0) return null;
    let start = Math.max(0, first - 80);
    // Slice a bounded number of UTF-16 units without splitting a surrogate pair.
    if (start && /[\uDC00-\uDFFF]/.test(text[start])) start--;
    let end = Math.min(text.length, start + 320);
    if (end < text.length && /[\uDC00-\uDFFF]/.test(text[end])) end--;
    const excerpt = text.slice(start, end);
    const container = document.createElement('div'); container.className = 'guavajam-search-excerpt';
    const label = document.createElement('p'); label.className = 'guavajam-excerpt-label';
    const labels = {title: 'Title match', authors: 'Author match', abstract: 'Description match',
      labels: 'Tag or subject match', git: 'Publication metadata match', name: 'Version name match', message: 'Commit message match'};
    const reason = row.excerpt_context === 'passage' ? 'Passage match' :
      row.excerpt_context === 'document' ? 'Document text match' : labels[row.excerpt_field];
    if (row.hit_url) label.append(captionLink(work ? workURL(row.hit_url) : collectionURL(row.hit_url), reason, false));
    else {
      const caption = document.createElement('span'); caption.className = 'guavajam-link-label';
      caption.textContent = reason; label.append(caption);
    }
    const source = document.createElement('p'); source.className = 'guavajam-match-source';
    source.textContent = [Number.isSafeInteger(row.match_position) ? versionLabel(row.match_position) : '',
      row.match_document || ''].filter(Boolean).join(' · ');
    const quote = document.createElement(row.excerpt_context === 'metadata' ? 'p' : 'blockquote');
    if (start) quote.append(document.createTextNode('…'));
    quote.className = 'guavajam-passage-excerpt';
    appendMarked(quote, excerpt);
    if (end < text.length) quote.append(document.createTextNode('…'));
    container.append(label);
    if (source.textContent) container.append(source);
    container.append(quote);
    return container;
  }

  function renderRows({id, rows, total, page: current, pageSize, kind: resultKind, highlights: matched = []}) {
    const position = facetPosition?.id === id ? facetPosition : undefined;
    highlights = new Map(matched);
    const focused = document.activeElement;
    const lostFocus = document.hasFocus() &&
      (results.contains(focused) || fallback?.contains(focused) || pagination.contains(focused));
    results.replaceChildren();
    for (const row of rows) {
      const li = document.createElement('li');
      const article = document.createElement('article');
      const heading = document.createElement('h3');
      const href = work ? workURL(row.url) :
        collectionURL(row.path + (row.latest_revision ? '/editions/' + row.latest_revision + '/read/index.html' : '/index.html'));
      heading.className = 'guavajam-scrollline'; heading.tabIndex = 0;
      heading.append(captionLink(href, row.title));

      article.append(heading);
      if (!work) {
        const byline = document.createElement('p');
        byline.className = 'guavajam-byline guavajam-scrollline';
        byline.tabIndex = 0;
        byline.setAttribute('aria-label', 'Work date and authors');
        byline.append(recordLink(collectionURL(row.path + '/index.html'), row.title + ' work page'),
          document.createTextNode(' '));
        if (row.latest_published) {
          const date = document.createElement('time');
          date.dateTime = row.latest_published;
          appendText(date, row.latest_published);
          byline.append(date);
        }
        if (row.authors) {
          if (row.latest_published) byline.append(document.createTextNode(' · '));
          appendText(byline, row.authors);
        }
        article.append(byline);
        const tags = JSON.parse(row.keywords_json || '[]');
        const subjects = JSON.parse(row.subjects_json || '[]');
        if (tags.length || subjects.length) {
          const facets = document.createElement('p');
          facets.className = 'guavajam-facets guavajam-scrollline';
          facets.setAttribute('aria-label', 'Subjects and tags');
          facets.tabIndex = 0;
          for (const tag of tags) facets.append(facetButton('keyword', tag, tag));
          for (const item of subjects) facets.append(facetButton('subject', item.key, item.label));
          article.append(facets);
        }
        if (row.abstract) {
          const abstract = document.createElement('p');
          abstract.className = 'guavajam-abstract';
          appendText(abstract, row.abstract);
          article.append(abstract);
        }
      } else {
        if (resultKind === 'editions') {
          const meta = document.createElement('p');
          meta.className = 'guavajam-meta guavajam-scrollline'; meta.tabIndex = 0;
          meta.setAttribute('aria-label', 'Version date and source');
          const date = document.createElement('time'); date.dateTime = row.published; appendText(date, row.published);
          const revision = document.createElement('code'); revision.title = row.revision; appendText(revision, row.revision.slice(0, 12));
          if (row.published) meta.append(date, document.createTextNode(' · '));
          meta.append(revision);
          article.append(meta);
        }
        if (resultKind === 'documents') {
          const fields = JSON.parse(row.fields_json);
          if (fields.length) article.append(documentFacets(fields));
        }
        if (resultKind === 'documents' && row.abstract) {
          const abstract = document.createElement('p'); abstract.className = 'guavajam-abstract';
          appendText(abstract, row.abstract); article.append(abstract);
        }
        if (resultKind === 'passages' && !row.excerpt) {
          const context = document.createElement('p'); context.className = 'guavajam-meta guavajam-scrollline'; context.tabIndex = 0;
          context.textContent = [scope === 'history' ? versionLabel(row.position) : '', row.document_title].filter(Boolean).join(' · ');
          article.append(context);
        }
        if (resultKind === 'editions' && row.message) {
          const [subject, ...more] = row.message.split('\n');
          const message = document.createElement('p');
          message.className = 'guavajam-message';
          appendText(message, subject);
          article.append(message);
          if (more.join('\n').trim()) {
            const details = document.createElement('details');
            details.className = 'guavajam-message-detail';
            details.open = highlights.has(more.join('\n'));
            const toggle = document.createElement('summary');
            toggle.textContent = 'Full commit message';
            const rest = document.createElement('p');
            rest.className = 'guavajam-message';
            appendText(rest, more.join('\n'));
            details.append(toggle, rest);
            article.append(details);
          }
        }
      }
      if (row.excerpt && resultKind !== 'documents') {
        const excerpt = matchedExcerpt(row);
        if (excerpt) article.append(excerpt);
      }
      li.append(article);
      results.append(li);
    }
    page = current;
    if (listing) listing.hidden = false;
    if (fallback) fallback.hidden = true;
    if (dedicated) divider.hidden = rows.length === 0;
    results.hidden = false;
    const pages = Math.max(1, Math.ceil(total / pageSize));
    summary.textContent = scope === 'history' ? total + (total === 1 ? ' passage' : ' passages') : total + ' total';
    pageLabel.textContent = `Page ${current} of ${pages}`;
    pagination.hidden = false;
    updateFacetSelection();
    // Hand focus from replaced content or its pager to the new results. A
    // reply must never pull readers away from the query, filters, another tab,
    // or any destination they have reached while the worker was busy.
    if (lostFocus) results.focus({preventScroll: !!position});
    back.disabled = current <= 1;
    next.disabled = current >= pages;
    back.removeAttribute('aria-disabled');
    next.removeAttribute('aria-disabled');
    results.removeAttribute('aria-busy');
    settled();
    if (position) {
      const row = [...results.children].find(node => node.querySelector('h3 a[href]')?.href === position.record);
      const target = [...(row?.querySelectorAll('button.guavajam-facet-type') || [])].find(node =>
        node.dataset.facet === position.kind && node.dataset.value === position.value &&
        (node.dataset.field || '') === position.field);
      alignFacetPosition(target, position);
      if (facetPosition === position) facetPosition = undefined;
    }
  }

  function pending() {
    spinner.hidden = false;
    progressStatus.textContent = 'Searching…';
    form.setAttribute('aria-busy', 'true');
    results.setAttribute('aria-busy', 'true');
    // Native disabled would blur the button that initiated a page change.
    // Keep it focused during the request; event handlers enforce this state.
    back.setAttribute('aria-disabled', 'true');
    next.setAttribute('aria-disabled', 'true');
  }


  const scopes = [...form.querySelectorAll('input[name="search-scope"]')];
  const queryLabel = form.querySelector('label[for="guavajam-query"]');
  const sortMarkup = sort.innerHTML;
  const recovery = document.createElement('div');
  recovery.className = 'guavajam-search-recovery';
  const cancelButton = document.querySelector('#guavajam-search-cancel');
  const retryButton = document.createElement('button');
  retryButton.type = 'button'; retryButton.textContent = 'Retry search'; retryButton.hidden = true;
  recovery.append(retryButton); form.append(recovery);
  const dateFrom = form.querySelector('[name="from"]'), dateTo = form.querySelector('[name="to"]');
  let navigationMethod = 'push';
  const facetState = {scope, metadata: []};
  let facetController, facetModule, facetLoad, facetScope;
  const filtersPanel = form.querySelector('details.guavajam-search-filters');
  const facetMessage = document.createElement('p');
  facetMessage.className = 'guavajam-facet-message'; facetMessage.setAttribute('role', 'status');
  facetMessage.hidden = true; filtersPanel.append(facetMessage);

  async function historyDescriptor(signal) {
    const response = await fetch(workURL('SEARCH.json'), {signal, cache: 'no-cache', mode: 'same-origin', redirect: 'error'});
    if (!response.ok || !response.body) throw new Error('Cannot load search routing');
    const reader = response.body.getReader(), decoder = new TextDecoder();
    let text = '', size = 0;
    try {
      while (true) {
        const {done, value} = await reader.read();
        if (done) break;
        size += value.length;
        if (size > 16384) throw new Error('Search routing exceeds its 16-KiB budget');
        text += decoder.decode(value, {stream: true});
      }
      text += decoder.decode();
    } catch (error) { await reader.cancel(error).catch(() => {}); throw error; }
    finally { reader.releaseLock(); }
    const routing = JSON.parse(text);
    if (routing.schema !== 'guavajam.search-routing.v1') throw new Error('Unsupported search routing');
    return routing.history;
  }

  function loadFacets() {
    if (facetScope === scope && facetController && !facetController.signal.aborted) return facetLoad;
    facetController?.abort(); facetController = undefined; facetScope = undefined;
    facetState.scope = scope; facetState.generation = undefined;
    facetMessage.hidden = true;
    if ((!filtersPanel.open && scope !== 'collection') || scope === 'versions') return;
    const controller = facetController = new AbortController(), selected = facetScope = scope;
    // A reveal keeps its controls. Only a scope change or failed load disposes
    // them; closing it merely closes any overlaid picker.
    facetLoad = (async () => {
      let descriptor = selected === 'history' ? (await historyDescriptor(controller.signal)).facets :
        form.dataset.facets ? JSON.parse(form.dataset.facets) : null;
      if (!descriptor) return;
      if (selected === 'history') descriptor = {...descriptor, url: workURL(descriptor.url)};
      if (controller.signal.aborted || scope !== selected) return;
      facetModule ||= import(new URL('search-facets.js', new URL(form.dataset.worker, document.baseURI)));
      const {attachFacets} = await facetModule;
      if (controller.signal.aborted || scope !== selected) return;
      await attachFacets(form, descriptor, selected, facetState, () => { updateFacetSelection(); execute(); }, controller.signal);
      alignFacetPosition(facetPosition?.source);
    })().catch(error => {
      if (!controller.signal.aborted && scope === selected) {
        facetScope = undefined; controller.abort();
        facetMessage.textContent = 'Filter options are unavailable. Reopen filters to retry.';
        facetMessage.hidden = false;
      }
    });
    return facetLoad;
  }
  filtersPanel.addEventListener('toggle', () => {
    if (filtersPanel.open) loadFacets();
    else form.dispatchEvent(new Event('guavajam-facets-hide'));
  });


  function showStatic() {
    if (fallback) fallback.hidden = false;
    if (dedicated) divider.hidden = true; results.hidden = true;
    results.removeAttribute('aria-busy'); pagination.hidden = true;
    summary.textContent = staticStatus;
    back.disabled = next.disabled = true;
  }

  function stop({message = '', release = true} = {}) {
    cancelPreparation();
    facetPosition = undefined;
    typing.compose(false); sequence++; queuedQuery = undefined;
    if (release) {
      worker?.terminate(); worker = undefined; workerEpoch++; activeQuery = undefined;
      routingController?.abort(); ready = loading = false; generation = undefined;
    }
    settled(); showStatic();
    if (message) { failure.textContent = message; failure.hidden = false; }
  }

  function setScope(value) {
    if (!scopes.length) return;
    const selected = value === 'history' ? 'history' : 'versions';
    if (selected !== scope) {
      stop(); scope = selected; executed = false; page = 1;
      facetState.metadata = []; facetState.scope = scope; loadFacets();
      if (documentFilter) documentFilter.value = '';
      if (supportingFilter) supportingFilter.value = 'all';
      sort.innerHTML = sortMarkup;
      if (scope === 'history') {
        sort.replaceChildren();
        for (const [value, label] of [['relevance', 'Relevance'], ['publication', 'Publication order (newest)'],
          ['oldest', 'Publication order (oldest)'], ['title', 'Title (A–Z)']]) {
          const option = document.createElement('option'); option.value = value; option.textContent = label; sort.append(option);
        }
      }
    }
    for (const radio of scopes) radio.checked = radio.value === selected;
    queryLabel.textContent = selected === 'history' ? 'Search passages in complete history' : 'Search versions and commit messages';
    input.placeholder = selected === 'history' ? 'Search complete history passages' : '';
    kind.value = selected === 'history' ? 'passages' : 'editions';
    if (databaseDownload) {
      databaseDownload.href = selected === 'history' ? workURL('history.sqlite') : nativeHref;
      const label = selected === 'history' ? 'Download complete history search database (SQLite)' : 'Download versions search database (SQLite)';
      databaseDownload.setAttribute('aria-label', label); databaseDownload.title = label;
    }
    if (supportingFilter) supportingFilter.closest('div').hidden = selected !== 'history';
  }

  function state() {
    return {term: input.value, keyword: keyword?.value || '', subject: subject?.value || '',
      document: documentFilter?.value || '', supporting: supportingFilter?.value || 'all',
      from: dateFrom && dateFrom.value !== dateFrom.min ? dateFrom.value : '',
      to: dateTo && dateTo.value !== dateTo.max ? dateTo.value : '', metadata: facetState.metadata, sort: sort.value, page};
  }

  function executableHistory() {
    return /[\p{L}\p{N}]/u.test(input.value) || documentFilter?.value ||
      supportingFilter?.value === 'manuscript' || facetState.metadata.some(item => item.values.length);
  }

  function writeURL(method, modeOnly = false) {
    const url = new URL(document.URL);
    for (const name of ['q', 'scope', 'keyword', 'subject', 'document', 'supporting', 'sort', 'page', 'from', 'to', 'metadata'])
      url.searchParams.delete(name);
    if (scopes.length && scope === 'history') url.searchParams.set('scope', 'history');
    if (!modeOnly) {
      const current = state(); url.searchParams.set('q', current.term);
      for (const name of ['keyword', 'subject', 'document', 'from', 'to'])
        if (current[name]) url.searchParams.set(name, current[name]);
      writeMetadataURL(url, current.metadata);
      if (current.supporting !== 'all') url.searchParams.set('supporting', current.supporting);
      url.searchParams.set('sort', current.sort);
      if (page > 1) url.searchParams.set('page', String(page));
    }
    if (modeOnly) writeMetadataURL(url, []);
    if (url.href !== location.href) history[method === 'push' ? 'pushState' : 'replaceState'](null, '', url);
  }

  function request(method = 'replace') {
    if (!ready) return;
    pending(); cancelButton.hidden = false; retryButton.hidden = true;
    writeURL(method);
    navigationMethod = 'replace';
    const query = {action: 'search', id: ++sequence, scope, generation, ...state()};
    if (facetPosition) {
      if (facetPosition.id === undefined) facetPosition.id = query.id;
      else facetPosition = undefined;
    }
    if (activeQuery !== undefined) queuedQuery = query;
    else { activeQuery = query.id; worker.postMessage(query); }
  }

  function ordinaryDescriptor() {
    return {
      database: new URL(form.dataset.database, document.baseURI).href,
      databaseSize: Number(form.dataset.databaseSize), transferSize: Number(form.dataset.databaseTransferSize),
      encoding: form.dataset.databaseEncoding, sha256: form.dataset.databaseSha256,
      transferSha256: form.dataset.databaseTransferSha256, expectedGeneration: form.dataset.generation
    };
  }

  function cancelPreparation() {
    preparation?.download.cancel(); preparation = undefined;
  }

  async function initialize() {
    if (ready || loading) return;
    loading = true;
    failure.hidden = reload.hidden = true; retryButton.hidden = true; cancelButton.hidden = false;
    spinner.hidden = false; form.setAttribute('aria-busy', 'true');
    progressStatus.textContent = 'Loading local search…';
    const epoch = ++workerEpoch, selected = scope;
    try {
      let descriptor = ordinaryDescriptor();
      if (scope === 'history') {
        routingController = new AbortController();
        const data = await historyDescriptor(routingController.signal);
        descriptor = {database: workURL(data.url), databaseSize: data.size, transferSize: data.transfer_size,
          encoding: data.encoding, sha256: data.sha256, transferSha256: data.transfer_sha256, expectedGeneration: data.generation};
      }
      if (workerEpoch !== epoch || scope !== selected) return;
      worker = new Worker(new URL(form.dataset.worker, document.baseURI), {type: 'module'});
      const active = worker;
      worker.onmessage = ({data}) => {
        if (worker !== active || workerEpoch !== epoch || scope !== selected || data.scope !== scope) return;
        if (data.progress) {
          if (loading || data.id === sequence && data.generation === generation)
            progressStatus.textContent = 'Searching local index…';
          return;
        }
        if (data.id !== 0) {
          if (data.id !== activeQuery || data.generation !== generation) return;
          activeQuery = undefined;
          if (queuedQuery) {
            const query = queuedQuery; queuedQuery = undefined;
            if (query.id === sequence) { activeQuery = query.id; worker.postMessage(query); return; }
          }
          if (data.id !== sequence) return;
        }
        if (!data.ok) { unavailable(); return; }
        if (data.ready) {
          generation = data.generation; ready = initialized = true; loading = false;
          if (typing.waiting) pending();
          else request(navigationMethod);
        } else renderRows(data);
      };
      worker.onerror = () => { if (worker === active && workerEpoch === epoch) unavailable(); };
      // The explicit search takes over at most one matching speculative
      // transfer. The existing epoch/worker guards also cover a pending take.
      let prefetched;
      const candidate = preparation;
      if (candidate) {
        if (!attempts && scope !== 'history' &&
            Object.keys(descriptor).every(key => descriptor[key] === candidate.descriptor[key])) {
          prefetched = await candidate.download.take();
        } else candidate.download.cancel();
        if (preparation === candidate) preparation = undefined;
      }
      if (worker !== active || workerEpoch !== epoch || scope !== selected) return;
      worker.postMessage({action: 'init', id: 0, scope, ...descriptor,
        revision: ['documents', 'passages'].includes(scope) ? edition.value : undefined,
        retry: attempts++ > 0, ...(prefetched ? {prefetched} : {})}, prefetched ? [prefetched] : []);
    } catch (error) {
      if (workerEpoch === epoch && scope === selected && error.name !== 'AbortError') unavailable();
    }
  }

  function execute({method = 'push', keepPage = false} = {}) {
    if (typing.composing) return;
    typing.clear();
    if (scope === 'history' && !executableHistory()) {
      stop({release: loading});
      failure.textContent = 'Enter search text or choose a filter, then search complete history.';
      failure.hidden = false; return;
    }
    if (!keepPage) page = 1;
    executed = true; navigationMethod = method;
    if (ready) request(method); else initialize();
  }

  function changed() {
    typing.clear(); page = 1; sequence++; updateFacetSelection();
    if (loading) { if (scope === 'history') { stop(); executed = false; } return; }
    if (scope === 'history') { settled(); showStatic(); return; }
    if (executed && ready && !typing.composing) request(navigationMethod);
  }

  function inputChanged(event) {
    sequence++; typing.clear(); page = 1;
    if (scope === 'history') {
      if (loading) { stop(); executed = false; }
      else { settled(); showStatic(); }
      return;
    }
    if (event?.isComposing) typing.compose(true);
    if (typing.composing) return;
    if (!executed) {
      // Use the worker's literal-word boundary: punctuation alone does not
      // activate an otherwise unused corpus.
      if (!/[\p{L}\p{N}]/u.test(input.value.slice(0, 256))) return;
      executed = true; navigationMethod = 'push';
    } else if (!ready && !loading) return; // Failure still requires deliberate retry.
    // First meaningful input starts initialization immediately; debounce only
    // query dispatch. Whichever of readiness or settled typing arrives last
    // sends the latest query, with no second debounce.
    typing.schedule();
    if (ready) pending();
    else initialize();
  }

  input.addEventListener('compositionstart', () => { typing.compose(true); inputChanged(); });
  input.addEventListener('compositionend', () => {
    if (typing.composing) { typing.compose(false); inputChanged(); }
  });
  input.addEventListener('input', inputChanged);
  for (const control of [keyword, subject, sort, documentFilter, supportingFilter, dateFrom, dateTo].filter(Boolean))
    control.addEventListener('change', () => {
      if (control === dateFrom || control === dateTo) {
        if (!control.value) control.value = control.defaultValue;
        const entered=control.value;
        if (control.min && control.value<control.min) control.value=control.min;
        if (control.max && control.value>control.max) control.value=control.max;
        const message=document.querySelector('#guavajam-date-status');
        message.hidden=entered===control.value;
        message.textContent=message.hidden?'':'Publication dates run from '+control.min+' through '+control.max+'.';
        if (!control.validity.valid) return;
        execute();return;
      }
      changed();
    });
  for (const radio of scopes) radio.addEventListener('change', () => {
    setScope(radio.value); writeURL('push', true);
  });
  form.addEventListener('submit', event => { event.preventDefault(); execute(); });
  cancelButton.addEventListener('click', () => {
    stop({message: 'Search canceled.'}); executed = false;
    retryButton.hidden = false;
  });
  retryButton.addEventListener('click', () => execute());
  back.addEventListener('click', () => {
    if (!ready || results.hasAttribute('aria-busy') || back.disabled) return;
    typing.clear(); if (page > 1) { page--; request('push'); }
  });
  next.addEventListener('click', () => {
    if (!ready || results.hasAttribute('aria-busy') || next.disabled) return;
    typing.clear(); page++; request('push');
  });
  toggle.addEventListener('click', () => {
    disclosure.hidden = !disclosure.hidden;
    toggle.setAttribute('aria-expanded', String(!disclosure.hidden));
    if (disclosure.hidden) form.dispatchEvent(new Event('guavajam-facets-hide'));
    else if (scope === 'collection') loadFacets();
    if (disclosure.hidden && scope === 'history') { stop(); executed = false; }
  });

  function restore() {
    const parameters = new URL(document.URL).searchParams;
    stop(); executed = false;
    if (scopes.length) setScope(parameters.get('scope'));
    facetState.metadata = scope === 'versions' || scope === 'collection' ? [] : readMetadataURL(new URL(document.URL));
    if (filtersPanel.open) loadFacets();
    input.value = (parameters.get('q') || '').slice(0, 256);
    for (const [control, name] of [[keyword, 'keyword'], [subject, 'subject'], [documentFilter, 'document'],
      [supportingFilter, 'supporting'], [dateFrom, 'from'], [dateTo, 'to'], [sort, 'sort']]) {
      if (!control) continue;
      let value = parameters.get(name);
      if (value === null) {
        if (control === dateFrom || control === dateTo) value = control.defaultValue;
        else if (control === keyword || control === subject || control === documentFilter) value = '';
        else if (control === supportingFilter) value = 'all';
        else value = control.options[0].value;
      }
      if (control === keyword || control === subject) {
        if (value && ![...control.options].some(item => item.value === value))
          option(control, {key: value, name: value, total: 1});
      }
      if (control.tagName !== 'SELECT' || [...control.options].some(item => item.value === value)) control.value = value;
      else control.selectedIndex = 0;
      if (control === dateFrom || control === dateTo) {
        if (!control.value) control.value = control.defaultValue;
        if (control.min && control.value < control.min) control.value = control.min;
        if (control.max && control.value > control.max) control.value = control.max;
      }
    }
    // Row labels are deliberate search triggers even with the panel closed.
    // Promotion installs controls only; preparation is independent of this path.
    promoteStaticFacets();
    const requested = Number(parameters.get('page'));
    page = Number.isSafeInteger(requested) && requested > 0 ? requested : 1;
    if (dedicated || parameters.has('scope') || parameters.has('q')) {
      disclosure.hidden = false; toggle.setAttribute('aria-expanded', 'true');
    }
    if (!disclosure.hidden && scope === 'collection') loadFacets();
    if (parameters.has('q') && (scope !== 'history' || executableHistory()))
      execute({method: 'replace', keepPage: true});
  }
  window.addEventListener('popstate', restore);
  if (scopes.length) setScope('versions');
  restore();
  // Only after the shared handlers have been installed, enhance the native link.
  if (databaseDownload) {
    const focused = document.activeElement === databaseDownload;
    form.querySelector('.guavajam-search-submit').append(databaseDownload);
    toggle.hidden = false;
    if (focused) (disclosure.hidden ? toggle : databaseDownload).focus();
  } else toggle.hidden = false;

  // Prepare only the initially restored ordinary scope, after essential page
  // resources. Do not reopen a canceled search or speculate after a scope
  // change, an explicit query, a hidden load or navigation.
  const initialEpoch = workerEpoch, initialScope = scope;
  let departed = false;
  window.addEventListener('pagehide', () => {
    departed = true;
    cancelPreparation();
  });
  const canPrepare = () => !departed && document.visibilityState === 'visible' &&
    scope !== 'history' && scope === initialScope && workerEpoch === initialEpoch &&
    !executed && !worker && !loading && form.dataset.databaseEncoding === 'gzip';
  async function prepare() {
    if (!canPrepare()) return;
    try {
      const {prepareSearchDownload} = await import(
        new URL('search-prefetch.js', new URL(form.dataset.worker, document.baseURI)));
      if (!canPrepare()) return;
      const descriptor = ordinaryDescriptor();
      const download = prepareSearchDownload(scope, descriptor);
      if (download) preparation = {descriptor, download};
    } catch { /* Speculation must never alter the ordinary search experience. */ }
  }
  if (document.readyState === 'complete') void prepare();
  else window.addEventListener('load', prepare, {once: true});
})();
