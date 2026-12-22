const region = document.querySelector("#account-comparison");
const pair = document.querySelector("#comparison-pair");
const status = document.querySelector("#comparison-status");
const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 2 });
const readable = (value) => value.replaceAll("_", " ").toLowerCase().replace(/^./, (first) => first.toUpperCase());

function validSnapshot(snapshot) {
  const rows = snapshot?.accounts;
  return snapshot?.schema_version === 1
    && snapshot.source?.kind === "synthetic_demo"
    && snapshot.source?.relation === "marts.mart_account_health"
    && snapshot.source?.currency === "USD"
    && Array.isArray(rows) && rows.length >= 2
    && rows.every((a) => a && [a.account_name, a.health_tier, a.primary_risk_driver].every((v) => typeof v === "string" && v.trim())
      && Number.isInteger(a.health_score) && Number.isFinite(a.outstanding_amount))
    && new Set(rows.map((a) => a.account_name)).size === rows.length;
}

function card(rows, label, id) {
  const container = document.createElement("div");
  container.className = "comparison-item";
  const caption = document.createElement("label");
  caption.htmlFor = id;
  caption.textContent = label;
  const select = document.createElement("select");
  select.id = id;
  rows.forEach((row, index) => select.add(new Option(row.account_name, String(index))));
  const facts = document.createElement("dl");
  const values = ["Queue position", "Health score", "Tier", "Primary driver", "Balance due"].map((name) => {
    const entry = document.createElement("div");
    const term = document.createElement("dt");
    term.textContent = name;
    const value = document.createElement("dd");
    entry.append(term, value);
    facts.append(entry);
    return value;
  });
  container.append(caption, select, facts);
  return {
    container, select,
    render(otherIndex) {
      // Keep the order published by the mart; never score or sort accounts here.
      const i = select.selectedIndex;
      const row = rows[i];
      const cells = [`#${i+1} of ${rows.length}`, String(row.health_score), readable(row.health_tier),
        readable(row.primary_risk_driver), usd.format(row.outstanding_amount)];
      values.forEach((value, index) => { value.textContent = cells[index]; });
      Array.from(select.options).forEach((opt, index) => { opt.disabled = index === otherIndex; });
    },
  };
}

async function loadComparison() {
  region.setAttribute("aria-busy", "true");
  status.textContent = "Loading the comparison…";
  try {
    const response = await fetch("./data/account-health.json");
    if (!response.ok) throw new Error("snapshot unavailable");
    const snapshot = await response.json();
    if (!validSnapshot(snapshot)) throw new Error("unexpected snapshot");
    const rows = snapshot.accounts;
    const left = card(rows, "First account", "first-account");
    const right = card(rows, "Compare with", "second-account");
    right.select.selectedIndex = 1;
    function update() {
      left.render(right.select.selectedIndex);
      right.render(left.select.selectedIndex);
      status.textContent = `Comparing ${rows[left.select.selectedIndex].account_name} and ${rows[right.select.selectedIndex].account_name}.`;
    }
    left.select.addEventListener("change", update);
    right.select.addEventListener("change", update);
    pair.replaceChildren(left.container, right.container);
    pair.hidden = false;
    update();
  } catch {
    status.textContent = "The comparison snapshot could not be loaded. The dashboard capture below is still available.";
    pair.hidden = true;
  } finally {
    region.removeAttribute("aria-busy");
  }
}

loadComparison();
