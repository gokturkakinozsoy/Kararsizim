document.addEventListener("DOMContentLoaded", () => {
    const container = document.getElementById("choices-container");
    const addBtn = document.getElementById("add-choice-btn");
    const counter = document.getElementById("choice-counter");

    if (!container || !addBtn) {
        return;
    }

    const minChoices = Number(container.dataset.min || 2);
    const maxChoices = Number(container.dataset.max || 5);

    function syncRows() {
        const rows = container.querySelectorAll(".choice-input-row");
        rows.forEach((row, index) => {
            const input = row.querySelector('input[name="choices"]');
            const removeBtn = row.querySelector(".btn-remove-choice");
            if (input) {
                input.placeholder = `${index + 1}. seçenek`;
            }
            if (removeBtn) {
                removeBtn.disabled = rows.length <= minChoices;
            }
        });

        if (counter) {
            counter.textContent = `${rows.length} / ${maxChoices}`;
        }
        addBtn.disabled = rows.length >= maxChoices;
        addBtn.hidden = rows.length >= maxChoices;
    }

    function createChoiceRow() {
        const row = document.createElement("div");
        row.className = "choice-input-row";

        const input = document.createElement("input");
        input.type = "text";
        input.name = "choices";
        input.maxLength = 100;
        input.required = true;

        const removeBtn = document.createElement("button");
        removeBtn.type = "button";
        removeBtn.className = "btn-remove-choice";
        removeBtn.setAttribute("aria-label", "Seçeneği kaldır");
        removeBtn.title = "Seçeneği kaldır";
        removeBtn.innerHTML = "&times;";

        row.appendChild(input);
        row.appendChild(removeBtn);
        return { row, input };
    }

    addBtn.addEventListener("click", () => {
        const currentCount = container.querySelectorAll(".choice-input-row").length;
        if (currentCount >= maxChoices) {
            return;
        }
        const { row, input } = createChoiceRow();
        container.appendChild(row);
        syncRows();
        input.focus();
    });

    container.addEventListener("click", (event) => {
        const removeBtn = event.target.closest(".btn-remove-choice");
        if (!removeBtn || removeBtn.disabled) {
            return;
        }
        const rows = container.querySelectorAll(".choice-input-row");
        if (rows.length <= minChoices) {
            return;
        }
        removeBtn.closest(".choice-input-row").remove();
        syncRows();
    });

    syncRows();
});
