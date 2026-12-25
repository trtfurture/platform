(() => {
  'use strict';

  const byId = (id) => document.getElementById(id);
  const startButton = byId('ks-recorder-start');
  const stopButton = byId('ks-recorder-stop');
  const qualitySelect = byId('ks-recorder-quality');
  const audioToggle = byId('ks-recorder-audio');
  const statePill = byId('ks-recorder-state');
  const stateText = byId('ks-recorder-state-text');
  const statusText = byId('ks-recorder-status');
  const clock = byId('ks-recorder-clock');
  const downloadPanel = byId('ks-recorder-download');
  const downloadButton = byId('ks-recorder-download-button');
  const fileInfo = byId('ks-recorder-file-info');

  if (!startButton || !stopButton) return;

  let recorder = null;
  let captureStream = null;
  let chunks = [];
  let lastBlobUrl = '';
  let lastFileName = '';
  let startedAt = 0;
  let clockTimer = null;
  let statusTimer = null;
  let enabled = true;
  let finishing = false;

  const formatTime = (seconds) => {
    const whole = Math.max(0, Math.floor(seconds));
    const hours = Math.floor(whole / 3600);
    const minutes = Math.floor((whole % 3600) / 60);
    const remainder = whole % 60;
    return hours
      ? `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}:${String(remainder).padStart(2, '0')}`
      : `${String(minutes).padStart(2, '0')}:${String(remainder).padStart(2, '0')}`;
  };

  const setStatus = (message) => { statusText.textContent = message; };

  const setReadyState = (message = 'Ready') => {
    statePill.classList.remove('is-recording');
    stateText.textContent = message;
  };

  const setRecordingState = () => {
    statePill.classList.add('is-recording');
    stateText.textContent = 'Recording';
  };

  const releaseStream = () => {
    if (captureStream) {
      captureStream.getTracks().forEach((track) => {
        try { track.stop(); } catch (_) { /* Track already ended. */ }
      });
      captureStream = null;
    }
  };

  const stopClock = () => {
    if (clockTimer) window.clearInterval(clockTimer);
    clockTimer = null;
  };

  const makeFileName = (extension) => {
    const now = new Date();
    const stamp = [now.getFullYear(), String(now.getMonth() + 1).padStart(2, '0'), String(now.getDate()).padStart(2, '0')].join('')
      + '-' + [String(now.getHours()).padStart(2, '0'), String(now.getMinutes()).padStart(2, '0'), String(now.getSeconds()).padStart(2, '0')].join('');
    return `Kenya-Schools-site-tour-${stamp}.${extension}`;
  };

  const triggerDownload = () => {
    if (!lastBlobUrl || !lastFileName) return;
    const link = document.createElement('a');
    link.href = lastBlobUrl;
    link.download = lastFileName;
    link.style.display = 'none';
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  const supportedMimeType = () => {
    if (!window.MediaRecorder || typeof MediaRecorder.isTypeSupported !== 'function') return '';
    const candidates = [
      'video/webm;codecs=vp9,opus',
      'video/webm;codecs=vp8,opus',
      'video/webm',
      'video/mp4'
    ];
    return candidates.find((type) => MediaRecorder.isTypeSupported(type)) || '';
  };

  const finishRecording = () => {
    if (finishing) return;
    finishing = true;
    stopClock();
    stopButton.disabled = true;
    startButton.disabled = !enabled;
    releaseStream();

    const mimeType = (recorder && recorder.mimeType) || 'video/webm';
    const blob = new Blob(chunks, { type: mimeType });
    chunks = [];
    recorder = null;

    if (!blob.size) {
      setReadyState(enabled ? 'Ready' : 'Disabled');
      setStatus('The capture ended before any video data was received. Please try again and allow the screen-sharing prompt.');
      finishing = false;
      return;
    }

    if (lastBlobUrl) URL.revokeObjectURL(lastBlobUrl);
    lastBlobUrl = URL.createObjectURL(blob);
    const extension = mimeType.includes('mp4') ? 'mp4' : 'webm';
    lastFileName = makeFileName(extension);
    const megabytes = (blob.size / (1024 * 1024)).toFixed(1);
    fileInfo.textContent = `${lastFileName} · ${megabytes} MB · stored on your PC when downloaded`;
    downloadPanel.hidden = false;
    setReadyState(enabled ? 'Saved locally' : 'Recorder disabled');
    setStatus('Your video is ready. The browser should download it now; use “Save video to PC” if the download did not start.');
    triggerDownload();
    finishing = false;
  };

  const stopRecording = () => {
    if (recorder && recorder.state !== 'inactive') {
      try { recorder.stop(); } catch (_) { finishRecording(); }
    } else if (captureStream) {
      finishRecording();
    }
  };

  const startRecording = async () => {
    if (!enabled || recorder) return;
    if (!window.isSecureContext || !navigator.mediaDevices || typeof navigator.mediaDevices.getDisplayMedia !== 'function') {
      setStatus('Screen recording requires a modern browser on a secure HTTPS page. Please open Kenya Schools in the latest Microsoft Edge or Google Chrome.');
      return;
    }
    if (typeof window.MediaRecorder !== 'function') {
      setStatus('This browser does not support browser-based video recording. Please use the latest Microsoft Edge or Google Chrome.');
      return;
    }

    startButton.disabled = true;
    setStatus('Opening the browser sharing picker. Choose the Kenya Schools public-site tab for a clean website-only recording.');

    try {
      const includeAudio = Boolean(audioToggle.checked);
      captureStream = await navigator.mediaDevices.getDisplayMedia({
        video: { frameRate: { ideal: 60, max: 60 } },
        audio: includeAudio
      });

      const requestedBitrate = Number(qualitySelect.value) || 16000000;
      const mimeType = supportedMimeType();
      const options = {
        videoBitsPerSecond: requestedBitrate,
        audioBitsPerSecond: 192000
      };
      if (mimeType) options.mimeType = mimeType;

      recorder = new MediaRecorder(captureStream, options);
      chunks = [];
      finishing = false;

      recorder.addEventListener('dataavailable', (event) => {
        if (event.data && event.data.size > 0) chunks.push(event.data);
      });
      recorder.addEventListener('error', (event) => {
        const message = event.error && event.error.message ? event.error.message : 'The browser reported a recording error.';
        setStatus(`Recording issue: ${message}`);
        stopRecording();
      });
      recorder.addEventListener('stop', finishRecording, { once: true });

      const videoTrack = captureStream.getVideoTracks()[0];
      if (videoTrack) {
        videoTrack.addEventListener('ended', () => {
          if (recorder && recorder.state !== 'inactive') stopRecording();
        }, { once: true });
      }

      startedAt = Date.now();
      clock.textContent = '00:00';
      downloadPanel.hidden = true;
      recorder.start(1000);
      stopButton.disabled = false;
      setRecordingState();
      setStatus('Recording in progress. Switch to the Kenya Schools public-site tab and browse normally. Return to this Studio tab when you are ready to stop and save.');
      clockTimer = window.setInterval(() => { clock.textContent = formatTime((Date.now() - startedAt) / 1000); }, 500);
    } catch (error) {
      releaseStream();
      recorder = null;
      startButton.disabled = !enabled;
      stopButton.disabled = true;
      setReadyState(enabled ? 'Ready' : 'Disabled');
      if (error && (error.name === 'NotAllowedError' || error.name === 'AbortError')) {
        setStatus('Screen sharing was cancelled or permission was not granted. Nothing was recorded. Press “Choose screen & start” when you are ready.');
      } else {
        setStatus(`Could not start recording: ${(error && error.message) || 'Please try again.'}`);
      }
    }
  };

  const checkEnabled = async () => {
    try {
      const response = await fetch('/admin/screen-recorder/status', { credentials: 'same-origin', cache: 'no-store' });
      if (response.status === 403) {
        enabled = false;
      } else if (!response.ok) {
        setStatus('Could not refresh the recorder status. Any active capture will continue until the server can confirm a change.');
        return;
      } else {
        const data = await response.json();
        enabled = data.enabled === true;
      }
    } catch (_) {
      setStatus('The status check could not reach the server. Any active capture will continue; retry when your connection is back.');
      return;
    }

    if (!enabled) {
      if (recorder && recorder.state !== 'inactive') {
        setStatus('The administrator disabled the recorder. The current capture is being stopped.');
        stopRecording();
      } else {
        startButton.disabled = true;
        setReadyState('Disabled');
        setStatus('Screen recording has been disabled in Admin Settings. Re-enable it there to start another capture.');
      }
    } else if (!recorder) {
      startButton.disabled = false;
      if (stateText.textContent === 'Disabled') setReadyState('Ready');
    }
  };

  startButton.addEventListener('click', startRecording);
  stopButton.addEventListener('click', stopRecording);
  downloadButton.addEventListener('click', triggerDownload);
  window.addEventListener('beforeunload', () => {
    stopClock();
    releaseStream();
    if (lastBlobUrl) URL.revokeObjectURL(lastBlobUrl);
  });

  checkEnabled();
  statusTimer = window.setInterval(checkEnabled, 5000);
  window.addEventListener('pagehide', () => { if (statusTimer) window.clearInterval(statusTimer); });
})();
