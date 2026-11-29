import { Entry, UpdateEntryPayload, StatsResponse } from "./types.js";

export function renderEntries(
  listEl: HTMLUListElement,
  entries: Entry[],
  onDelete: (id: number) => Promise<void>,
  onUpdate: (id: number, payload: UpdateEntryPayload) => Promise<void>
): void {
  listEl.innerHTML = "";

  if (entries.length === 0) {
    const empty = document.createElement("li");
    empty.className = "empty-state";
    empty.textContent = "No entries found.";
    listEl.appendChild(empty);
    return;
  }

  entries.forEach((item) => {
    const li = document.createElement("li");
    li.className = "entry-item";

    const renderViewMode = () => {
      li.innerHTML = "";

      const info = document.createElement("div");
      info.className = "entry-info";

      const badge = document.createElement("span");
      badge.className = "badge";
      badge.textContent = item.category;

      const titleSpan = document.createElement("span");
      titleSpan.className = "entry-title";
      titleSpan.textContent = item.title;

      const dateSpan = document.createElement("small");
      dateSpan.className = "entry-date";
      dateSpan.textContent = item.created_at;

      info.append(badge, titleSpan, dateSpan);

      const actions = document.createElement("div");
      actions.className = "entry-actions";

      const editBtn = document.createElement("button");
      editBtn.textContent = "Edit";
      editBtn.className = "btn-secondary";
      editBtn.addEventListener("click", renderEditMode);

      const delBtn = document.createElement("button");
      delBtn.textContent = "Delete";
      delBtn.className = "btn-danger";
      delBtn.addEventListener("click", () => onDelete(item.id));

      actions.append(editBtn, delBtn);
      li.append(info, actions);
    };

    const renderEditMode = () => {
      li.innerHTML = "";

      const editGroup = document.createElement("div");
      editGroup.className = "edit-group";

      const titleEdit = document.createElement("input");
      titleEdit.type = "text";
      titleEdit.value = item.title;

      const catEdit = document.createElement("input");
      catEdit.type = "text";
      catEdit.value = item.category;
      catEdit.style.maxWidth = "130px";

      const saveBtn = document.createElement("button");
      saveBtn.textContent = "Save";
      saveBtn.addEventListener("click", async () => {
        const newTitle = titleEdit.value.trim();
        const newCat = catEdit.value.trim();
        if (!newTitle) return;
        await onUpdate(item.id, { title: newTitle, category: newCat || "General" });
      });

      const cancelBtn = document.createElement("button");
      cancelBtn.textContent = "Cancel";
      cancelBtn.className = "btn-secondary";
      cancelBtn.addEventListener("click", renderViewMode);

      editGroup.append(titleEdit, catEdit, saveBtn, cancelBtn);
      li.appendChild(editGroup);
    };

    renderViewMode();
    listEl.appendChild(li);
  });
}

export function renderStats(statsEl: HTMLElement, stats: StatsResponse): void {
  const categories = Object.entries(stats.by_category)
    .map(([cat, count]) => `${cat}: ${count}`)
    .join(" · ");

  statsEl.innerHTML = `
    <div class="stats-summary">
      <span><strong>${stats.total_entries}</strong> Entries</span>
      <span><strong>${stats.total_words}</strong> Words</span>
      <span class="stats-cats">${categories || "No categories yet"}</span>
    </div>
  `;
}
