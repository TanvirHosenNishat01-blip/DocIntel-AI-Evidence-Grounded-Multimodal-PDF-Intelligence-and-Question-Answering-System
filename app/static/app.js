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
const capabilityNote = get("capability-note");
const sessionCount = get("session-count");
const charCount = get("char-count");
const scrim = get("scrim");
const lightbox = get("lightbox");
const lightboxImage = get("lightbox-image");
const lightboxCaption = get("lightbox-caption");
const lightboxTitle = get("lightbox-title");
const narrow = matchMedia("(max-width: 850px)");
const overlayEvidence = matchMedia("(max-width: 1179px)");
const suggestions = [...document.querySelectorAll("[data-question]")];

let pending = null;
let previewRequest = null;
let drawer = null;
let drawerTrigger = null;
let lightboxTrigger = null;
let currentSources = [];
let runtimeCheck = null;
let mobileEvidenceOpen = false;
let turnCount = 0;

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

function updateSessionCount() {
  if (!sessionCount) return;
  if (turnCount === 0) sessionCount.textContent = "No questions yet";
  else sessionCount.textContent = turnCount === 1 ? "1 question in session" : `${turnCount} questions in session`;
}

function syncComposer() {
  sendButton.disabled = Boolean(pending) || !input.value.trim();
  for (const button of suggestions) button.disabled = Boolean(pending);
  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, 150) + "px";
  if (charCount) {
    const len = input.value.length;
    charCount.textContent = len > 0 ? `${len} / 1500` : "";
  }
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

function openLightbox(src, title, caption, trigger) {
  if (!lightbox) return;
  lightboxTrigger = trigger;
  lightboxTitle.textContent = title;
  lightboxImage.src = src;
  lightboxImage.alt = title + ". " + caption;
  lightboxCaption.textContent = caption;
  lightbox.hidden = false;
  get("close-lightbox").focus();
}

function closeLightbox() {
  if (!lightbox || lightbox.hidden) return;
  lightbox.hidden = true;
  lightboxImage.removeAttribute("src");
  const trigger = lightboxTrigger;
  lightboxTrigger = null;
  if (trigger?.isConnected) trigger.focus();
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
get("close-lightbox")?.addEventListener("click", () => closeLightbox());
get("lightbox-backdrop")?.addEventListener("click", () => closeLightbox());
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    if (lightbox && !lightbox.hidden) closeLightbox();
    else if (drawer) dismissDrawer();
  }
});
for (const query of [narrow, overlayEvidence]) {
  query.addEventListener("change", () => {
    dismissDrawer(false);
    evidence.hidden = overlayEvidence.matches;
    updatePanels();
  });
}

function showRuntime(state, providerState, display, description, bannerText) {
  status.dataset.state = state;
  status.dataset.provider = providerState;
  status.lastElementChild.textContent = display;
  status.title = description;
  if (capabilityNote && bannerText) {
    capabilityNote.textContent = bannerText;
    capabilityNote.classList.toggle("configured", providerState === "configured");
    capabilityNote.hidden = false;
  }
}

function checkRuntime() {
  if (runtimeCheck) return runtimeCheck;
  runtimeCheck = fetch("/ready", {cache: "no-store"})
    .then(async (res) => {
      if (!res.ok) throw new Error("Readiness failed");
      const info = await res.json();
      if (info.provider === "configured") {
        const model = info.capabilities?.llm_model;
        const label = model ? `Gemini ready (${model})` : "Gemini ready";
        showRuntime(
          "ready",
          "configured",
          "Gemini ready",
          `${label}. Local reasoning and grounded LLM synthesis are available.`,
          `${label}: Local tables, figures, formulas, book overviews, and Gemini prose synthesis are active.`
        );
      } else {
        showRuntime(
          "ready",
          "unconfigured",
          "Local ready · LLM off",
          "Local reasoning (definitions, overviews, tables, figures, decision trees, and 29 formulas) is ready. Set GEMINI_API_KEY and GEMINI_MODEL to enable open-ended LLM synthesis.",
          "Local reasoning is active (definitions, book/chapter overviews, tables, figures, decision trees, and calculations). Open-ended prose synthesis requires GEMINI_API_KEY and GEMINI_MODEL."
        );
      }
    })
    .catch(() => showRuntime(
      "error",
      "unavailable",
      "Workspace unavailable",
      "Check that the verified corpus and vector index are built.",
      "The local retrieval workspace could not be reached. Verify that the FastAPI server and index are running."
    ))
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
    image.title = "Click to zoom figure";
    const actions = make("div", "figure-actions");
    const zoom = action("Zoom figure", "zoom-button", () => openLightbox(path, title, figure.caption, zoom));
    image.addEventListener("click", () => openLightbox(path, title, figure.caption, zoom));
    const full = make("a", "expand-figure", "Open full crop ↗");
    full.href = path;
    full.target = "_blank";
    full.rel = "noopener noreferrer";
    actions.append(zoom, full);
    image.addEventListener("error", () => {
      image.replaceWith(make("p", "error-text", "The verified figure crop is unavailable."));
      actions.remove();
    }, {once: true});
    target.append(image, actions, make("p", "source-caption", figure.caption));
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

/**
 * Safely render structured plain text into clean typography using textContent only.
 * Never parses HTML, keeping XSS payloads inert as literal text.
 */
function renderAnswerBody(text, sources) {
  const container = make("div", "answer-text");
  const isFormula = sources.length > 0 && sources.every((s) => s.type === "formula");
  const bengali = /[\u0985-\u09b9]/.test(text);
  if (bengali) container.lang = "bn";
  if (isFormula && /(?:=|≈)/.test(text)) {
    const split = bengali ? text.indexOf("\n\n") : -1;
    if (split >= 0) container.append(make("p", "answer-paragraph", text.slice(0, split)));
    container.append(make("div", "answer-math", split >= 0 ? text.slice(split + 2) : text));
    return container;
  }

  const blocks = text.split(/\n{2,}/);
  for (const block of blocks) {
    const lines = block.split("\n").map((line) => line.trim()).filter(Boolean);
    if (!lines.length) continue;

    // Bullet list block
    if (lines.every((line) => /^[•\-]\s+/.test(line))) {
      const list = make("ul", "answer-list");
      for (const line of lines) {
        list.append(make("li", "", line.replace(/^[•\-]\s+/, "")));
      }
      container.append(list);
      continue;
    }

    // Heading + body inside a single block (e.g., "Definition 1.1.1 — Machine learning\n...")
    if (lines.length >= 2 && (
      /^(?:Definition|Chapter|Appendix|Machine Learning Essentials|Structure & Topics|Prerequisites)\b/.test(lines[0])
      && lines[0].length <= 90
    )) {
      container.append(make("h4", "answer-heading", lines[0]));
      const rest = lines.slice(1);
      if (rest.every((line) => /^[•\-]\s+/.test(line))) {
        const list = make("ul", "answer-list");
        for (const line of rest) list.append(make("li", "", line.replace(/^[•\-]\s+/, "")));
        container.append(list);
      } else {
        container.append(make("p", "answer-paragraph", rest.join("\n")));
      }
      continue;
    }

    // Standalone short heading block
    if (lines.length === 1 && lines[0].length <= 75 && /^(?:Machine Learning Essentials —|Chapter [1-9] —|Appendix —|Structure & Topics|Prerequisites)/.test(lines[0])) {
      container.append(make("h4", "answer-heading", lines[0]));
      continue;
    }

    container.append(make("p", "answer-paragraph", lines.join("\n")));
  }
  return container;
}

function appendAssistant(turn) {
  const message = make("div", "assistant-message");
  const icon = make("span", "brand-mark assistant-mark");
  icon.setAttribute("aria-hidden", "true");
  icon.append(make("i"));
  const content = make("div", "assistant-content");
  const header = make("div", "assistant-header");
  const name = make("h3", "assistant-name", "DocIntel AI");
  header.append(name);
  const pane = make("div");
  content.append(header, pane);
  message.append(icon, content);
  turn.append(message);
  return {pane, header};
}

function displayAnswer(slot, result) {
  const {pane, header} = slot;
  const oldBadge = header.querySelector(".abstention-badge");
  if (oldBadge) oldBadge.remove();
  if (!result.sources.length && /^(?:I don't know|আমি জানি না)/i.test(result.answer)) {
    const bengali = result.answer.startsWith("আমি জানি না");
    header.append(make("span", "abstention-badge", bengali ? "বইটিতে নেই" : "Not in reference book"));
  }

  const body = renderAnswerBody(result.answer, result.sources);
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
    button.title = `${source.section} (PDF p. ${source.page})`;
    tools.append(button);
  }
  pane.replaceChildren(body, tools);
  if (result.sources.length && !evidence.hidden && !overlayEvidence.matches) {
    selectSource(result.sources, 0);
  } else if (!result.sources.length && currentSources.length) {
    clearEvidence();
  }
}

function friendlyError(code, detail, language) {
  if (language === "bn" && [502, 503, 504].includes(code) && /[\u0985-\u09b9]/.test(detail)) {
    return {text: detail, providerNotice: code === 503 || code === 504, language: "bn"};
  }
  if (code === 503 && /configured Gemini provider/.test(detail)) {
    return {
      text: "This question needs Gemini synthesis. Configure GEMINI_API_KEY and GEMINI_MODEL in .env, restart the server, and retry. Local definitions, book/chapter overviews, tables, figures, and calculations work without an API key.",
      providerNotice: true,
    };
  }
  if (code === 503 && /rate.limit/i.test(detail)) {
    return {text: "Gemini is rate-limiting requests. Wait a moment, then retry.", providerNotice: true};
  }
  if (code === 503 && /credentials|configured model/.test(detail)) {
    return {text: "Gemini rejected the configured credentials or model. Check the local configuration, then retry.", providerNotice: true};
  }
  if (code === 503) {
    return {text: "The workspace or answer provider is temporarily unavailable. Check the local service and retry.", providerNotice: true};
  }
  if (code === 504) return {text: "The answer provider timed out. Try again.", providerNotice: true};
  if (code === 502) return {text: "The provider response could not be verified against the book. Try again or ask a more specific question.", providerNotice: false};
  if (code === 413) return {text: "The question is too long (maximum 1,500 characters). Shorten it and try again.", providerNotice: false};
  if (code === 400 || code === 422) return {text: "Enter a valid non-empty question about the reference book.", providerNotice: false};
  return {text: "The request failed. Check your connection to the local service, then try again.", providerNotice: false};
}

async function submitQuestion(question, existingSlot = null) {
  question = question.trim();
  if (pending || !question) return;
  if (!existingSlot) {
    const turn = make("article", "turn");
    const userMessage = make("p", "user-message", question);
    if (/[\u0985-\u09b9]/.test(question)) userMessage.lang = "bn";
    userMessage.setAttribute("aria-label", "Your question");
    turn.append(userMessage);
    get("welcome").hidden = true;
    get("messages").append(turn);
    existingSlot = appendAssistant(turn);
    input.value = "";
    turnCount += 1;
    updateSessionCount();
  }
  const request = new AbortController();
  pending = request;
  const label = make("p", "loading-text", "Searching the reference…");
  label.setAttribute("role", "status");
  existingSlot.pane.replaceChildren(label);
  syncComposer();
  latestMessage();

  let failure = null;
  try {
    const res = await fetch("/ask", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({question}),
      signal: request.signal
    });
    const payload = await res.json();
    if (pending !== request) return;
    if (!res.ok) failure = friendlyError(res.status, String(payload.detail ?? ""), res.headers.get("X-DocIntel-Response-Language"));
    else if (typeof payload.answer !== "string" || !Array.isArray(payload.sources)) failure = friendlyError(500, "");
    else displayAnswer(existingSlot, payload);
  } catch {
    if (!request.signal.aborted) failure = friendlyError(0, "");
  } finally {
    if (pending === request) {
      pending = null;
      if (failure) {
        const alert = make("p", failure.providerNotice ? "error-text provider-notice" : "error-text", failure.text);
        alert.setAttribute("role", "alert");
        if (failure.language) alert.lang = failure.language;
        existingSlot.pane.replaceChildren(
          alert,
          action(failure.language === "bn" ? "আবার চেষ্টা করুন" : "Retry", "retry-button",
                 () => submitQuestion(question, existingSlot))
        );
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
  closeLightbox();
  input.value = "";
  get("messages").replaceChildren();
  get("welcome").hidden = false;
  turnCount = 0;
  updateSessionCount();
  clearEvidence();
  syncComposer();
  input.focus();
});

evidence.hidden = overlayEvidence.matches;
updatePanels();
updateSessionCount();
syncComposer();
checkRuntime();
