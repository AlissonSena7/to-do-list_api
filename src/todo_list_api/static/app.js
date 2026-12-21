const STORAGE_KEY = "todo_api_jwt";

const state = {
  token: localStorage.getItem(STORAGE_KEY) || "",
  user: null,
  pagina: 1,
  limite: 10,
  total: 0,
  tarefas: [],
};

const els = {
  authSection: document.getElementById("auth-section"),
  dashboardSection: document.getElementById("dashboard-section"),
  userBadge: document.getElementById("user-badge"),
  userName: document.getElementById("user-name"),
  btnLogout: document.getElementById("btn-logout"),
  tabLogin: document.getElementById("tab-login"),
  tabRegister: document.getElementById("tab-register"),
  formLogin: document.getElementById("form-login"),
  formRegister: document.getElementById("form-register"),
  formCreate: document.getElementById("form-create-task"),
  tasksList: document.getElementById("tasks-list"),
  paginationBar: document.getElementById("pagination-bar"),
  paginationInfo: document.getElementById("pagination-info"),
  btnPrev: document.getElementById("btn-prev-page"),
  btnNext: document.getElementById("btn-next-page"),
  btnClearFilters: document.getElementById("btn-clear-filters"),
  statTotal: document.getElementById("stat-total"),
  statPageCount: document.getElementById("stat-page-count"),
  statDone: document.getElementById("stat-done"),
  statPending: document.getElementById("stat-pending"),
  filterTitulo: document.getElementById("filter-titulo"),
  filterTag: document.getElementById("filter-tag"),
  filterConcluida: document.getElementById("filter-concluida"),
  filterOrdenar: document.getElementById("filter-ordenar"),
  filterOrdem: document.getElementById("filter-ordem"),
  filterLimite: document.getElementById("filter-limite"),
  filterInicio: document.getElementById("filter-inicio"),
  filterFim: document.getElementById("filter-fim"),
  editModal: document.getElementById("edit-modal"),
  formEdit: document.getElementById("form-edit-task"),
  btnCloseModal: document.getElementById("btn-close-modal"),
  btnCancelEdit: document.getElementById("btn-cancel-edit"),
  toastContainer: document.getElementById("toast-container"),
};

function showToast(message, type = "success") {
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  els.toastContainer.appendChild(toast);
  setTimeout(() => toast.remove(), 3200);
}

function parseTags(raw) {
  return raw
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

function formatDate(iso) {
  if (!iso) return "";
  const date = new Date(iso);
  return date.toLocaleString("pt-BR", {
    dateStyle: "short",
    timeStyle: "short",
  });
}

async function apiFetch(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (state.token) {
    headers.Authorization = `Bearer ${state.token}`;
  }
  const response = await fetch(path, { ...options, headers });

  if (response.status === 401 && state.token) {
    logout(false);
    throw new Error("Sessão expirada. Faça login novamente.");
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail =
      typeof data.detail === "string"
        ? data.detail
        : Array.isArray(data.detail)
          ? data.detail.map((d) => d.msg).join(" | ")
          : "Erro ao comunicar com a API.";
    throw new Error(detail);
  }
  return data;
}

function setAuthView(authenticated) {
  els.authSection.classList.toggle("hidden", authenticated);
  els.dashboardSection.classList.toggle("hidden", !authenticated);
  els.userBadge.classList.toggle("hidden", !authenticated);
}

function logout(notify = true) {
  state.token = "";
  state.user = null;
  localStorage.removeItem(STORAGE_KEY);
  setAuthView(false);
  if (notify) showToast("Sessão encerrada.");
}

async function authenticate(email, password) {
  const body = new URLSearchParams({ username: email, password });
  const data = await apiFetch("/auth/token", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body,
  });
  state.token = data.access_token;
  localStorage.setItem(STORAGE_KEY, state.token);
  await loadUserAndTasks();
}

async function loadUserAndTasks() {
  try {
    state.user = await apiFetch("/usuarios/me");
    els.userName.textContent = `${state.user.nome} (${state.user.email})`;
    setAuthView(true);
    await loadTasks();
  } catch (err) {
    logout(false);
    showToast(err.message, "error");
  }
}

function buildQueryParams() {
  const params = new URLSearchParams();
  params.set("pagina", String(state.pagina));
  params.set("limite", els.filterLimite.value);
  params.set("ordenar_por", els.filterOrdenar.value);
  params.set("ordem", els.filterOrdem.value);

  if (els.filterTitulo.value.trim()) params.set("titulo", els.filterTitulo.value.trim());
  if (els.filterTag.value.trim()) params.set("tag", els.filterTag.value.trim());
  if (els.filterConcluida.value) params.set("concluida", els.filterConcluida.value);
  if (els.filterInicio.value) params.set("data_inicio", els.filterInicio.value);
  if (els.filterFim.value) params.set("data_fim", els.filterFim.value);
  return params.toString();
}

async function loadTasks() {
  try {
    const query = buildQueryParams();
    const data = await apiFetch(`/tarefas/?${query}`);
    state.total = data.total;
    state.limite = data.limite;
    state.pagina = data.pagina;
    state.tarefas = data.tarefas;
    renderStats();
    renderTasks();
    renderPagination();
  } catch (err) {
    showToast(err.message, "error");
  }
}

function renderStats() {
  const done = state.tarefas.filter((t) => t.concluida).length;
  els.statTotal.textContent = String(state.total);
  els.statPageCount.textContent = String(state.tarefas.length);
  els.statDone.textContent = String(done);
  els.statPending.textContent = String(state.tarefas.length - done);
}

function renderTasks() {
  els.tasksList.innerHTML = "";

  if (!state.tarefas.length) {
    const empty = document.createElement("div");
    empty.className = "card empty-state";
    empty.textContent = "Nenhuma tarefa encontrada para os filtros selecionados.";
    els.tasksList.appendChild(empty);
    return;
  }

  for (const tarefa of state.tarefas) {
    const card = document.createElement("article");
    card.className = `card task-item ${tarefa.concluida ? "done" : ""}`;

    const left = document.createElement("div");
    left.className = "task-left";

    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.className = "task-checkbox";
    checkbox.checked = tarefa.concluida;
    checkbox.title = "Alternar conclusão";
    checkbox.addEventListener("change", () => toggleTask(tarefa.id, checkbox.checked));

    const body = document.createElement("div");
    body.className = "task-body";

    const title = document.createElement("div");
    title.className = "task-title";
    title.textContent = tarefa.titulo;
    body.appendChild(title);

    if (tarefa.descricao) {
      const desc = document.createElement("p");
      desc.className = "task-desc";
      desc.textContent = tarefa.descricao;
      body.appendChild(desc);
    }

    const meta = document.createElement("div");
    meta.className = "task-meta";

    for (const tag of tarefa.tags) {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "tag-chip";
      chip.textContent = `#${tag}`;
      chip.addEventListener("click", () => {
        els.filterTag.value = tag;
        state.pagina = 1;
        loadTasks();
      });
      meta.appendChild(chip);
    }

    const dateSpan = document.createElement("span");
    dateSpan.className = "task-date";
    dateSpan.textContent = `Criada: ${formatDate(tarefa.data_criacao)}`;
    meta.appendChild(dateSpan);

    body.appendChild(meta);
    left.append(checkbox, body);

    const actions = document.createElement("div");
    actions.className = "task-actions";

    const btnEdit = document.createElement("button");
    btnEdit.type = "button";
    btnEdit.className = "btn btn-ghost btn-sm";
    btnEdit.textContent = "Editar";
    btnEdit.addEventListener("click", () => openEditModal(tarefa));

    const btnDelete = document.createElement("button");
    btnDelete.type = "button";
    btnDelete.className = "btn btn-danger-ghost btn-sm";
    btnDelete.textContent = "Excluir";
    btnDelete.addEventListener("click", () => deleteTask(tarefa.id));

    actions.append(btnEdit, btnDelete);
    card.append(left, actions);
    els.tasksList.appendChild(card);
  }
}

function renderPagination() {
  const totalPages = Math.max(1, Math.ceil(state.total / state.limite));
  els.paginationBar.classList.toggle("hidden", state.total === 0);
  els.paginationInfo.textContent = `Página ${state.pagina} de ${totalPages} • Total: ${state.total}`;
  els.btnPrev.disabled = state.pagina <= 1;
  els.btnNext.disabled = state.pagina >= totalPages;
}

async function toggleTask(id, concluida) {
  try {
    await apiFetch(`/tarefas/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ concluida }),
    });
    showToast(concluida ? "Tarefa concluída!" : "Tarefa marcada como pendente.");
    await loadTasks();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function deleteTask(id) {
  try {
    await apiFetch(`/tarefas/${id}`, { method: "DELETE" });
    showToast("Tarefa removida.");
    if (state.tarefas.length === 1 && state.pagina > 1) {
      state.pagina -= 1;
    }
    await loadTasks();
  } catch (err) {
    showToast(err.message, "error");
  }
}

function openEditModal(tarefa) {
  document.getElementById("edit-id").value = String(tarefa.id);
  document.getElementById("edit-title").value = tarefa.titulo;
  document.getElementById("edit-desc").value = tarefa.descricao || "";
  document.getElementById("edit-tags").value = (tarefa.tags || []).join(", ");
  document.getElementById("edit-done").checked = Boolean(tarefa.concluida);
  els.editModal.classList.remove("hidden");
}

function closeEditModal() {
  els.editModal.classList.add("hidden");
}

// Eventos de abas de autenticação
els.tabLogin.addEventListener("click", () => {
  els.tabLogin.classList.add("active");
  els.tabRegister.classList.remove("active");
  els.formLogin.classList.remove("hidden");
  els.formRegister.classList.add("hidden");
});

els.tabRegister.addEventListener("click", () => {
  els.tabRegister.classList.add("active");
  els.tabLogin.classList.remove("active");
  els.formRegister.classList.remove("hidden");
  els.formLogin.classList.add("hidden");
});

els.formLogin.addEventListener("submit", async (event) => {
  event.preventDefault();
  const email = document.getElementById("login-email").value.trim();
  const password = document.getElementById("login-password").value;
  try {
    await authenticate(email, password);
    showToast("Login realizado com sucesso!");
  } catch (err) {
    showToast(err.message, "error");
  }
});

els.formRegister.addEventListener("submit", async (event) => {
  event.preventDefault();
  const nome = document.getElementById("reg-name").value.trim();
  const email = document.getElementById("reg-email").value.trim();
  const senha = document.getElementById("reg-password").value;
  try {
    await apiFetch("/usuarios/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ nome, email, senha }),
    });
    await authenticate(email, senha);
    showToast("Conta criada e autenticada!");
  } catch (err) {
    showToast(err.message, "error");
  }
});

els.btnLogout.addEventListener("click", () => logout(true));

els.formCreate.addEventListener("submit", async (event) => {
  event.preventDefault();
  const titulo = document.getElementById("task-title").value.trim();
  const descricao = document.getElementById("task-desc").value.trim();
  const tags = parseTags(document.getElementById("task-tags").value);

  try {
    await apiFetch("/tarefas/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ titulo, descricao, tags }),
    });
    els.formCreate.reset();
    state.pagina = 1;
    showToast("Tarefa criada!");
    await loadTasks();
  } catch (err) {
    showToast(err.message, "error");
  }
});

els.formEdit.addEventListener("submit", async (event) => {
  event.preventDefault();
  const id = document.getElementById("edit-id").value;
  const payload = {
    titulo: document.getElementById("edit-title").value.trim(),
    descricao: document.getElementById("edit-desc").value.trim(),
    tags: parseTags(document.getElementById("edit-tags").value),
    concluida: document.getElementById("edit-done").checked,
  };
  try {
    await apiFetch(`/tarefas/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    closeEditModal();
    showToast("Tarefa atualizada!");
    await loadTasks();
  } catch (err) {
    showToast(err.message, "error");
  }
});

els.btnCloseModal.addEventListener("click", closeEditModal);
els.btnCancelEdit.addEventListener("click", closeEditModal);
els.editModal.addEventListener("click", (event) => {
  if (event.target === els.editModal) closeEditModal();
});

let filterTimer = null;
function scheduleReload() {
  state.pagina = 1;
  clearTimeout(filterTimer);
  filterTimer = setTimeout(loadTasks, 220);
}

for (const input of [els.filterTitulo, els.filterTag]) {
  input.addEventListener("input", scheduleReload);
}
for (const select of [
  els.filterConcluida,
  els.filterOrdenar,
  els.filterOrdem,
  els.filterLimite,
  els.filterInicio,
  els.filterFim,
]) {
  select.addEventListener("change", () => {
    state.pagina = 1;
    loadTasks();
  });
}

els.btnClearFilters.addEventListener("click", () => {
  els.filterTitulo.value = "";
  els.filterTag.value = "";
  els.filterConcluida.value = "";
  els.filterOrdenar.value = "data_criacao";
  els.filterOrdem.value = "desc";
  els.filterLimite.value = "10";
  els.filterInicio.value = "";
  els.filterFim.value = "";
  state.pagina = 1;
  loadTasks();
});

els.btnPrev.addEventListener("click", () => {
  if (state.pagina > 1) {
    state.pagina -= 1;
    loadTasks();
  }
});

els.btnNext.addEventListener("click", () => {
  state.pagina += 1;
  loadTasks();
});

// Inicialização
if (state.token) {
  loadUserAndTasks();
} else {
  setAuthView(false);
}
