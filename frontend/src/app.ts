import {
  clearToken,
  createEntry,
  deleteEntry,
  getEntries,
  getToken,
  login,
  updateEntry,
  getStats
} from "./api.js";
import { UpdateEntryPayload } from "./types.js";
import { renderEntries, renderStats } from "./ui.js";
import { connectWebSocket, disconnectWebSocket } from "./ws.js";


const authSection = document.getElementById("auth-section") as HTMLElement;
const appSection = document.getElementById("app-section") as HTMLElement;
const loginForm = document.getElementById("login-form") as HTMLFormElement;
const usernameInput = document.getElementById("username-input") as HTMLInputElement;
const passwordInput = document.getElementById("password-input") as HTMLInputElement;
const authError = document.getElementById("auth-error") as HTMLParagraphElement;
const logoutBtn = document.getElementById("logout-btn") as HTMLButtonElement;

const form = document.getElementById("entry-form") as HTMLFormElement;
const titleInput = document.getElementById("title-input") as HTMLInputElement;
const categoryInput = document.getElementById("category-input") as HTMLInputElement;
const filterInput = document.getElementById("filter-input") as HTMLInputElement;
const filterBtn = document.getElementById("filter-btn") as HTMLButtonElement;
const clearFilterBtn = document.getElementById("clear-filter-btn") as HTMLButtonElement;
const listEl = document.getElementById("entry-list") as HTMLUListElement;

const statsBar = document.getElementById("stats-bar") as HTMLElement;

// Inside updateAuthUI():
function updateAuthUI(): void {
  const loggedIn = Boolean(getToken());
  authSection.style.display = loggedIn ? "none" : "block";
  appSection.style.display = loggedIn ? "block" : "none";
  logoutBtn.style.display = loggedIn ? "inline-block" : "none";
  if (loggedIn) {
    refreshList();
    connectWebSocket(refreshList);
  } else {
    disconnectWebSocket();
  }
}

function getActiveFilter(): string | undefined {
  const val = filterInput.value.trim();
  return val.length > 0 ? val : undefined;
}

async function handleDelete(id: number): Promise<void> {
  await deleteEntry(id);
  await refreshList();
}

async function handleUpdate(id: number, payload: UpdateEntryPayload): Promise<void> {
  await updateEntry(id, payload);
  await refreshList();
}
async function refreshList(): Promise<void> {
  try {
    const [entries, stats] = await Promise.all([
      getEntries(getActiveFilter()),
      getStats(),
    ]);
    renderEntries(listEl, entries, handleDelete, handleUpdate);
    renderStats(statsBar, stats);
  } catch {
    clearToken();
    updateAuthUI();
  }
}


loginForm.addEventListener("submit", async (e: SubmitEvent) => {
  e.preventDefault();
  authError.textContent = "";
  try {
    await login(usernameInput.value.trim(), passwordInput.value);
    passwordInput.value = "";
    updateAuthUI();
  } catch {
    authError.textContent = "Invalid username or password.";
  }
});

logoutBtn.addEventListener("click", () => {
  clearToken();
  updateAuthUI();
});

form.addEventListener("submit", async (e: SubmitEvent) => {
  e.preventDefault();
  const title = titleInput.value.trim();
  const category = categoryInput.value.trim() || "General";
  if (!title) return;

  await createEntry({ title, category });
  titleInput.value = "";
  await refreshList();
});

filterBtn.addEventListener("click", refreshList);

clearFilterBtn.addEventListener("click", () => {
  filterInput.value = "";
  refreshList();
});

updateAuthUI();
