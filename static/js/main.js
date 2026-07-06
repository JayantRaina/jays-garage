document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".item-card").forEach(card => {
        card.addEventListener("click", (e) => {
            if (e.target.tagName === "BUTTON" || e.target.tagName === "A") return;
        });
    });
});