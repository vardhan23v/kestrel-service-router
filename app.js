/* ============================================================
   Kestrel Home — service intelligence workspace
   Vanilla JS: hash navigation, health checks, routing intake.
   ============================================================ */

(() => {
  'use strict';

  /* ----------------------------------------------------------
     Routes and shared helpers
     ---------------------------------------------------------- */

  const ROUTES = {
    overview: { crumb: 'Overview', doc: 'Overview · Kestrel Home' },
    route: { crumb: 'Service intake', doc: 'Service request intake · Kestrel Home' },
    insights: { crumb: 'Routing insights', doc: 'Routing insights · Kestrel Home' },
    health: { crumb: 'Model health', doc: 'Model health · Kestrel Home' },
    docs: { crumb: 'Documentation', doc: 'Documentation · Kestrel Home' },
  };

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  const setText = (selector, value) => {
    const node = typeof selector === 'string' ? $(selector) : selector;
    if (node) node.textContent = value;
  };

  const timeFormatter = new Intl.DateTimeFormat(undefined, {
    hour: 'numeric',
    minute: '2-digit',
    second: '2-digit',
  });

  const formatTime = (date) => timeFormatter.format(date);

  /* ----------------------------------------------------------
     View navigation
     ---------------------------------------------------------- */

  const views = $$('[data-view]');
  const navLinks = $$('[data-route]');
  const crumb = $('#crumb-current');
  const sidebar = $('#sidebar');
  const scrim = $('#scrim');
  const navOpenButton = $('#nav-open');
  const navCloseButton = $('#nav-close');
  const mainRegion = $('.main');
  const mobileNavQuery = window.matchMedia('(max-width: 980px)');
  let scrimTimer = 0;

  function normalizeRoute(hash) {
    const value = String(hash || '').replace(/^#/, '').replace(/^\/+/, '');
    return Object.prototype.hasOwnProperty.call(ROUTES, value) ? value : 'overview';
  }

  function activeView() {
    return views.find((view) => !view.hidden) || views[0];
  }

  function showView(route, { focus = true } = {}) {
    const name = normalizeRoute(route);

    views.forEach((view) => {
      const isActive = view.dataset.view === name;
      if (isActive) {
        view.hidden = false;
        view.classList.remove('is-entering');
        // Restart the short entrance transition on each visit.
        void view.offsetWidth;
        view.classList.add('is-entering');
      } else {
        view.hidden = true;
        view.classList.remove('is-entering');
      }
    });

    navLinks.forEach((link) => {
      if (link.dataset.route === name) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });

    const meta = ROUTES[name];
    if (crumb) crumb.textContent = meta.crumb;
    document.title = meta.doc;

    if (name === 'health' && Date.now() - lastHealthFetch > 30000) {
      checkHealth();
    }

    if (name === 'route') warmPrediction();

    if (focus) {
      const heading = activeView().querySelector('h1');
      if (heading) heading.focus({ preventScroll: true });
      window.scrollTo({ top: 0, behavior: 'auto' });
    }
  }

  // Serverless inference pays a cold-start cost on its first call. Warm the
  // endpoint with the fixed, non-customer sample while the operator fills the
  // form, so the real submission is not the one waiting on a cold container.
  let predictWarmed = false;
  function warmPrediction() {
    if (predictWarmed) return;
    predictWarmed = true;
    fetch('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({
        channel: 'chat',
        product_family: 'Water Purifier',
        warranty_status: 'in_warranty',
        request_text: 'Water purifier showing error code E3',
      }),
    })
      .then((response) => response.text())
      .catch(() => {});
  }

  function openNav() {
    if (!mobileNavQuery.matches || document.body.classList.contains('nav-open')) return;
    clearTimeout(scrimTimer);
    scrim.hidden = false;
    document.body.classList.add('nav-open');
    navOpenButton.setAttribute('aria-expanded', 'true');
    mainRegion.inert = true;
    navCloseButton.focus();
  }

  function closeNav({ restoreFocus = false } = {}) {
    if (!document.body.classList.contains('nav-open')) return;
    document.body.classList.remove('nav-open');
    navOpenButton.setAttribute('aria-expanded', 'false');
    mainRegion.inert = false;
    clearTimeout(scrimTimer);
    scrimTimer = window.setTimeout(() => {
      if (!document.body.classList.contains('nav-open')) scrim.hidden = true;
    }, 280);
    if (restoreFocus) navOpenButton.focus();
  }

  navOpenButton.addEventListener('click', openNav);
  navCloseButton.addEventListener('click', () => closeNav({ restoreFocus: true }));
  scrim.addEventListener('click', () => closeNav({ restoreFocus: true }));

  navLinks.forEach((link) => {
    link.addEventListener('click', () => closeNav({ restoreFocus: true }));
  });

  $('.brand')?.addEventListener('click', () => closeNav({ restoreFocus: true }));

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && document.body.classList.contains('nav-open')) {
      closeNav({ restoreFocus: true });
    }
  });

  mobileNavQuery.addEventListener('change', (event) => {
    if (!event.matches) closeNav();
  });

  window.addEventListener('hashchange', () => {
    closeNav();
    showView(window.location.hash);
  });

  /* ----------------------------------------------------------
     Health state
     ---------------------------------------------------------- */

  let healthRequest = 0;
  let lastHealthFetch = 0;
  const healthState = {
    status: 'loading',
    checkedAt: null,
    detail: '',
  };

  const HEALTH_COPY = {
    loading: {
      chip: 'Checking model',
      summary: 'Checking model…',
      badge: 'Checking',
      title: 'Checking routing model',
      subtitle: 'Reading /api/health…',
      healthTitle: 'Checking routing service',
      healthCopy: 'Requesting /api/health from this deployment…',
      api: 'Checking…',
      model: 'Checking…',
    },
    ready: {
      chip: 'Model ready',
      summary: 'Local routing model ready',
      badge: 'Operational',
      title: 'Routing model is available',
      subtitle: 'GET /api/health responded and the model artifact is present.',
      healthTitle: 'Routing service is operational',
      healthCopy: 'GET /api/health responded successfully and the model artifact is present.',
      api: 'Reachable',
      model: 'Present',
    },
    warning: {
      chip: 'Model unavailable',
      summary: 'Model needs setup',
      badge: 'Needs setup',
      title: 'Model artifact unavailable',
      subtitle: 'The API is online, but the routing model is not available.',
      healthTitle: 'Routing model unavailable',
      healthCopy: 'The health endpoint responded, but the model artifact is not available in this deployment.',
      api: 'Reachable',
      model: 'Not available',
    },
    error: {
      chip: 'Status unknown',
      summary: 'Status unavailable',
      badge: 'Unreachable',
      title: 'Routing service status unknown',
      subtitle: 'The health check did not respond. You can still submit a request.',
      healthTitle: 'Routing service unreachable',
      healthCopy: 'GET /api/health did not respond. The prediction endpoint may also be unavailable.',
      api: 'Unreachable',
      model: 'Unknown',
    },
  };

  function renderHealth() {
    const copy = HEALTH_COPY[healthState.status];

    $$('[data-health-chip]').forEach((chip) => {
      chip.dataset.state = healthState.status;
      const text = chip.querySelector('[data-health-chip-text]');
      if (text) text.textContent = copy.chip;
      chip.title = healthState.detail || copy.subtitle;
    });

    $$('[data-health-dot]').forEach((dot) => {
      dot.dataset.state = healthState.status;
    });
    setText('[data-health-summary-title]', copy.summary);

    $$('[data-status-badge]').forEach((badge) => {
      badge.dataset.state = healthState.status;
      badge.textContent = copy.badge;
    });
    $$('[data-status-orb]').forEach((orb) => {
      orb.dataset.state = healthState.status;
    });
    setText('[data-status-title]', copy.title);
    const subtitle = $('[data-status-subtitle]');
    if (subtitle) {
      subtitle.textContent = '';
      subtitle.append(copy.subtitle);
    }
    if (healthState.checkedAt) setText('[data-status-checked]', formatTime(healthState.checkedAt));

    const healthOrb = $('#health-orb');
    if (healthOrb) healthOrb.dataset.state = healthState.status;
    const healthBadge = $('#health-badge');
    if (healthBadge) {
      healthBadge.dataset.state = healthState.status;
      healthBadge.textContent = copy.badge;
    }
    setText('#health-state-title', copy.healthTitle);
    setText('#health-state-copy', healthState.detail && healthState.status !== 'loading' ? healthState.detail : copy.healthCopy);

    const api = $('#health-api');
    if (api) {
      api.dataset.state = healthState.status === 'loading' ? 'loading' : (healthState.status === 'error' ? 'error' : 'ready');
      api.textContent = copy.api;
    }
    const model = $('#health-model');
    if (model) {
      model.dataset.state = healthState.status === 'loading' ? 'loading' : (healthState.status === 'ready' ? 'ready' : (healthState.status === 'error' ? 'error' : 'warning'));
      model.textContent = copy.model;
    }
    if (healthState.checkedAt) {
      const checked = formatTime(healthState.checkedAt);
      setText('#health-checked', checked);
      setText('#health-row-checked', checked);
    }
  }

  function setHealth(status, detail = '') {
    healthState.status = status;
    healthState.detail = detail;
    if (status !== 'loading') healthState.checkedAt = new Date();
    renderHealth();
  }

  async function checkHealth({ manual = false } = {}) {
    const requestId = ++healthRequest;
    lastHealthFetch = Date.now();
    healthState.status = 'loading';
    renderHealth();

    const refreshButton = $('#health-refresh');
    if (refreshButton) {
      refreshButton.disabled = true;
      refreshButton.setAttribute('aria-busy', 'true');
    }

    try {
      const response = await fetch('/api/health', {
        headers: { Accept: 'application/json' },
        cache: 'no-store',
      });

      if (requestId !== healthRequest) return;

      if (!response.ok) {
        setHealth('error', `The health check returned HTTP ${response.status}. You can still try a request.`);
        return;
      }

      let data = null;
      try {
        data = await response.json();
      } catch {
        setHealth('error', 'The health endpoint returned an unreadable response.');
        return;
      }

      if (requestId !== healthRequest) return;

      const reported = data && (typeof data.model_loaded === 'boolean' || typeof data.model_present === 'boolean');
      const modelAvailable = Boolean(data && (data.model_loaded === true || data.model_present === true));

      if (!reported) {
        setHealth('warning', 'The health endpoint responded without a model status field.');
      } else if (modelAvailable) {
        setHealth('ready');
      } else {
        setHealth('warning', 'The API is online, but the model artifact is not available. Predictions will return HTTP 503.');
      }
    } catch {
      if (requestId !== healthRequest) return;
      setHealth('error', 'The health check did not respond. The routing API may be offline.');
    } finally {
      if (requestId === healthRequest) {
        if (refreshButton) {
          refreshButton.disabled = false;
          refreshButton.removeAttribute('aria-busy');
        }
        if (manual) {
          announce(`Health checks refreshed. Status: ${HEALTH_COPY[healthState.status].badge.toLowerCase()}.`);
        }
      }
    }
  }

  function announce(message) {
    const region = $('#sr-status');
    if (!region) return;
    region.textContent = '';
    window.setTimeout(() => {
      region.textContent = message;
    }, 30);
  }

  $('#health-refresh')?.addEventListener('click', () => checkHealth({ manual: true }));

  /* ----------------------------------------------------------
     Synthetic probe
     ---------------------------------------------------------- */

  const SAMPLE_PAYLOAD = {
    channel: 'chat',
    product_family: 'Water Purifier',
    warranty_status: 'in_warranty',
    request_text: 'Water purifier showing error code E3',
  };

  function sampleLine(children) {
    const line = document.createElement('div');
    line.className = 'sample-line';
    children.forEach((child) => line.append(child));
    return line;
  }

  async function runSample() {
    const button = $('#run-sample');
    const output = $('#sample-result');
    if (!button || !output || button.disabled) return;

    button.disabled = true;
    button.setAttribute('aria-busy', 'true');
    output.dataset.state = '';
    output.replaceChildren(Object.assign(document.createElement('p'), {
      className: 'sample-idle',
      textContent: 'Sending one synthetic request…',
    }));

    const started = performance.now();
    try {
      const response = await fetch('/api/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify(SAMPLE_PAYLOAD),
      });
      const elapsed = Math.round(performance.now() - started);

      let data = null;
      try {
        data = await response.json();
      } catch {
        data = null;
      }

      if (!response.ok) {
        output.dataset.state = 'error';
        output.replaceChildren(sampleLine([
          Object.assign(document.createElement('span'), {
            className: 'sample-error',
            textContent: `HTTP ${response.status} · ${data?.error || 'The prediction could not be completed.'}`,
          }),
        ]));
        return;
      }

      if (!data || typeof data.team !== 'string') {
        output.dataset.state = 'error';
        output.replaceChildren(sampleLine([
          Object.assign(document.createElement('span'), {
            className: 'sample-error',
            textContent: 'The response did not include a suggested team.',
          }),
        ]));
        return;
      }

      output.dataset.state = 'ok';
      const review = data.review_recommended === true;
      const margin = typeof data.decision_margin === 'number' ? data.decision_margin.toFixed(3) : 'not reported';

      const teamLine = document.createElement('div');
      teamLine.className = 'sample-line';
      const team = document.createElement('strong');
      team.textContent = data.team;
      const meta = document.createElement('span');
      meta.className = 'sample-meta';
      meta.textContent = `HTTP ${response.status} · ${elapsed} ms round-trip`;
      teamLine.append(team, meta);

      const reviewLine = document.createElement('div');
      reviewLine.className = 'sample-line';
      const reviewLabel = document.createElement('span');
      reviewLabel.className = 'sample-meta';
      reviewLabel.textContent = 'Review cue:';
      const reviewValue = document.createElement('span');
      reviewValue.className = review ? 'sample-review' : 'sample-clear';
      reviewValue.textContent = review ? 'recommended' : 'not flagged';
      reviewLine.append(reviewLabel, reviewValue);

      const marginLine = document.createElement('p');
      marginLine.className = 'sample-meta';
      marginLine.textContent = `Decision margin ${margin} — a ranking gap, not a calibrated probability.`;

      output.replaceChildren(teamLine, reviewLine, marginLine);
    } catch {
      output.dataset.state = 'error';
      output.replaceChildren(sampleLine([
        Object.assign(document.createElement('span'), {
          className: 'sample-error',
          textContent: 'The prediction endpoint could not be reached.',
        }),
      ]));
    } finally {
      button.disabled = false;
      button.removeAttribute('aria-busy');
    }
  }

  $('#run-sample')?.addEventListener('click', runSample);

  /* ----------------------------------------------------------
     Routing form
     ---------------------------------------------------------- */

  const form = $('#request-form');
  const messageInput = $('#message');
  const messageError = $('#message-error');
  const characterCount = $('#character-count');
  const submitButton = $('#submit');
  const submitLabel = submitButton?.querySelector('.btn-label');
  const resultCard = $('#result-card');
  const resultContent = $('#result-content');
  const resultState = $('#result-state');
  const emptyResultMarkup = resultContent ? resultContent.innerHTML : '';
  let submitting = false;

  function updateCounter() {
    if (!messageInput || !characterCount) return;
    const length = messageInput.value.length;
    characterCount.textContent = `${length.toLocaleString()} / 2,000`;
    characterCount.classList.toggle('is-near', length >= 1900);
  }

  const fieldChecks = {
    channel: {
      input: $('#channel'),
      error: $('#channel-error'),
      message: 'Select the channel this request arrived through.',
    },
    product: {
      input: $('#product'),
      error: $('#product-error'),
      message: 'Select the product family named in the request.',
    },
    warranty: {
      input: $('#warranty'),
      error: $('#warranty-error'),
      message: 'Confirm the warranty status, or choose “Not confirmed”.',
    },
    message: {
      input: messageInput,
      error: messageError,
      message: 'Add a short description of the customer’s issue before routing.',
    },
  };

  function clearFieldError(key) {
    const field = fieldChecks[key];
    if (!field || !field.input || !field.error) return;
    field.error.hidden = true;
    field.error.textContent = '';
    field.input.closest('.field')?.classList.remove('invalid');
    field.input.removeAttribute('aria-invalid');
  }

  function markFieldInvalid(key, text) {
    const field = fieldChecks[key];
    if (!field || !field.input || !field.error) return;
    field.error.textContent = text || field.message;
    field.error.hidden = false;
    field.input.closest('.field')?.classList.add('invalid');
    field.input.setAttribute('aria-invalid', 'true');
  }

  function validateRequest(text) {
    const invalid = [];

    if (!fieldChecks.channel.input?.value) invalid.push(['channel']);
    if (!fieldChecks.product.input?.value) invalid.push(['product']);
    if (!fieldChecks.warranty.input?.value) invalid.push(['warranty']);

    if (!text) {
      invalid.push(['message', 'Add a short description of the customer’s issue before routing.']);
    } else if (text.length > 2000) {
      invalid.push(['message', 'Shorten the issue description to 2,000 characters or fewer.']);
    }

    invalid.forEach(([key, text]) => markFieldInvalid(key, text));
    if (invalid.length) {
      fieldChecks[invalid[0][0]].input?.focus();
      return false;
    }
    return true;
  }

  function setLoading(loading) {
    submitting = loading;
    if (!submitButton || !resultCard || !resultState) return;

    submitButton.disabled = loading;
    submitButton.classList.toggle('is-loading', loading);
    submitButton.setAttribute('aria-busy', String(loading));
    resultCard.setAttribute('aria-busy', String(loading));

    if (submitLabel) submitLabel.textContent = loading ? 'Reviewing request…' : 'Suggest a team';

    if (loading) {
      resultCard.classList.remove('has-result', 'error-state');
      resultState.textContent = 'Working';
      resultState.dataset.state = 'loading';
      resultContent.innerHTML = `
        <div class="skeleton" aria-hidden="true">
          <div class="skeleton-line w-40"></div>
          <div class="skeleton-line w-65"></div>
          <div class="skeleton-block"></div>
          <div class="skeleton-line w-90"></div>
          <div class="skeleton-line w-40"></div>
        </div>`;
      announce('Reviewing the request.');
    }
  }

  function resetResult({ focusMessage = false } = {}) {
    if (!resultCard || !resultContent || !resultState) return;
    resultCard.classList.remove('has-result', 'error-state', 'loading');
    resultCard.setAttribute('aria-busy', 'false');
    resultState.textContent = 'Ready';
    resultState.dataset.state = 'ready';
    resultContent.innerHTML = emptyResultMarkup;
    announce('Result cleared.');
    if (focusMessage && messageInput) messageInput.focus();
  }

  function revealResult() {
    if (!resultCard) return;
    if (!window.matchMedia('(max-width: 980px)').matches) return;

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    resultCard.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'start' });

    const heading = $('#result-title');
    if (heading) heading.focus({ preventScroll: true });
  }

  function reviewCopy(review) {
    return review
      ? {
          title: 'Employee review recommended',
          body: 'The router flagged this request for a human check before dispatch.',
        }
      : {
          title: 'Clear routing signals',
          body: 'No review cue was raised. Confirm the issue before dispatch.',
        };
  }

  function displayResult(data) {
    if (!resultCard || !resultContent || !resultState) return;

    const review = data.review_recommended === true;
    const reasons = data.reasons && typeof data.reasons === 'object' ? data.reasons : {};
    const team = typeof data.team === 'string' ? data.team : 'Team not reported';
    const summary = typeof reasons.summary === 'string' && reasons.summary
      ? reasons.summary
      : 'The request details were matched with historical routing patterns.';
    const scope = typeof reasons.team_scope === 'string' ? reasons.team_scope : '';
    const matched = Array.isArray(reasons.matched_signals)
      ? reasons.matched_signals.filter((item) => typeof item === 'string' && item)
      : [];
    const competing = reasons.competing_topics && typeof reasons.competing_topics === 'object'
      ? Object.entries(reasons.competing_topics)
      : [];
    const margin = typeof data.decision_margin === 'number' && Number.isFinite(data.decision_margin)
      ? data.decision_margin.toFixed(3)
      : 'Not reported';
    const copy = reviewCopy(review);

    resultCard.classList.remove('error-state', 'loading');
    resultCard.classList.add('has-result');
    resultState.textContent = review ? 'Review' : 'Suggestion';
    resultState.dataset.state = review ? 'review' : 'clear';

    resultContent.innerHTML = `
      <div class="result-body">
        <div class="review-banner ${review ? 'is-review' : 'is-clear'}">
          <svg class="icon" aria-hidden="true"><use href="${review ? '#i-alert' : '#i-check-circle'}"/></svg>
          <div><strong data-slot="banner-title"></strong><p data-slot="banner-body"></p></div>
        </div>
        <p class="result-kicker">Suggested team</p>
        <p class="team-name" data-slot="team"></p>
        <p class="team-scope" data-slot="scope" hidden></p>

        <div class="result-section">
          <h3>Why this team</h3>
          <p data-slot="summary"></p>
          <div class="chip-row" data-slot="signals" hidden></div>
        </div>

        <div class="result-section" data-slot="competing-section" hidden>
          <h3>Also mentioned</h3>
          <div class="chip-row" data-slot="competing"></div>
          <p class="detail-note">These topics point at other queues. They do not override the suggestion, but they are the reason a human should confirm the primary issue.</p>
        </div>

        <div class="result-section">
          <h3>Decision detail</h3>
          <dl class="detail-list">
            <div><dt>Decision margin</dt><dd data-slot="margin"></dd></div>
            <div><dt>Review cue</dt><dd data-slot="review"></dd></div>
          </dl>
          <p class="detail-note">The decision margin is the gap between the top two ranking scores — a ranking signal, not a calibrated probability. A suggestion is not an approved dispatch decision.</p>
        </div>

        <div class="result-actions">
          <button class="btn btn-secondary" type="button" data-copy>
            <svg class="icon" aria-hidden="true"><use href="#i-copy"/></svg><span class="btn-label">Copy summary</span>
          </button>
          <button class="btn btn-ghost" type="button" data-reset>Route another request</button>
        </div>
      </div>`;

    resultContent.querySelector('[data-slot="banner-title"]').textContent = copy.title;
    resultContent.querySelector('[data-slot="banner-body"]').textContent = copy.body;
    resultContent.querySelector('[data-slot="team"]').textContent = team;
    resultContent.querySelector('[data-slot="summary"]').textContent = summary;
    resultContent.querySelector('[data-slot="margin"]').textContent = margin;
    resultContent.querySelector('[data-slot="review"]').textContent = review ? 'Recommended' : 'Not flagged';

    if (scope) {
      const scopeNode = resultContent.querySelector('[data-slot="scope"]');
      scopeNode.textContent = scope.charAt(0).toUpperCase() + scope.slice(1) + '.';
      scopeNode.hidden = false;
    }

    if (matched.length) {
      const signals = resultContent.querySelector('[data-slot="signals"]');
      matched.slice(0, 6).forEach((signal) => {
        const chip = document.createElement('span');
        chip.className = 'chip';
        chip.textContent = signal;
        signals.append(chip);
      });
      signals.hidden = false;
    }

    if (competing.length) {
      const section = resultContent.querySelector('[data-slot="competing-section"]');
      const container = resultContent.querySelector('[data-slot="competing"]');
      competing.slice(0, 4).forEach(([topic, terms]) => {
        const chip = document.createElement('span');
        chip.className = 'chip is-warn';
        const termsText = Array.isArray(terms) ? terms.filter((term) => typeof term === 'string').slice(0, 2).join(', ') : '';
        chip.textContent = termsText ? `${topic} · ${termsText}` : topic;
        container.append(chip);
      });
      section.hidden = false;
    }

    const copyButton = resultContent.querySelector('[data-copy]');
    copyButton?.addEventListener('click', async () => {
      const text = [
        'Kestrel Home routing suggestion',
        `Suggested team: ${team}`,
        `Review cue: ${review ? 'employee review recommended' : 'not flagged'}`,
        `Decision margin: ${margin} (ranking gap, not a probability)`,
        '',
        summary,
      ].join('\n');

      const label = copyButton.querySelector('.btn-label');
      try {
        await navigator.clipboard.writeText(text);
        if (label) label.textContent = 'Copied';
        announce('Routing summary copied to the clipboard.');
      } catch {
        if (label) label.textContent = 'Copy unavailable';
        announce('The clipboard is not available in this browser.');
      }
      window.setTimeout(() => {
        if (label) label.textContent = 'Copy summary';
      }, 1800);
    });

    resultContent.querySelector('[data-reset]')?.addEventListener('click', () => {
      resetResult({ focusMessage: true });
    });

    announce(`Suggestion ready: ${team}. ${review ? 'Employee review recommended.' : 'No review cue was raised.'}`);
    revealResult();
  }

  function displayError(text, status) {
    if (!resultCard || !resultContent || !resultState) return;

    const hints = {
      400: 'Check the request fields and submit again.',
      413: 'The request is too long for the service. Shorten the issue description and try again.',
      503: 'The routing model is not available in this deployment. Open Model health for details.',
      500: 'The service could not complete the prediction. Try again in a moment.',
    };
    const hint = hints[status] || (status === 'network'
      ? 'Check your connection and try again. If the problem continues, contact the site owner.'
      : 'Review the request details and try again.');

    resultCard.classList.remove('has-result', 'loading');
    resultCard.classList.add('error-state');
    resultCard.setAttribute('aria-busy', 'false');
    resultState.textContent = 'Error';
    resultState.dataset.state = 'error';

    resultContent.innerHTML = `
      <div class="error-state">
        <span class="error-icon" aria-hidden="true"><svg class="icon"><use href="#i-alert"/></svg></span>
        <h3>We couldn’t complete this request</h3>
        <p class="error-detail" data-slot="error-detail"></p>
        <p data-slot="error-hint"></p>
        <button class="btn btn-secondary" type="button" data-retry>Try again</button>
      </div>`;

    resultContent.querySelector('[data-slot="error-detail"]').textContent = text;
    resultContent.querySelector('[data-slot="error-hint"]').textContent = hint;
    resultContent.querySelector('[data-retry]')?.addEventListener('click', () => form?.requestSubmit());

    announce(`Request failed. ${text}`);
    revealResult();
  }

  messageInput?.addEventListener('input', () => {
    updateCounter();
    if (messageInput.value.trim()) clearFieldError('message');
  });

  Object.entries(fieldChecks).forEach(([key, field]) => {
    field.input?.addEventListener('change', () => {
      if (field.input.value) clearFieldError(key);
    });
  });

  $('#load-example')?.addEventListener('click', () => {
    if (submitting) return;
    const values = {
      channel: SAMPLE_PAYLOAD.channel,
      product: SAMPLE_PAYLOAD.product_family,
      warranty: SAMPLE_PAYLOAD.warranty_status,
      text: 'Water purifier showing error code E3 and leaking from the base.',
    };
    const channel = $('#channel');
    const product = $('#product');
    const warranty = $('#warranty');
    if (channel) channel.value = values.channel;
    if (product) product.value = values.product;
    if (warranty) warranty.value = values.warranty;
    if (messageInput) {
      messageInput.value = values.text;
      updateCounter();
      Object.keys(fieldChecks).forEach(clearFieldError);
      messageInput.focus();
      messageInput.setSelectionRange(values.text.length, values.text.length);
    }
    resetResult();
    announce('Example request loaded. Select Suggest a team to route it.');
  });

  form?.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (submitting) return;

    const text = messageInput ? messageInput.value.trim() : '';
    if (!validateRequest(text)) return;
    Object.keys(fieldChecks).forEach(clearFieldError);

    const payload = {
      channel: $('#channel')?.value || 'unknown',
      product_family: $('#product')?.value || 'unknown',
      warranty_status: $('#warranty')?.value || 'unknown',
      request_text: text,
    };

    setLoading(true);
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 60000);

    try {
      const response = await fetch('/api/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify(payload),
        signal: controller.signal,
      });

      let data = null;
      try {
        data = await response.json();
      } catch {
        data = null;
      }

      if (!response.ok) {
        displayError(
          (data && typeof data.error === 'string' && data.error) || `The routing service returned HTTP ${response.status}.`,
          response.status,
        );
        return;
      }

      if (!data || typeof data.team !== 'string' || !data.reasons) {
        displayError('The service response was missing routing details.', 'invalid');
        return;
      }

      displayResult(data);
    } catch (error) {
      if (error && error.name === 'AbortError') {
        displayError('The request took too long to complete.', 'timeout');
      } else if (error instanceof TypeError) {
        displayError('The routing service could not be reached.', 'network');
      } else {
        displayError((error && error.message) || 'The request could not be completed.', 'unknown');
      }
    } finally {
      window.clearTimeout(timeout);
      setLoading(false);
    }
  });

  /* ----------------------------------------------------------
     Boot
     ---------------------------------------------------------- */

  updateCounter();
  showView(window.location.hash, { focus: false });
  if (!lastHealthFetch) checkHealth();

  // Keep the editor honest if the tab is restored from the back/forward cache.
  window.addEventListener('pageshow', (event) => {
    if (event.persisted) showView(window.location.hash, { focus: false });
  });
})();
