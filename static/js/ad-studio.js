(() => {
  const root = document.querySelector('[data-ad-studio-root]');
  if (!root) return;

  const $ = (selector, scope = root) => scope.querySelector(selector);
  const $$ = (selector, scope = root) => [...scope.querySelectorAll(selector)];
  const forms = $$('[data-model-form]');
  const choices = $$('[data-campaign-select]');
  const stage = $('[data-studio-stage]');
  const titleEl = $('[data-stage-title]');
  const subtitleEl = $('[data-stage-subtitle]');
  const ctaEl = $('[data-stage-cta]');
  const qrEl = $('[data-stage-qr]');
  const imageEl = $('[data-stage-image]');
  const videoEl = $('[data-stage-video]');
  const emptyEl = $('[data-stage-empty]');
  const backgroundEl = $('[data-stage-background]');
  const timeline = $('[data-studio-timeline]');
  const toast = $('[data-studio-toast]');
  const imagePicker = $('[data-studio-file-image]');
  const videoPicker = $('[data-studio-file-video]');
  let activeTier = root.dataset.startTier || 'screen1';
  let activeForm = null;
  let activeSceneIndex = 0;
  let activeLayer = 'title';
  let toastTimer = null;
  let draggedScene = null;
  let objectUrl = '';
  let qrObjectUrl = '';

  const tierNames = { screen1: 'SCREEN 01', screen2: 'SCREEN 02', screen3: 'SCREEN 03', screen4: 'SCREEN 04' };
  const showToast = (message) => {
    if (!toast) return;
    toast.textContent = message;
    toast.classList.add('is-visible');
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toast.classList.remove('is-visible'), 2600);
  };
  const scenes = () => activeForm ? $$('[data-ad-scene-card]', activeForm.querySelector('[data-ad-scene-list]')) : [];
  const currentCard = () => scenes()[activeSceneIndex] || scenes()[0] || null;
  const field = (card, name) => card?.querySelector(`[name="${name}[]"]`);
  const value = (card, name, fallback = '') => field(card, name)?.value ?? fallback;
  const put = (card, name, next) => { const el = field(card, name); if (el) el.value = String(next); };
  const modelValue = (name) => activeForm?.querySelector(`[name="${name}"]`);
  const campaignList = $('[data-campaign-list]');

  function updateSaveScopeLabels() {
    const label = `Save ${tierNames[activeTier] || 'this screen'}`;
    $$('[data-studio-save]').forEach((button) => {
      button.textContent = label;
      button.setAttribute('aria-label', `${label}. Only this screen is changed; enabled campaigns are served on the public website.`);
      button.title = 'Saves only the selected campaign on this screen. Enabled campaigns within their schedule appear on the matching public advertising screen.';
    });
    const note = $('[data-save-scope-note]');
    if (note) note.textContent = activeTier === 'screen1' ? 'Saving updates the public homepage Screen 01 playlist. Keep Campaign enabled and its schedule current for it to display.' : `Only ${tierNames[activeTier] || 'this screen'} will be changed. Its enabled campaigns appear on that public screen.`;
  }

  function setTier(tier, preferredId = '') {
    activeTier = tier;
    $$('[data-tier-tab]').forEach((button) => button.classList.toggle('is-active', button.dataset.tierTab === tier));
    stage.classList.toggle('studio-square-screen', tier === 'screen1');
    stage.classList.toggle('studio-rectangle-screen', tier !== 'screen1');
    choices.forEach((button) => { button.hidden = button.dataset.campaignTier !== tier; });
    const visible = choices.filter((button) => button.dataset.campaignTier === tier);
    const noCampaigns = $('[data-no-campaigns]');
    if (noCampaigns) noCampaigns.hidden = visible.length > 0;
    const choice = preferredId
      ? visible.find((button) => button.dataset.campaignSelect === String(preferredId))
      : visible[0];
    if (choice) selectForm(choice.dataset.campaignSelect);
    else selectForm(`new-${tier}`);
  }

  function selectForm(id) {
    const form = forms.find((item) => item.dataset.modelId === String(id));
    if (!form) return;
    activeForm = form;
    activeSceneIndex = 0;
    const tier = form.dataset.tier || activeTier;
    activeTier = tier;
    $$('[data-tier-tab]').forEach((button) => button.classList.toggle('is-active', button.dataset.tierTab === tier));
    stage.classList.toggle('studio-square-screen', tier === 'screen1');
    stage.classList.toggle('studio-rectangle-screen', tier !== 'screen1');
    choices.forEach((button) => button.classList.toggle('is-active', button.dataset.campaignSelect === String(id)));
    const title = modelValue('title')?.value || (form.hasAttribute('data-new-model') ? `New ${tierNames[tier]} campaign` : 'Untitled campaign');
    $('[data-active-campaign-title]').textContent = title;
    updateSaveScopeLabels();
    bindCampaignInspector();
    renderTimeline();
    renderScene();
  }

  function bindCampaignInspector() {
    const get = (name) => modelValue(name)?.value || '';
    $('[data-campaign-name]').value = get('title');
    $('[data-campaign-url]').value = get('target_url');
    $('[data-campaign-active]').checked = get('active') !== '0';
    $('[data-campaign-order]').value = get('sort_order') || 0;
    $('[data-campaign-start]').value = get('starts_at');
    $('[data-campaign-end]').value = get('ends_at');
    const name = get('title') || `New ${tierNames[activeTier]} campaign`;
    $('[data-active-campaign-title]').textContent = name;
  }

  function setInspector(group) {
    $$('[data-inspector-group]').forEach((panel) => panel.classList.toggle('is-current', panel.dataset.inspectorGroup === group));
    $$('[data-tool]').forEach((button) => button.classList.toggle('is-active', button.dataset.tool === group || (group === 'media' && ['image', 'video'].includes(button.dataset.tool)) || (group === 'motion' && ['animation', 'timing'].includes(button.dataset.tool)) || (group === 'background' && button.dataset.tool === 'layout')));
    const labels = { campaign: 'Campaign properties', text: 'Text properties', media: 'Media properties', background: 'Background & layout', motion: 'Animation & timing', qr: 'QR properties', layers: 'Layer controls' };
    $('[data-inspector-title]').textContent = labels[group] || 'Properties';
  }

  function bindInspector() {
    const card = currentCard();
    if (!card) return;
    const assign = (selector, val) => { const el = $(selector); const next = String(val ?? ''); if (el && el.value !== next) el.value = next; };
    assign('[data-prop="title"]', value(card, 'scene_title'));
    assign('[data-prop="subtitle"]', value(card, 'scene_subtitle'));
    const savedCta = value(card, 'scene_cta');
    assign('[data-prop="cta"]', savedCta === 'Discover this school' ? '' : savedCta);
    assign('[data-prop="title_size"]', value(card, 'scene_title_size', 38));
    assign('[data-prop="subtitle_size"]', value(card, 'scene_subtitle_size', 18));
    assign('[data-prop="title_color"]', value(card, 'scene_title_color', value(card, 'scene_color', '#ffffff')));
    assign('[data-prop="subtitle_color"]', value(card, 'scene_subtitle_color', value(card, 'scene_color', '#ffffff')));
    assign('[data-prop="cta_color"]', value(card, 'scene_cta_color', '#17232d'));
    assign('[data-prop="font"]', value(card, 'scene_font', 'modern'));
    assign('[data-prop="fit"]', value(card, 'scene_media_fit', 'cover'));
    assign('[data-prop="alignment"]', value(card, 'scene_alignment', 'left'));
    assign('[data-prop="background"]', value(card, 'scene_background', '#10283f'));
    assign('[data-prop="layout"]', value(card, 'scene_layout', 'overlay'));
    assign('[data-prop="animation"]', value(card, 'scene_animation', 'type'));
    assign('[data-prop="transition"]', value(card, 'scene_transition', 'fade'));
    assign('[data-prop="delay"]', value(card, 'scene_text_delay', 0));
    assign('[data-prop="duration"]', value(card, 'scene_duration', 8));
    assign('[data-prop="qr_url"]', value(card, 'scene_qr_url'));
    $('[data-output-title-size]').textContent = `${value(card, 'scene_title_size', 38)}px`;
    $('[data-output-subtitle-size]').textContent = `${value(card, 'scene_subtitle_size', 18)}px`;
    $('[data-output-delay]').textContent = `${value(card, 'scene_text_delay', 0)} sec`;
    $('[data-output-duration]').textContent = `${value(card, 'scene_duration', 8)} sec`;
  }

  function fontStack(font) {
    return ({ editorial: 'Georgia,serif', rounded: 'system-ui,sans-serif', condensed: 'Impact,"Arial Narrow",sans-serif', classic: 'Georgia,serif' })[font] || 'Manrope,Arial,sans-serif';
  }

  function renderScene() {
    const card = currentCard();
    if (!card) return;
    const sceneTitle = value(card, 'scene_title').trim();
    const sceneSubtitle = value(card, 'scene_subtitle').trim();
    const rawCta = value(card, 'scene_cta').trim();
    const sceneCta = rawCta === 'Discover this school' ? '' : rawCta;
    const bg = value(card, 'scene_background', '#10283f');
    const titleX = Number(value(card, 'scene_title_x', 8));
    const titleY = Number(value(card, 'scene_title_y', 38));
    const subX = Number(value(card, 'scene_subtitle_x', 8));
    const subY = Number(value(card, 'scene_subtitle_y', 57));
    const qrX = Number(value(card, 'scene_qr_x', 88));
    const qrY = Number(value(card, 'scene_qr_y', 82));
    const mediaBox = $('[data-scene-current-media]', card);
    const chosenFile = $('input[name="scene_media[]"]', card)?.files?.[0];
    let imagePath = mediaBox?.dataset.existingImage || '';
    let videoPath = mediaBox?.dataset.existingVideo || '';
    if (chosenFile) {
      if (objectUrl) URL.revokeObjectURL(objectUrl);
      objectUrl = URL.createObjectURL(chosenFile);
      if (chosenFile.type.startsWith('video/')) { videoPath = objectUrl; imagePath = ''; }
      else { imagePath = objectUrl; videoPath = ''; }
    }
    imageEl.hidden = !imagePath;
    videoEl.hidden = !videoPath;
    if (imagePath) { imageEl.src = imagePath; imageEl.style.objectFit = value(card, 'scene_media_fit', 'cover'); imageEl.style.objectPosition = `${value(card, 'scene_media_x', 50)}% ${value(card, 'scene_media_y', 50)}%`; }
    else imageEl.removeAttribute('src');
    if (videoPath) {
      if (videoEl.src !== videoPath) { videoEl.src = videoPath; videoEl.load(); }
      videoEl.style.objectFit = value(card, 'scene_media_fit', 'cover'); videoEl.style.objectPosition = `${value(card, 'scene_media_x', 50)}% ${value(card, 'scene_media_y', 50)}%`;
    } else { videoEl.pause(); videoEl.removeAttribute('src'); }
    backgroundEl.style.background = bg;
    titleEl.textContent = sceneTitle; titleEl.hidden = !sceneTitle;
    subtitleEl.textContent = sceneSubtitle; subtitleEl.hidden = !sceneSubtitle;
    ctaEl.textContent = sceneCta; ctaEl.hidden = !sceneCta;
    stage.style.setProperty('--ad-copy-color', value(card, 'scene_color', '#ffffff'));
    stage.style.setProperty('--ad-title-color', value(card, 'scene_title_color', value(card, 'scene_color', '#ffffff')));
    stage.style.setProperty('--ad-subtitle-color', value(card, 'scene_subtitle_color', value(card, 'scene_color', '#ffffff')));
    stage.style.setProperty('--ad-cta-color', value(card, 'scene_cta_color', '#17232d'));
    titleEl.style.color = value(card, 'scene_title_color', value(card, 'scene_color', '#ffffff'));
    subtitleEl.style.color = value(card, 'scene_subtitle_color', value(card, 'scene_color', '#ffffff'));
    ctaEl.style.color = value(card, 'scene_cta_color', '#17232d');
    stage.style.setProperty('--ad-bg', bg);
    stage.style.setProperty('--ad-title-size', `${value(card, 'scene_title_size', 38)}px`);
    stage.style.setProperty('--ad-subtitle-size', `${value(card, 'scene_subtitle_size', 18)}px`);
    stage.style.setProperty('--ad-font', fontStack(value(card, 'scene_font', 'modern')));
    stage.classList.remove('studio-layout-overlay','studio-layout-cinematic','studio-layout-clean','studio-layout-poster','studio-layout-minimal','studio-motion-fade-up','studio-motion-fade','studio-motion-zoom','studio-motion-type','studio-motion-color-cycle','studio-motion-none');
    stage.classList.add(`studio-layout-${value(card, 'scene_layout', 'overlay')}`);
    const motion = value(card, 'scene_animation', 'type');
    stage.classList.add(`studio-motion-${motion}`);
    titleEl.style.animationDelay = `${value(card, 'scene_text_delay', 0)}s`;
    subtitleEl.style.animationDelay = `${value(card, 'scene_text_delay', 0)}s`;
    ctaEl.style.animationDelay = `${value(card, 'scene_text_delay', 0)}s`;
    stage.style.setProperty('--ad-title-x', `${titleX}%`); stage.style.setProperty('--ad-title-y', `${titleY}%`);
    stage.style.setProperty('--ad-subtitle-x', `${subX}%`); stage.style.setProperty('--ad-subtitle-y', `${subY}%`);
    titleEl.style.left = `${titleX}%`; titleEl.style.top = `${titleY}%`;
    titleEl.style.textAlign = value(card, 'scene_alignment', 'left'); subtitleEl.style.textAlign = value(card, 'scene_alignment', 'left');
    subtitleEl.style.left = `${subX}%`; subtitleEl.style.top = `${subY}%`;
    ctaEl.style.background = bg.toLowerCase() === '#ffffff' ? '#d7ad62' : '#d7ad62';
    const qrUrl = value(card, 'scene_qr_url').trim();
    qrEl.hidden = !qrUrl;
    if (emptyEl) emptyEl.hidden = activeTier !== 'screen1' || Boolean(imagePath || videoPath || sceneTitle || sceneSubtitle || sceneCta || qrUrl);
    if (qrUrl) {
      const adId = activeForm.dataset.modelId;
      const sceneId = field(card, 'scene_id')?.value || '0';
      if (adId && !String(adId).startsWith('new-') && Number(sceneId) > 0) {
        qrEl.style.backgroundImage = `url(\"/ad-qr/${adId}/${sceneId}.png?v=${encodeURIComponent(qrUrl)}\")`;
        qrEl.classList.add('is-generated-qr'); qrEl.classList.remove('is-pending-qr'); qrEl.querySelector('span').hidden = true;
      } else {
        qrEl.style.backgroundImage = ''; qrEl.classList.add('is-pending-qr'); qrEl.classList.remove('is-generated-qr'); qrEl.querySelector('span').hidden = false;
      }
      qrEl.style.left = `${qrX}%`; qrEl.style.top = `${qrY}%`;
      qrEl.title = qrUrl;
    } else { qrEl.style.backgroundImage = ''; qrEl.classList.remove('is-generated-qr','is-pending-qr'); qrEl.querySelector('span').hidden = false; }
    [imageEl, videoEl, titleEl, subtitleEl, qrEl].forEach((el) => el.classList.toggle('is-selected-layer', el.dataset.stageLayer === activeLayer && !el.hidden));
    ctaEl.classList.toggle('is-selected-layer', activeLayer === 'cta' && !ctaEl.hidden);
    $('[data-active-scene-label]').textContent = `Scene ${String(activeSceneIndex + 1).padStart(2, '0')} · ${value(card, 'scene_duration', 8)} sec · ${activeTier === 'screen1' ? 'Circular screen preview' : (activeTier === 'screen2' ? 'Rectangle screen preview' : 'Wide screen preview')}`;
    $('[data-media-note]').textContent = chosenFile ? chosenFile.name : (imagePath || videoPath ? 'Current media retained. Upload a replacement to change it.' : 'No media selected for this scene.');
    bindInspector();
  }

  function renderTimeline() {
    if (!activeForm || !timeline) return;
    timeline.replaceChildren();
    const cards = scenes();
    cards.forEach((card, index) => {
      const chip = document.createElement('button');
      chip.type = 'button'; chip.className = 'studio-scene-chip' + (index === activeSceneIndex ? ' is-active' : '');
      chip.draggable = true; chip.dataset.timelineIndex = String(index);
      const thumb = document.createElement('span'); thumb.className = 'studio-scene-thumb';
      const media = $('[data-scene-current-media]', card);
      const file = $('input[name="scene_media[]"]', card)?.files?.[0];
      const existingImage = file && file.type.startsWith('image/') ? URL.createObjectURL(file) : (media?.dataset.existingImage || '');
      const existingVideo = file && file.type.startsWith('video/') ? URL.createObjectURL(file) : (media?.dataset.existingVideo || '');
      if (existingImage) { const img = document.createElement('img'); img.src = existingImage; if (file) { const revoke = () => URL.revokeObjectURL(existingImage); img.addEventListener('load', revoke, { once: true }); img.addEventListener('error', revoke, { once: true }); } thumb.append(img); }
      else if (existingVideo) { const play = document.createElement('span'); play.textContent = '▶ VIDEO'; thumb.append(play); }
      else thumb.textContent = 'SCENE';
      const copy = document.createElement('span'); copy.className = 'studio-scene-chip-copy';
      const heading = document.createElement('strong'); heading.textContent = value(card, 'scene_title') || `Scene ${index + 1}`;
      const sub = document.createElement('small'); sub.textContent = `${value(card, 'scene_duration', 8)} sec · ${value(card, 'scene_transition', 'fade')}`;
      copy.append(heading, sub); chip.append(thumb, copy);
      chip.addEventListener('click', () => { activeSceneIndex = index; activeLayer = 'title'; renderTimeline(); renderScene(); });
      chip.addEventListener('dragstart', (event) => { draggedScene = card; chip.classList.add('is-dragging'); event.dataTransfer.effectAllowed = 'move'; });
      chip.addEventListener('dragover', (event) => { if (!draggedScene) return; event.preventDefault(); const targetCard = cards[Number(chip.dataset.timelineIndex)]; if (targetCard && targetCard !== draggedScene) { const rect = chip.getBoundingClientRect(); activeForm.querySelector('[data-ad-scene-list]').insertBefore(draggedScene, event.clientX > rect.left + rect.width / 2 ? targetCard.nextElementSibling : targetCard); } });
      chip.addEventListener('dragend', () => { const moved = draggedScene; draggedScene = null; activeSceneIndex = Math.max(0, scenes().indexOf(moved || card)); renderTimeline(); renderScene(); });
      timeline.append(chip);
    });
    const count = document.createElement('span'); count.className = 'studio-scene-count'; count.textContent = `${cards.length}/20`; timeline.append(count);
  }

  function updateCurrentProperty(key, next) {
    const card = currentCard(); if (!card) return;
    const map = { title: 'scene_title', subtitle: 'scene_subtitle', cta: 'scene_cta', title_size: 'scene_title_size', subtitle_size: 'scene_subtitle_size', color: 'scene_color', title_color: 'scene_title_color', subtitle_color: 'scene_subtitle_color', cta_color: 'scene_cta_color', font: 'scene_font', fit: 'scene_media_fit', alignment: 'scene_alignment', background: 'scene_background', layout: 'scene_layout', animation: 'scene_animation', transition: 'scene_transition', delay: 'scene_text_delay', duration: 'scene_duration', qr_url: 'scene_qr_url' };
    put(card, map[key], next);
    if (key === 'alignment') put(card, 'scene_position', next);
    if (key === 'title' || key === 'subtitle') renderTimeline();
    if (key === 'duration' || key === 'transition') renderTimeline();
    if (key === 'title_size') $('[data-output-title-size]').textContent = `${next}px`;
    if (key === 'subtitle_size') $('[data-output-subtitle-size]').textContent = `${next}px`;
    if (key === 'delay') $('[data-output-delay]').textContent = `${next} sec`;
    if (key === 'duration') $('[data-output-duration]').textContent = `${next} sec`;
    renderScene();
  }

  function acceptUpload(file, type) {
    const card = currentCard(); if (!card || !file) return;
    const allowed = type === 'image' ? ['image/jpeg', 'image/png', 'image/webp'] : ['video/mp4', 'video/webm'];
    const limit = type === 'image' ? 8 * 1024 * 1024 : 30 * 1024 * 1024;
    if (!allowed.includes(file.type) || file.size > limit) { showToast(type === 'image' ? 'Choose JPG, PNG or WebP up to 8 MB.' : 'Choose MP4 or WebM up to 30 MB.'); return; }
    const input = $('input[name="scene_media[]"]', card);
    if (!input) return;
    const transfer = new DataTransfer(); transfer.items.add(file); input.files = transfer.files;
    const box = $('[data-scene-current-media]', card);
    if (box) { box.dataset.existingImage = ''; box.dataset.existingVideo = ''; }
    const clearFlag = field(card, 'scene_clear_media'); if (clearFlag) clearFlag.value = '0';
    renderTimeline(); renderScene(); showToast(`${type === 'image' ? 'Image' : 'Video'} added to this scene. Save to publish it.`);
  }

  function openFilePicker(type) {
    const picker = type === 'video' ? videoPicker : imagePicker;
    if (!picker) return;
    picker.value = '';
    picker.click();
  }

  function removeScene() {
    const list = $('[data-ad-scene-list]', activeForm);
    const cards = scenes();
    const current = currentCard();
    if (!current) return;
    if (cards.length <= 1) { showToast('Keep at least one scene in each campaign.'); return; }
    current.remove();
    activeSceneIndex = Math.max(0, Math.min(activeSceneIndex, scenes().length - 1));
    renderTimeline(); renderScene();
    showToast('Scene removed from this draft. Save the campaign to apply the change.');
  }

  function addScene() {
    if (!activeForm) return;
    const list = $('[data-ad-scene-list]', activeForm);
    const current = scenes();
    if (current.length >= 20) { showToast('A campaign can contain up to 20 scenes.'); return; }
    const template = $('[data-ad-studio-scene-template]', activeForm);
    if (!template) return;
    const fragment = template.content.cloneNode(true);
    list.append(fragment);
    activeSceneIndex = scenes().length - 1;
    renderTimeline(); renderScene();
    showToast('New scene added. Add its image or video.');
  }

  function clearSelectedLayer() {
    const card = currentCard();
    if (!card) return;
    const map = { title: 'scene_title', subtitle: 'scene_subtitle', cta: 'scene_cta', qr: 'scene_qr_url' };
    if (activeLayer === 'media') {
      const input = $('input[name="scene_media[]"]', card);
      if (input) input.value = '';
      const mediaBox = $('[data-scene-current-media]', card);
      if (mediaBox) { mediaBox.dataset.existingImage = ''; mediaBox.dataset.existingVideo = ''; }
      const clearFlag = field(card, 'scene_clear_media');
      if (clearFlag) clearFlag.value = '1';
      if (objectUrl) { URL.revokeObjectURL(objectUrl); objectUrl = ''; }
      showToast('Media cleared from this scene. Save to apply the change.');
    } else if (map[activeLayer]) {
      put(card, map[activeLayer], '');
      const selector = ({ title: '[data-prop="title"]', subtitle: '[data-prop="subtitle"]', cta: '[data-prop="cta"]', qr: '[data-prop="qr_url"]' })[activeLayer];
      const input = selector ? $(selector) : null;
      if (input) input.value = '';
      showToast('Selected object cleared. Save to apply the change.');
    } else {
      showToast('Select a text, image, video or QR object first.');
      return;
    }
    renderTimeline();
    renderScene();
  }

  function saveCampaign() {
    if (!activeForm) return;
    const formTier = activeForm.dataset.tier || '';
    if (!Object.prototype.hasOwnProperty.call(tierNames, formTier) || formTier !== activeTier) {
      showToast('Screen selection changed. Select the campaign again before saving.');
      return;
    }
    const title = $('[data-campaign-name]').value.trim();
    const target = $('[data-campaign-url]').value.trim();
    if (!title) { setInspector('campaign'); $('[data-campaign-name]').focus(); showToast('Enter a campaign name first.'); return; }
    try { const parsed = new URL(target); if (!['https:', 'http:'].includes(parsed.protocol)) throw new Error(); }
    catch (_) { setInspector('campaign'); $('[data-campaign-url]').focus(); showToast('Enter a complete campaign destination URL.'); return; }
    if (!scenes().length) { showToast('Add at least one scene.'); return; }
    for (const [index, card] of scenes().entries()) {
      const media = $('[data-scene-current-media]', card);
      const hasSaved = Boolean(media?.dataset.existingImage || media?.dataset.existingVideo);
      const hasFile = Boolean($('input[name="scene_media[]"]', card)?.files?.length);
      const hasTextOrQr = Boolean(value(card, 'scene_title').trim() || value(card, 'scene_subtitle').trim() || value(card, 'scene_cta').trim() || value(card, 'scene_qr_url').trim());
      if (!hasSaved && !hasFile && !hasTextOrQr) { activeSceneIndex = index; renderTimeline(); renderScene(); showToast(`Add an image, video, text or QR code to scene ${index + 1}.`); setInspector('media'); return; }
    }
    modelValue('title').value = title;
    modelValue('subtitle').value = value(scenes()[0], 'scene_subtitle', '');
    modelValue('target_url').value = target;
    modelValue('active').value = $('[data-campaign-active]').checked ? '1' : '0';
    modelValue('sort_order').value = $('[data-campaign-order]').value || '0';
    modelValue('starts_at').value = $('[data-campaign-start]').value;
    modelValue('ends_at').value = $('[data-campaign-end]').value;
    // The selected form owns its screen. Never infer the destination from a
    // different tab or from another campaign's state.
    const placementField = modelValue('placement');
    const scopeField = modelValue('screen_scope');
    if (!placementField || !scopeField || placementField.value !== formTier || scopeField.value !== formTier) {
      showToast('This campaign is assigned to a different screen. Reopen it from its own screen tab.');
      return;
    }
    const button = $('[data-studio-save]');
    $$('[data-studio-save]').forEach((btn) => { btn.disabled = true; btn.textContent = 'Saving…'; });
    $('[data-save-status]').textContent = 'Saving campaign…';
    // The model form is intentionally kept off-canvas; submit() avoids browser
    // trying to focus required fields in that hidden form. The server validates all values.
    activeForm.submit();
  }

  $$('[data-tier-tab]').forEach((button) => button.addEventListener('click', () => setTier(button.dataset.tierTab)));
  choices.forEach((button) => button.addEventListener('click', () => selectForm(button.dataset.campaignSelect)));
  $('[data-new-campaign]').addEventListener('click', () => selectForm(`new-${activeTier}`));
  $('[data-open-campaign-settings]').addEventListener('click', () => setInspector('campaign'));
  $('[data-clear-selected]').addEventListener('click', clearSelectedLayer);
  $('[data-add-scene]').addEventListener('click', addScene);
  $('[data-remove-scene]').addEventListener('click', removeScene);
  $$('[data-studio-save]').forEach((button) => button.addEventListener('click', saveCampaign));
  $('[data-pick-image]').addEventListener('click', () => openFilePicker('image'));
  $('[data-pick-video]').addEventListener('click', () => openFilePicker('video'));
  imagePicker.addEventListener('change', () => acceptUpload(imagePicker.files?.[0], 'image'));
  videoPicker.addEventListener('change', () => acceptUpload(videoPicker.files?.[0], 'video'));

  $$('[data-tool]').forEach((button) => button.addEventListener('click', () => {
    const tool = button.dataset.tool;
    const group = ({ image: 'media', video: 'media', qr: 'qr', text: 'text', typography: 'text', background: 'background', layout: 'background', animation: 'motion', timing: 'motion', layers: 'layers' })[tool] || 'text';
    setInspector(group);
    if (tool === 'image') openFilePicker('image');
    if (tool === 'video') openFilePicker('video');
    if (tool === 'text') activeLayer = 'title';
    if (tool === 'qr') $('[data-prop="qr_url"]').focus();
  }));

  $$('[data-inspector-group="campaign"] input').forEach((input) => input.addEventListener('input', () => {
    const map = { 'data-campaign-name': 'title', 'data-campaign-url': 'target_url', 'data-campaign-order': 'sort_order', 'data-campaign-start': 'starts_at', 'data-campaign-end': 'ends_at' };
    const key = Object.keys(map).find((attr) => input.hasAttribute(attr));
    if (key && modelValue(map[key])) modelValue(map[key]).value = input.value;
    if (key === 'data-campaign-name') $('[data-active-campaign-title]').textContent = input.value || `New ${tierNames[activeTier]} campaign`;
  }));
  $('[data-campaign-active]').addEventListener('change', (event) => { if (modelValue('active')) modelValue('active').value = event.target.checked ? '1' : '0'; });

  $$('[data-prop]').forEach((input) => {
    const eventName = input.tagName === 'SELECT' || input.type === 'range' || input.type === 'color' ? 'input' : 'input';
    input.addEventListener(eventName, () => updateCurrentProperty(input.dataset.prop, input.value));
  });

  $$('[data-select-layer]').forEach((button) => button.addEventListener('click', () => {
    activeLayer = button.dataset.selectLayer;
    renderScene();
    if (activeLayer === 'qr') setInspector('qr'); else if (activeLayer === 'media') setInspector('media'); else setInspector('text');
  }));

  // Direct manipulation: drag text and QR objects on the canvas; coordinates are
  // saved into the selected scene and are used by the public TV playback too.
  let moving = null;
  stage.addEventListener('pointerdown', (event) => {
    const target = event.target.closest('[data-stage-layer],[data-stage-clearable]');
    if (!target || target.hidden) return;
    moving = { target, startX: event.clientX, startY: event.clientY, pointerId: event.pointerId };
    activeLayer = target.dataset.stageLayer || target.dataset.stageClearable;
    stage.focus({ preventScroll: true });
    target.setPointerCapture?.(event.pointerId);
    event.preventDefault();
  });
  stage.addEventListener('pointermove', (event) => {
    if (!moving || moving.pointerId !== event.pointerId) return;
    const bounds = stage.getBoundingClientRect();
    const x = Math.max(0, Math.min(100, ((event.clientX - bounds.left) / bounds.width) * 100));
    const y = Math.max(0, Math.min(100, ((event.clientY - bounds.top) / bounds.height) * 100));
    const card = currentCard();
    const layerName = moving.target.dataset.stageLayer || moving.target.dataset.stageClearable;
    const layerMap = { title: ['scene_title_x', 'scene_title_y'], subtitle: ['scene_subtitle_x', 'scene_subtitle_y'], qr: ['scene_qr_x', 'scene_qr_y'], media: ['scene_media_x', 'scene_media_y'] }[layerName];
    if (!layerMap || !card) return;
    put(card, layerMap[0], Math.round(x)); put(card, layerMap[1], Math.round(y));
    if (moving.target.dataset.stageLayer === 'media') { imageEl.style.objectPosition = `${x}% ${y}%`; videoEl.style.objectPosition = `${x}% ${y}%`; }
    else { moving.target.style.left = `${x}%`; moving.target.style.top = `${y}%`; }
  });
  const stopMoving = () => { if (moving) { moving.target.releasePointerCapture?.(moving.pointerId); moving = null; renderScene(); } };
  stage.addEventListener('pointerup', stopMoving); stage.addEventListener('pointercancel', stopMoving);
  stage.addEventListener('dragover', (event) => {
    if (event.dataTransfer?.types?.includes('Files')) { event.preventDefault(); stage.classList.add('is-file-drop-target'); }
  });
  stage.addEventListener('dragleave', (event) => {
    if (!stage.contains(event.relatedTarget)) stage.classList.remove('is-file-drop-target');
  });
  stage.addEventListener('drop', (event) => {
    const file = event.dataTransfer?.files?.[0];
    if (!file) return;
    event.preventDefault(); stage.classList.remove('is-file-drop-target');
    if (file.type.startsWith('image/')) acceptUpload(file, 'image');
    else if (file.type.startsWith('video/')) acceptUpload(file, 'video');
    else showToast('Drop a supported image or video file onto the canvas.');
  });

  $('[data-canvas-fullscreen]').addEventListener('click', () => {
    const page = root; const button = $('[data-canvas-fullscreen]');
    if (!document.fullscreenElement) page.requestFullscreen?.().then(() => { page.classList.add('is-fullscreen'); button.textContent = 'Exit fullscreen'; }).catch(() => showToast('Fullscreen is unavailable in this browser.'));
    else document.exitFullscreen?.();
  });
  document.addEventListener('fullscreenchange', () => {
    const full = Boolean(document.fullscreenElement);
    root.classList.toggle('is-fullscreen', full);
    $('[data-canvas-fullscreen]').textContent = full ? 'Exit fullscreen' : '⛶ Fullscreen';
  });
  $('[data-canvas-fit]').addEventListener('click', () => { stage.style.transform = ''; showToast('Canvas fitted to the workspace.'); });

  document.addEventListener('keydown', (event) => {
    if (event.key !== 'Backspace' && event.key !== 'Delete') return;
    const target = event.target instanceof Element ? event.target : null;
    if (target?.closest('input,textarea,select,button,a,[contenteditable="true"]')) return;
    const focus = document.activeElement;
    const canvasSelected = focus === stage || stage.contains(focus) || target === stage || Boolean(target?.closest('[data-stage-layer],[data-stage-clearable]'));
    if (!canvasSelected) return;
    event.preventDefault();
    clearSelectedLayer();
  });

  const startTier = root.dataset.startTier;
  const startAd = root.dataset.startAd;
  setTier(startTier, startAd);
  if (new URLSearchParams(window.location.search).get('saved') === '1') showToast('Campaign saved successfully.');
})();
