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
  const editButton = byId('ks-recorder-edit-button');
  const fileInfo = byId('ks-recorder-file-info');
  const saveLocation = byId('ks-recorder-save-location');
  const preview = byId('ks-recorder-preview');

  if (!startButton || !stopButton) return;

  let recorder = null;
  let captureStream = null;
  let chunks = [];
  let lastBlobUrl = '';
  let lastBlob = null;
  let lastFileName = '';
  let lastMimeType = 'video/webm';
  let lastDurationSeconds = 0;
  let lastVideoWidth = 0;
  let lastVideoHeight = 0;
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
    return `Toror-network-site-tour-${stamp}.${extension}`;
  };

  const triggerDownload = () => {
    if (!lastBlobUrl || !lastFileName) return false;
    const link = document.createElement('a');
    link.href = lastBlobUrl;
    link.download = lastFileName;
    link.style.display = 'none';
    document.body.appendChild(link);
    link.click();
    link.remove();
    return true;
  };

  const saveRecording = async () => {
    if (!lastBlob || !lastFileName) {
      setStatus('There is no finished recording to save yet. Record a video and stop it first.');
      return;
    }
    downloadButton.disabled = true;
    const extension = lastFileName.split('.').pop().toLowerCase();
    const baseMime = (lastMimeType || lastBlob.type || 'video/webm').split(';')[0];

    if (typeof window.showSaveFilePicker === 'function') {
      try {
        setStatus('Opening the Save As dialog. Choose the folder where you want this video stored.');
        const handle = await window.showSaveFilePicker({
          suggestedName: lastFileName,
          types: [{ description: 'Recorded website video', accept: { [baseMime]: [`.${extension}`] } }]
        });
        const writable = await handle.createWritable();
        await writable.write(lastBlob);
        await writable.close();
        downloadButton.textContent = 'Save another copy';
        saveLocation.textContent = `Saved successfully as ${lastFileName}. You chose the destination folder in the Save As window. For privacy, the browser does not reveal the full folder path to this website.`;
        setStatus(`Saved to your chosen folder: ${lastFileName} (${(lastBlob.size / (1024 * 1024)).toFixed(1)} MB).`);
        setReadyState('Saved to PC');
        downloadButton.disabled = false;
        return;
      } catch (error) {
        if (error && error.name === 'AbortError') {
          setStatus('Save was cancelled. Your recording is still available in this Studio; choose Save video to PC when ready.');
          downloadButton.disabled = false;
          return;
        }
        // Older browsers and restricted environments use the normal download route.
      }
    }

    const started = triggerDownload();
    if (started) {
      downloadButton.textContent = 'Download another copy';
      saveLocation.textContent = `Download sent to your browser as ${lastFileName}. In Microsoft Edge press Ctrl+J, then select “Show in folder”. It normally goes to your Windows Downloads folder unless you changed the browser's download location.`;
      setStatus('Your browser has started the download. Press Ctrl+J to open Edge Downloads, then choose “Show in folder” to see the exact location.');
      setReadyState('Download started');
    } else {
      setStatus('The download could not be started. Try saving again or use a current Microsoft Edge or Chrome browser.');
    }
    downloadButton.disabled = false;
  };

  const supportedMimeType = () => {
    if (!window.MediaRecorder || typeof MediaRecorder.isTypeSupported !== 'function') return '';
    // Prefer MP4/H.264 when this browser can record it natively. Browsers
    // that only support WebM still work: the local editor can convert that take.
    const candidates = [
      'video/mp4;codecs=avc1.42E01E,mp4a.40.2',
      'video/mp4;codecs=avc1.42E01E',
      'video/mp4',
      'video/webm;codecs=vp9,opus',
      'video/webm;codecs=vp8,opus',
      'video/webm'
    ];
    return candidates.find((type) => MediaRecorder.isTypeSupported(type)) || '';
  };

  const finishRecording = () => {
    if (finishing) return;
    finishing = true;
    stopClock();
    stopButton.disabled = true;
    startButton.disabled = !enabled;
    const videoTrackForMetadata = captureStream && captureStream.getVideoTracks ? captureStream.getVideoTracks()[0] : null;
    const trackSettingsForMetadata = videoTrackForMetadata && videoTrackForMetadata.getSettings ? videoTrackForMetadata.getSettings() : {};
    lastVideoWidth = Number(trackSettingsForMetadata.width) || 0;
    lastVideoHeight = Number(trackSettingsForMetadata.height) || 0;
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
    lastBlob = blob;
    lastMimeType = mimeType;
    lastDurationSeconds = startedAt ? (Date.now() - startedAt) / 1000 : 0;
    lastBlobUrl = URL.createObjectURL(blob);
    const extension = mimeType.includes('mp4') ? 'mp4' : 'webm';
    lastFileName = makeFileName(extension);
    const megabytes = (blob.size / (1024 * 1024)).toFixed(1);
    fileInfo.textContent = `${lastFileName} · ${extension.toUpperCase()} · ${megabytes} MB · ${formatTime(lastDurationSeconds)}`;
    if (preview) {
      preview.src = lastBlobUrl;
      preview.hidden = false;
      preview.load();
    }
    saveLocation.textContent = 'Not saved to your PC yet. Your recording is temporarily held in this Studio. Choose “Save video to PC” and select a folder.';
    downloadButton.textContent = `Save original ${extension.toUpperCase()} to PC · choose folder`;
    downloadButton.disabled = false;
    if (editButton) editButton.hidden = false;
    downloadPanel.hidden = false;
    setReadyState(enabled ? 'Ready to save' : 'Recorder disabled');
    setStatus('Recording complete. Your video is ready to save, but it has not been placed in a PC folder yet. Choose Save video to PC below.');
    downloadPanel.scrollIntoView({ behavior: 'smooth', block: 'center' });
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
    setStatus('Opening the browser sharing picker. Choose the public website tab you want to showcase for a clean website-only recording.');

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

      try {
        recorder = new MediaRecorder(captureStream, options);
      } catch (preferredCodecError) {
        // Some browser builds advertise a codec but reject it for a particular
        // display stream. Retry with the browser's default recording format.
        if (!mimeType) throw preferredCodecError;
        delete options.mimeType;
        recorder = new MediaRecorder(captureStream, options);
      }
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
      setStatus('Recording in progress. Switch to the public-site tab you selected and browse normally. Return here to stop, preview and save the video.');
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
  downloadButton.addEventListener('click', saveRecording);
  if (editButton) {
    editButton.addEventListener('click', () => {
      if (!lastBlob) return;
      if (window.KSVideoEditor && typeof window.KSVideoEditor.loadFile === 'function') {
        const file = new File([lastBlob], lastFileName || makeFileName('webm'), { type: lastMimeType || lastBlob.type || 'video/webm' });
        window.KSVideoEditor.loadFile(file, { duration: lastDurationSeconds, width: lastVideoWidth, height: lastVideoHeight });
      } else {
        setStatus('The video editor is not ready yet. Refresh the Studio and try again.');
      }
    });
  }
  window.addEventListener('beforeunload', () => {
    stopClock();
    releaseStream();
    if (lastBlobUrl) URL.revokeObjectURL(lastBlobUrl);
    if (preview) preview.removeAttribute('src');
  });

  checkEnabled();
  statusTimer = window.setInterval(checkEnabled, 5000);
  window.addEventListener('pagehide', () => { if (statusTimer) window.clearInterval(statusTimer); });
})();
