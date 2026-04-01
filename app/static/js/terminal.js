(function () {
    "use strict";

    const outputEl = document.getElementById("output");
    const progressLineEl = document.getElementById("progress-line");
    const inputLineEl = document.getElementById("input-line");
    const promptEl = document.getElementById("prompt");
    const inputDisplayEl = document.getElementById("input-display");
    const cursorEl = document.getElementById("cursor");
    const screenEl = document.getElementById("screen");
    const crtEl = document.getElementById("crt");
    const hiddenInput = document.getElementById("hidden-input");

    let socket;
    let inputBuffer = "";
    let isPassword = false;
    let inputEnabled = false;
    let history = [];
    let historyIdx = -1;
    let tempBuffer = "";

    const queue = [];
    let processing = false;

    function scrollToBottom() {
        screenEl.scrollTop = screenEl.scrollHeight;
    }

    function appendOutput(text) {
        outputEl.textContent += text;
        scrollToBottom();
    }

    function clearScreen() {
        outputEl.textContent = "";
    }

    function showInputLine(promptText, password) {
        promptEl.textContent = promptText;
        inputBuffer = "";
        isPassword = password;
        inputDisplayEl.textContent = "";
        inputLineEl.style.display = "flex";
        inputEnabled = true;
        historyIdx = -1;
        tempBuffer = "";
        hiddenInput.value = "";
        hiddenInput.focus();
        scrollToBottom();
    }

    function hideInputLine() {
        inputLineEl.style.display = "none";
        inputEnabled = false;
        hiddenInput.blur();
        hiddenInput.value = "";
    }

    /* ── Queue system for sequential rendering ── */

    function enqueue(item) {
        queue.push(item);
        processQueue();
    }

    async function processQueue() {
        if (processing) return;
        processing = true;

        while (queue.length > 0) {
            const item = queue.shift();
            switch (item.type) {
                case "output":
                    if (item.effect === "typewriter") {
                        await typewriter(item.text);
                    } else {
                        appendOutput(item.text);
                    }
                    break;
                case "clear":
                    clearScreen();
                    break;
                case "prompt":
                    showInputLine(item.text, item.password);
                    break;
                case "alert":
                    showAlert(item.text);
                    break;
                case "splash":
                    clearScreen();
                    outputEl.classList.add("splash-text");
                    appendOutput(item.text);
                    await new Promise(r => setTimeout(r, 3000));
                    outputEl.classList.remove("splash-text");
                    break;
                case "system_status":
                    await typewriter(item.text);
                    await new Promise(r => setTimeout(r, 3000));
                    break;
            }
        }
        processing = false;
    }

    function typewriter(text) {
        return new Promise((resolve) => {
            let i = 0;
            const speed = 18;
            function tick() {
                if (i < text.length) {
                    const chunk = text.substring(i, Math.min(i + 3, text.length));
                    outputEl.textContent += chunk;
                    i += chunk.length;
                    scrollToBottom();
                    setTimeout(tick, speed);
                } else {
                    resolve();
                }
            }
            tick();
        });
    }

    function buildProgressBar(description, percent) {
        const barWidth = 30;
        const filled = Math.round((percent / 100) * barWidth);
        const empty = barWidth - filled;
        const bar = "\u2588".repeat(filled) + "\u2591".repeat(empty);
        const pct = String(percent).padStart(3, " ");
        return "EXECUTING: " + description + "\n[" + bar + "] " + pct + "%\n";
    }

    function showProgress(description, percent) {
        progressLineEl.textContent = buildProgressBar(description, percent);
        progressLineEl.style.display = "block";
        hideInputLine();
        scrollToBottom();
    }

    function hideProgress() {
        progressLineEl.textContent = "";
        progressLineEl.style.display = "none";
    }

    function showAlert(text) {
        crtEl.classList.remove("alert-flash");
        void crtEl.offsetWidth;
        crtEl.classList.add("alert-flash");

        const alertLine = "\n" + text + "\n";
        const span = document.createElement("span");
        span.className = "alert-text";
        span.textContent = alertLine;
        outputEl.appendChild(span);
        scrollToBottom();

        setTimeout(() => crtEl.classList.remove("alert-flash"), 600);
    }

    /* ── Keyboard input ── */

    function updateInputDisplay() {
        if (isPassword) {
            inputDisplayEl.textContent = "•".repeat(inputBuffer.length);
        } else {
            inputDisplayEl.textContent = inputBuffer;
        }
        scrollToBottom();
    }

    function submitInput() {
        const text = inputBuffer;
        const displayText = isPassword
            ? "•".repeat(text.length)
            : text;

        appendOutput(promptEl.textContent + displayText + "\n");
        hiddenInput.value = "";
        hideInputLine();

        if (text && !isPassword) {
            history.push(text);
            if (history.length > 50) history.shift();
        }

        socket.emit("input", { text: text });
    }

    hiddenInput.addEventListener("keydown", function (e) {
        if (!inputEnabled) return;

        if (e.key === "Enter") {
            e.preventDefault();
            submitInput();
        } else if (e.key === "Backspace") {
            e.preventDefault();
            if (inputBuffer.length > 0) {
                inputBuffer = inputBuffer.slice(0, -1);
                syncHiddenInput();
                updateInputDisplay();
            }
        } else if (e.key === "ArrowUp") {
            e.preventDefault();
            if (!isPassword && history.length > 0) {
                if (historyIdx === -1) {
                    tempBuffer = inputBuffer;
                    historyIdx = history.length - 1;
                } else if (historyIdx > 0) {
                    historyIdx--;
                }
                inputBuffer = history[historyIdx];
                syncHiddenInput();
                updateInputDisplay();
            }
        } else if (e.key === "ArrowDown") {
            e.preventDefault();
            if (!isPassword && historyIdx !== -1) {
                if (historyIdx < history.length - 1) {
                    historyIdx++;
                    inputBuffer = history[historyIdx];
                } else {
                    historyIdx = -1;
                    inputBuffer = tempBuffer;
                }
                syncHiddenInput();
                updateInputDisplay();
            }
        }
    });

    hiddenInput.addEventListener("input", function () {
        if (!inputEnabled) return;
        inputBuffer = hiddenInput.value;
        updateInputDisplay();
    });

    function syncHiddenInput() {
        hiddenInput.value = inputBuffer;
    }

    document.addEventListener("keydown", function () {
        if (inputEnabled && document.activeElement !== hiddenInput) {
            hiddenInput.focus();
        }
    });

    screenEl.addEventListener("click", function () {
        if (inputEnabled) {
            hiddenInput.focus();
        }
    });

    /* ── Socket.IO connection ── */

    socket = io();

    socket.on("output", function (data) {
        hideInputLine();
        enqueue({
            type: "output",
            text: data.text,
            effect: data.effect || "instant",
        });
    });

    socket.on("clear", function () {
        enqueue({ type: "clear" });
    });

    socket.on("prompt", function (data) {
        enqueue({
            type: "prompt",
            text: data.text,
            password: data.password || false,
        });
    });

    socket.on("alert", function (data) {
        enqueue({ type: "alert", text: data.text });
    });

    socket.on("splash", function (data) {
        enqueue({ type: "splash", text: data.text });
    });

    socket.on("system_status", function (data) {
        enqueue({ type: "system_status", text: data.text });
    });

    socket.on("progress", function (data) {
        showProgress(data.description, data.percent);
    });

    socket.on("progress_complete", function () {
        hideProgress();
    });

    socket.on("disconnect", function () {
        appendOutput("\n*** CONNECTION LOST ***\n");
        hideInputLine();
    });

    socket.on("connect", function () {
        /* Server sends boot sequence on connect */
    });
})();
