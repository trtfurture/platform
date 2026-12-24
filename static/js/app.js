(() => {
  const toggle = document.querySelector('.nav-toggle');
  const nav = document.querySelector('.main-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', () => {
      const open = nav.classList.toggle('is-open');
      toggle.setAttribute('aria-expanded', String(open));
      toggle.textContent = open ? 'Close' : 'Menu';
    });
  }

  // PWA installation. Chrome/Android uses the native prompt; iOS users receive clear Add to Home Screen guidance.
  const installButton = document.getElementById('pwa-install');
  let deferredInstallPrompt = null;
  const standalone = window.matchMedia?.('(display-mode: standalone)').matches || window.navigator.standalone === true;
  const isIos = /iphone|ipad|ipod/i.test(navigator.userAgent) && !window.MSStream;
  if (installButton && !standalone) {
    // Keep a visible install entry point even in browsers that do not expose
    // beforeinstallprompt; the click handler then explains the browser menu path.
    installButton.hidden = false;
    window.addEventListener('beforeinstallprompt', (event) => {
      event.preventDefault();
      deferredInstallPrompt = event;
      installButton.hidden = false;
    });
    if (isIos) installButton.hidden = false;
    installButton.addEventListener('click', async () => {
      if (deferredInstallPrompt) {
        deferredInstallPrompt.prompt();
        await deferredInstallPrompt.userChoice;
        deferredInstallPrompt = null;
        installButton.hidden = true;
      } else if (isIos) {
        window.alert('To install Kenya Schools on your iPhone or iPad: open the Share menu in Safari, choose “Add to Home Screen”, then tap Add.');
      } else {
        window.alert('Open your browser menu and choose “Install app” or “Add to Home screen” to install Kenya Schools.');
      }
    });
    window.addEventListener('appinstalled', () => { installButton.hidden = true; deferredInstallPrompt = null; });
  }

  // TV-style sponsored playlists: each campaign runs all of its scenes before the next campaign starts.
  document.querySelectorAll('[data-ad-campaign-rotator]').forEach((rotator) => {
    const campaigns = [...rotator.querySelectorAll('[data-ad-campaign]')];
    if (!campaigns.length) return;
    let campaignIndex = 0;
    let sceneIndex = 0;
    let timer = null;
    let activeVideo = null;
    let stoppedForVisibility = false;
    const clearPlayback = () => {
      if (timer) window.clearTimeout(timer);
      timer = null;
      if (activeVideo) {
        activeVideo.pause?.();
        activeVideo.onended = null;
        activeVideo.onerror = null;
      }
      activeVideo = null;
    };
    const markImpression = (campaign) => {
      const endpoint = campaign?.dataset?.adImpressionUrl;
      if (!endpoint || campaign.dataset.impressionSent === '1') return;
      campaign.dataset.impressionSent = '1';
      fetch(endpoint, { method: 'POST', credentials: 'same-origin', headers: { 'X-Requested-With': 'fetch' } }).catch(() => {});
    };
    const setProgress = (campaign, seconds) => {
      const bar = campaign.querySelector('[data-ad-campaign-progress]');
      if (!bar) return;
      bar.style.transition = 'none';
      bar.style.transform = 'scaleX(0)';
      requestAnimationFrame(() => {
        bar.style.transition = `transform ${Math.max(3, seconds)}s linear`;
        bar.style.transform = 'scaleX(1)';
      });
    };
    const nextScene = () => {
      clearPlayback();
      const current = campaigns[campaignIndex];
      const scenes = [...current.querySelectorAll('[data-ad-scene]')];
      if (sceneIndex + 1 < scenes.length) {
        sceneIndex += 1;
        playScene();
      } else {
        campaignIndex = (campaignIndex + 1) % campaigns.length;
        sceneIndex = 0;
        showCampaign();
      }
    };
    const playScene = () => {
      clearPlayback();
      const campaign = campaigns[campaignIndex];
      const scenes = [...campaign.querySelectorAll('[data-ad-scene]')];
      if (!scenes.length) return;
      const scene = scenes[sceneIndex];
      scenes.forEach((item, index) => {
        const active = index === sceneIndex;
        item.classList.toggle('is-active', active);
        item.setAttribute('aria-hidden', String(!active));
      });
      const configuredSeconds = Math.max(3, Math.min(60, Number(scene.dataset.duration || 8)));
      const video = scene.querySelector('video');
      if (video) {
        activeVideo = video;
        video.currentTime = 0;
        video.muted = true;
        video.playsInline = true;
        video.onended = nextScene;
        video.onerror = () => { if (timer) window.clearTimeout(timer); setProgress(campaign, configuredSeconds); timer = window.setTimeout(nextScene, configuredSeconds * 1000); };
        setProgress(campaign, configuredSeconds);
        const playing = video.play?.();
        if (playing && typeof playing.catch === 'function') {
          playing.catch(() => {
            if (activeVideo === video) {
              if (timer) window.clearTimeout(timer);
              setProgress(campaign, configuredSeconds);
              timer = window.setTimeout(nextScene, configuredSeconds * 1000);
            }
          });
        } else if (!playing) {
          timer = window.setTimeout(nextScene, configuredSeconds * 1000);
        }
        // A safety timeout prevents one damaged/unfinished video from blocking the screen indefinitely.
        if (!timer) timer = window.setTimeout(() => { if (activeVideo === video) nextScene(); }, 180000);
      } else {
        setProgress(campaign, configuredSeconds);
        timer = window.setTimeout(nextScene, configuredSeconds * 1000);
      }
    };
    const showCampaign = () => {
      clearPlayback();
      campaigns.forEach((campaign, index) => {
        const active = index === campaignIndex;
        campaign.classList.toggle('is-active', active);
        campaign.setAttribute('aria-hidden', String(!active));
        if (active) campaign.removeAttribute('tabindex');
        else campaign.setAttribute('tabindex', '-1');
      });
      markImpression(campaigns[campaignIndex]);
      playScene();
    };
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        stoppedForVisibility = true;
        clearPlayback();
      } else if (stoppedForVisibility && rotator.isConnected) {
        stoppedForVisibility = false;
        playScene();
      }
    });
    showCampaign();
  });

  // Practical campaign editor: add/remove/reorder scenes and preview the sequence before publishing.
  document.querySelectorAll('[data-ad-tv-editor]').forEach((editor) => {
    const form = editor.closest('form');
    const list = editor.querySelector('[data-ad-scene-list]');
    const template = editor.querySelector('[data-ad-scene-template]');
    const preview = editor.querySelector('[data-ad-tv-preview]');
    const stage = editor.querySelector('[data-preview-stage]');
    const counter = editor.querySelector('[data-preview-counter]');
    const status = editor.querySelector('[data-preview-status]');
    if (!form || !list || !template || !preview || !stage) return;
    let previewTimer = null;
    let previewVideo = null;
    let previewIndex = 0;
    let previewRunning = false;
    const cards = () => [...list.querySelectorAll('[data-ad-scene-card]')];
    const cleanupPreview = () => {
      if (previewTimer) window.clearTimeout(previewTimer);
      previewTimer = null;
      if (previewVideo) { previewVideo.pause?.(); previewVideo.onended = null; }
      previewVideo = null;
    };
    const renumber = () => cards().forEach((card, index) => {
      const number = card.querySelector('[data-ad-scene-number]');
      if (number) number.textContent = String(index + 1).padStart(2, '0');
      const remove = card.querySelector('[data-scene-remove]');
      if (remove) remove.disabled = cards().length <= 1;
      const up = card.querySelector('[data-scene-up]');
      const down = card.querySelector('[data-scene-down]');
      if (up) up.disabled = index === 0;
      if (down) down.disabled = index === cards().length - 1;
    });
    const updateCurrentMedia = (card, file) => {
      const box = card.querySelector('[data-scene-current-media]');
      if (!box || !file) return;
      const url = URL.createObjectURL(file);
      box.replaceChildren();
      let media;
      if (file.type.startsWith('video/')) {
        media = document.createElement('video'); media.controls = true; media.muted = true; media.preload = 'metadata'; media.src = url;
      } else {
        media = document.createElement('img'); media.alt = 'Selected scene artwork'; media.src = url;
      }
      box.append(media);
    };
    editor.addEventListener('click', (event) => {
      const add = event.target.closest('[data-add-ad-scene]');
      const remove = event.target.closest('[data-scene-remove]');
      const up = event.target.closest('[data-scene-up]');
      const down = event.target.closest('[data-scene-down]');
      const play = event.target.closest('[data-preview-campaign]');
      const stop = event.target.closest('[data-preview-stop]');
      if (add) {
        if (cards().length >= 20) { window.alert('A campaign can contain up to 20 scenes.'); return; }
        const clone = template.content.cloneNode(true);
        list.append(clone);
        renumber();
      }
      if (remove) {
        if (cards().length > 1) remove.closest('[data-ad-scene-card]')?.remove();
        renumber();
      }
      if (up || down) {
        const card = (up || down).closest('[data-ad-scene-card]');
        if (!card) return;
        if (up && card.previousElementSibling) list.insertBefore(card, card.previousElementSibling);
        if (down && card.nextElementSibling) list.insertBefore(card.nextElementSibling, card);
        renumber();
      }
      if (play) startPreview();
      if (stop) stopPreview();
    });
    const acceptMediaFile = (card, file) => {
      if (!card || !file) return;
      const allowed = ['image/jpeg','image/png','image/webp','video/mp4','video/webm'];
      const limit = file.type.startsWith('video/') ? 30 * 1024 * 1024 : 8 * 1024 * 1024;
      if (!allowed.includes(file.type) || file.size > limit) {
        window.alert('Choose JPG, PNG or WebP up to 8MB, or MP4/WebM video up to 30MB.');
        return;
      }
      const input = card.querySelector('input[name="scene_media[]"]');
      if (!input) return;
      const transfer = new DataTransfer(); transfer.items.add(file); input.files = transfer.files;
      updateCurrentMedia(card, file);
      const drop = card.querySelector('[data-ad-dropzone]');
      if (drop) { const strong = drop.querySelector('strong'); if (strong) strong.textContent = file.name; drop.classList.add('has-file'); }
    };
    editor.addEventListener('change', (event) => {
      if (event.target.matches('input[type="file"][name="scene_media[]"]')) {
        acceptMediaFile(event.target.closest('[data-ad-scene-card]'), event.target.files?.[0]);
      }
    });
    editor.addEventListener('dragover', (event) => {
      const zone = event.target.closest('[data-ad-dropzone]');
      if (zone && event.dataTransfer?.types?.includes('Files')) { event.preventDefault(); zone.classList.add('is-over'); }
    });
    editor.addEventListener('dragleave', (event) => {
      const zone = event.target.closest('[data-ad-dropzone]');
      if (zone && !zone.contains(event.relatedTarget)) zone.classList.remove('is-over');
    });
    editor.addEventListener('drop', (event) => {
      const zone = event.target.closest('[data-ad-dropzone]');
      if (!zone || !event.dataTransfer?.files?.length) return;
      event.preventDefault(); zone.classList.remove('is-over');
      acceptMediaFile(zone.closest('[data-ad-scene-card]'), event.dataTransfer.files[0]);
    });
    let dragging = null;
    list.addEventListener('dragstart', (event) => {
      const card = event.target.closest('[data-ad-scene-card]');
      if (!card) return;
      dragging = card; card.classList.add('is-dragging');
      event.dataTransfer.effectAllowed = 'move';
    });
    list.addEventListener('dragover', (event) => {
      if (!dragging) return;
      event.preventDefault();
      const target = event.target.closest('[data-ad-scene-card]');
      if (target && target !== dragging) {
        const rect = target.getBoundingClientRect();
        const after = event.clientY > rect.top + rect.height / 2;
        list.insertBefore(dragging, after ? target.nextElementSibling : target);
      }
    });
    list.addEventListener('dragend', () => { if (dragging) dragging.classList.remove('is-dragging'); dragging = null; renumber(); });
    const getSceneData = (card) => {
      const value = (selector) => card.querySelector(selector)?.value?.trim() || '';
      const file = card.querySelector('input[type="file"]')?.files?.[0];
      const mediaBox = card.querySelector('[data-scene-current-media]');
      const currentVideo = mediaBox?.dataset?.existingVideo || '';
      const currentImage = mediaBox?.dataset?.existingImage || '';
      return {
        title: value('input[name="scene_title[]"]') || form.querySelector('[name="title"]')?.value || 'School spotlight',
        subtitle: value('input[name="scene_subtitle[]"]') || form.querySelector('[name="subtitle"]')?.value || '',
        duration: Math.max(3, Math.min(60, Number(value('input[name="scene_duration[]"]') || 8))),
        transition: value('select[name="scene_transition[]"]') || 'fade',
        font: value('select[name="scene_font[]"]') || 'modern',
        animation: value('select[name="scene_animation[]"]') || 'fade-up',
        layout: value('select[name="scene_layout[]"]') || 'cinematic',
        position: value('select[name="scene_position[]"]') || 'left',
        color: value('input[name="scene_color[]"]') || '#ffffff',
        file,
        src: file ? URL.createObjectURL(file) : (currentVideo || currentImage),
        isVideo: file ? file.type.startsWith('video/') : Boolean(currentVideo)
      };
    };
    const renderPreviewScene = () => {
      const sceneCards = cards();
      if (!previewRunning || !sceneCards.length) return stopPreview();
      cleanupPreview();
      const data = getSceneData(sceneCards[previewIndex]);
      preview.hidden = false;
      counter.textContent = `Scene ${previewIndex + 1} of ${sceneCards.length}`;
      status.textContent = data.isVideo ? 'Video plays to its ending.' : `Image holds for ${data.duration} seconds.`;
      stage.replaceChildren();
      const frame = document.createElement('div'); frame.className = 'ad-preview-live-frame';
      const mediaWrap = document.createElement('div'); mediaWrap.className = 'ad-preview-live-media';
      if (data.src) {
        let media;
        if (data.isVideo) {
          media = document.createElement('video'); media.src = data.src; media.muted = true; media.playsInline = true; media.controls = true; media.preload = 'metadata';
          previewVideo = media;
        } else {
          media = document.createElement('img'); media.src = data.src; media.alt = data.title;
        }
        mediaWrap.append(media);
      } else {
        const placeholder = document.createElement('div'); placeholder.className = 'ad-preview-live-placeholder'; placeholder.textContent = 'Upload artwork or video for this scene'; mediaWrap.append(placeholder);
      }
      const copy = document.createElement('div'); copy.className = `ad-preview-live-copy ad-font-${data.font} ad-layout-${data.layout} ad-text-${data.position} ad-motion-${data.animation}`;
      copy.style.setProperty('--ad-copy-color', data.color);
      const heading = document.createElement('strong'); heading.textContent = data.title;
      const message = document.createElement('span'); message.textContent = data.subtitle;
      const cta = document.createElement('em'); cta.textContent = 'Discover this school ↗';
      copy.append(heading, message, cta); frame.append(mediaWrap, copy); stage.append(frame);
      const next = () => {
        if (!previewRunning) return;
        previewIndex += 1;
        if (previewIndex >= sceneCards.length) { counter.textContent = 'Campaign complete'; status.textContent = 'The next campaign on this screen would now start.'; previewRunning = false; return; }
        renderPreviewScene();
      };
      if (previewVideo) {
        previewVideo.onended = next;
        const result = previewVideo.play?.();
        if (result && typeof result.catch === 'function') result.catch(() => { status.textContent = 'Video preview could not autoplay; use its play control. Moving on after the fallback time.'; previewTimer = window.setTimeout(next, data.duration * 1000); });
        previewTimer = window.setTimeout(() => { if (previewVideo) next(); }, 180000);
      } else {
        previewTimer = window.setTimeout(next, data.duration * 1000);
      }
    };
    function startPreview() { cleanupPreview(); previewRunning = true; previewIndex = 0; renderPreviewScene(); }
    function stopPreview() { cleanupPreview(); previewRunning = false; preview.hidden = true; counter.textContent = 'Ready'; status.textContent = 'Preview is private to this editor.'; }
    form.addEventListener('submit', (event) => {
      if (!cards().length) { event.preventDefault(); window.alert('Add at least one scene to this campaign.'); return; }
      if (cards().length > 20) { event.preventDefault(); window.alert('A campaign can contain up to 20 scenes.'); }
    });
    renumber();
  });

  // Live portal quote preview. The server recalculates the same quote on submission.
  document.querySelectorAll('[data-portal-calculator]').forEach((form) => {
    let prices = {};
    try { prices = JSON.parse(form.getAttribute('data-prices') || '{}'); } catch (_) { prices = {}; }
    const money = (amount) => `KES ${Number(amount || 0).toLocaleString('en-KE')}`;
    const selectedPackage = () => form.querySelector('input[name="package"]:checked');
    const updateQuote = () => {
      const selected = selectedPackage();
      if (!selected) return;
      const key = selected.value;
      const card = selected.closest('.portal-package-card');
      const packageName = card?.querySelector('.portal-package-name')?.textContent?.trim() || key;
      const base = Number(prices[key] || 0);
      const annual = Number(prices.annual_hosting || 0);
      const configuredKeys = new Set(prices._configured || []);
      const features = [...form.querySelectorAll('input[name="features"]:checked')].map((input) => {
        const featureCard = input.closest('.portal-addon');
        const featureName = featureCard?.querySelector('strong')?.textContent?.trim() || input.value;
        const amount = Number(prices[input.value] || 0);
        return { key: input.value, name: featureName, amount, configured: configuredKeys.has(input.value) };
      });
      const addons = features.reduce((sum, feature) => sum + feature.amount, 0);
      const oneTime = base + addons;
      const configured = configuredKeys.has(key) && configuredKeys.has('annual_hosting') && features.every((feature) => feature.configured);
      const depositPercent = Math.max(10, Math.min(100, Number(prices.deposit_percent || 50)));
      const depositAmount = Math.ceil(oneTime * depositPercent / 100);
      const remaining = Math.max(0, oneTime - depositAmount) + annual;
      const setText = (selector, value) => { const el = form.querySelector(selector); if (el) el.textContent = value; };
      setText('[data-quote-package]', packageName);
      setText('[data-quote-base]', configuredKeys.has(key) ? money(base) : 'Not configured');
      setText('[data-quote-addons]', money(addons));
      setText('[data-quote-onetime]', configured ? money(oneTime) : 'Awaiting configuration');
      setText('[data-quote-hosting]', configuredKeys.has('annual_hosting') ? money(annual) : 'Not configured');
      setText('[data-deposit-percent]', String(depositPercent));
      setText('[data-quote-deposit]', configured ? money(depositAmount) : 'Awaiting configuration');
      setText('[data-quote-balance]', configured ? money(remaining) : 'Awaiting configuration');
      setText('[data-quote-total]', configured && configuredKeys.has('annual_hosting') ? money(oneTime + annual) : 'Price to be configured');
      const featureContainer = form.querySelector('[data-quote-features]');
      if (featureContainer) {
        featureContainer.replaceChildren();
        features.forEach((feature) => {
          const row = document.createElement('div');
          row.className = 'portal-quote-feature-row';
          const name = document.createElement('span'); name.textContent = feature.name;
          const amount = document.createElement('strong'); amount.textContent = feature.configured ? money(feature.amount) : 'Price to be configured';
          row.append(name, amount); featureContainer.append(row);
        });
      }
      const note = form.querySelector('[data-quote-message]');
      if (note) note.textContent = !configured || !configuredKeys.has('annual_hosting')
        ? 'One or more selected prices are not configured yet. You can submit your requirements, but the team will confirm the quotation before requesting payment.'
        : 'This is the complete first-year estimate for the selected options. The team will confirm scope and delivery terms before any payment is due.';
      form.querySelectorAll('[data-package-price]').forEach((el) => {
        const value = Number(prices[el.dataset.packagePrice] || 0);
        el.textContent = configuredKeys.has(el.dataset.packagePrice) ? money(value) : 'Price to be configured';
      });
      form.querySelectorAll('[data-feature-price]').forEach((el) => {
        const value = Number(prices[el.dataset.featurePrice] || 0);
        el.textContent = configuredKeys.has(el.dataset.featurePrice) ? money(value) : 'Price to be configured';
      });
    };
    form.addEventListener('change', updateQuote);
    updateQuote();
  });

  // Save a public school page and its displayed images for offline viewing.
  document.querySelectorAll('[data-school-offline]').forEach((button) => {
    button.addEventListener('click', async () => {
      const status = button.parentElement?.querySelector('.offline-save-status');
      if (!('serviceWorker' in navigator)) { if (status) status.textContent = 'Offline saving is not available in this browser.'; return; }
      button.disabled = true;
      if (status) status.textContent = 'Saving this profile…';
      try {
        const registration = await navigator.serviceWorker.ready;
        const worker = registration.active || navigator.serviceWorker.controller;
        if (!worker) throw new Error('The offline service is not ready yet. Refresh and try again.');
        const assets = [...document.querySelectorAll('img[src]')].map((img) => img.getAttribute('src')).filter((src) => src && (src.startsWith('/') || src.startsWith(location.origin)));
        const channel = new MessageChannel();
        const result = await new Promise((resolve, reject) => {
          const timeout = window.setTimeout(() => reject(new Error('Saving took too long. Please try again while connected.')), 15000);
          channel.port1.onmessage = (event) => { window.clearTimeout(timeout); event.data?.ok ? resolve(event.data) : reject(new Error(event.data?.message || 'Could not save this page.')); };
          worker.postMessage({ type: 'CACHE_SCHOOL', url: location.pathname, assets }, [channel.port2]);
        });
        if (status) status.textContent = result.message || 'Saved. This profile is available offline on this device.';
        button.textContent = 'Saved for offline viewing';
      } catch (error) {
        if (status) status.textContent = error.message || 'Could not save this profile.';
        button.disabled = false;
      }
    });
  });

  // Featured-school ordering works with mouse drag-and-drop and phone-friendly arrow controls.
  const featuredList = document.getElementById('featured-sort-list');
  const featuredForm = document.getElementById('featured-order-form');
  const featuredInput = document.getElementById('featured-ordered-ids');
  if (featuredList && featuredForm && featuredInput) {
    let dragging = null;
    const refreshIds = () => { featuredInput.value = JSON.stringify([...featuredList.querySelectorAll('[data-school-id]')].filter((item) => item.querySelector('.featured-select')?.checked).map((item) => Number(item.dataset.schoolId))); };
    featuredList.addEventListener('dragstart', (event) => { const item = event.target.closest('[data-school-id]'); if (!item) return; dragging = item; item.classList.add('dragging'); event.dataTransfer.effectAllowed = 'move'; });
    featuredList.addEventListener('dragend', () => { dragging?.classList.remove('dragging'); dragging = null; refreshIds(); });
    featuredList.addEventListener('dragover', (event) => { event.preventDefault(); const target = event.target.closest('[data-school-id]'); if (!dragging || !target || target === dragging) return; const rect = target.getBoundingClientRect(); const after = event.clientY > rect.top + rect.height / 2; featuredList.insertBefore(dragging, after ? target.nextSibling : target); });
    featuredList.addEventListener('change', (event) => { if (event.target.matches('.featured-select')) refreshIds(); });
    featuredList.addEventListener('click', (event) => {
      const button = event.target.closest('.move-featured-up,.move-featured-down'); if (!button) return;
      const item = button.closest('[data-school-id]'); if (!item) return;
      if (button.classList.contains('move-featured-up') && item.previousElementSibling) featuredList.insertBefore(item, item.previousElementSibling);
      if (button.classList.contains('move-featured-down') && item.nextElementSibling) featuredList.insertBefore(item.nextElementSibling, item);
      refreshIds();
    });
    featuredForm.addEventListener('submit', refreshIds);
    refreshIds();
  }

  // Device-local saved schools and comparison shortlist. No account or private data is required.
  const storageRead = (key, fallback) => {
    try { const value = JSON.parse(localStorage.getItem(key) || 'null'); return value ?? fallback; }
    catch (_) { return fallback; }
  };
  const storageWrite = (key, value) => { try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch (_) { return false; } };
  const savedSchools = () => storageRead('kenyaSchoolsSavedV1', []);
  const compareSlugs = () => storageRead('kenyaSchoolsCompareV1', []);
  const schoolFromControl = (control) => ({
    slug: control.dataset.schoolSlug || '', name: control.dataset.schoolName || 'Institution',
    location: control.dataset.schoolLocation || 'Kenya', category: control.dataset.schoolCategory || '',
    levels: control.dataset.schoolLevels || '', accommodation: control.dataset.schoolAccommodation || '',
    ownership: control.dataset.schoolOwnership || '', curriculum: control.dataset.schoolCurriculum || '',
    image: control.dataset.schoolImage || '', url: `/school/${encodeURIComponent(control.dataset.schoolSlug || '')}`
  });
  const refreshSchoolControls = () => {
    const saved = savedSchools(); const compare = compareSlugs();
    document.querySelectorAll('[data-save-school]').forEach((button) => {
      const exists = saved.some((item) => item.slug === button.dataset.schoolSlug);
      button.textContent = exists ? 'Saved' : (button.closest('.profile-save-actions') ? 'Save school' : 'Save');
      button.classList.toggle('is-selected', exists); button.setAttribute('aria-pressed', String(exists));
    });
    document.querySelectorAll('[data-compare-school]').forEach((button) => {
      const exists = compare.includes(button.dataset.schoolSlug);
      button.textContent = exists ? 'Added to compare' : (button.closest('.profile-save-actions') ? 'Add to compare' : 'Compare');
      button.classList.toggle('is-selected', exists); button.setAttribute('aria-pressed', String(exists));
    });
    const dock = document.getElementById('compare-selection-dock');
    const count = document.getElementById('compare-selection-count');
    const link = document.getElementById('compare-selection-link');
    if (dock) dock.hidden = compare.length === 0;
    if (count) count.textContent = String(compare.length);
    if (link) { link.href = `/compare-schools?schools=${encodeURIComponent(compare.join(','))}`; link.setAttribute('aria-disabled', String(compare.length < 2)); link.classList.toggle('is-disabled', compare.length < 2); }
  };
  const renderSavedSchools = () => {
    const grid = document.getElementById('saved-school-grid'); if (!grid) return;
    const items = savedSchools(); grid.replaceChildren();
    if (!items.length) {
      const empty = document.createElement('div'); empty.className = 'saved-empty-state';
      const title = document.createElement('h2'); title.textContent = 'You have not saved a school yet.';
      const note = document.createElement('p'); note.textContent = 'Browse the directory and tap Save on any institution you would like to revisit.';
      const action = document.createElement('a'); action.className = 'button button-dark'; action.href = '/schools'; action.textContent = 'Explore schools';
      empty.append(title, note, action); grid.append(empty); return;
    }
    items.forEach((item) => {
      const card = document.createElement('article'); card.className = 'school-card saved-school-card';
      if (item.image) { const link = document.createElement('a'); link.className = 'school-card-image'; link.href = item.url; const image = document.createElement('img'); image.src = item.image; image.alt = `${item.name} campus`; image.loading = 'lazy'; link.append(image); card.append(link); }
      const body = document.createElement('div'); body.className = 'school-card-body';
      const name = document.createElement('h3'); const link = document.createElement('a'); link.href = item.url; link.textContent = item.name; name.append(link);
      const location = document.createElement('p'); location.className = 'school-location'; location.textContent = item.location || 'Kenya';
      const category = document.createElement('small'); category.className = 'saved-school-meta'; category.textContent = [item.category, item.levels].filter(Boolean).join(' · ');
      const actions = document.createElement('div'); actions.className = 'school-card-tools';
      const compare = document.createElement('button'); compare.type = 'button'; compare.className = 'mini-button'; compare.dataset.compareSchool = ''; compare.dataset.schoolSlug = item.slug; compare.textContent = 'Compare';
      const remove = document.createElement('button'); remove.type = 'button'; remove.className = 'mini-button'; remove.dataset.removeSavedSchool = ''; remove.dataset.schoolSlug = item.slug; remove.textContent = 'Remove';
      actions.append(compare, remove); body.append(name, location); if (category.textContent) body.append(category); body.append(actions); card.append(body); grid.append(card);
    });
    refreshSchoolControls();
  };
  document.addEventListener('click', (event) => {
    const saveButton = event.target.closest('[data-save-school]');
    if (saveButton) {
      const item = schoolFromControl(saveButton); if (!item.slug) return;
      const list = savedSchools(); const exists = list.some((entry) => entry.slug === item.slug);
      const next = exists ? list.filter((entry) => entry.slug !== item.slug) : [item, ...list].slice(0, 100);
      if (!storageWrite('kenyaSchoolsSavedV1', next)) { window.alert('This browser could not save the list. Check your device storage settings.'); return; }
      refreshSchoolControls(); renderSavedSchools(); return;
    }
    const compareButton = event.target.closest('[data-compare-school]');
    if (compareButton) {
      const slug = compareButton.dataset.schoolSlug; if (!slug) return;
      let list = compareSlugs();
      if (list.includes(slug)) list = list.filter((item) => item !== slug);
      else if (list.length >= 3) { window.alert('Compare up to three schools at a time. Remove one before adding another.'); return; }
      else list = [...list, slug];
      storageWrite('kenyaSchoolsCompareV1', list); refreshSchoolControls(); return;
    }
    const removeButton = event.target.closest('[data-remove-saved-school]');
    if (removeButton) {
      storageWrite('kenyaSchoolsSavedV1', savedSchools().filter((item) => item.slug !== removeButton.dataset.schoolSlug));
      renderSavedSchools(); return;
    }
    if (event.target.closest('[data-clear-compare]')) { storageWrite('kenyaSchoolsCompareV1', []); refreshSchoolControls(); }
  });
  refreshSchoolControls(); renderSavedSchools();

  const banner = document.getElementById('cookie-banner');
  const customPanel = document.getElementById('cookie-custom-panel');
  const cookie = (name) => document.cookie.split('; ').find((item) => item.startsWith(name + '='))?.split('=').slice(1).join('=') || '';
  const saveCookie = (name, value) => {
    const secure = location.protocol === 'https:' ? '; Secure' : '';
    document.cookie = `${name}=${encodeURIComponent(value)}; Max-Age=31536000; Path=/; SameSite=Lax${secure}`;
  };
  const analytics = document.getElementById('cookie-analytics');
  const hideCookiePanel = () => { if (banner) banner.hidden = true; if (customPanel) customPanel.hidden = true; };
  const setChoices = (allowAnalytics, mode) => {
    saveCookie('schools_analytics', allowAnalytics ? '1' : '0');
    saveCookie('schools_cookie_consent', mode);
    hideCookiePanel();
    window.location.reload();
  };
  if (banner) {
    if (!cookie('schools_cookie_consent')) banner.hidden = false;
    if (analytics) analytics.checked = cookie('schools_analytics') === '1';
    document.querySelectorAll('[data-cookie-all]').forEach((button) => button.addEventListener('click', () => setChoices(true, 'all')));
    document.querySelectorAll('[data-cookie-essential]').forEach((button) => button.addEventListener('click', () => setChoices(false, 'essential')));
    document.querySelectorAll('[data-cookie-customize]').forEach((button) => button.addEventListener('click', () => { if (customPanel) customPanel.hidden = false; }));
    document.querySelectorAll('[data-cookie-save]').forEach((button) => button.addEventListener('click', () => setChoices(Boolean(analytics?.checked), 'custom')));
    document.querySelectorAll('[data-cookie-cancel]').forEach((button) => button.addEventListener('click', () => { if (customPanel) customPanel.hidden = true; }));
    document.querySelectorAll('[data-open-cookie-settings]').forEach((button) => button.addEventListener('click', () => {
      banner.hidden = false;
      if (customPanel) customPanel.hidden = false;
      if (analytics) analytics.checked = cookie('schools_analytics') === '1';
      banner.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }));
  }

  // Directory-support forms save to the inbox; WhatsApp opens a prepared copy for the sender to send.
  document.querySelectorAll('[data-whatsapp-support-form]').forEach((form) => {
    form.addEventListener('submit', () => {
      const raw = form.getAttribute('data-whatsapp-phone') || '';
      let digits = raw.replace(/\D/g, '');
      if (digits.startsWith('2540') && digits.length === 13) digits = '254' + digits.slice(4);
      else if (digits.length === 10 && digits.startsWith('0')) digits = '254' + digits.slice(1);
      else if (digits.length === 9 && /^[17]/.test(digits)) digits = '254' + digits;
      else if (digits.startsWith('00')) digits = digits.slice(2);
      if (digits.length < 10 || digits.length > 15) return;
      const value = (name) => form.querySelector(`[name="${name}"]`)?.value?.trim() || '';
      const message = ['Hello Kenya Schools team. I am contacting you through kenyanschools.co.ke.', `Name: ${value('name')}`, `Email: ${value('email')}`, `Phone: ${value('phone')}`, `Subject: ${value('subject')}`, `Message: ${value('message')}`].filter((line) => !line.endsWith(': ')).join('\n');
      window.open(`https://wa.me/${digits}?text=${encodeURIComponent(message)}`, '_blank', 'noopener,noreferrer');
    });
  });

  if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => navigator.serviceWorker.register('/service-worker.js?v=ks-2026-12-24-release-07', { updateViaCache: 'none' }).then((registration) => registration.update()).catch(() => {}));
  }

  // Admin inbox appearance: themes are local to this browser and do not alter site data.
  const inboxWorkspaces = [...document.querySelectorAll('.inbox-workspace[data-inbox-theme]')];
  if (inboxWorkspaces.length) {
    const themeButtons = inboxWorkspaces.flatMap((workspace) => [...workspace.querySelectorAll('[data-inbox-theme-choice]')]);
    const allowedThemes = ['classic', 'chat', 'night'];
    let savedTheme = 'classic';
    try { const stored = window.localStorage.getItem('kenyaschools-inbox-theme'); if (allowedThemes.includes(stored)) savedTheme = stored; } catch (_) {}
    const applyInboxTheme = (theme) => {
      if (!allowedThemes.includes(theme)) return;
      inboxWorkspaces.forEach((workspace) => { workspace.dataset.inboxTheme = theme; });
      themeButtons.forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.inboxThemeChoice === theme)));
      try { window.localStorage.setItem('kenyaschools-inbox-theme', theme); } catch (_) {}
    };
    applyInboxTheme(savedTheme);
    themeButtons.forEach((button) => button.addEventListener('click', () => applyInboxTheme(button.dataset.inboxThemeChoice)));
  }
})();
