function updateClock() {
    const now = new Date();
    document.getElementById("clock").innerText =
        now.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});
    document.getElementById("date").innerText =
        now.toDateString();
}

setInterval(updateClock, 1000);
updateClock();
