// ai-crm - core front-end behaviors (no framework, vanilla JS).

(function () {
  "use strict";

  /* ---------------------------------------------------------------- */
  /* Dark mode                                                         */
  /* ---------------------------------------------------------------- */

  const THEME_KEY = "ai-crm-theme";
  const root = document.documentElement;
  const themeIcon = document.getElementById("themeIcon");

  function currentTheme() {
    return root.getAttribute("data-theme") === "dark" ? "dark" : "light";
  }

  function applyThemeIcon() {
    if (themeIcon) themeIcon.textContent = currentTheme() === "dark" ? "☀" : "◐";
  }

  function toggleTheme() {
    const next = currentTheme() === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    localStorage.setItem(THEME_KEY, next);
    applyThemeIcon();
  }

  const themeToggle = document.getElementById("themeToggle");
  if (themeToggle) themeToggle.addEventListener("click", toggleTheme);
  applyThemeIcon();

  /* ---------------------------------------------------------------- */
  /* Mobile sidebar toggle                                             */
  /* ---------------------------------------------------------------- */

  const sidebar = document.getElementById("sidebar");
  const sidebarToggle = document.getElementById("sidebarToggle");
  if (sidebarToggle && sidebar) {
    sidebarToggle.addEventListener("click", () => sidebar.classList.toggle("open"));
    document.addEventListener("click", (event) => {
      if (
        sidebar.classList.contains("open") &&
        !sidebar.contains(event.target) &&
        event.target !== sidebarToggle
      ) {
        sidebar.classList.remove("open");
      }
    });
  }

  /* ---------------------------------------------------------------- */
  /* Confirm-before-delete for any form with [data-confirm]            */
  /* ---------------------------------------------------------------- */

  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      const message = form.getAttribute("data-confirm") || "Are you sure?";
      if (!window.confirm(message)) {
        event.preventDefault();
      }
    });
  });

  /* ---------------------------------------------------------------- */
  /* Kanban board drag-and-drop (Sales Pipeline)                       */
  /* ---------------------------------------------------------------- */

  const board = document.querySelector(".kanban-board");
  if (board) {
    let draggedCard = null;

    board.querySelectorAll(".kanban-card").forEach((card) => {
      card.addEventListener("dragstart", () => {
        draggedCard = card;
        card.classList.add("dragging");
      });
      card.addEventListener("dragend", () => {
        card.classList.remove("dragging");
        draggedCard = null;
      });
    });

    board.querySelectorAll(".kanban-column").forEach((column) => {
      column.addEventListener("dragover", (event) => {
        event.preventDefault();
        column.classList.add("drag-over");
      });
      column.addEventListener("dragleave", () => column.classList.remove("drag-over"));
      column.addEventListener("drop", async (event) => {
        event.preventDefault();
        column.classList.remove("drag-over");
        if (!draggedCard) return;

        const dealId = draggedCard.getAttribute("data-deal-id");
        const newStage = column.getAttribute("data-stage");
        const cardList = column.querySelector(".kanban-card-list");
        if (cardList) cardList.appendChild(draggedCard);

        try {
          const response = await fetch(`/pipeline/${dealId}/stage`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ stage: newStage }),
          });
          if (!response.ok) throw new Error("Failed to update stage");
        } catch (err) {
          console.error(err);
          window.location.reload();
        }
      });
    });
  }
})();
