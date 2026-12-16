import {
  createMovement, currentToken, identity, listOrders, listSkus, loadSku, openLogin,
} from "./api.js";

const page = document.body.dataset.page;
const status = document.querySelector("#status");
const error = document.querySelector("#error");
const content = document.querySelector("#inventory-content");
const signOut = document.querySelector("#sign-out");
const warehouseNames = { LA: "Los Angeles", ZGZ: "Zaragoza" };
const dateTime = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" });

function message(element, value) {
  element.textContent = value;
  element.hidden = !value;
}

function cell(row, value, tag = "td") {
  const element = document.createElement(tag);
  if (tag === "th") element.scope = "row";
  if (value instanceof Node) element.append(value);
  else element.textContent = value;
  row.append(element);
  return element;
}

function badge(text, className = "") {
  const indicator = document.createElement("span");
  indicator.className = `badge ${className}`;
  indicator.textContent = text;
  return indicator;
}

async function renderProducts() {
  const records = await listSkus();
  const rows = document.querySelector("#rows");
  for (const sku of records) {
    const row = document.createElement("tr");
    const heading = cell(row, sku.name, "th");
    heading.className = "sku-name-cell";
    const code = document.createElement("small");
    code.className = "sku-name";
    code.textContent = sku.sku;
    heading.append(code);
    cell(row, sku.client_name);
    cell(row, sku.category);
    cell(row, warehouseNames[sku.warehouse]);
    // Empty = 0 units, low = 1–9 units, healthy = 10 or more units.
    const level = sku.current_stock === 0 ? "empty" : sku.current_stock < 10 ? "low" : "healthy";
    const stock = badge(`${sku.current_stock} · ${level}`, "stock-indicator");
    stock.dataset.level = level;
    cell(row, stock);
    const actions = cell(row, "");
    actions.className = "inventory-actions";
    for (const [direction, label] of [["inbound", "Stock entry"], ["outbound", "Stock exit"]]) {
      const link = document.createElement("a");
      link.href = `/backoffice/inventory/orders/${direction}/?sku=${sku.id}`;
      link.textContent = label;
      link.setAttribute("aria-label", `${label} for ${sku.name} in ${warehouseNames[sku.warehouse]}`);
      actions.append(link);
    }
    rows.append(row);
  }
  message(status, records.length ? "" : "No SKUs are registered yet.");
}

async function renderHistory() {
  const orders = await listOrders();
  const rows = document.querySelector("#rows");
  for (const order of orders) {
    const row = document.createElement("tr");
    const inbound = order.order_type === "inbound";
    cell(row, order.sku.name, "th");
    cell(row, badge(inbound ? "Stock entry" : `Stock exit · ${order.exit_type}`,
      inbound ? "" : "movement-outbound"));
    cell(row, warehouseNames[order.warehouse]);
    cell(row, order.quantity);
    const created = document.createElement("time");
    created.dateTime = order.created_at;
    created.textContent = dateTime.format(new Date(order.created_at));
    cell(row, created);
    cell(row, order.user_uuid).className = "inventory-uuid";
    cell(row, order.reference || order.tracking_number || "—");
    rows.append(row);
  }
  message(status, orders.length ? "" : "No stock movements have been recorded.");
}

async function renderForm() {
  const catalog = await listSkus();
  if (!catalog.length) {
    message(status, "No SKUs are registered yet.");
    return;
  }
  const byId = new Map(catalog.map((sku) => [String(sku.id), sku]));
  const form = document.querySelector("form");
  const selector = form.querySelector("#sku");
  const quantity = form.querySelector("#quantity");
  const button = form.querySelector("button");
  const warehouse = form.querySelector("#warehouse");
  const outbound = page === "outbound";
  const available = form.querySelector("#available");
  const fieldError = form.querySelector("#quantity-error");
  const type = form.querySelector("#exit-type");
  const tracking = form.querySelector("#tracking");
  let currentStock = null;
  let selectionVersion = 0;
  let submitting = false;

  for (const sku of catalog) {
    selector.add(new Option(`${sku.name} (${sku.sku} · ${warehouseNames[sku.warehouse]})`, sku.id));
  }
  const initial = new URLSearchParams(location.search).get("sku");
  if (byId.has(initial)) selector.value = initial;

  function validateQuantity() {
    const exceeds = outbound && currentStock !== null && quantity.valueAsNumber > currentStock;
    button.disabled = submitting || !selector.value || (outbound && currentStock === null) || exceeds;
    if (outbound) {
      message(fieldError, exceeds ? `Only ${currentStock} units are available in this warehouse.` : "");
      quantity.setAttribute("aria-invalid", String(exceeds));
    }
    return !exceeds;
  }

  async function selectSku({ preserveError = false } = {}) {
    const version = ++selectionVersion;
    const selected = byId.get(selector.value);
    message(warehouse, selected ? `Warehouse: ${warehouseNames[selected.warehouse]}` : "");
    if (!outbound) {
      validateQuantity();
      return;
    }
    currentStock = null;
    quantity.disabled = true;
    button.disabled = true;
    if (!preserveError) {
      message(fieldError, "");
      quantity.setAttribute("aria-invalid", "false");
    }
    if (!selected) {
      message(available, "Choose a SKU to check available stock.");
      return;
    }
    message(available, "Checking available stock…");
    try {
      const record = await loadSku(selected.id);
      if (version !== selectionVersion) return;
      currentStock = record.current_stock;
      message(available, `${currentStock} units available in ${warehouseNames[record.warehouse]}.`);
      quantity.disabled = false;
      if (!preserveError) validateQuantity();
      else button.disabled = true;
    } catch (failure) {
      if (version !== selectionVersion) return;
      message(available, "Available stock could not be loaded.");
      if (!preserveError) message(fieldError, failure.message);
    }
  }

  function syncTracking() {
    const isDispatch = type.value === "dispatch";
    form.querySelector("#tracking-field").hidden = !isDispatch;
    tracking.required = isDispatch;
    tracking.disabled = !isDispatch;
    if (!isDispatch) tracking.value = "";
  }

  selector.addEventListener("change", () => {
    message(status, "");
    message(error, "");
    void selectSku();
  });
  quantity.addEventListener("input", validateQuantity);
  if (outbound) {
    type.addEventListener("change", syncTracking);
    syncTracking();
  }
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const sku = byId.get(selector.value);
    if (submitting || !sku || (outbound && currentStock === null) || !validateQuantity()) return;
    const payload = { sku_id: sku.id, warehouse: sku.warehouse, quantity: quantity.valueAsNumber };
    if (outbound) {
      payload.exit_type = type.value;
      payload.tracking_number = type.value === "dispatch" ? tracking.value.trim() : null;
    } else {
      payload.reference = form.querySelector("#reference").value.trim();
    }
    submitting = true;
    for (const control of form.elements) control.disabled = true;
    message(status, "");
    message(error, "");
    let rejected = false;
    try {
      await createMovement(page, payload);
      form.reset();
      message(status, outbound ? "Stock exit recorded." : "Stock entry recorded.");
    } catch (failure) {
      rejected = outbound && failure.status === 400;
      if (rejected) {
        message(fieldError, failure.message);
        quantity.setAttribute("aria-invalid", "true");
      } else if (failure.status !== 401) {
        message(error, failure.message);
      }
    } finally {
      submitting = false;
      for (const control of form.elements) control.disabled = false;
      if (outbound) syncTracking();
      await selectSku({ preserveError: rejected });
    }
  });
  form.hidden = false;
  message(status, "");
  await selectSku();
}

const openingToken = currentToken();
signOut.addEventListener("click", () => openLogin(currentToken(), false));
window.addEventListener("storage", (event) => {
  if ((event.key === "trackflow.accessToken" || event.key === null) && currentToken() !== openingToken) {
    content.hidden = true;
    location.reload();
  }
});

try {
  await identity();
  signOut.hidden = false;
  message(status, "Loading inventory…");
  const render = { products: renderProducts, history: renderHistory, inbound: renderForm, outbound: renderForm };
  await render[page]();
  content.hidden = false;
} catch (failure) {
  message(status, "");
  if (failure.status !== 401) message(error, failure.message);
}
