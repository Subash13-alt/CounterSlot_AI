/* Shared helpers used by every page */

function esc(text) {
  var div = document.createElement('div');
  div.textContent = text == null ? '' : String(text);
  return div.innerHTML;
}

function toast(message, type) {
  var colors = { success: 'text-bg-success', error: 'text-bg-danger', warning: 'text-bg-warning', info: 'text-bg-primary' };
  var box = document.getElementById('toastBox');
  if (!box) return;
  var el = document.createElement('div');
  el.className = 'toast align-items-center border-0 ' + (colors[type] || colors.info);
  el.setAttribute('role', 'alert');
  el.innerHTML = '<div class="d-flex"><div class="toast-body">' + esc(message) +
    '</div><button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button></div>';
  box.appendChild(el);
  var t = new bootstrap.Toast(el, { delay: 4000 });
  el.addEventListener('hidden.bs.toast', function () { el.remove(); });
  t.show();
}

/* A toast that survives a page reload */
function toastAfterReload(message, type) {
  try { sessionStorage.setItem('pendingToast', JSON.stringify({ m: message, t: type || 'success' })); } catch (e) { /* ignore */ }
}
(function showPending() {
  try {
    var raw = sessionStorage.getItem('pendingToast');
    if (raw) {
      sessionStorage.removeItem('pendingToast');
      var p = JSON.parse(raw);
      document.addEventListener('DOMContentLoaded', function () { toast(p.m, p.t); });
    }
  } catch (e) { /* ignore */ }
})();

var pendingRequests = 0;
function loading(on) {
  var bar = document.getElementById('loadingBar');
  if (!bar) return;
  pendingRequests += on ? 1 : -1;
  if (on) { bar.classList.remove('done'); bar.classList.add('on'); }
  else if (pendingRequests <= 0) {
    pendingRequests = 0;
    bar.classList.add('done');
    setTimeout(function () { bar.classList.remove('on', 'done'); }, 350);
  }
}

/* fetch wrapper: always resolves to an object with ok true/false */
function api(url, options) {
  options = options || {};
  var init = { method: options.method || 'POST', headers: {} };
  if (options.form) {
    init.body = options.form;
  } else if (options.data !== undefined) {
    init.headers['Content-Type'] = 'application/json';
    init.body = JSON.stringify(options.data);
  }
  loading(true);
  return fetch(url, init).then(function (res) {
    if (res.status === 401) { window.location = '/login'; }
    return res.json().catch(function () { return { ok: false, error: 'Unexpected server response.' }; });
  }).catch(function () {
    return { ok: false, error: 'Could not reach the server. Check your connection.' };
  }).then(function (data) { loading(false); return data; });
}

function apiGet(url) { return api(url, { method: 'GET' }); }

/* Run an action from a button: spinner, toast, optional reload */
function act(button, url, data, opts) {
  opts = opts || {};
  var original = button ? button.innerHTML : '';
  if (button) { button.disabled = true; button.innerHTML = '<span class="spinner-border spinner-border-sm"></span>'; }
  return api(url, { data: data || {} }).then(function (res) {
    if (button) { button.disabled = false; button.innerHTML = original; }
    if (res.ok) {
      if (opts.reload !== false) { toastAfterReload(res.message || 'Done', 'success'); location.reload(); }
      else if (res.message) toast(res.message, 'success');
    } else {
      toast(res.error || 'Something went wrong.', 'error');
    }
    return res;
  });
}

/* WhatsApp click-to-chat. Numbers in the demo are samples. */
function article(word) { return /^[aeiou]/i.test(word) ? 'an' : 'a'; }
function whatsappLink(phone, serviceName, apptCode) {
  var text;
  if (serviceName && apptCode) {
    text = 'Hello, I want to apply for ' + article(serviceName) + ' ' + serviceName +
      '. I have booked an appointment through CounterSlot AI (ID: ' + apptCode +
      '). Please confirm document requirements and availability.';
  } else if (serviceName) {
    text = 'Hello, I want to apply for ' + article(serviceName) + ' ' + serviceName +
      '. I found your centre on CounterSlot AI. Please confirm document requirements and availability.';
  } else {
    text = 'Hello, I found your centre on CounterSlot AI. Please tell me which services and documents you handle.';
  }
  return 'https://wa.me/' + phone + '?text=' + encodeURIComponent(text);
}
document.addEventListener('click', function (e) {
  var btn = e.target.closest('.js-wa');
  if (!btn) return;
  e.preventDefault();
  window.open(whatsappLink(btn.dataset.phone, btn.dataset.service, btn.dataset.appt), '_blank', 'noopener');
  toast('Opening WhatsApp with a ready-made message (sample number for the demo).', 'info');
});

function statusClass(status) { return 'st-' + String(status).toLowerCase().replace(/\s+/g, '-'); }

/* Service knowledge card, used by the assistant and the services page */
var CONFIRM_LABEL = { charges: 'charges', processing_time: 'time', eligibility: 'eligibility' };
function confirmTag(service, field) {
  return service.confirm_fields.indexOf(field) >= 0 ? '<span class="confirm-tag"><i class="bi bi-exclamation-triangle"></i> Confirm before relying on this</span>' : '';
}
function renderServiceCard(s, checklist, opts) {
  opts = opts || {};
  var html = '<div class="svc-card"><div class="svc-head"><i class="bi ' + esc(s.icon) + '"></i><div><div class="fw-semibold">' +
    esc(s.name) + '</div><div class="small text-muted">' + esc(s.name_ta) + '</div></div></div><div class="svc-body">';
  html += '<div class="svc-sec"><p class="mb-0">' + esc(s.description) + '</p></div>';
  html += '<div class="svc-sec"><h6>Eligibility ' + confirmTag(s, 'eligibility') + '</h6><div>' + esc(s.eligibility) + '</div></div>';
  html += '<div class="svc-sec"><h6>How to apply</h6><ol class="svc-steps">' + s.procedure.map(function (p) { return '<li>' + esc(p) + '</li>'; }).join('') + '</ol></div>';

  html += '<div class="svc-sec"><h6>Required documents</h6>';
  if (checklist) {
    html += checklist.items.map(function (i) {
      var icon = i.have ? '<i class="bi bi-check-circle-fill ok"></i>' : (i.optional ? '<i class="bi bi-dash-circle opt"></i>' : '<i class="bi bi-x-circle-fill no"></i>');
      var tag = i.have ? '<span class="status-badge st-pass">Available</span>' : (i.optional ? '<span class="status-badge st-warn">Optional / if applicable</span>' : '<span class="status-badge st-fail">Missing</span>');
      return '<div class="doc-line">' + icon + '<span>' + esc(i.name) + '</span>' + tag + '</div>';
    }).join('');
    html += '<div class="small mt-2 ' + (checklist.missing.length ? 'text-danger' : 'text-success') + '">' +
      (checklist.missing.length ? 'You have ' + checklist.required_have + ' of ' + checklist.required_total + ' required documents. Missing: ' + esc(checklist.missing.join(', ')) + '.' : 'All required documents are marked available.') + '</div>';
  } else {
    html += s.documents.map(function (d) {
      return '<div class="doc-line"><i class="bi bi-file-earmark-text text-primary"></i><span>' + esc(d.name) + (d.optional ? ' <span class="text-muted">(if applicable)</span>' : '') + '</span></div>';
    }).join('');
  }
  html += '</div>';

  html += '<div class="fact-grid svc-sec"><div class="fact"><small>Estimated charges ' + confirmTag(s, 'charges') + '</small>' + esc(s.charges) + '</div>' +
    '<div class="fact"><small>Processing time ' + confirmTag(s, 'processing_time') + '</small>' + esc(s.processing_time) + '</div>' +
    '<div class="fact"><small>Online application</small>' + (s.online_available ? '<i class="bi bi-check-circle-fill text-success"></i> Possible. ' : '<i class="bi bi-x-circle-fill text-danger"></i> Not available. ') + esc(s.online_note) +
    (s.online_available && s.online_url ? ' <a href="' + esc(s.online_url) + '" target="_blank" rel="noopener">Open portal</a>' : '') + '</div></div>';

  html += '<div class="alert alert-primary py-2 small mb-2"><i class="bi bi-signpost-split me-1"></i><b>Next step:</b> ' + esc(s.next_step) + '</div>';
  html += '<div class="small text-muted mb-3"><i class="bi bi-info-circle"></i> Sample information for the demo. Always confirm fees, timelines and rules with the official portal or the centre.</div>';
  if (!opts.noActions) {
    html += '<div class="d-flex flex-wrap gap-2">' +
      '<a class="btn btn-primary btn-sm" href="/documents?service=' + s.id + '"><i class="bi bi-folder-check"></i> Check my documents</a>' +
      '<a class="btn btn-outline-primary btn-sm" href="/centres?service=' + s.id + '"><i class="bi bi-geo-alt"></i> Find centres</a>' +
      '<a class="btn btn-outline-primary btn-sm" href="/book?service=' + s.id + '"><i class="bi bi-calendar-check"></i> Book appointment</a></div>';
  }
  return html + '</div></div>';
}

document.addEventListener('DOMContentLoaded', function () {
  /* Operator sidebar links switch tabs on the operator page */
  var links = document.querySelectorAll('.op-link');
  if (links.length) {
    var onOperator = location.pathname === '/operator';
    function show(tab) {
      links.forEach(function (l) { l.classList.toggle('active', onOperator && l.dataset.tab === tab); });
      var trigger = document.querySelector('[data-op-tab="' + tab + '"]');
      if (trigger && window.bootstrap) bootstrap.Tab.getOrCreateInstance(trigger).show();
    }
    if (onOperator) {
      show((location.hash || '#overview').slice(1));
      window.addEventListener('hashchange', function () { show((location.hash || '#overview').slice(1)); });
      links.forEach(function (l) {
        l.addEventListener('click', function () {
          var off = document.getElementById('sidebar');
          if (off && window.innerWidth < 992) bootstrap.Offcanvas.getOrCreateInstance(off).hide();
        });
      });
    }
  }
});
