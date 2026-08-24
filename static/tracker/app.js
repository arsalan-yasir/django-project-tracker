const state = {
  organizations: [],
  projects: [],
  members: [],
  tasks: [],
  filter: "all",
  taskFilter: "",
  selectedProject: null,
};
const $ = (selector) => document.querySelector(selector);

function csrfToken() {
  const cookie = document.cookie
    .split("; ")
    .find((row) => row.startsWith("csrftoken="));
  return cookie?.split("=")[1] || "";
}

async function api(url, options = {}) {
  const response = await fetch(url, {
    credentials: "same-origin",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": csrfToken(),
      ...options.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const details = body?.error?.details;
    const message = details
      ? Object.values(details).flat().join(" ")
      : `Request failed (${response.status})`;
    throw new Error(message);
  }

  return response.status === 204 ? null : response.json();
}

function initials(username) {
  return username.slice(0, 2).toUpperCase();
}

function escapeHtml(value) {
  const node = document.createElement("span");
  node.textContent = value;
  return node.innerHTML;
}

function showError(error) {
  const taskDialog = $("#task-dialog");
  const notice = taskDialog?.open ? $("#task-notice") : $("#notice");
  notice.textContent = error.message;
  notice.classList.remove("hidden");
}

function canWriteTasks() {
  const organizationId = $("#organization").value;
  const membership = state.organizations.find(
    (organization) => String(organization.id) === organizationId,
  );
  return membership && membership.role !== "viewer";
}

function projectCard(project) {
  const name = escapeHtml(project.name);
  const createdAt = new Date(project.created_at).toLocaleDateString();
  const statusClass = project.is_active ? "" : "inactive";
  const statusLabel = project.is_active ? "Active" : "Archived";
  const taskLabel = project.open_task_count === 1 ? "open task" : "open tasks";
  const avatars = project.assignees
    .slice(0, 5)
    .map(
      (username) =>
        `<span class="avatar" title="${escapeHtml(username)}">${initials(username)}</span>`,
    )
    .join("");

  return `
    <article class="project-card" data-project-id="${project.id}" tabindex="0"
      role="button" aria-label="Open tasks for ${name}">
      <div class="card-head">
        <div><h2>${name}</h2><span class="muted">Created ${createdAt}</span></div>
        <span class="badge ${statusClass}">${statusLabel}</span>
      </div>
      <div class="card-meta">
        <div class="task-count"><strong>${project.open_task_count}</strong><span>${taskLabel}</span></div>
        <div><div class="assignees-label">Assignees</div><div class="avatars">${avatars || '<span class="muted">—</span>'}</div></div>
      </div>
    </article>`;
}

function render() {
  const visible = state.projects.filter(
    (project) => state.filter === "all" || project.is_active,
  );
  const openTasks = state.projects.reduce(
    (total, project) => total + project.open_task_count,
    0,
  );
  const assigneeCount = new Set(
    state.projects.flatMap((project) => project.assignees),
  ).size;

  $("#stats").innerHTML = `
    <div class="stat"><strong>${state.projects.length}</strong><span>Total projects</span></div>
    <div class="stat"><strong>${openTasks}</strong><span>Open tasks</span></div>
    <div class="stat"><strong>${assigneeCount}</strong><span>Active assignees</span></div>`;
  $("#projects").innerHTML = visible.length
    ? visible.map(projectCard).join("")
    : '<div class="empty">No projects match this view.</div>';
}

function taskUrl(suffix = "") {
  return `/api/v1/organizations/${$("#organization").value}/projects/${state.selectedProject.id}/tasks/${suffix}`;
}

function taskRow(task) {
  const assignee = task.assigned_to_detail?.username || "Unassigned";
  const dueDate = task.due_date
    ? `Due ${new Date(`${task.due_date}T00:00:00`).toLocaleDateString()}`
    : assignee;
  const isDone = task.status === "done";
  const doneControl = canWriteTasks()
    ? `<button class="task-check" data-done-id="${task.id}" ${isDone ? "disabled" : ""}
         aria-label="Mark ${escapeHtml(task.title)} done">✓</button>`
    : `<span class="task-check" aria-hidden="true">${isDone ? "✓" : ""}</span>`;
  const description = task.description
    ? `<div class="task-description">${escapeHtml(task.description)}</div>`
    : "";

  return `
    <article class="task-row ${isDone ? "done" : ""}">
      <div class="task-main">
        ${doneControl}
        <div>
          <div class="task-title">${escapeHtml(task.title)}</div>
          ${description}
          <div class="task-description">${escapeHtml(assignee)}</div>
        </div>
      </div>
      <div class="task-side">
        <span class="task-status">${task.status.replace("_", " ")}</span>
        <span class="task-due">${escapeHtml(dueDate)}</span>
      </div>
    </article>`;
}

function renderTasks() {
  $("#task-list").innerHTML = state.tasks.length
    ? state.tasks.map(taskRow).join("")
    : '<div class="task-empty">No tasks in this view yet.</div>';
}

async function loadTasks() {
  const query = state.taskFilter ? `?status=${state.taskFilter}` : "";
  state.tasks = await api(taskUrl(query));
  renderTasks();
}

async function openProject(projectId) {
  state.selectedProject = state.projects.find(
    (project) => project.id === Number(projectId),
  );
  if (!state.selectedProject) {
    return;
  }

  $("#task-project-name").textContent = state.selectedProject.name;
  $("#task-notice").classList.add("hidden");
  $("#show-task-form").hidden = !canWriteTasks();
  $("#task-list").innerHTML = '<div class="task-empty">Loading tasks…</div>';
  $("#task-dialog").showModal();
  try {
    const orgId = $("#organization").value;
    if (!state.members.length) {
      state.members = await api(`/api/v1/organizations/${orgId}/members/`);
    }
    const options = state.members
      .map(
        (member) =>
          `<option value="${member.id}">${escapeHtml(member.username)} · ${member.role}</option>`,
      )
      .join("");
    $("#task-form select[name=assigned_to]").innerHTML =
      '<option value="">Unassigned</option>' + options;
    await loadTasks();
  } catch (error) {
    showError(error);
  }
}

async function loadProjects() {
  const orgId = $("#organization").value;
  state.members = [];
  if (!orgId) {
    state.projects = [];
    render();
    return;
  }
  state.projects = await api(`/api/v1/organizations/${orgId}/projects/`);
  const membership = state.organizations.find((o) => String(o.id) === orgId);
  $("#new-project").hidden = membership?.role !== "admin";
  render();
}

async function init() {
  try {
    state.organizations = await api("/api/v1/organizations/");
    $("#organization").innerHTML = state.organizations
      .map(
        (organization) =>
          `<option value="${organization.id}">${escapeHtml(organization.name)} · ${organization.role}</option>`,
      )
      .join("");
    await loadProjects();
  } catch (error) {
    showError(error);
  }
}

$("#organization").addEventListener("change", loadProjects);
$("#projects").addEventListener("click", (event) => {
  const card = event.target.closest("[data-project-id]");
  if (card) {
    openProject(card.dataset.projectId);
  }
});
$("#projects").addEventListener("keydown", (event) => {
  const isOpenKey = event.key === "Enter" || event.key === " ";
  if (isOpenKey && event.target.matches("[data-project-id]")) {
    event.preventDefault();
    openProject(event.target.dataset.projectId);
  }
});
document.querySelectorAll("[data-filter]").forEach((button) => {
  button.addEventListener("click", () => {
    document
      .querySelectorAll("[data-filter]")
      .forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    state.filter = button.dataset.filter;
    render();
  });
});
$("#new-project").addEventListener("click", () => $("#project-dialog").showModal());
document.querySelectorAll("[data-close]").forEach((button) => {
  button.addEventListener("click", () => $("#project-dialog").close());
});
$("#project-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const data = new FormData(form);
  try {
    await api(`/api/v1/organizations/${$("#organization").value}/projects/`, {
      method: "POST",
      body: JSON.stringify({
        name: data.get("name"),
        is_active: data.has("is_active"),
      }),
    });
    $("#project-dialog").close();
    form.reset();
    await loadProjects();
  } catch (error) {
    showError(error);
  }
});
document.querySelectorAll("[data-task-close]").forEach((button) => {
  button.addEventListener("click", () => $("#task-dialog").close());
});
$("#show-task-form").addEventListener("click", () => {
  $("#task-form").classList.remove("hidden");
  $("#task-form input[name=title]").focus();
});
$("#cancel-task").addEventListener("click", () => {
  $("#task-form").reset();
  $("#task-form").classList.add("hidden");
});
document.querySelectorAll("[data-task-filter]").forEach((button) => {
  button.addEventListener("click", async () => {
    document
      .querySelectorAll("[data-task-filter]")
      .forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    state.taskFilter = button.dataset.taskFilter;
    try {
      await loadTasks();
    } catch (error) {
      showError(error);
    }
  });
});
$("#task-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const data = new FormData(form);
  const payload = {
    title: data.get("title"),
    description: data.get("description"),
    status: data.get("status"),
    due_date: data.get("due_date") || null,
    assigned_to: data.get("assigned_to") || null,
  };
  try {
    await api(taskUrl(), { method: "POST", body: JSON.stringify(payload) });
    form.reset();
    form.classList.add("hidden");
    await Promise.all([loadTasks(), loadProjects()]);
  } catch (error) {
    showError(error);
  }
});
$("#task-list").addEventListener("click", async (event) => {
  const button = event.target.closest("[data-done-id]");
  if (!button) {
    return;
  }
  button.disabled = true;
  try {
    await api(taskUrl(`${button.dataset.doneId}/done/`), {
      method: "POST",
      body: "{}",
    });
    await Promise.all([loadTasks(), loadProjects()]);
  } catch (error) {
    button.disabled = false;
    showError(error);
  }
});
init();
