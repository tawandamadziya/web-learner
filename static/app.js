const initialDataScript = document.getElementById('initialData');
const initialData = initialDataScript ? JSON.parse(initialDataScript.textContent || '{}') : {};

const askForm = document.getElementById('askForm');
const queryInput = document.getElementById('query');
const cameraNoteInput = document.getElementById('cameraNote');
const submitButton = document.getElementById('submitButton');
const voiceButton = document.getElementById('voiceButton');
const readButton = document.getElementById('readButton');
const stopSpeechButton = document.getElementById('stopSpeechButton');
const answerText = document.getElementById('answerText');
const sourcesList = document.getElementById('sourcesList');
const interactionStatus = document.getElementById('interactionStatus');
const voiceSupport = document.getElementById('voiceSupport');
const cameraSupport = document.getElementById('cameraSupport');
const cameraToggle = document.getElementById('cameraToggle');
const snapshotButton = document.getElementById('snapshotButton');
const clearSnapshotButton = document.getElementById('clearSnapshotButton');
const cameraPreview = document.getElementById('cameraPreview');
const snapshotCanvas = document.getElementById('snapshotCanvas');
const snapshotImage = document.getElementById('snapshotImage');
const cameraFrame = document.querySelector('.camera-frame');

let recognition = null;
let isListening = false;
let cameraStream = null;
let latestAnswer = initialData.answer || '';

function setStatus(message, isError = false) {
  interactionStatus.textContent = message;
  interactionStatus.classList.toggle('is-error', isError);
}

function setBusy(isBusy) {
  submitButton.disabled = isBusy;
  queryInput.disabled = isBusy;
  cameraNoteInput.disabled = isBusy;
  submitButton.textContent = isBusy ? 'Searching' : 'Ask';
  answerText.classList.toggle('is-loading', isBusy);
}

function clearNode(node) {
  while (node.firstChild) {
    node.removeChild(node.firstChild);
  }
}

function renderSources(sources) {
  clearNode(sourcesList);

  if (!sources || sources.length === 0) {
    const empty = document.createElement('li');
    empty.className = 'empty-source';
    empty.textContent = latestAnswer ? 'No sources available for this answer.' : 'Sources will appear after a search.';
    sourcesList.appendChild(empty);
    return;
  }

  sources.forEach((source) => {
    const item = document.createElement('li');
    const title = source.title || source.url || 'Search result';

    if (source.url) {
      const link = document.createElement('a');
      link.href = source.url;
      link.target = '_blank';
      link.rel = 'noreferrer';
      link.textContent = title;
      item.appendChild(link);
    } else {
      const label = document.createElement('span');
      label.textContent = title;
      item.appendChild(label);
    }

    if (source.snippet) {
      const snippet = document.createElement('p');
      snippet.textContent = source.snippet;
      item.appendChild(snippet);
    }

    sourcesList.appendChild(item);
  });
}

function renderAnswer(answer, sources) {
  latestAnswer = answer || '';
  answerText.textContent = latestAnswer || 'No answer was returned.';
  readButton.disabled = !latestAnswer;
  renderSources(sources || []);
}

async function submitQuestion(event) {
  if (event) {
    event.preventDefault();
  }

  const query = queryInput.value.trim();
  const cameraNote = cameraNoteInput.value.trim();
  if (!query) {
    setStatus('Ask a question first.', true);
    queryInput.focus();
    return;
  }

  setBusy(true);
  setStatus('Searching live web sources.');
  answerText.textContent = 'Searching, reading, and building a source-backed answer...';

  try {
    const response = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, camera_note: cameraNote }),
    });

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || 'The search request failed.');
    }

    renderAnswer(data.answer, data.sources);
    setStatus('Answer ready.');
  } catch (error) {
    answerText.textContent = error.message;
    readButton.disabled = true;
    renderSources([]);
    setStatus(error.message, true);
  } finally {
    setBusy(false);
  }
}

function setupSpeechRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    voiceSupport.textContent = 'Voice unavailable';
    voiceButton.disabled = true;
    return;
  }

  voiceSupport.textContent = 'Voice ready';
  recognition = new SpeechRecognition();
  recognition.continuous = false;
  recognition.interimResults = true;
  recognition.lang = navigator.language || 'en-US';

  recognition.addEventListener('start', () => {
    isListening = true;
    voiceButton.classList.add('is-listening');
    voiceButton.textContent = 'Listening';
    setStatus('Listening.');
  });

  recognition.addEventListener('result', (event) => {
    let transcript = '';
    let isFinal = false;

    for (let index = event.resultIndex; index < event.results.length; index += 1) {
      transcript += event.results[index][0].transcript;
      isFinal = event.results[index].isFinal || isFinal;
    }

    queryInput.value = transcript.trim();
    if (isFinal && queryInput.value) {
      submitQuestion();
    }
  });

  recognition.addEventListener('end', () => {
    isListening = false;
    voiceButton.classList.remove('is-listening');
    voiceButton.textContent = 'Talk';
    if (!queryInput.value.trim()) {
      setStatus('Ready for a question.');
    }
  });

  recognition.addEventListener('error', (event) => {
    setStatus(`Voice input stopped: ${event.error}`, true);
  });
}

function toggleListening() {
  if (!recognition) {
    return;
  }

  if (isListening) {
    recognition.stop();
  } else {
    recognition.start();
  }
}

function speakAnswer() {
  if (!latestAnswer || !window.speechSynthesis) {
    setStatus('Read aloud is unavailable in this browser.', true);
    return;
  }

  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(latestAnswer);
  utterance.rate = 0.95;
  utterance.pitch = 1;
  utterance.onstart = () => {
    readButton.disabled = true;
    stopSpeechButton.disabled = false;
    setStatus('Reading answer.');
  };
  utterance.onend = () => {
    readButton.disabled = false;
    stopSpeechButton.disabled = true;
    setStatus('Answer ready.');
  };
  utterance.onerror = () => {
    readButton.disabled = false;
    stopSpeechButton.disabled = true;
    setStatus('Read aloud stopped.', true);
  };
  window.speechSynthesis.speak(utterance);
}

function stopSpeaking() {
  if (window.speechSynthesis) {
    window.speechSynthesis.cancel();
  }
  readButton.disabled = !latestAnswer;
  stopSpeechButton.disabled = true;
  setStatus('Speech stopped.');
}

function setupCameraSupport() {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    cameraSupport.textContent = 'Camera unavailable';
    cameraToggle.disabled = true;
    return;
  }

  cameraSupport.textContent = 'Camera ready';
}

async function startCamera() {
  try {
    cameraStream = await navigator.mediaDevices.getUserMedia({
      video: {
        facingMode: { ideal: 'environment' },
        width: { ideal: 1280 },
        height: { ideal: 720 },
      },
      audio: false,
    });

    cameraPreview.srcObject = cameraStream;
    snapshotImage.hidden = true;
    cameraFrame.classList.remove('has-snapshot');
    cameraFrame.classList.add('is-live');
    cameraToggle.textContent = 'Stop';
    snapshotButton.disabled = false;
    clearSnapshotButton.disabled = true;
    setStatus('Camera started.');
  } catch (error) {
    setStatus(`Camera could not start: ${error.message}`, true);
  }
}

function stopCamera() {
  if (cameraStream) {
    cameraStream.getTracks().forEach((track) => track.stop());
    cameraStream = null;
  }

  cameraPreview.srcObject = null;
  cameraFrame.classList.remove('is-live');
  cameraToggle.textContent = 'Start';
  snapshotButton.disabled = true;
  setStatus('Camera stopped.');
}

function toggleCamera() {
  if (cameraStream) {
    stopCamera();
  } else {
    startCamera();
  }
}

function captureSnapshot() {
  if (!cameraStream || !cameraPreview.videoWidth) {
    setStatus('Start the camera before capturing.', true);
    return;
  }

  snapshotCanvas.width = cameraPreview.videoWidth;
  snapshotCanvas.height = cameraPreview.videoHeight;
  const context = snapshotCanvas.getContext('2d');
  context.drawImage(cameraPreview, 0, 0, snapshotCanvas.width, snapshotCanvas.height);

  snapshotImage.src = snapshotCanvas.toDataURL('image/jpeg', 0.9);
  snapshotImage.hidden = false;
  cameraFrame.classList.add('has-snapshot');
  clearSnapshotButton.disabled = false;

  if (!cameraNoteInput.value.trim()) {
    cameraNoteInput.placeholder = 'Describe the captured frame so WebLearner can use it as context.';
    cameraNoteInput.focus();
  }

  setStatus('Snapshot captured. Add a camera note before asking.');
}

function clearSnapshot() {
  snapshotImage.removeAttribute('src');
  snapshotImage.hidden = true;
  cameraFrame.classList.remove('has-snapshot');
  clearSnapshotButton.disabled = true;
  setStatus('Snapshot cleared.');
}

askForm.addEventListener('submit', submitQuestion);
voiceButton.addEventListener('click', toggleListening);
readButton.addEventListener('click', speakAnswer);
stopSpeechButton.addEventListener('click', stopSpeaking);
cameraToggle.addEventListener('click', toggleCamera);
snapshotButton.addEventListener('click', captureSnapshot);
clearSnapshotButton.addEventListener('click', clearSnapshot);

setupSpeechRecognition();
setupCameraSupport();
renderSources(initialData.sources || []);
