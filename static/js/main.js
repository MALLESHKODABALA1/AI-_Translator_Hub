const languageSpeechMap = {
    en: "en-US",
    hi: "hi-IN",
    es: "es-ES",
    fr: "fr-FR",
    de: "de-DE",
    it: "it-IT",
    pt: "pt-PT",
    ru: "ru-RU",
    ja: "ja-JP",
    ko: "ko-KR",
    zh: "zh-CN",
    ar: "ar-SA",
    bn: "bn-IN",
    ta: "ta-IN",
    te: "te-IN",
    mr: "mr-IN",
    gu: "gu-IN",
    kn: "kn-IN",
    ml: "ml-IN",
    pa: "pa-IN",
    ur: "ur-PK"
};

function setStatus(id, message, isError = false) {
    const node = document.getElementById(id);
    if (!node) return;
    node.textContent = message;
    node.className = `form-status mt-3 mb-0 ${isError ? "text-danger" : "text-muted"}`;
}

async function translateText({ text, sourceLanguage, targetLanguage, inputType }) {
    const response = await fetch("/translate-text", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            text,
            source_language: sourceLanguage,
            target_language: targetLanguage,
            input_type: inputType
        })
    });
    const payload = await response.json();
    if (!response.ok || !payload.success) {
        throw new Error(payload.error || "Translation failed.");
    }
    return payload;
}

function wireTextForm() {
    const form = document.getElementById("textTranslateForm");
    if (!form) return;

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const spinner = document.getElementById("textSpinner");
        spinner.classList.remove("d-none");
        setStatus("textStatus", "Translating...");
        try {
            const payload = await translateText({
                text: document.getElementById("inputText").value,
                sourceLanguage: "auto",
                targetLanguage: document.getElementById("targetLanguage").value,
                inputType: "text"
            });
            document.getElementById("translatedText").value = payload.translated_text;
            setStatus("textStatus", payload.warning || "Translation saved to history.");
        } catch (error) {
            setStatus("textStatus", error.message, true);
        } finally {
            spinner.classList.add("d-none");
        }
    });
}

function wireVoiceForm() {
    const form = document.getElementById("voiceTranslateForm");
    if (!form) return;

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const startButton = document.getElementById("startVoiceBtn");
    const stopButton = document.getElementById("stopVoiceBtn");
    const recognizedText = document.getElementById("recognizedText");
    let recognition = null;

    if (!SpeechRecognition) {
        startButton.disabled = true;
        setStatus("voiceStatus", "Speech recognition is not supported in this browser.", true);
    } else {
        recognition = new SpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true;

        recognition.onresult = (event) => {
            let transcript = "";
            for (let i = 0; i < event.results.length; i += 1) {
                transcript += event.results[i][0].transcript;
            }
            recognizedText.value = transcript.trim();
        };
        recognition.onerror = (event) => setStatus("voiceStatus", event.error, true);
        recognition.onend = () => {
            startButton.disabled = false;
            stopButton.disabled = true;
        };

        startButton.addEventListener("click", () => {
            recognition.lang = "en-US";
            recognition.start();
            startButton.disabled = true;
            stopButton.disabled = false;
            setStatus("voiceStatus", "Listening...");
        });

        stopButton.addEventListener("click", () => recognition.stop());
    }

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const spinner = document.getElementById("voiceSpinner");
        spinner.classList.remove("d-none");
        setStatus("voiceStatus", "Translating recognized speech...");
        try {
            const payload = await translateText({
                text: recognizedText.value,
                sourceLanguage: "auto",
                targetLanguage: document.getElementById("voiceTargetLanguage").value,
                inputType: "voice"
            });
            document.getElementById("voiceTranslatedText").value = payload.translated_text;
            setStatus("voiceStatus", payload.warning || "Voice translation saved to history.");
        } catch (error) {
            setStatus("voiceStatus", error.message, true);
        } finally {
            spinner.classList.add("d-none");
        }
    });
}

function wireCopyButtons() {
    document.querySelectorAll("[data-copy-target]").forEach((button) => {
        button.addEventListener("click", async () => {
            const target = document.getElementById(button.dataset.copyTarget);
            const text = target.value || target.textContent;
            await navigator.clipboard.writeText(text || "");
            button.innerHTML = '<i class="bi bi-check2"></i> Copied';
            setTimeout(() => {
                button.innerHTML = '<i class="bi bi-clipboard"></i> Copy';
            }, 1200);
        });
    });
}

async function speakWithServer(text, language) {
    const response = await fetch("/tts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, language })
    });
    const payload = await response.json();
    if (!response.ok || !payload.success) {
        throw new Error(payload.error || "Text-to-speech failed.");
    }
    new Audio(payload.audio_url).play();
}

function speakWithBrowser(text, language) {
    if (!("speechSynthesis" in window)) return;
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = languageSpeechMap[language] || "en-US";
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
}

function wireSpeakButtons() {
    document.querySelectorAll("[data-speak-target]").forEach((button) => {
        button.addEventListener("click", async () => {
            const target = document.getElementById(button.dataset.speakTarget);
            const languageNode = document.getElementById(button.dataset.languageTarget);
            const text = (target.value || target.textContent || "").trim();
            const language = languageNode ? languageNode.value : "en";
            if (!text) return;
            try {
                await speakWithServer(text, language);
            } catch (_error) {
                speakWithBrowser(text, language);
            }
        });
    });
}

function wireImageSpinner() {
    const form = document.getElementById("imageTranslateForm");
    if (!form) return;
    form.addEventListener("submit", () => {
        document.getElementById("imageSpinner").classList.remove("d-none");
    });
}

wireTextForm();
wireVoiceForm();
wireCopyButtons();
wireSpeakButtons();
wireImageSpinner();
