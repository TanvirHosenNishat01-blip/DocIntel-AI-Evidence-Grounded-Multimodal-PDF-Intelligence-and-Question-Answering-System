"use strict";

const get = (id) => document.getElementById(id);
const workspace = get("workspace");
const sidebar = get("sidebar");
const evidence = get("evidence");
const evidenceContent = get("evidence-content");
const initialEvidence = evidenceContent.firstElementChild.cloneNode(true);
const conversation = get("conversation");
const form = get("question-form");
const input = get("question");
const sendButton = get("send");
const status = get("runtime-status");
const scrim = get("scrim");
const narrow = matchMedia("(max-width: 850px)");
const overlayEvidence = matchMedia("(max-width: 1179px)");
const suggestions = [...document.querySelectorAll("[data-question]")];

let pending = null;
let previewRequest = null;
let drawer = null;
let drawerTrigger = null;
let currentSources = [];
let runtimeCheck = null;
let mobileEvidenceOpen = false;

function make(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function action(text, className, handler) {
  const button = make("button", className, text);
  button.type = "button";
  button.addEventListener("click", handler);
  return button;
}

function latestMessage() {
  conversation.scrollTop = conversation.scrollHeight;
}

function syncComposer() {
  sendButton.disabled = Boolean(pending) || !input.value.trim();
  for (const button of suggestions) button.disabled = Boolean(pending);
  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, 145) + "px";
}

function updatePanels() {
  sidebar.hidden = narrow.matches && drawer !== "sidebar";
  if (overlayEvidence.matches) {
    evidence.hidden = !mobileEvidenceOpen;
    workspace.classList.remove("evidence-closed");
  } else {
    workspace.classList.toggle("evidence-closed", evidence.hidden);
  }
  get("open-sidebar").setAttribute("aria-expanded", String(!sidebar.hidden));
  get("toggle-evidence").setAttribute("aria-expanded", String(!evidence.hidden));
  scrim.hidden = drawer === null;
  get("chat").inert = drawer !== null;
  sidebar.inert = drawer === "evidence";
  evidence.inert = drawer === "sidebar";
}

function dismissDrawer(restoreFocus = true) {
  if (!drawer) return;
  const trigger = drawerTrigger;
  if (drawer === "evidence") mobileEvidenceOpen = false;
  drawer = null;
  drawerTrigger = null;
  updatePanels();
  if (restoreFocus && trigger?.isConnected) trigger.focus();
}

function showEvidence(trigger) {
  if (overlayEvidence.matches) {
    drawer = "evidence";
    drawerTrigger = trigger;
    mobileEvidenceOpen = true;
    updatePanels();
    get("close-evidence").focus();
  } else {
    evidence.hidden = false;
    updatePanels();
  }
}

get("open-sidebar").addEventListener("click", (event) => {
  drawer = "sidebar";
  drawerTrigger = event.currentTarget;
  updatePanels();
  get("close-sidebar").focus();
});
get("close-sidebar").addEventListener("click", () => dismissDrawer());
get("toggle-evidence").addEventListener("click", (event) => {
  if (!evidence.hidden && !overlayEvidence.matches) {
    evidence.hidden = true;
    updatePanels();
  } else {
    showEvidence(event.currentTarget);
  }
});
get("close-evidence").addEventListener("click", () => {
  if (overlayEvidence.matches) {
    dismissDrawer();
  } else {
    evidence.hidden = true;
    updatePanels();
    get("toggle-evidence").focus();
  }
});
scrim.addEventListener("click", () => dismissDrawer());
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && drawer) dismissDrawer();
});
for (const query of [narrow, overlayEvidence]) {
  query.addEventListener("change", () => {
    dismissDrawer(false);
    evidence.hidden = overlayEvidence.matches;
    updatePanels();
  });
}

function showRuntime(state, display, description) {
  status.dataset.state = state;
  status.lastElementChild.textContent = display;
  status.title = description;
}

function checkRuntime() {
  if (runtimeCheck) return runtimeCheck;
  runtimeCheck = fetch("/ready", {cache: "no-store"})
    .then(async (res) => {
      if (!res.ok) throw new Error("Readiness failed");
      const info = await res.json();
      if (info.provider === "configured") {
        showRuntime("ready", "Gemini configured", "Gemini is configured for synthesis.");
      } else {
        showRuntime("ready", "Local answers", "Gemini is unconfigured. Local evidence and calculation routes are available.");
      }
    })
    .catch(() => showRuntime("error", "Workspace unavailable", "Check that the reference corpus and index have been built."))
    .finally(() => { runtimeCheck = null; });
  return runtimeCheck;
}

function sourceLabel(source) {
  const kinds = {text: "Text", table: "Table", figure: "Figure", formula: "Formula"};
  return (source.label || kinds[source.type] || "Source") + " · p. " + source.page;
}

function tablePreview(table) {
  const scroll = make("div", "table-scroll");
  scroll.tabIndex = 0;
  scroll.setAttribute("role", "region");
  scroll.setAttribute("aria-label", "Scrollable table");
  const element = make("table");
  const group = [table.row_group, table.column_group].filter(Boolean);
  if (group.length) element.createCaption().textContent = group.join(" / ");
  const header = element.createTHead().insertRow();
  for (const name of table.headers) {
    const cell = make("th", "", name);
    cell.scope = "col";
    header.append(cell);
  }
  const body = element.createTBody();
  for (const row of table.rows) {
    const line = body.insertRow();
    for (const [index, value] of row.entries()) {
      const rowHeader = index === 0;
      const cell = make(rowHeader ? "th" : "td", "", value);
      if (rowHeader) cell.scope = "row";
      line.append(cell);
    }
  }
  scroll.append(element);
  return scroll;
}

function renderPreview(target, data) {
  const source = data.source;
  const title = source.label || source.section;
  target.replaceChildren(
    make("h3", "", title),
    make("p", "source-meta", (source.label ? source.section + " · " : "") + "PDF page " + source.page)
  );
  if (data.table) {
    if (data.caption) target.append(make("p", "source-caption", data.caption));
    target.append(tablePreview(data.table));
  }
  if (data.figure) {
    const figure = data.figure;
    const path = "/api/evidence/figures/" + encodeURIComponent(figure.image_id);
    const image = make("img", "source-image");
    image.alt = title + ". " + figure.caption;
    image.src = path;
    const full = make("a", "expand-figure", "Open full crop");
    full.href = path;
    full.target = "_blank";
    full.rel = "noopener noreferrer";
    image.addEventListener("error", () => {
      image.replaceWith(make("p", "error-text", "The verified figure crop is unavailable."));
      full.remove();
    }, {once: true});
    target.append(image, full, make("p", "source-caption", figure.caption));
    const description = make("details", "source-caption");
    description.append(make("summary", "", "Verified visual description"), make("p", "", figure.description));
    target.append(description);
  }
  for (const formula of data.formulas) {
    const block = make("div", "formula-preview");
    block.append(make("strong", "", formula.name), make("p", "formula-expression", formula.normalized_expression));
    if (formula.expression !== formula.normalized_expression) {
      const printed = make("details");
      printed.append(make("summary", "", "Book expression"), make("p", "", formula.expression));
      block.append(printed);
    }
    for (const [name, unit] of Object.entries(formula.units)) {
      block.append(make("p", "", name.replaceAll("_", " ") + " · " + unit));
    }
    target.append(block);
  }
  for (const excerpt of data.excerpts) target.append(make("p", "source-excerpt", excerpt));
}

function selectSource(sources, index, openTrigger, keepTabFocus = false) {
  if (openTrigger) showEvidence(openTrigger);
  currentSources = sources;
  previewRequest?.abort();
  const request = new AbortController();
  previewRequest = request;
  const source = sources[index];
  const tabs = make("div", "source-list");
  tabs.setAttribute("role", "group");
  tabs.setAttribute("aria-label", "Answer citations");
  for (const [position, item] of sources.entries()) {
    const button = action(sourceLabel(item), "citation-button", () => selectSource(sources, position, null, true));
    button.setAttribute("aria-pressed", String(index === position));
    tabs.append(button);
    if (keepTabFocus && index === position) requestAnimationFrame(() => button.focus());
  }
  const preview = make("article", "source-card");
  preview.setAttribute("aria-live", "polite");
  preview.append(make("p", "loading-text", "Loading source…"));
  evidenceContent.replaceChildren(tabs, preview);
  evidenceContent.scrollTop = 0;
  const query = new URLSearchParams({
    section: source.section, page: String(source.page), type: source.type, label: source.label
  });
  fetch("/api/evidence?" + query, {signal: request.signal, cache: "no-store"})
    .then(async (res) => {
      if (!res.ok) throw new Error("Preview unavailable");
      const data = await res.json();
      if (!request.signal.aborted) renderPreview(preview, data);
    })
    .catch(() => {
      if (!request.signal.aborted) preview.replaceChildren(make("p", "error-text", "Source preview is unavailable. The citation remains in the answer."));
    });
}

function clearEvidence() {
  previewRequest?.abort();
  currentSources = [];
  evidenceContent.replaceChildren(initialEvidence.cloneNode(true));
}

function appendAssistant(turn) {
  const message = make("div", "assistant-message");
  const icon = make("span", "brand-mark assistant-mark");
  icon.setAttribute("aria-hidden", "true");
  icon.append(make("i"));
  const content = make("div", "assistant-content");
  const name = make("h3", "assistant-name", "DocIntel AI");
  const pane = make("div");
  content.append(name, pane);
  message.append(icon, content);
  turn.append(message);
  return pane;
}

function displayAnswer(pane, result) {
  const text = make("p", "answer-text", result.answer);
  const tools = make("div", "answer-tools");
  const copy = action("Copy answer", "copy-button", async () => {
    try {
      await navigator.clipboard.writeText(result.answer);
      copy.textContent = "Copied";
    } catch {
      copy.textContent = "Unable to copy";
    }
    setTimeout(() => { copy.textContent = "Copy answer"; }, 1800);
  });
  copy.setAttribute("aria-live", "polite");
  tools.append(copy);
  for (const [index, source] of result.sources.entries()) {
    const button = action(sourceLabel(source), "citation-button", () => selectSource(result.sources, index, button));
    button.title = source.section;
    tools.append(button);
  }
  pane.replaceChildren(text, tools);
  if (result.sources.length && !evidence.hidden && !overlayEvidence.matches) {
    selectSource(result.sources, 0);
  } else if (!result.sources.length && currentSources.length) {
    clearEvidence();
  }
}

function friendlyError(code, detail) {
  if (code === 503 && /configured Gemini provider/.test(detail)) {
    return "This question needs Gemini synthesis. Configure Gemini, then try again. Local table, figure, and calculation questions are still available.";
  }
  if (code === 503 && /rate.limit/i.test(detail)) return "Gemini is rate-limiting requests. Wait a moment, then retry.";
  if (code === 503 && /credentials|configured model/.test(detail)) return "Gemini rejected the configured credentials or model. Check the local configuration, then retry.";
  if (code === 503) return "The workspace or answer provider is temporarily unavailable. Check the local service and retry.";
  if (code === 504) return "The answer provider timed out. Try again.";
  if (code === 502) return "The provider response could not be verified against the book. Try again or ask a more specific question.";
  if (code === 413) return "The question is too long. Shorten it and try again.";
  if (code === 400 || code === 422) return "Enter a valid question about the reference book.";
  return "The request failed. Check your connection to the local service, then try again.";
}

async function submitQuestion(question, existingPane = null) {
  question = question.trim();
  if (pending || !question) return;
  if (!existingPane) {
    const turn = make("article", "turn");
    const userMessage = make("p", "user-message", question);
    userMessage.setAttribute("aria-label", "Your question");
    turn.append(userMessage);
    get("welcome").hidden = true;
    get("messages").append(turn);
    existingPane = appendAssistant(turn);
    input.value = "";
  }
  const request = new AbortController();
  pending = request;
  const label = make("p", "loading-text", "Searching the reference…");
  label.setAttribute("role", "status");
  existingPane.replaceChildren(label);
  syncComposer();
  latestMessage();

  let failure = "";
  try {
    const res = await fetch("/ask", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({question}),
      signal: request.signal
    });
    const payload = await res.json();
    if (pending !== request) return;
    if (!res.ok) failure = friendlyError(res.status, String(payload.detail ?? ""));
    else if (typeof payload.answer !== "string" || !Array.isArray(payload.sources)) failure = friendlyError(500, "");
    else displayAnswer(existingPane, payload);
  } catch {
    if (!request.signal.aborted) failure = friendlyError(0, "");
  } finally {
    if (pending === request) {
      pending = null;
      if (failure) {
        const alert = make("p", "error-text", failure);
        alert.setAttribute("role", "alert");
        existingPane.replaceChildren(alert,
          action("Retry", "retry-button", () => submitQuestion(question, existingPane)));
      }
      syncComposer();
      latestMessage();
    }
  }
}

for (const button of suggestions) {
  button.addEventListener("click", () => {
    dismissDrawer(false);
    input.focus();
    submitQuestion(button.dataset.question);
  });
}
input.addEventListener("input", syncComposer);
input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    if (!sendButton.disabled) form.requestSubmit();
  }
});
form.addEventListener("submit", (event) => {
  event.preventDefault();
  submitQuestion(input.value);
});
get("new-chat").addEventListener("click", () => {
  pending?.abort();
  pending = null;
  dismissDrawer(false);
  input.value = "";
  get("messages").replaceChildren();
  get("welcome").hidden = false;
  clearEvidence();
  syncComposer();
  input.focus();
});

evidence.hidden = overlayEvidence.matches;
updatePanels();
syncComposer();
checkRuntime();
