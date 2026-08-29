const API_BASE = "http://localhost:8000";

/** Currently displayed account (for details/edit/delete-confirm views). */
let currentAccount = null;

// ---------------------------------------------------------------------------
// View switching -- plain show/hide, no full page reload.
// ---------------------------------------------------------------------------

function showView(name) {
  document.querySelectorAll(".view").forEach((el) => el.classList.add("hidden"));
  document.getElementById(`view-${name}`).classList.remove("hidden");
}

document.querySelectorAll("[data-nav]").forEach((el) => {
  el.addEventListener("click", () => showView(el.dataset.nav));
});

// ---------------------------------------------------------------------------
// Error handling helpers
// ---------------------------------------------------------------------------

function clearFieldErrors(form) {
  form.querySelectorAll(".field-error").forEach((el) => (el.textContent = ""));
}

const FIELD_LABELS = { name: "Name", dob: "Date of birth", city: "City" };

/**
 * Translates a raw Pydantic/FastAPI error object into plain user-facing
 * copy. Falls back to the raw message for anything unmapped, so a genuinely
 * new error is still visible rather than silently swallowed (found during
 * /qa: users were seeing "Value error, name must not be empty" and "Input
 * should be a valid date or datetime, input is too short" verbatim).
 */
function humanizeFieldError(field, err) {
  const label = FIELD_LABELS[field] || field;

  if (err.type === "missing") return `${label} is required.`;
  if (err.type === "extra_forbidden") return `${label} cannot be set here.`;

  if (err.msg.startsWith("Value error, ")) {
    // Pydantic v2 prefixes custom ValueError messages this way. Our own
    // validators always start their message with the raw field name
    // (e.g. "name must not be empty") -- swap that prefix for the
    // human-readable label instead of showing the raw field name.
    let stripped = err.msg.slice("Value error, ".length);
    if (stripped.startsWith(`${field} `)) {
      stripped = label + stripped.slice(field.length);
    }
    return stripped.charAt(0).toUpperCase() + stripped.slice(1) + ".";
  }

  if (field === "dob") {
    // Pydantic's built-in date-parsing error ("Input should be a valid
    // date or datetime, input is too short") for an empty/malformed date
    // -- happens before our custom validator ever runs.
    return "Date of birth must be a valid date in the past.";
  }

  return err.msg;
}

function showFieldErrors(form, detail) {
  // FastAPI's default 422 shape: {"detail": [{"loc": ["body","dob"], "msg": "...", ...}]}
  detail.forEach((err) => {
    const field = err.loc[err.loc.length - 1];
    const target = form.querySelector(`[data-error-for="${field}"]`);
    if (target) {
      target.textContent = humanizeFieldError(field, err);
    }
  });
}

function showErrorBanner(message) {
  const banner = document.getElementById("error-banner");
  banner.textContent = message;
  banner.classList.remove("hidden");
}

function clearErrorBanner() {
  const banner = document.getElementById("error-banner");
  banner.classList.add("hidden");
  banner.textContent = "";
}

/**
 * Wraps fetch() with the network-vs-HTTP-error distinction the design's
 * failure-mode review flagged as a critical gap: an uncaught fetch()
 * rejection (backend unreachable) must show a clear message, not fail
 * silently or throw an unhandled promise rejection.
 */
async function apiFetch(path, options) {
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, options);
  } catch (networkError) {
    showErrorBanner("Can't reach the server. Is the API running?");
    throw networkError;
  }
  return response;
}

/**
 * Parses a response body as JSON, converting a parse failure into the same
 * visible error banner as a network failure -- instead of an uncaught
 * exception. Caught by /review's adversarial pass: `response.json()` calls
 * used to sit outside any try/catch, so a malformed body (server crash
 * mid-response, proxy interference) would throw with no visible feedback,
 * exactly the failure class this app otherwise takes care to avoid.
 */
async function safeJson(response) {
  try {
    return await response.json();
  } catch (parseError) {
    showErrorBanner("Server returned an unreadable response.");
    throw parseError;
  }
}

/**
 * Disables a submit button for the duration of an async action, so a
 * double-click or repeated Enter can't fire two overlapping requests (a
 * double-submit could otherwise create two accounts, since duplicate
 * customers are intentionally allowed and nothing else would catch it).
 * Always re-enables the button afterward, success or failure.
 */
async function withButtonGuard(button, fn) {
  button.disabled = true;
  try {
    await fn();
  } finally {
    button.disabled = false;
  }
}

// ---------------------------------------------------------------------------
// Create
// ---------------------------------------------------------------------------

const createForm = document.getElementById("create-form");
createForm.addEventListener("submit", (event) => {
  event.preventDefault();
  withButtonGuard(createForm.querySelector('button[type="submit"]'), async () => {
    clearErrorBanner();
    clearFieldErrors(createForm);

    const payload = Object.fromEntries(new FormData(createForm).entries());

    let response;
    try {
      response = await apiFetch("/accounts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
    } catch {
      return; // network error already shown by apiFetch
    }

    if (response.status === 201) {
      let account;
      try {
        account = await safeJson(response);
      } catch {
        return;
      }
      createForm.reset();
      currentAccount = account;
      renderDetails(account);
      showView("details");
      return;
    }

    if (response.status === 422) {
      const body = await safeJson(response).catch(() => null);
      if (body) showFieldErrors(createForm, body.detail);
      return;
    }

    showErrorBanner(`Unexpected error (${response.status}).`);
  });
});

// ---------------------------------------------------------------------------
// Lookup
// ---------------------------------------------------------------------------

// Guards against overlapping lookups: if a slow first search resolves after
// a second, later search, its stale response must not clobber currentAccount
// (caught by /review's adversarial pass -- a race requiring two rapid,
// out-of-order-completing searches by the same user).
let lookupRequestSeq = 0;

const lookupForm = document.getElementById("lookup-form");
lookupForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearErrorBanner();
  document.getElementById("lookup-not-found").classList.add("hidden");

  const thisRequest = ++lookupRequestSeq;
  const accountNumber = new FormData(lookupForm).get("account_number").trim();

  let response;
  try {
    response = await apiFetch(`/accounts/${encodeURIComponent(accountNumber)}`);
  } catch {
    return;
  }

  if (thisRequest !== lookupRequestSeq) return; // a newer search has since started

  if (response.status === 200) {
    let account;
    try {
      account = await safeJson(response);
    } catch {
      return;
    }
    currentAccount = account;
    renderDetails(account);
    showView("details");
    return;
  }

  if (response.status === 404) {
    document.getElementById("lookup-not-found").classList.remove("hidden");
    return;
  }

  showErrorBanner(`Unexpected error (${response.status}).`);
});

// ---------------------------------------------------------------------------
// Details
// ---------------------------------------------------------------------------

function renderDetails(account) {
  document
    .querySelectorAll("#view-details [data-field]")
    .forEach((el) => (el.textContent = account[el.dataset.field]));
}

// ---------------------------------------------------------------------------
// Edit
// ---------------------------------------------------------------------------

const editForm = document.getElementById("edit-form");

document.querySelector('[data-nav="edit"]').addEventListener("click", () => {
  if (!currentAccount) return;
  document
    .querySelectorAll("#view-edit [data-field]")
    .forEach((el) => (el.textContent = currentAccount[el.dataset.field]));
  editForm.elements["name"].value = currentAccount.name;
  editForm.elements["dob"].value = currentAccount.dob;
  editForm.elements["city"].value = currentAccount.city;
  clearFieldErrors(editForm);
});

editForm.addEventListener("submit", (event) => {
  event.preventDefault();
  withButtonGuard(editForm.querySelector('button[type="submit"]'), async () => {
    clearErrorBanner();
    clearFieldErrors(editForm);

    const payload = Object.fromEntries(new FormData(editForm).entries());

    let response;
    try {
      response = await apiFetch(`/accounts/${currentAccount.account_number}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
    } catch {
      return;
    }

    if (response.status === 200) {
      let updated;
      try {
        updated = await safeJson(response);
      } catch {
        return;
      }
      currentAccount = updated;
      renderDetails(currentAccount);
      showView("details");
      return;
    }

    if (response.status === 422) {
      const body = await safeJson(response).catch(() => null);
      if (body) showFieldErrors(editForm, body.detail);
      return;
    }

    if (response.status === 404) {
      showErrorBanner("This account no longer exists.");
      return;
    }

    showErrorBanner(`Unexpected error (${response.status}).`);
  });
});

// ---------------------------------------------------------------------------
// Delete
// ---------------------------------------------------------------------------

document.querySelector('[data-nav="delete-confirm"]').addEventListener("click", () => {
  if (!currentAccount) return;
  document
    .querySelectorAll("#view-delete-confirm [data-field]")
    .forEach((el) => (el.textContent = currentAccount[el.dataset.field]));
});

const confirmDeleteBtn = document.getElementById("confirm-delete-btn");
confirmDeleteBtn.addEventListener("click", () => {
  withButtonGuard(confirmDeleteBtn, async () => {
    clearErrorBanner();

    let response;
    try {
      response = await apiFetch(`/accounts/${currentAccount.account_number}`, {
        method: "DELETE",
      });
    } catch {
      return;
    }

    if (response.status === 204) {
      currentAccount = null;
      showView("lookup");
      return;
    }

    if (response.status === 404) {
      showErrorBanner("This account was already deleted.");
      return;
    }

    showErrorBanner(`Unexpected error (${response.status}).`);
  });
});
