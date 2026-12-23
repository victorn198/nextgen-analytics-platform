const views = {
  "account-health": {
    kicker: "Operational priority",
    title: "Account Health",
    tag: "Multi-source watchlist",
    image: "assets/gallery/desktop-account-health.png",
    alt: "Account Health dashboard watchlist combining CRM, billing, support, and ecommerce signals",
    question: "Who needs follow-up first?",
    copy: "The simulated CRM, billing and support feeds are combined with retail activity to explain which account needs attention first.",
    facts: [["Decision", "Prioritize owner follow-up"], ["Signals", "Risk tier, balance, tickets"], ["Output", "Explainable watchlist"]],
  },
  "sales-overview": {
    kicker: "Revenue decision",
    title: "Sales Overview",
    tag: "Revenue and concentration",
    image: "assets/gallery/desktop-sales-overview.png",
    alt: "Sales Overview with revenue trends and category Pareto analysis",
    question: "Where is revenue concentrated?",
    copy: "Revenue, order volume, average ticket, and Pareto concentration appear together for a faster commercial read.",
    facts: [["Decision", "Focus the revenue mix"], ["Signals", "Net sales, orders, category share"], ["Output", "Pareto drilldown"]],
  },
  "source-health": {
    kicker: "Data reliability",
    title: "Source Health",
    tag: "Governed ingestion",
    image: "assets/gallery/desktop-source-health.png",
    alt: "Source Health showing registered loads, duplicate checks, and null profiling",
    question: "Can this source support BI?",
    copy: "Load metadata, duplicate-key checks, and null profiling are visible before the data is promoted into analytics models.",
    facts: [["Decision", "Promote or repair a source"], ["Signals", "Loads, duplicates, nulls"], ["Output", "Source reliability view"]],
  },
  "predictive-outlook": {
    kicker: "Forward view",
    title: "Predictive Outlook",
    tag: "Scenario comparison",
    image: "assets/gallery/desktop-predictive-outlook.png",
    alt: "Predictive Outlook showing forecast scenarios and next-step watchlist",
    question: "What changes under each scenario?",
    copy: "Base, conservative, and upside scenarios translate the warehouse signals into a concrete next-step watchlist.",
    facts: [["Decision", "Plan the next commercial move"], ["Signals", "Forecast range, category shift"], ["Output", "Scenario watchlist"]],
  },
};

const image = document.querySelector("#demo-image");
const kicker = document.querySelector("#view-kicker");
const title = document.querySelector("#view-title");
const tag = document.querySelector("#view-tag");
const contextTitle = document.querySelector("#context-title");
const contextCopy = document.querySelector("#context-copy");
const contextFacts = document.querySelector("#context-facts");
const buttons = Array.from(document.querySelectorAll("[data-view]"));
const tablist = document.querySelector(".view-list");
const panel = document.querySelector("#view-panel");
const fullCapture = document.querySelector("#full-capture");
const comparison = document.querySelector("#account-comparison");
const compactLayout = window.matchMedia("(max-width: 720px)");

function syncOrientation() {
  tablist.setAttribute("aria-orientation", compactLayout.matches ? "horizontal" : "vertical");
}
syncOrientation();
compactLayout.addEventListener("change", syncOrientation);

function renderFacts(facts) {
  contextFacts.replaceChildren(...facts.map(([label, value]) => {
    const row = document.createElement("div");
    const term = document.createElement("dt");
    const description = document.createElement("dd");
    term.textContent = label;
    description.textContent = value;
    row.append(term, description);
    return row;
  }));
}

function selectView(key) {
  const view = views[key];
  if (!view) return;

  comparison.hidden = key !== "account-health";
  document.querySelector("#metric-rules").href = "business-rules.html#" + key;
  image.src = view.image;
  fullCapture.href = view.image;
  panel.setAttribute("aria-labelledby", "tab-" + key);
  image.alt = view.alt;
  kicker.textContent = view.kicker;
  title.textContent = view.title;
  tag.textContent = view.tag;
  contextTitle.textContent = view.question;
  contextCopy.textContent = view.copy;
  renderFacts(view.facts);

  buttons.forEach((button) => {
    const active = button.dataset.view === key;
    button.classList.toggle("is-active", active);
    button.tabIndex = active ? 0 : -1;
    button.setAttribute("aria-selected", String(active));
  });
}

buttons.forEach((button) => {
  button.addEventListener("click", () => selectView(button.dataset.view));
});


// Use one Tab stop for the view selector. Once a tab has focus, arrows
// switch views; Home and End reach the first and last capture directly.
tablist.addEventListener("keydown", (event) => {
  const current = buttons.indexOf(event.target);
  if (current < 0) return;
  const horizontal = tablist.getAttribute("aria-orientation") === "horizontal";
  let next;
  if (event.key === "Home") next = 0;
  else if (event.key === "End") next = buttons.length - 1;
  else if (event.key === (horizontal ? "ArrowRight" : "ArrowDown")) next = (current + 1) % buttons.length;
  else if (event.key === (horizontal ? "ArrowLeft" : "ArrowUp")) next = (current + buttons.length - 1) % buttons.length;
  else return;
  event.preventDefault();
  selectView(buttons[next].dataset.view);
  buttons[next].focus();
});
