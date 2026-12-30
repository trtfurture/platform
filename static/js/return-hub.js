(() => {
  const root = document.querySelector('[data-ks-return-hub]');
  if (!root) return;

  const STORAGE_KEY = 'kenyaSchoolsDiscoveryV1';
  const QUESTIONS = [
    { q: 'How many counties make up Kenya?', a: ['24', '36', '47', '52'], correct: 2, why: 'Kenya is divided into 47 counties under the devolved system of government.' },
    { q: 'Which organ pumps blood around the human body?', a: ['Lungs', 'Heart', 'Kidneys', 'Liver'], correct: 1, why: 'The heart is a muscular organ that pumps blood through the circulatory system.' },
    { q: 'What is 12 × 8?', a: ['86', '92', '96', '108'], correct: 2, why: '12 multiplied by 8 equals 96.' },
    { q: 'Which planet is commonly called the Red Planet?', a: ['Venus', 'Mars', 'Jupiter', 'Mercury'], correct: 1, why: 'Mars often appears reddish because iron minerals in its soil have oxidised.' },
    { q: 'What is the change from liquid water to water vapour called?', a: ['Condensation', 'Freezing', 'Evaporation', 'Melting'], correct: 2, why: 'Evaporation happens when liquid water changes into water vapour at the surface.' },
    { q: 'Which unit measures electric current?', a: ['Volt', 'Watt', 'Ohm', 'Ampere'], correct: 3, why: 'Electric current is measured in amperes, often shortened to amps.' },
    { q: 'What is the capital city of Kenya?', a: ['Mombasa', 'Nakuru', 'Nairobi', 'Kisumu'], correct: 2, why: 'Nairobi is the capital city of Kenya.' },
    { q: 'Which fraction is equal to one half?', a: ['2/4', '1/3', '3/5', '4/6'], correct: 0, why: 'Two quarters simplify to one half when the numerator and denominator are divided by two.' },
    { q: 'Which gas do green plants absorb during photosynthesis?', a: ['Oxygen', 'Carbon dioxide', 'Nitrogen', 'Hydrogen'], correct: 1, why: 'Plants use carbon dioxide, water and light energy to produce sugars during photosynthesis.' },
    { q: 'How many sides does a hexagon have?', a: ['Five', 'Six', 'Seven', 'Eight'], correct: 1, why: 'A hexagon is a polygon with six sides.' },
    { q: 'Which word is closest in meaning to “rapid”?', a: ['Gentle', 'Silent', 'Fast', 'Careful'], correct: 2, why: 'Rapid means happening or moving quickly; fast is a close synonym.' },
    { q: 'At sea level, pure water boils at approximately what temperature?', a: ['50°C', '75°C', '100°C', '125°C'], correct: 2, why: 'At standard atmospheric pressure at sea level, pure water boils at about 100°C.' },
    { q: 'Kenya is located on which continent?', a: ['Asia', 'Africa', 'Europe', 'South America'], correct: 1, why: 'Kenya is an East African country.' },
    { q: 'What is the square root of 81?', a: ['7', '8', '9', '10'], correct: 2, why: 'Nine multiplied by nine equals 81, so the square root of 81 is 9.' }
  ];

  const byId = (id) => document.getElementById(id);
  const safeRead = () => {
    try {
      const value = JSON.parse(window.localStorage.getItem(STORAGE_KEY) || '{}');
      return value && typeof value === 'object' && !Array.isArray(value) ? value : {};
    } catch (_) { return {}; }
  };
  const safeWrite = (value) => {
    try { window.localStorage.setItem(STORAGE_KEY, JSON.stringify(value)); return true; }
    catch (_) { return false; }
  };
  const localDateKey = (date = new Date()) => [date.getFullYear(), String(date.getMonth() + 1).padStart(2, '0'), String(date.getDate()).padStart(2, '0')].join('-');
  const localDayNumber = (date = new Date()) => Math.floor(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) / 86400000);
  const today = localDateKey();
  const todayQuestion = QUESTIONS[((localDayNumber() % QUESTIONS.length) + QUESTIONS.length) % QUESTIONS.length];
  const dateLabel = new Intl.DateTimeFormat(undefined, { weekday: 'long', day: 'numeric', month: 'long' }).format(new Date());
  const numberValue = (value) => Number.isFinite(Number(value)) ? Math.max(0, Math.floor(Number(value))) : 0;

  let state = safeRead();
  state.points = numberValue(state.points);
  state.currentStreak = numberValue(state.currentStreak);
  state.bestStreak = numberValue(state.bestStreak);
  state.totalAnswered = numberValue(state.totalAnswered);
  state.recent = Array.isArray(state.recent) ? state.recent.filter((item) => item && typeof item === 'object' && /^[a-z0-9-]{1,100}$/.test(String(item.slug || ''))).slice(0, 5) : [];

  const yesterday = new Date();
  yesterday.setDate(yesterday.getDate() - 1);
  const effectiveStreak = () => (state.lastAnsweredDate === today || state.lastAnsweredDate === localDateKey(yesterday)) ? numberValue(state.currentStreak) : 0;

  const renderStats = () => {
    if (byId('ks-stat-streak')) byId('ks-stat-streak').textContent = String(effectiveStreak());
    if (byId('ks-stat-points')) byId('ks-stat-points').textContent = String(state.points);
    if (byId('ks-stat-best')) byId('ks-stat-best').textContent = String(state.bestStreak);
    let level = 'Curious explorer';
    if (state.bestStreak >= 30) level = 'Knowledge champion';
    else if (state.bestStreak >= 14) level = 'Discovery scholar';
    else if (state.bestStreak >= 7) level = 'Weekly explorer';
    else if (state.bestStreak >= 3) level = 'Consistent learner';
    else if (state.totalAnswered >= 1) level = 'Curious learner';
    if (byId('ks-passport-level')) byId('ks-passport-level').textContent = level;
  };

  const showAnswerState = (selectedIndex, completed, correct) => {
    const optionRoot = byId('ks-answer-options');
    if (!optionRoot) return;
    optionRoot.replaceChildren();
    todayQuestion.a.forEach((answer, index) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'ks-answer-option';
      button.textContent = answer;
      button.dataset.answerIndex = String(index);
      button.setAttribute('aria-pressed', String(completed && index === selectedIndex));
      if (completed) {
        button.disabled = true;
        if (index === todayQuestion.correct) button.classList.add('is-correct');
        if (index === selectedIndex && !correct) button.classList.add('is-incorrect');
      }
      optionRoot.append(button);
    });
  };

  const completeChallenge = (selectedIndex) => {
    if (state.lastAnsweredDate === today) return;
    const correct = selectedIndex === todayQuestion.correct;
    const yesterdayKey = localDateKey(yesterday);
    const nextStreak = state.lastAnsweredDate === yesterdayKey ? state.currentStreak + 1 : 1;
    state = {
      ...state,
      lastAnsweredDate: today,
      lastSelectedIndex: selectedIndex,
      lastCorrect: correct,
      currentStreak: nextStreak,
      bestStreak: Math.max(state.bestStreak, nextStreak),
      points: state.points + (correct ? 10 : 4),
      totalAnswered: state.totalAnswered + 1
    };
    const saved = safeWrite(state);
    showAnswerState(selectedIndex, true, correct);
    const feedback = byId('ks-quiz-feedback');
    if (feedback) feedback.textContent = correct ? 'Correct — well done. You earned 10 learning points.' : 'Good attempt. You earned 4 learning points for taking part.';
    const explanation = byId('ks-quiz-explanation');
    if (explanation) { explanation.hidden = false; explanation.textContent = todayQuestion.why; }
    const award = byId('ks-quiz-award');
    if (award) award.textContent = saved ? 'Progress saved on this device' : 'Storage is unavailable in this browser';
    renderStats();
  };

  if (byId('ks-daily-date')) byId('ks-daily-date').textContent = `Daily challenge · ${dateLabel}`;
  if (byId('ks-daily-question')) byId('ks-daily-question').textContent = todayQuestion.q;
  const alreadyAnswered = state.lastAnsweredDate === today;
  if (alreadyAnswered) {
    const selected = Number.isInteger(state.lastSelectedIndex) ? state.lastSelectedIndex : -1;
    showAnswerState(selected, true, Boolean(state.lastCorrect));
    if (byId('ks-quiz-feedback')) byId('ks-quiz-feedback').textContent = state.lastCorrect ? 'You have completed today’s challenge. Nice work.' : 'You have completed today’s challenge. The right answer is highlighted below.';
    if (byId('ks-quiz-award')) byId('ks-quiz-award').textContent = 'A new question arrives tomorrow';
    if (byId('ks-quiz-explanation')) { byId('ks-quiz-explanation').hidden = false; byId('ks-quiz-explanation').textContent = todayQuestion.why; }
  } else {
    showAnswerState(-1, false, false);
    if (byId('ks-quiz-award')) byId('ks-quiz-award').textContent = '+10 points for a correct answer';
    byId('ks-answer-options')?.addEventListener('click', (event) => {
      const button = event.target.closest('[data-answer-index]');
      if (!button || button.disabled) return;
      completeChallenge(Number(button.dataset.answerIndex));
    });
  }

  const readList = (key) => {
    try {
      const value = JSON.parse(window.localStorage.getItem(key) || '[]');
      return Array.isArray(value) ? value : [];
    } catch (_) { return []; }
  };

  // Record only institution-profile visits, not unrelated browsing or form activity.
  const profile = document.querySelector('[data-ks-school-profile]');
  if (profile) {
    const slug = String(profile.dataset.schoolSlug || '');
    if (/^[a-z0-9-]{1,100}$/.test(slug)) {
      const item = {
        slug,
        name: String(profile.dataset.schoolName || 'Institution').slice(0, 160),
        location: String(profile.dataset.schoolLocation || 'Kenya').slice(0, 140),
        image: String(profile.dataset.schoolImage || '').slice(0, 500)
      };
      state.recent = [item, ...state.recent.filter((entry) => entry.slug !== slug)].slice(0, 5);
      safeWrite(state);
    }
  }

  const recentGrid = byId('ks-recent-grid');
  const clearHistory = byId('ks-clear-history');
  const renderRecent = () => {
    if (!recentGrid) return;
    recentGrid.replaceChildren();
    const items = state.recent.slice(0, 5);
    if (clearHistory) clearHistory.hidden = items.length === 0;
    if (!items.length) {
      const empty = document.createElement('div'); empty.className = 'ks-recent-empty';
      const title = document.createElement('strong'); title.textContent = 'Your discovery trail starts here.';
      const note = document.createElement('span'); note.textContent = 'Open an institution profile and it will appear here next time.';
      const link = document.createElement('a'); link.href = '/schools'; link.textContent = 'Explore institutions →';
      empty.append(title, note, link); recentGrid.append(empty); return;
    }
    items.forEach((item) => {
      const card = document.createElement('article'); card.className = 'ks-recent-item';
      const link = document.createElement('a'); link.className = 'ks-recent-item-link'; link.href = `/school/${encodeURIComponent(item.slug)}`;
      if (item.image) {
        try {
          const imageUrl = new URL(item.image, window.location.origin);
          if (imageUrl.origin === window.location.origin) {
            const image = document.createElement('img'); image.src = imageUrl.href; image.alt = ''; image.loading = 'lazy'; link.append(image);
          }
        } catch (_) {}
      }
      const copy = document.createElement('span'); copy.className = 'ks-recent-copy';
      const name = document.createElement('strong'); name.textContent = item.name || 'Institution';
      const location = document.createElement('small'); location.textContent = item.location || 'Kenya';
      const open = document.createElement('span'); open.className = 'ks-recent-open'; open.textContent = 'Open profile →';
      copy.append(name, location, open); link.append(copy); card.append(link); recentGrid.append(card);
    });
  };
  if (clearHistory) clearHistory.addEventListener('click', () => {
    state.recent = [];
    safeWrite(state);
    renderRecent();
  });

  const renderMissions = () => {
    const saved = readList('kenyaSchoolsSavedV1');
    const compare = readList('kenyaSchoolsCompareV1');
    const milestones = [
      { done: state.recent.length > 0, text: 'Visit an institution profile', href: '/schools' },
      { done: saved.length > 0, text: 'Save an institution to your shortlist', href: '/schools' },
      { done: compare.length >= 2, text: 'Compare at least two institutions', href: '/compare-schools' }
    ];
    const complete = milestones.filter((item) => item.done).length;
    if (byId('ks-mission-count')) byId('ks-mission-count').textContent = `${complete} of 3 complete`;
    if (byId('ks-mission-progress')) byId('ks-mission-progress').style.width = `${(complete / 3) * 100}%`;
    const list = byId('ks-mission-list');
    if (!list) return;
    list.replaceChildren();
    milestones.forEach((item) => {
      const li = document.createElement('li');
      const icon = document.createElement('span'); icon.className = 'ks-mission-icon'; icon.textContent = item.done ? '✓' : '○';
      const text = document.createElement('span'); text.textContent = item.text;
      if (item.done) li.classList.add('is-complete');
      li.append(icon, text); list.append(li);
    });
  };

  const refreshAll = () => { renderStats(); renderRecent(); renderMissions(); };
  refreshAll();
  document.addEventListener('click', (event) => {
    if (event.target.closest('[data-save-school], [data-compare-school], [data-clear-compare], [data-remove-saved-school]')) {
      window.setTimeout(renderMissions, 0);
    }
  });
  window.addEventListener('storage', (event) => {
    if (['kenyaSchoolsSavedV1', 'kenyaSchoolsCompareV1', STORAGE_KEY].includes(event.key)) {
      state = safeRead();
      state.recent = Array.isArray(state.recent) ? state.recent : [];
      refreshAll();
    }
  });
})();
