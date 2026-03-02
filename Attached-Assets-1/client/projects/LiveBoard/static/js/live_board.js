function updateClock() {
    const now = new Date();

    document.getElementById("clock").innerText =
        now.toLocaleTimeString("en-IN", {
            hour: "2-digit",
            minute: "2-digit"
        });

    document.getElementById("date").innerText =
        now.toLocaleDateString("en-IN", {
            weekday: "long",
            year: "numeric",
            month: "long",
            day: "numeric"
        });
}

function toggleFullscreen() {
    if (!document.fullscreenElement) {
        document.documentElement.requestFullscreen();
    } else {
        document.exitFullscreen();
    }
}

setInterval(updateClock, 1000);
updateClock();
function updateProgressBars() {
    const rows = document.querySelectorAll(".faculty-cell");
    const now = new Date();

    rows.forEach(cell => {
        const startStr = cell.dataset.start;
        const endStr = cell.dataset.end;

        if (!startStr || !endStr) return;

        const today = now.toISOString().split("T")[0];

        const start = new Date(`${today} ${startStr}`);
        const end = new Date(`${today} ${endStr}`);

        const fill = cell.querySelector(".progress-fill");
        const text = cell.querySelector(".progress-text");

        if (now < start) {
            fill.style.width = "0%";
            fill.style.background = "#9ca3af";
            text.innerText = "Yet to start";
            text.className = "progress-text progress-yet";
        }
        else if (now >= start && now <= end) {
            const total = end - start;
            const elapsed = now - start;
            const percent = Math.min((elapsed / total) * 100, 100);

            fill.style.width = percent.toFixed(1) + "%";
            fill.style.background = "linear-gradient(90deg,#2563eb,#1d4ed8)";
            text.innerText = "In progress";
            text.className = "progress-text progress-running";
        }
        else {
            fill.style.width = "100%";
            fill.style.background = "#16a34a";
            text.innerText = "Completed";
            text.className = "progress-text progress-done";
        }
    });
}

setInterval(updateProgressBars, 30000);
updateProgressBars();

