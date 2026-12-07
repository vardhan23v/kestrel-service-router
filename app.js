const form = document.querySelector('#request-form');
const submitButton = document.querySelector('#submit');
const resultCard = document.querySelector('#result-card');
const resultContent = document.querySelector('#result-content');
const resultState = document.querySelector('#result-state');
const message = document.querySelector('#message');
const messageError = document.querySelector('#message-error');
const count = document.querySelector('#character-count');
const modelStatusText = document.querySelector('#model-status-text');
const modelStatusTitle = document.querySelector('#model-status-title');
const modelStatusSubtitle = document.querySelector('#model-status-subtitle');
const modelStatusDots = document.querySelectorAll('.model-status-dot');

const escapeText = (value) => String(value ?? '');

async function updateModelStatus() {
  try {
    const response = await fetch('/api/health', { headers: { Accept: 'application/json' } });
    if (!response.ok) throw new Error('Health check failed');
    const data = await response.json();
    if (data.model_loaded || data.model_present) {
      modelStatusText.textContent = 'Available for suggestions';
      modelStatusTitle.textContent = 'Local routing model ready';
      modelStatusSubtitle.textContent = 'No external AI service';
      modelStatusDots.forEach((dot) => dot.classList.remove('is-warning'));
    } else {
      modelStatusText.textContent = 'Model needs setup';
      modelStatusTitle.textContent = 'Routing model unavailable';
      modelStatusSubtitle.textContent = 'Suggestions may not be available';
      modelStatusDots.forEach((dot) => dot.classList.add('is-warning'));
    }
  } catch {
    modelStatusText.textContent = 'Status unavailable';
    modelStatusTitle.textContent = 'Routing service status unknown';
    modelStatusSubtitle.textContent = 'You can still try a request';
    modelStatusDots.forEach((dot) => dot.classList.add('is-warning'));
  }
}

updateModelStatus();

message.addEventListener('input', () => {
  count.textContent = `${message.value.length.toLocaleString()} / 2,000`;
  if (message.value.trim()) clearFieldError();
});

function clearFieldError() {
  messageError.hidden = true;
  messageError.textContent = '';
  message.closest('.field').classList.remove('invalid');
  message.removeAttribute('aria-invalid');
}

function showFieldError(text) {
  messageError.textContent = text;
  messageError.hidden = false;
  message.closest('.field').classList.add('invalid');
  message.setAttribute('aria-invalid', 'true');
  message.focus();
}

function setLoading(loading) {
  submitButton.disabled = loading;
  submitButton.querySelector('span:first-child').textContent = loading ? 'Reviewing request…' : 'Suggest a team';
  submitButton.setAttribute('aria-busy', String(loading));
  resultCard.setAttribute('aria-busy', String(loading));
  resultCard.classList.toggle('loading', loading);
  if (loading) {
    resultState.textContent = 'WORKING';
    resultCard.classList.remove('error-state');
  }
}

function displayError(messageText) {
  resultCard.classList.remove('has-result', 'loading');
  resultCard.classList.add('error-state');
  resultState.textContent = 'NEEDS ATTENTION';
  resultContent.replaceChildren();
  const heading = document.createElement('h2');
  heading.id = 'result-title';
  heading.textContent = 'We couldn’t make a suggestion';
  const text = document.createElement('p');
  text.className = 'reason-text';
  text.textContent = messageText;
  const action = document.createElement('p');
  action.className = 'reason-text error-action';
  action.textContent = 'Check the request details and try again. If the problem continues, contact the site owner.';
  resultContent.append(heading, text, action);
}

function displayResult(data) {
  resultCard.classList.remove('loading', 'error-state');
  resultCard.classList.add('has-result');
  resultState.textContent = data.review_recommended ? 'REVIEW SUGGESTED' : 'SUGGESTION READY';
  resultContent.replaceChildren();

  const heading = document.createElement('h2');
  heading.textContent = 'Suggested team';
  const team = document.createElement('p');
  team.className = 'team-label';
  team.textContent = escapeText(data.team);
  const badges = document.createElement('div');
  badges.className = 'result-badge-row';
  const confidence = document.createElement('span');
  confidence.className = 'result-badge';
  confidence.textContent = data.review_recommended ? 'Employee review recommended' : 'Clear routing signals';
  badges.append(confidence);
  const reasonTitle = document.createElement('p');
  reasonTitle.className = 'reason-heading';
  reasonTitle.textContent = 'Why this team';
  const reason = document.createElement('p');
  reason.className = 'reason-text';
  reason.textContent = escapeText(data.reasons?.summary || 'The request details were matched with similar historical service requests.');
  const divider = document.createElement('div');
  divider.className = 'result-divider';
  const note = document.createElement('p');
  note.className = 'reason-text';
  note.textContent = escapeText(data.confidence_note || 'Review the request before dispatch. This is a suggestion, not a final decision.');
  resultContent.append(heading, team, badges, reasonTitle, reason, divider, note);
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const requestText = message.value.trim();
  if (!requestText) {
    showFieldError('Add a short description of the customer’s issue before routing.');
    return;
  }
  clearFieldError();
  const payload = {
    channel: document.querySelector('#channel').value,
    product_family: document.querySelector('#product').value,
    warranty_status: document.querySelector('#warranty').value,
    request_text: requestText,
  };

  setLoading(true);
  try {
    const response = await fetch('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    let data;
    try { data = await response.json(); } catch { throw new Error('The service returned an unreadable response.'); }
    if (!response.ok) throw new Error(data.error || 'The routing service could not complete this request.');
    if (!data.team || !data.reasons) throw new Error('The service response was missing routing details.');
    displayResult(data);
  } catch (error) {
    displayError(error instanceof TypeError ? 'The routing service could not be reached.' : (error.message || 'The request could not be completed.'));
  } finally {
    setLoading(false);
  }
});
