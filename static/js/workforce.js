(() => {
  'use strict';

  const roleSelect = document.getElementById('workforce-role');
  const registerForm = document.querySelector('[data-workforce-register]');
  if (roleSelect && registerForm) {
    const refreshRoleFields = () => {
      const role = roleSelect.value;
      registerForm.querySelectorAll('[data-role-only]').forEach((group) => {
        const visible = group.dataset.roleOnly === role;
        group.hidden = !visible;
        group.querySelectorAll('input,select,textarea').forEach((input) => {
          input.disabled = !visible;
          if (!visible) input.required = false;
        });
      });
      const organisation = registerForm.querySelector('[name="organisation_name"]');
      if (organisation) organisation.required = role === 'employer';
      const guardian = registerForm.querySelector('[name="guardian_consent"]');
      if (guardian) guardian.required = role === 'parent';
    };
    roleSelect.addEventListener('change', refreshRoleFields);
    refreshRoleFields();
  }

  const root = document.querySelector('[data-assistant-widget]');
  if (!root) return;
  const launch = root.querySelector('.ks-assistant-launch');
  const panel = root.querySelector('.ks-assistant-panel');
  const close = root.querySelector('.ks-assistant-close');
  const messages = root.querySelector('.ks-assistant-messages');
  const askForm = root.querySelector('.ks-assistant-form');
  const input = root.querySelector('#ks-assistant-input');
  const humanButton = root.querySelector('[data-assistant-human]');
  const supportForm = root.querySelector('.ks-assistant-support-form');

  function setOpen(open) {
    panel.hidden = !open;
    launch.setAttribute('aria-expanded', String(open));
    if (open) input.focus();
  }
  function appendMessage(text, links = [], kind = 'assistant') {
    const bubble = document.createElement('p');
    bubble.className = kind === 'user' ? 'ks-assistant-message' : 'ks-assistant-note';
    bubble.textContent = text;
    messages.appendChild(bubble);
    if (Array.isArray(links) && links.length) {
      const list = document.createElement('div');
      list.className = 'ks-assistant-links';
      links.slice(0, 5).forEach((item) => {
        if (!item || typeof item.url !== 'string' || !item.url.startsWith('/') || item.url.startsWith('//')) return;
        const link = document.createElement('a');
        link.href = item.url;
        link.textContent = String(item.label || 'Open page').slice(0, 120);
        list.appendChild(link);
      });
      if (list.childElementCount) messages.appendChild(list);
    }
    messages.scrollTop = messages.scrollHeight;
  }
  document.querySelectorAll('[data-open-kenyaschools-assistant]').forEach((button) => button.addEventListener('click', () => setOpen(true)));
  launch.addEventListener('click', () => setOpen(panel.hidden));
  close.addEventListener('click', () => setOpen(false));
  askForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const message = input.value.trim();
    if (message.length < 2) return;
    appendMessage(message, [], 'user');
    input.value = '';
    const send = askForm.querySelector('button');
    send.disabled = true;
    send.textContent = '…';
    try {
      const response = await fetch('/api/assistant', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({ message })
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.message || 'The assistant is unavailable right now.');
      appendMessage(result.answer || 'I could not find a reliable answer. Please contact our support team.', result.links || []);
    } catch (error) {
      appendMessage(error.message || 'The assistant is unavailable. Please try again or contact human support.');
    } finally {
      send.disabled = false;
      send.textContent = 'Send';
    }
  });
  humanButton.addEventListener('click', () => {
    supportForm.hidden = !supportForm.hidden;
    if (!supportForm.hidden) supportForm.querySelector('[name="name"]').focus();
  });
  supportForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const formData = new FormData(supportForm);
    const payload = Object.fromEntries(formData.entries());
    try {
      const response = await fetch('/api/assistant/support', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify(payload)
      });
      const result = await response.json();
      if (!response.ok || !result.ok) throw new Error(result.message || 'Your message could not be submitted.');
      supportForm.reset();
      supportForm.hidden = true;
      appendMessage(`${result.message} Reference: ${result.ticket}`);
    } catch (error) {
      appendMessage(error.message || 'Your message could not be submitted. Please try again.');
    }
  });
})();
