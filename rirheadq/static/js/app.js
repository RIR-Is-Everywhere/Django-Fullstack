document.addEventListener("DOMContentLoaded", () => {
    const passwordToggles = document.querySelectorAll("[data-password-toggle]");
    passwordToggles.forEach((toggle) => {
        const wrapper = toggle.closest("[data-password-field]");
        const input = wrapper ? wrapper.querySelector("input") : null;
        if (!input) {
            return;
        }

        toggle.addEventListener("click", () => {
            const isPassword = input.type === "password";
            input.type = isPassword ? "text" : "password";
            toggle.setAttribute("aria-label", isPassword ? "Hide password" : "Show password");
        });
    });

    const composer = document.querySelector("[data-composer]");
    if (composer) {
        const textarea = composer.querySelector("textarea");
        const counter = composer.querySelector("[data-char-counter]");
        const maxLength = textarea ? Number(textarea.getAttribute("maxlength")) || 0 : 0;

        const updateCount = () => {
            if (!textarea || !counter || !maxLength) {
                return;
            }
            counter.textContent = `${maxLength - textarea.value.length} characters left`;
        };

        updateCount();
        textarea?.addEventListener("input", updateCount);
    }

    const chatStream = document.querySelector("[data-chat-stream]");
    if (chatStream) {
        const refreshMessages = async () => {
            const url = chatStream.getAttribute("data-url");
            if (!url) {
                return;
            }
            try {
                const response = await fetch(url, {
                    headers: { "X-Requested-With": "XMLHttpRequest" },
                    cache: "no-store",
                });
                if (!response.ok) {
                    return;
                }
                const html = await response.text();
                const nearBottom =
                    chatStream.scrollHeight - chatStream.scrollTop - chatStream.clientHeight < 80;
                chatStream.innerHTML = html;
                if (nearBottom) {
                    chatStream.scrollTop = chatStream.scrollHeight;
                }
            } catch (error) {
                console.debug("Chat refresh skipped.", error);
            }
        };

        chatStream.scrollTop = chatStream.scrollHeight;
        window.setInterval(refreshMessages, 5000);
    }

    const imageInput = document.getElementById("id_image");
    const videoInput = document.getElementById("id_video");
    const voiceInput = document.getElementById("id_voice");
    const chatForm = document.querySelector(".chat-form");
    const voiceButton = document.querySelector("[data-voice-record]");
    const imageButton = imageInput
        ? document.querySelector(`label[for="${imageInput.id}"]`)
        : null;
    const videoButton = videoInput
        ? document.querySelector(`label[for="${videoInput.id}"]`)
        : null;

    const syncSelectedState = (input, button) => {
        if (!input || !button) {
            return;
        }
        button.classList.toggle("is-selected", Boolean(input.files && input.files.length));
    };

    imageInput?.addEventListener("change", () => syncSelectedState(imageInput, imageButton));
    videoInput?.addEventListener("change", () => syncSelectedState(videoInput, videoButton));

    if (voiceButton && voiceInput && chatForm) {
        let mediaRecorder;
        let mediaStream;
        let recordedChunks = [];
        let isRecording = false;

        const stopTracks = () => {
            if (mediaStream) {
                mediaStream.getTracks().forEach((track) => track.stop());
                mediaStream = null;
            }
        };

        const assignVoiceFile = (blob) => {
            const extension = blob.type.includes("ogg") ? "ogg" : "webm";
            const file = new File([blob], `voice-message.${extension}`, {
                type: blob.type || "audio/webm",
            });
            const dataTransfer = new DataTransfer();
            dataTransfer.items.add(file);
            voiceInput.files = dataTransfer.files;
            voiceButton.classList.add("is-selected");
        };

        const startRecording = async () => {
            if (
                !navigator.mediaDevices ||
                !navigator.mediaDevices.getUserMedia ||
                typeof MediaRecorder === "undefined"
            ) {
                voiceInput.click();
                return;
            }

            mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
            recordedChunks = [];
            mediaRecorder = new MediaRecorder(mediaStream);

            mediaRecorder.addEventListener("dataavailable", (event) => {
                if (event.data && event.data.size > 0) {
                    recordedChunks.push(event.data);
                }
            });

            mediaRecorder.addEventListener("stop", () => {
                const mimeType = mediaRecorder.mimeType || "audio/webm";
                const audioBlob = new Blob(recordedChunks, { type: mimeType });
                if (audioBlob.size > 0) {
                    assignVoiceFile(audioBlob);
                    if (!imageInput?.files?.length && !videoInput?.files?.length) {
                        chatForm.requestSubmit();
                    }
                }
                voiceButton.classList.remove("is-recording");
                isRecording = false;
                stopTracks();
            });

            mediaRecorder.start();
            isRecording = true;
            voiceButton.classList.remove("is-selected");
            voiceButton.classList.add("is-recording");
        };

        voiceButton.addEventListener("click", async () => {
            try {
                if (isRecording && mediaRecorder) {
                    mediaRecorder.stop();
                    return;
                }
                await startRecording();
            } catch (error) {
                console.debug("Voice recording unavailable.", error);
                voiceButton.classList.remove("is-recording");
                isRecording = false;
                stopTracks();
                voiceInput.click();
            }
        });

        voiceInput.addEventListener("change", () => {
            voiceButton.classList.toggle("is-selected", Boolean(voiceInput.files && voiceInput.files.length));
        });
    }
});
