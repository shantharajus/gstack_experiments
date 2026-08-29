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

function showFieldErrors(form, detail) {
  // FastAPI's default 422 shape: {"detail": [{"loc": ["body","dob"], "msg": "...", ...}]}
  detail.forEach((err) => {
    const field = err.loc[err.loc.length - 1];
    const target = form.querySelector(`[data-error-for="${field}"]`);
    if (target) {
      target.textContent = err.msg;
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

// ---------------------------------------------------------------------------
// Create
// ---------------------------------------------------------------------------

const createForm = document.getElementById("create-form");
createForm.addEventListener("submit", async (event) => {
  event.preventDefault();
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
    const account = await response.json();
    createForm.reset();
    currentAccount = account;
    renderDetails(account);
    showView("details");
    return;
  }

  if (response.status === 422) {
    const body = await response.json();
    showFieldErrors(createForm, body.detail);
    return;
  }

  showErrorBanner(`Unexpected error (${response.status}).`);
});

// ---------------------------------------------------------------------------
// Lookup
// ---------------------------------------------------------------------------

const lookupForm = document.getElementById("lookup-form");
lookupForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearErrorBanner();
  document.getElementById("lookup-not-found").classList.add("hidden");

  const accountNumber = new FormData(lookupForm).get("account_number").trim();

  let response;
  try {
    response = await apiFetch(`/accounts/${encodeURIComponent(accountNumber)}`);
  } catch {
    return;
  }

  if (response.status === 200) {
    const account = await response.json();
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

editForm.addEventListener("submit", async (event) => {
  event.preventDefault();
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
    currentAccount = await response.json();
    renderDetails(currentAccount);
    showView("details");
    return;
  }

  if (response.status === 422) {
    const body = await response.json();
    showFieldErrors(editForm, body.detail);
    return;
  }

  if (response.status === 404) {
    showErrorBanner("This account no longer exists.");
    return;
  }

  showErrorBanner(`Unexpected error (${response.status}).`);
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

document.getElementById("confirm-delete-btn").addEventListener("click", async () => {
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
