// ai-crm - AI feature panels (follow-up suggestions, email drafting, customer insights).
// These call the JSON endpoints in app/routers/ai.py and render results inline,
// without a full page reload.

(function () {
  "use strict";

  function setLoading(panel, isLoading) {
    const loading = panel.querySelector(".ai-loading");
    const output = panel.querySelector(".ai-output, .ai-empty");
    if (loading) loading.classList.toggle("active", isLoading);
    if (output) output.style.opacity = isLoading ? "0.5" : "1";
  }

  function renderOutput(panel, text) {
    let output = panel.querySelector(".ai-output");
    const empty = panel.querySelector(".ai-empty");
    if (empty) empty.remove();
    if (!output) {
      output = document.createElement("div");
      output.className = "ai-output";
      panel.appendChild(output);
    }
    output.textContent = text;
  }

  async function postJSON(url, body) {
    const response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body || {}),
    });
    if (!response.ok) {
      throw new Error(`Request failed (${response.status})`);
    }
    return response.json();
  }

  /* ---------------------------------------------------------------- */
  /* Follow-up suggestions                                             */
  /* ---------------------------------------------------------------- */

  document.querySelectorAll("[data-ai-followups]").forEach((button) => {
    button.addEventListener("click", async () => {
      const panel = document.getElementById(button.getAttribute("data-panel"));
      if (!panel) return;
      setLoading(panel, true);
      try {
        const data = await postJSON("/api/ai/followups", {
          related_type: button.getAttribute("data-related-type"),
          related_id: Number(button.getAttribute("data-related-id")),
        });
        const text = data.suggestions.map((s, i) => `${i + 1}. ${s}`).join("\n");
        renderOutput(panel, text);
      } catch (err) {
        renderOutput(panel, "Something went wrong generating suggestions. Please try again.");
        console.error(err);
      } finally {
        setLoading(panel, false);
      }
    });
  });

  /* ---------------------------------------------------------------- */
  /* Email drafting                                                    */
  /* ---------------------------------------------------------------- */

  document.querySelectorAll("[data-ai-email-form]").forEach((form) => {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const panel = document.getElementById(form.getAttribute("data-panel"));
      if (!panel) return;
      setLoading(panel, true);
      const formData = new FormData(form);
      try {
        const data = await postJSON("/api/ai/draft-email", {
          purpose: formData.get("purpose") || "",
          recipient_name: formData.get("recipient_name") || null,
          context: formData.get("context") || null,
          tone: formData.get("tone") || "professional",
          related_type: form.getAttribute("data-related-type") || null,
          related_id: form.getAttribute("data-related-id")
            ? Number(form.getAttribute("data-related-id"))
            : null,
        });
        renderOutput(panel, data.result);
      } catch (err) {
        renderOutput(panel, "Something went wrong drafting the email. Please try again.");
        console.error(err);
      } finally {
        setLoading(panel, false);
      }
    });
  });

  /* ---------------------------------------------------------------- */
  /* Customer insights                                                 */
  /* ---------------------------------------------------------------- */

  document.querySelectorAll("[data-ai-insights]").forEach((button) => {
    button.addEventListener("click", async () => {
      const panel = document.getElementById(button.getAttribute("data-panel"));
      if (!panel) return;
      setLoading(panel, true);
      try {
        const customerId = button.getAttribute("data-customer-id");
        const data = await postJSON(`/api/ai/customer-insights/${customerId}`, {});
        renderOutput(panel, data.result);
      } catch (err) {
        renderOutput(panel, "Something went wrong generating insights. Please try again.");
        console.error(err);
      } finally {
        setLoading(panel, false);
      }
    });
  });
})();
