document.addEventListener("DOMContentLoaded", () => {
    const container = document.getElementById("choices-container");
    const addBtn = document.getElementById("add-choice-btn");
    const counter = document.getElementById("choice-counter");
    const questionInput = document.getElementById("id_question");
    const questionCounter = document.getElementById("question-counter");

    if (questionInput && questionCounter) {
        const maxLen = Number(questionInput.getAttribute("maxlength") || 255);
        const updateQuestionCount = () => {
            questionCounter.textContent = `${questionInput.value.length} / ${maxLen}`;
        };
        questionInput.addEventListener("input", updateQuestionCount);
        updateQuestionCount();
    }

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
            const badge = row.querySelector(".choice-index");
            if (badge) {
                badge.textContent = `${index + 1}`;
            }
            if (input) {
                input.placeholder = `${index + 1}. seçenek`;
            }
            if (removeBtn) {
                removeBtn.disabled = rows.length <= minChoices;
            }
        });

        if (counter) {
            counter.textContent = `${rows.length} / ${maxChoices} seçenek`;
        }
        addBtn.disabled = rows.length >= maxChoices;
        addBtn.hidden = rows.length >= maxChoices;
    }

    function createChoiceRow() {
        const row = document.createElement("div");
        row.className = "choice-input-row";

        const badge = document.createElement("span");
        badge.className = "choice-index";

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

        row.appendChild(badge);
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
