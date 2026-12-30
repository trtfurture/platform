(() => {
  'use strict';
  document.querySelectorAll('[data-school-whatsapp-form]').forEach((form) => {
    form.addEventListener('submit', (event) => {
      event.preventDefault();
      const phone = String(form.dataset.phone || '').replace(/\D/g, '');
      const school = form.dataset.school || 'the institution';
      if (!phone) return;
      const values = new FormData(form);
      const lines = [
        `Hello ${school}, I found your profile on Kenya Schools and would like to make an admissions enquiry.`,
        values.get('programme') ? `Grade / programme: ${values.get('programme')}` : '',
        values.get('intake') ? `Preferred intake: ${values.get('intake')}` : '',
        values.get('budget') ? `Fee budget: ${values.get('budget')}` : '',
        values.get('question') ? `Question: ${values.get('question')}` : ''
      ].filter(Boolean);
      const target = `https://wa.me/${phone}?text=${encodeURIComponent(lines.join('\n'))}`;
      const opened = window.open(target, '_blank', 'noopener,noreferrer');
      if (!opened) window.location.assign(target);
    });
  });
})();
