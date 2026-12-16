document.addEventListener("DOMContentLoaded", () => {
    const toastContainer = document.getElementById("toast-container");

    function showToast(message, type = "success") {
        if (!toastContainer) return;
        const toast = document.createElement("div");
        toast.className = `toast toast-${type}`;
        toast.setAttribute("role", "status");
        toast.textContent = message;
        toastContainer.appendChild(toast);

        requestAnimationFrame(() => {
            toast.classList.add("is-visible");
        });

        setTimeout(() => {
            toast.classList.remove("is-visible");
            toast.addEventListener("transitionend", () => toast.remove(), { once: true });
        }, 3000);
    }

    function escapeHtml(text) {
        const div = document.createElement("div");
        div.textContent = text;
        return div.innerHTML;
    }

    function renderPollResults(pollCard, data) {
        const body = pollCard.querySelector(".poll-body");
        if (!body) return;

        const maxVotes = Math.max(...data.choices.map((c) => c.votes), 0);

        const resultsEl = document.createElement("div");
        resultsEl.className = "poll-results is-entering";

        data.choices.forEach((choice) => {
            const isLeader = maxVotes > 0 && choice.votes === maxVotes;
            const row = document.createElement("div");
            row.className = "result-row";
            if (choice.is_selected) row.classList.add("is-selected");
            if (isLeader) row.classList.add("is-leader");

            const tagHtml = choice.is_selected
                ? '<span class="voted-tag">Senin oyun</span>'
                : "";

            row.innerHTML = `
                <div class="result-bar-track">
                    <div class="result-bar-fill" style="width: 0%;" data-target-width="${choice.percentage}%"></div>
                    <div class="result-bar-content">
                        <span class="result-text">
                            <span class="result-label">${escapeHtml(choice.text)}</span>
                            ${tagHtml}
                        </span>
                        <span class="result-stats">
                            <span class="result-count">${choice.votes} oy</span>
                            <span class="result-percent">%${choice.percentage}</span>
                        </span>
                    </div>
                </div>
            `;
            resultsEl.appendChild(row);
        });

        body.innerHTML = "";
        body.appendChild(resultsEl);

        // Trigger smooth bar fill animation on next frame
        requestAnimationFrame(() => {
            requestAnimationFrame(() => {
                resultsEl.classList.remove("is-entering");
                resultsEl.querySelectorAll(".result-bar-fill").forEach((bar) => {
                    bar.style.width = bar.dataset.targetWidth || "0%";
                });
            });
        });

        // Update footer metadata
        const totalEl = pollCard.querySelector(".total-votes");
        if (totalEl) {
            totalEl.textContent = `${data.total_votes} oy`;
        }
        const statusEl = pollCard.querySelector(".poll-status");
        if (statusEl) {
            statusEl.textContent = "Oy kullandın";
            statusEl.className = "poll-status voted-status";
        }
    }

    // Async voting via Fetch API
    document.addEventListener("submit", async (event) => {
        const form = event.target.closest(".choice-form");
        if (!form) return;

        event.preventDefault();

        const pollCard = form.closest(".poll-card");
        if (!pollCard || pollCard.dataset.voting === "true") return;

        const buttons = pollCard.querySelectorAll(".choice-btn");
        const clickedBtn = form.querySelector(".choice-btn");
        const csrfInput = form.querySelector('input[name="csrfmiddlewaretoken"]');
        const csrfToken = csrfInput ? csrfInput.value : "";

        pollCard.dataset.voting = "true";
        buttons.forEach((btn) => {
            btn.disabled = true;
        });
        if (clickedBtn) {
            clickedBtn.classList.add("is-loading");
        }

        try {
            const response = await fetch(form.action, {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrfToken,
                    "X-Requested-With": "XMLHttpRequest",
                    Accept: "application/json",
                },
                credentials: "same-origin",
            });

            const contentType = response.headers.get("content-type") || "";
            const isJson = contentType.includes("application/json");
            const data = isJson ? await response.json() : null;

            if (response.ok && data) {
                renderPollResults(pollCard, data);
                showToast("Oyun kaydedildi!", "success");
            } else if (response.status === 409 && data && data.already_voted) {
                renderPollResults(pollCard, data);
                showToast("Bu ankete daha önce oy verdin.", "info");
            } else {
                let errorMessage = "Bir hata oluştu, lütfen tekrar dene.";
                if (response.status === 429) {
                    errorMessage =
                        (data && data.error) ||
                        "Çok fazla istek gönderdiniz. Lütfen biraz bekleyip tekrar dene.";
                } else if (response.status === 404) {
                    errorMessage = "Bu anket artık mevcut değil. Sayfayı yenileyebilirsin.";
                } else if (response.status === 403) {
                    errorMessage =
                        "Oturum doğrulaması yenilenmeli. Lütfen sayfayı yenileyip tekrar dene.";
                }
                throw new Error(errorMessage);
            }
        } catch (err) {
            buttons.forEach((btn) => {
                btn.disabled = false;
                btn.classList.remove("is-loading");
            });
            const message =
                err instanceof Error && err.message && !(err instanceof TypeError)
                    ? err.message
                    : "Bir hata oluştu, lütfen tekrar dene.";
            showToast(message, "error");
        } finally {
            delete pollCard.dataset.voting;
        }
    });

    // Animate existing server-rendered result bars gently on page load
    document.querySelectorAll(".result-bar-fill[data-target-width]").forEach((bar) => {
        const target = bar.dataset.targetWidth;
        bar.style.width = "0%";
        requestAnimationFrame(() => {
            requestAnimationFrame(() => {
                bar.style.width = target;
            });
        });
    });

    // Custom delete confirmation modal
    const deleteModal = document.getElementById("delete-modal");
    const confirmDeleteBtn = document.getElementById("confirm-delete-btn");
    const cancelDeleteBtn = document.getElementById("cancel-delete-btn");
    const deleteModalQuestion = document.getElementById("delete-modal-question");
    let pendingDeleteForm = null;

    function openDeleteModal(form) {
        if (!deleteModal) return;
        pendingDeleteForm = form;
        const pollCard = form.closest(".poll-card");
        const questionEl = pollCard ? pollCard.querySelector(".poll-question") : null;
        if (deleteModalQuestion) {
            deleteModalQuestion.textContent = questionEl ? `"${questionEl.textContent.trim()}"` : "";
        }
        deleteModal.hidden = false;
        requestAnimationFrame(() => deleteModal.classList.add("is-open"));
        if (confirmDeleteBtn) confirmDeleteBtn.focus();
    }

    function closeDeleteModal() {
        if (!deleteModal) return;
        deleteModal.classList.remove("is-open");
        deleteModal.hidden = true;
        pendingDeleteForm = null;
    }

    document.addEventListener("submit", (event) => {
        const deleteForm = event.target.closest(".delete-poll-form");
        if (!deleteForm || !deleteModal) return;
        if (deleteForm.dataset.confirmed === "true") return;

        event.preventDefault();
        openDeleteModal(deleteForm);
    });

    if (confirmDeleteBtn) {
        confirmDeleteBtn.addEventListener("click", () => {
            if (!pendingDeleteForm || confirmDeleteBtn.disabled) return;
            confirmDeleteBtn.disabled = true;
            pendingDeleteForm.dataset.confirmed = "true";
            pendingDeleteForm.submit();
            closeDeleteModal();
        });
    }

    // Prevent accidental double-submits on auth & poll creation forms
    document.querySelectorAll("form.auth-form").forEach((form) => {
        form.addEventListener("submit", (event) => {
            if (form.dataset.submitting === "true") {
                event.preventDefault();
                return;
            }
            form.dataset.submitting = "true";
            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) {
                submitBtn.dataset.originalText = submitBtn.textContent;
                submitBtn.disabled = true;
                submitBtn.textContent = "Gönderiliyor...";
            }
        });
    });

    // Re-enable forms if user navigates back via browser bfcache
    window.addEventListener("pageshow", () => {
        document.querySelectorAll("form.auth-form").forEach((form) => {
            delete form.dataset.submitting;
            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) {
                submitBtn.disabled = false;
                if (submitBtn.dataset.originalText) {
                    submitBtn.textContent = submitBtn.dataset.originalText;
                }
            }
        });
        if (confirmDeleteBtn) {
            confirmDeleteBtn.disabled = false;
        }
    });

    if (cancelDeleteBtn) {
        cancelDeleteBtn.addEventListener("click", closeDeleteModal);
    }

    if (deleteModal) {
        deleteModal.addEventListener("click", (event) => {
            if (event.target === deleteModal) {
                closeDeleteModal();
            }
        });
    }

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && deleteModal && !deleteModal.hidden) {
            closeDeleteModal();
        }
    });

    // Auto-dismiss flash alerts gently after 5s
    document.querySelectorAll(".messages .alert").forEach((alert) => {
        setTimeout(() => {
            alert.classList.add("is-fading");
            alert.addEventListener("transitionend", () => alert.remove(), { once: true });
        }, 5000);
    });
});
