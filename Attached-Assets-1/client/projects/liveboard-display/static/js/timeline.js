function updateProgress() {
    const now = new Date();

    document.querySelectorAll(".faculty-cell").forEach(cell => {
        const start = cell.dataset.start;
        const end = cell.dataset.end;

        const [sh, sm, ss] = start.split(":").map(Number);
        const [eh, em, es] = end.split(":").map(Number);

        const startTime = new Date();
        startTime.setHours(sh, sm, ss || 0);

        const endTime = new Date();
        endTime.setHours(eh, em, es || 0);

        const fill = cell.querySelector(".progress-fill");
        const text = cell.querySelector(".progress-text");

        let progress = 0;

        if (now < startTime) {
            progress = 0;
            text.innerText = "Yet to start";
        }
        else if (now >= endTime) {
            progress = 100;
            text.innerText = "Completed";
        }
        else {
            progress = ((now - startTime) / (endTime - startTime)) * 100;
            text.innerText = "In progress";
        }

        fill.style.width = progress + "%";
    });
}

setInterval(updateProgress, 1000);
updateProgress();
