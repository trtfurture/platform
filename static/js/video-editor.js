(() => {
  'use strict';

  const byId = (id) => document.getElementById(id);
  const fileInput = byId('ks-video-editor-file');
  const dropzone = byId('ks-video-editor-dropzone');
  const browseButton = byId('ks-video-editor-browse');
  const workspace = byId('ks-video-editor-workspace');
  const sourceVideo = byId('ks-video-editor-preview');
  const previewFrame = byId('ks-video-editor-preview-frame');
  const cropOverlay = byId('ks-video-editor-crop-overlay');
  const status = byId('ks-video-editor-status');
  const sourceName = byId('ks-video-editor-source-name');
  const sourceInfo = byId('ks-video-editor-source-info');
  const durationLabel = byId('ks-video-editor-duration-label');
  const startInput = byId('ks-video-editor-start');
  const endInput = byId('ks-video-editor-end');
  const startRange = byId('ks-video-editor-start-range');
  const endRange = byId('ks-video-editor-end-range');
  const ratioSelect = byId('ks-video-editor-ratio');
  const xRange = byId('ks-video-editor-x');
  const yRange = byId('ks-video-editor-y');
  const xValue = byId('ks-video-editor-x-value');
  const yValue = byId('ks-video-editor-y-value');
  const sizeSelect = byId('ks-video-editor-size');
  const qualitySelect = byId('ks-video-editor-quality');
  const filenameInput = byId('ks-video-editor-filename');
  const exportButton = byId('ks-video-editor-export');
  const previewSelectionButton = byId('ks-video-editor-preview-selection');
  const whatsappButton = byId('ks-video-editor-whatsapp');
  const clearButton = byId('ks-video-editor-clear');
  const progressPanel = byId('ks-video-editor-progress');
  const progressLabel = byId('ks-video-editor-progress-label');
  const progressValue = byId('ks-video-editor-progress-value');
  const progressBar = byId('ks-video-editor-progress-bar');
  const outputPanel = byId('ks-video-editor-output');
  const outputName = byId('ks-video-editor-output-name');
  const outputInfo = byId('ks-video-editor-output-info');
  const outputSaveLocation = byId('ks-video-editor-output-save-location');
  const outputPreview = byId('ks-video-editor-output-preview');
  const saveButton = byId('ks-video-editor-save');

  if (!fileInput || !sourceVideo || !exportButton) return;

  const FFMPEG_VERSION = '0.12.15';
  const CORE_VERSION = '0.12.10';
  const FFMPEG_BASE = `https://cdn.jsdelivr.net/npm/@ffmpeg/ffmpeg@${FFMPEG_VERSION}/dist/umd`;
  const CORE_BASE = `https://cdn.jsdelivr.net/npm/@ffmpeg/core@${CORE_VERSION}/dist/umd`;
  const LOAD_SCRIPT_URL = `${FFMPEG_BASE}/ffmpeg.js`;
  const WORKER_SCRIPT_URL = `${FFMPEG_BASE}/814.ffmpeg.js`;

  let sourceFile = null;
  let sourceUrl = '';
  let sourceDuration = 0;
  let sourceWidth = 0;
  let sourceHeight = 0;
  let outputBlob = null;
  let outputUrl = '';
  let outputFilename = '';
  let ffmpeg = null;
  let ffmpegLoading = null;
  let workerBlobUrl = '';
  let coreBlobUrl = '';
  let wasmBlobUrl = '';
  let isExporting = false;
  let durationHint = 0;
  let dimensionsHint = null;
  let freeCrop = null;
  let cropDragStart = null;

  const formatTime = (seconds) => {
    const total = Math.max(0, Math.floor(Number(seconds) || 0));
    const hours = Math.floor(total / 3600);
    const minutes = Math.floor((total % 3600) / 60);
    const remainder = total % 60;
    return hours
      ? `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}:${String(remainder).padStart(2, '0')}`
      : `${String(minutes).padStart(2, '0')}:${String(remainder).padStart(2, '0')}`;
  };

  const bytesLabel = (bytes) => {
    const mb = Number(bytes || 0) / (1024 * 1024);
    return mb >= 1024 ? `${(mb / 1024).toFixed(2)} GB` : `${mb.toFixed(1)} MB`;
  };

  const setStatus = (message, kind = 'info') => {
    status.textContent = message;
    status.dataset.kind = kind;
  };

  const safeBaseName = (name) => {
    const base = String(name || 'kenya-schools-video').replace(/\.[^.]+$/, '');
    const cleaned = base.normalize('NFKD').replace(/[^a-zA-Z0-9_-]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 72);
    return cleaned || 'kenya-schools-video';
  };

  const releaseSourceUrl = () => {
    if (sourceUrl) URL.revokeObjectURL(sourceUrl);
    sourceUrl = '';
  };

  const releaseOutput = () => {
    if (outputUrl) URL.revokeObjectURL(outputUrl);
    outputUrl = '';
    outputBlob = null;
    outputFilename = '';
    outputPanel.hidden = true;
    outputPreview.removeAttribute('src');
    outputPreview.load();
  };

  const clearPreviewPlayback = () => {
    try { sourceVideo.pause(); } catch (_) { /* No media loaded. */ }
  };

  const updateCropPreview = () => {
    if (!sourceWidth || !sourceHeight) return;
    const ratioValue = ratioSelect.value;
    let ratio = sourceWidth / sourceHeight;
    if (ratioValue !== 'original') {
      const parts = ratioValue.split(':').map(Number);
      if (parts.length === 2 && parts[0] > 0 && parts[1] > 0) ratio = parts[0] / parts[1];
    }
    previewFrame.style.aspectRatio = String(ratio);
    sourceVideo.style.objectFit = ratioValue === 'original' || ratioValue === 'custom' ? 'contain' : 'cover';
    if (cropOverlay) {
      cropOverlay.hidden = ratioValue !== 'custom';
      if (freeCrop) { cropOverlay.style.left = `${freeCrop.x * 100}%`; cropOverlay.style.top = `${freeCrop.y * 100}%`; cropOverlay.style.width = `${freeCrop.w * 100}%`; cropOverlay.style.height = `${freeCrop.h * 100}%`; }
    }
    sourceVideo.style.objectPosition = `${xRange.value}% ${yRange.value}%`;
    xValue.textContent = `${xRange.value}%`;
    yValue.textContent = `${yRange.value}%`;
  };

  const clamp = (value, min, max) => Math.min(Math.max(Number(value) || 0, min), max);

  const updateTrimControls = (changed) => {
    if (!sourceDuration) return;
    const minimumGap = Math.min(0.1, sourceDuration);
    let start = clamp(startInput.value, 0, Math.max(0, sourceDuration - minimumGap));
    let end = clamp(endInput.value, Math.min(sourceDuration, start + minimumGap), sourceDuration);

    if (changed === 'start' && start >= end - minimumGap) end = Math.min(sourceDuration, start + minimumGap);
    if (changed === 'end' && end <= start + minimumGap) start = Math.max(0, end - minimumGap);
    start = Math.round(start * 10) / 10;
    end = Math.round(end * 10) / 10;

    startInput.value = start.toFixed(1);
    endInput.value = end.toFixed(1);
    startRange.max = String(Math.max(0.1, sourceDuration - minimumGap));
    endRange.max = String(sourceDuration);
    endRange.min = String(Math.min(sourceDuration, start + minimumGap));
    startRange.value = String(start);
    endRange.value = String(end);
  };

  const setProgress = (value, label) => {
    const safe = Math.max(0, Math.min(100, Math.round(Number(value) || 0)));
    progressPanel.hidden = false;
    progressLabel.textContent = label || 'Preparing';
    progressValue.textContent = `${safe}%`;
    progressBar.style.width = `${safe}%`;
  };

  const showDuration = () => {
    durationLabel.textContent = `Duration: ${formatTime(sourceDuration)} · ${sourceWidth} × ${sourceHeight}`;
  };

  const loadFile = (file, hints = {}) => {
    if (!file) return;
    if (!file.size) {
      setStatus('That file is empty. Please choose a valid video recording.', 'error');
      return;
    }
    if (file.type && !file.type.startsWith('video/') && !/\.(webm|mp4|mov|m4v|mkv|avi|3gp)$/i.test(file.name || '')) {
      setStatus('Please choose a video file such as WebM, MP4, MOV, MKV, AVI or 3GP.', 'error');
      return;
    }

    clearPreviewPlayback();
    releaseSourceUrl();
    releaseOutput();
    sourceFile = file;
    durationHint = Number(hints.duration) > 0 ? Number(hints.duration) : 0;
    dimensionsHint = hints.width > 0 && hints.height > 0 ? { width: Number(hints.width), height: Number(hints.height) } : null;
    sourceDuration = 0;
    sourceWidth = 0;
    sourceHeight = 0;
    sourceUrl = URL.createObjectURL(file);
    // Attach media handlers before assigning the object URL so fast local files
    // cannot fire metadata/error before the editor is listening.
    const finalizeMetadata = () => {
      sourceWidth = sourceVideo.videoWidth || (dimensionsHint && dimensionsHint.width) || 0;
      sourceHeight = sourceVideo.videoHeight || (dimensionsHint && dimensionsHint.height) || 0;
      const mediaDuration = Number.isFinite(sourceVideo.duration) && sourceVideo.duration > 0 ? sourceVideo.duration : 0;
      const seekableEnd = sourceVideo.seekable && sourceVideo.seekable.length ? sourceVideo.seekable.end(sourceVideo.seekable.length - 1) : 0;
      sourceDuration = mediaDuration || (Number.isFinite(seekableEnd) && seekableEnd > 0 ? seekableEnd : 0) || durationHint;
      if (sourceDuration > 0 && sourceWidth > 0 && sourceHeight > 0) {
        startInput.value = '0.0';
        endInput.value = sourceDuration.toFixed(1);
        startRange.value = '0';
        endRange.value = sourceDuration.toFixed(1);
        startRange.max = String(Math.max(0.1, sourceDuration - 0.1));
        endRange.max = String(sourceDuration);
        endRange.min = '0.1';
        updateTrimControls('end');
        showDuration();
        updateCropPreview();
      } else {
        durationLabel.textContent = 'Duration: unavailable in browser preview';
        setStatus('The file is loaded, but its video dimensions or duration could not be read in this browser. Try a browser-supported WebM or MP4 recording.', 'warning');
      }
      if (file.size > 500 * 1024 * 1024) {
        setStatus('Large video loaded. Processing stays on this PC, but files above 500 MB can use substantial browser memory. Consider trimming a shorter source clip first.', 'warning');
      }
    };
    sourceVideo.onloadedmetadata = () => {
      finalizeMetadata();
      // WebM recordings frequently report Infinity because the container has
      // no duration index. A seek-to-end asks Chromium to resolve its duration.
      if ((!Number.isFinite(sourceVideo.duration) || sourceVideo.duration === Infinity) && !durationHint) {
        try { sourceVideo.currentTime = 1e101; } catch (_) { /* Use seekable range if available. */ }
      }
    };
    sourceVideo.onloadeddata = finalizeMetadata;
    sourceVideo.onseeked = () => {
      if ((!sourceDuration || !sourceWidth || !sourceHeight) && sourceVideo.currentTime > 0) finalizeMetadata();
    };
    sourceVideo.onerror = () => {
      durationLabel.textContent = 'Preview unavailable for this codec';
      setStatus('This browser cannot preview the selected video codec. Try a WebM or MP4 file that plays in this browser; the editor needs readable preview details for trim and crop.', 'warning');
    };
    sourceVideo.src = sourceUrl;
    sourceVideo.load();
    workspace.hidden = false;
    outputPanel.hidden = true;
    sourceName.textContent = file.name || 'Imported video';
    sourceInfo.textContent = `${bytesLabel(file.size)} · ${file.type || 'Video file'}`;
    filenameInput.value = `${safeBaseName(file.name)}-edited.mp4`;
    progressPanel.hidden = true;
    setStatus(`Loaded ${file.name || 'video'}. The editor is using a local preview; the original file has not been uploaded.`, 'success');
    workspace.scrollIntoView({ behavior: 'smooth', block: 'nearest' });

    // Preview metadata is read by the handlers attached above; files with codecs
    // unsupported by this browser should be converted to a browser-playable file first.
  };

  const addScript = (src) => new Promise((resolve, reject) => {
    if (window.FFmpegWASM && window.FFmpegWASM.FFmpeg) return resolve();
    const existing = document.querySelector('script[data-ks-ffmpeg-wrapper="true"]');
    if (existing) {
      existing.addEventListener('load', resolve, { once: true });
      existing.addEventListener('error', () => reject(new Error('The video engine wrapper could not be loaded.')), { once: true });
      return;
    }
    const script = document.createElement('script');
    script.src = src;
    script.crossOrigin = 'anonymous';
    script.async = true;
    script.dataset.ksFfmpegWrapper = 'true';
    script.onload = resolve;
    script.onerror = () => reject(new Error('The video engine wrapper could not be downloaded. Check your internet connection and try again.'));
    document.head.appendChild(script);
  });

  const fetchAsBlobUrl = async (url, mimeType, label) => {
    const response = await fetch(url, { mode: 'cors', cache: 'force-cache' });
    if (!response.ok) throw new Error(`${label} could not be downloaded (HTTP ${response.status}).`);
    const data = await response.arrayBuffer();
    if (!data.byteLength) throw new Error(`${label} download was empty.`);
    return URL.createObjectURL(new Blob([data], { type: mimeType }));
  };

  const loadEngine = async () => {
    if (ffmpeg) return ffmpeg;
    if (ffmpegLoading) return ffmpegLoading;

    ffmpegLoading = (async () => {
      setStatus('Loading the local video engine. The first load is about 31 MB; this happens only when you first export.', 'info');
      await addScript(LOAD_SCRIPT_URL);
      const FFmpegClass = window.FFmpegWASM && window.FFmpegWASM.FFmpeg;
      if (typeof FFmpegClass !== 'function') throw new Error('The FFmpeg browser library loaded, but its editor class was not found. Refresh the Studio and try again.');

      // The small worker is turned into a same-origin Blob URL so the browser
      // does not have to start a Web Worker directly from a third-party CDN.
      workerBlobUrl = await fetchAsBlobUrl(WORKER_SCRIPT_URL, 'text/javascript', 'Video worker');
      coreBlobUrl = await fetchAsBlobUrl(`${CORE_BASE}/ffmpeg-core.js`, 'text/javascript', 'FFmpeg core');
      wasmBlobUrl = await fetchAsBlobUrl(`${CORE_BASE}/ffmpeg-core.wasm`, 'application/wasm', 'FFmpeg WebAssembly engine');

      const instance = new FFmpegClass();
      instance.on('log', ({ message }) => {
        if (message && /error|invalid|failed|unsupported/i.test(message)) {
          // Detailed codec logs are noisy; the user-facing status is updated
          // by the process state and any execution error below.
          console.debug('[Kenya Schools video editor]', message);
        }
      });
      instance.on('progress', ({ progress }) => {
        if (isExporting && Number.isFinite(progress)) setProgress(progress * 100, 'Encoding MP4');
      });
      await instance.load({ classWorkerURL: workerBlobUrl, coreURL: coreBlobUrl, wasmURL: wasmBlobUrl });
      ffmpeg = instance;
      return ffmpeg;
    })();

    try {
      return await ffmpegLoading;
    } catch (error) {
      ffmpegLoading = null;
      throw error;
    }
  };

  const cropRect = () => {
    const width = sourceWidth;
    const height = sourceHeight;
    if (!width || !height || ratioSelect.value === 'original') return null;
    if (ratioSelect.value === 'custom') {
      if (!freeCrop) return null;
      const cropWidth = Math.max(2, Math.floor(width * freeCrop.w / 2) * 2);
      const cropHeight = Math.max(2, Math.floor(height * freeCrop.h / 2) * 2);
      return { width: cropWidth, height: cropHeight, x: Math.max(0, Math.floor(width * freeCrop.x / 2) * 2), y: Math.max(0, Math.floor(height * freeCrop.y / 2) * 2) };
    }
    const parts = ratioSelect.value.split(':').map(Number);
    const targetRatio = parts[0] / parts[1];
    const sourceRatio = width / height;
    let cropWidth = width;
    let cropHeight = height;
    if (sourceRatio > targetRatio) cropWidth = height * targetRatio;
    else cropHeight = width / targetRatio;

    // libx264/yuv420p requires even crop geometry. Keep the crop fully within
    // the source frame after rounding the size and origin to even pixels.
    cropWidth = Math.max(2, Math.min(width, Math.floor(cropWidth / 2) * 2));
    cropHeight = Math.max(2, Math.min(height, Math.floor(cropHeight / 2) * 2));
    const maxX = Math.max(0, width - cropWidth);
    const maxY = Math.max(0, height - cropHeight);
    const x = Math.max(0, Math.min(maxX, Math.floor((maxX * Number(xRange.value) / 100) / 2) * 2));
    const y = Math.max(0, Math.min(maxY, Math.floor((maxY * Number(yRange.value) / 100) / 2) * 2));
    return { width: cropWidth, height: cropHeight, x, y };
  };

  const makeFilter = () => {
    const filters = [];
    const crop = cropRect();
    if (crop) filters.push(`crop=${crop.width}:${crop.height}:${crop.x}:${crop.y}`);
    const maxDimension = sizeSelect.value === '1080' ? 1920 : (sizeSelect.value === '720' ? 1280 : 0);
    if (maxDimension) {
      filters.push(`scale=w='min(iw\\,${maxDimension})':h='min(ih\\,${maxDimension})':force_original_aspect_ratio=decrease:force_divisible_by=2`);
    }
    return filters.join(',');
  };

  const makeOutputFilename = () => {
    let name = String(filenameInput.value || 'kenya-schools-video-edited.mp4').trim();
    name = name.replace(/[\\/:*?"<>|]+/g, '-').replace(/\s+/g, '-').replace(/-+/g, '-').slice(0, 96);
    if (!name) name = 'kenya-schools-video-edited.mp4';
    if (!name.toLowerCase().endsWith('.mp4')) name = name.replace(/\.[^.]+$/, '') + '.mp4';
    return name;
  };

  const exportMp4 = async () => {
    if (!sourceFile) {
      setStatus('Choose a video from your PC before exporting.', 'warning');
      return;
    }
    if (!sourceDuration || !sourceWidth || !sourceHeight) {
      setStatus('The editor needs readable video dimensions and duration. Try a browser-supported WebM or MP4 file.', 'error');
      return;
    }
    const start = Math.max(0, Number(startInput.value) || 0);
    const end = Math.min(sourceDuration, Number(endInput.value) || sourceDuration);
    if (end <= start + 0.05) {
      setStatus('Choose an end time that is later than the start time.', 'warning');
      return;
    }

    isExporting = true;
    exportButton.disabled = true;
    saveButton.disabled = true;
    setProgress(0, 'Starting editor');
    releaseOutput();

    const extensionMatch = /\.([a-z0-9]{2,5})$/i.exec(sourceFile.name || '');
    const inputExtension = extensionMatch ? extensionMatch[1].toLowerCase() : 'video';
    const stamp = Date.now();
    const inputFilename = `ks_source_${stamp}.${inputExtension}`;
    const inputDirectory = `/ks_input_${stamp}`;
    let inputName = inputFilename;
    const outputNameInFs = `ks_finished_${stamp}.mp4`;

    let engine = null;
    let mountedInput = false;
    let createdInputDirectory = false;
    try {
      engine = await loadEngine();
      setProgress(2, 'Preparing your local video');
      // WORKERFS reads the selected File directly without first cloning the
      // entire source into another JavaScript ArrayBuffer. This helps with
      // large recordings on PCs with limited available memory.
      try {
        await engine.createDir(inputDirectory);
        createdInputDirectory = true;
        const didMount = await engine.mount('WORKERFS', { files: [sourceFile] }, inputDirectory);
        if (!didMount) throw new Error('The browser file mount is unavailable.');
        mountedInput = true;
        // WORKERFS exposes the selected File under its original basename.
        inputName = `${inputDirectory}/${sourceFile.name || inputFilename}`;
      } catch (mountError) {
        // Older browser/runtime builds may not expose WORKERFS. Keep a safe
        // compatibility path that writes the video into FFmpeg's virtual FS.
        if (createdInputDirectory) {
          try { await engine.deleteDir(inputDirectory); } catch (_) { /* Best-effort cleanup. */ }
          createdInputDirectory = false;
        }
        setProgress(3, 'Using compatibility video reader');
        await engine.writeFile(inputName, new Uint8Array(await sourceFile.arrayBuffer()));
      }

      const filter = makeFilter();
      const args = [
        '-hide_banner', '-loglevel', 'warning',
        '-ss', start.toFixed(3), '-i', inputName,
        '-t', (end - start).toFixed(3),
        '-map', '0:v:0', '-map', '0:a?',
      ];
      if (filter) args.push('-vf', filter);
      args.push(
        '-c:v', 'libx264',
        '-threads', '1',
        '-preset', Number(qualitySelect.value) === 16 ? 'slow' : (Number(qualitySelect.value) === 21 ? 'fast' : 'medium'),
        '-crf', String(Number(qualitySelect.value) || 18),
        '-pix_fmt', 'yuv420p',
        '-profile:v', 'high',
        '-tag:v', 'avc1',
        '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
        '-movflags', '+faststart',
        outputNameInFs
      );

      setProgress(4, 'Trimming and encoding H.264 MP4');
      const exitCode = await engine.exec(args);
      if (exitCode !== 0) throw new Error(`The video engine stopped with code ${exitCode}. Try a shorter clip or a browser-supported input file.`);

      const outputData = await engine.readFile(outputNameInFs);
      outputBlob = new Blob([outputData], { type: 'video/mp4' });
      outputFilename = makeOutputFilename();
      outputUrl = URL.createObjectURL(outputBlob);
      outputName.textContent = outputFilename;
      outputInfo.textContent = `MP4 · H.264 video · AAC audio when present · ${bytesLabel(outputBlob.size)} · ${formatTime(end - start)} · ${sourceWidth} × ${sourceHeight} source`;
      outputSaveLocation.textContent = 'Not saved to your PC yet. Choose a folder with the Save MP4 button. The video is currently held only in this browser tab.';
      outputPreview.src = outputUrl;
      outputPreview.load();
      outputPanel.hidden = false;
      setProgress(100, 'MP4 export complete');
      setStatus(`Your MP4 is ready: ${outputFilename} (${bytesLabel(outputBlob.size)}). Preview it, then save it to your PC.`, 'success');
      outputPanel.scrollIntoView({ behavior: 'smooth', block: 'center' });
    } catch (error) {
      console.error('[Kenya Schools video editor]', error);
      setStatus(error && error.message ? error.message : 'MP4 export failed. Check your connection and available PC memory, then try again.', 'error');
      progressLabel.textContent = 'Export could not finish';
      progressValue.textContent = '—';
    } finally {
      if (engine) {
        if (mountedInput) {
          try { await engine.unmount(inputDirectory); } catch (_) { /* Temporary mount cleanup is best-effort. */ }
        } else {
          try { await engine.deleteFile(inputName); } catch (_) { /* Temporary file cleanup is best-effort. */ }
        }
        if (createdInputDirectory) {
          try { await engine.deleteDir(inputDirectory); } catch (_) { /* Temporary directory cleanup is best-effort. */ }
        }
        try { await engine.deleteFile(outputNameInFs); } catch (_) { /* Temporary file cleanup is best-effort. */ }
      }
      isExporting = false;
      exportButton.disabled = false;
      saveButton.disabled = !outputBlob;
    }
  };

  const saveMp4 = async () => {
    if (!outputBlob || !outputFilename) {
      setStatus('Prepare an MP4 export before saving.', 'warning');
      return;
    }
    saveButton.disabled = true;
    if (typeof window.showSaveFilePicker === 'function') {
      try {
        setStatus('Opening Save As. Choose the folder where you want the MP4 stored.');
        const handle = await window.showSaveFilePicker({
          suggestedName: outputFilename,
          types: [{ description: 'MP4 video', accept: { 'video/mp4': ['.mp4'] } }]
        });
        const writable = await handle.createWritable();
        await writable.write(outputBlob);
        await writable.close();
        outputSaveLocation.textContent = `Saved successfully as ${outputFilename}. You chose the destination folder in the Save As window. The browser does not disclose the private full folder path to this website.`;
        setStatus(`Saved ${outputFilename} to the folder you selected.`, 'success');
        saveButton.textContent = 'Save another MP4 copy';
        saveButton.disabled = false;
        return;
      } catch (error) {
        if (error && error.name === 'AbortError') {
          setStatus('Save was cancelled. Your finished MP4 is still available in this Studio.');
          saveButton.disabled = false;
          return;
        }
        // Use the standard browser download if the file picker is unavailable.
      }
    }

    try {
      const link = document.createElement('a');
      link.href = outputUrl;
      link.download = outputFilename;
      link.style.display = 'none';
      document.body.appendChild(link);
      link.click();
      link.remove();
      outputSaveLocation.textContent = `Your browser has started downloading ${outputFilename}. In Edge press Ctrl+J, then choose “Show in folder” to locate the MP4. The normal destination is Downloads unless your browser uses another folder.`;
      setStatus('MP4 download started. Press Ctrl+J in Edge and choose “Show in folder” to locate it.');
      saveButton.textContent = 'Download another MP4 copy';
    } catch (error) {
      setStatus('The MP4 download could not be started. Please try saving again.', 'error');
    }
    saveButton.disabled = false;
  };

  const resetEditor = () => {
    clearPreviewPlayback();
    releaseSourceUrl();
    releaseOutput();
    sourceFile = null;
    sourceDuration = 0;
    durationHint = 0;
    dimensionsHint = null;
    freeCrop = null;
    sourceWidth = 0;
    sourceHeight = 0;
    sourceVideo.removeAttribute('src');
    sourceVideo.load();
    workspace.hidden = true;
    progressPanel.hidden = true;
    fileInput.value = '';
    setStatus('No video selected yet. Import an existing recording or finish a recording above and choose “Edit / convert this recording”.');
  };

  browseButton.addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', () => {
    if (fileInput.files && fileInput.files[0]) loadFile(fileInput.files[0]);
    fileInput.value = '';
  });

  dropzone.addEventListener('dragover', (event) => {
    event.preventDefault();
    dropzone.classList.add('is-dragging');
  });
  dropzone.addEventListener('dragleave', (event) => {
    if (!dropzone.contains(event.relatedTarget)) dropzone.classList.remove('is-dragging');
  });
  dropzone.addEventListener('drop', (event) => {
    event.preventDefault();
    dropzone.classList.remove('is-dragging');
    const file = event.dataTransfer && event.dataTransfer.files && event.dataTransfer.files[0];
    if (file) loadFile(file);
  });

  startInput.addEventListener('change', () => updateTrimControls('start'));
  endInput.addEventListener('change', () => updateTrimControls('end'));
  startRange.addEventListener('input', () => { startInput.value = startRange.value; updateTrimControls('start'); });
  endRange.addEventListener('input', () => { endInput.value = endRange.value; updateTrimControls('end'); });
  ratioSelect.addEventListener('change', updateCropPreview);
  xRange.addEventListener('input', updateCropPreview);
  yRange.addEventListener('input', updateCropPreview);
  if (cropOverlay) {
    previewFrame.addEventListener('pointerdown', (event) => {
      if (ratioSelect.value !== 'custom') return;
      const rect = previewFrame.getBoundingClientRect();
      cropDragStart = { x: Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width)), y: Math.max(0, Math.min(1, (event.clientY - rect.top) / rect.height)) };
      freeCrop = { x: cropDragStart.x, y: cropDragStart.y, w: 0.01, h: 0.01 };
      previewFrame.setPointerCapture(event.pointerId);
      updateCropPreview();
    });
    previewFrame.addEventListener('pointermove', (event) => {
      if (!cropDragStart) return;
      const rect = previewFrame.getBoundingClientRect();
      const x = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width));
      const y = Math.max(0, Math.min(1, (event.clientY - rect.top) / rect.height));
      freeCrop = { x: Math.min(x, cropDragStart.x), y: Math.min(y, cropDragStart.y), w: Math.max(0.02, Math.abs(x - cropDragStart.x)), h: Math.max(0.02, Math.abs(y - cropDragStart.y)) };
      updateCropPreview();
    });
    const finishCrop = () => { cropDragStart = null; };
    previewFrame.addEventListener('pointerup', finishCrop);
    previewFrame.addEventListener('pointercancel', finishCrop);
  }
  exportButton.addEventListener('click', exportMp4);
  saveButton.addEventListener('click', saveMp4);
  clearButton.addEventListener('click', resetEditor);

  previewSelectionButton.addEventListener('click', async () => {
    if (!sourceDuration) return;
    const start = Math.max(0, Number(startInput.value) || 0);
    try {
      sourceVideo.currentTime = start;
      await sourceVideo.play();
      setStatus(`Previewing the selected section from ${formatTime(start)} to ${formatTime(Number(endInput.value) || sourceDuration)}.`);
    } catch (_) {
      setStatus('The browser could not start video preview. Use the player controls to preview the source.', 'warning');
    }
  });
  sourceVideo.addEventListener('timeupdate', () => {
    if (!sourceDuration || sourceVideo.paused) return;
    const start = Math.max(0, Number(startInput.value) || 0);
    const end = Math.min(sourceDuration, Number(endInput.value) || sourceDuration);
    if (sourceVideo.currentTime < start) sourceVideo.currentTime = start;
    if (sourceVideo.currentTime >= end) {
      sourceVideo.pause();
      sourceVideo.currentTime = start;
    }
  });

  whatsappButton.addEventListener('click', () => {
    if (!sourceDuration) {
      ratioSelect.value = '9:16';
      updateCropPreview();
      setStatus('Vertical Status framing selected. Import a video to apply the 90-second trim.', 'info');
      return;
    }
    ratioSelect.value = '9:16';
    sizeSelect.value = '1080';
    const start = Math.max(0, Number(startInput.value) || 0);
    endInput.value = Math.min(sourceDuration, start + 90).toFixed(1);
    updateTrimControls('end');
    updateCropPreview();
    setStatus('WhatsApp Status preset applied: vertical 9:16 framing, no upscaling, and a maximum 90-second selected section. WhatsApp may compress the upload.', 'success');
  });

  window.KSVideoEditor = { loadFile, reset: resetEditor };

  window.addEventListener('beforeunload', () => {
    clearPreviewPlayback();
    releaseSourceUrl();
    releaseOutput();
    [workerBlobUrl, coreBlobUrl, wasmBlobUrl].forEach((url) => { if (url) URL.revokeObjectURL(url); });
    if (ffmpeg && typeof ffmpeg.terminate === 'function') {
      try { ffmpeg.terminate(); } catch (_) { /* Browser is closing. */ }
    }
  });
})();
