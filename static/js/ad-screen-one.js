(() => {
  'use strict';

  const messages = [
    'Big ideas begin here.',
    'Every campus has a story.',
    'Make room for possibility.',
    'A brighter way to discover.',
    'Where ambition finds direction.',
    'Good things are taking shape.',
    'Your next chapter starts here.',
    'Learning opens new horizons.',
    'A little space for big ideas.',
    'Discover something remarkable.',
    'The future has a place for you.',
    'Let curiosity lead the way.'
  ];

  function initialiseIdleScreen(screen) {
    const message = screen.querySelector('[data-ks-screen-one-message]');
    if (!message || messages.length < 2) return;

    let previousIndex = -1;
    let transitionTimer = 0;

    const chooseMessage = () => {
      let nextIndex = Math.floor(Math.random() * messages.length);
      while (nextIndex === previousIndex) {
        nextIndex = Math.floor(Math.random() * messages.length);
      }
      previousIndex = nextIndex;
      return messages[nextIndex];
    };

    const showMessage = () => {
      if (document.hidden) return;
      message.classList.add('is-changing');
      window.clearTimeout(transitionTimer);
      transitionTimer = window.setTimeout(() => {
        message.textContent = chooseMessage();
        message.classList.remove('is-changing');
      }, 260);
    };

    message.textContent = chooseMessage();

    const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!reducedMotion) window.setInterval(showMessage, 8500);
  }

  function start() {
    document.querySelectorAll('[data-ks-screen-one-idle]').forEach(initialiseIdleScreen);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start, { once: true });
  } else {
    start();
  }
})();
