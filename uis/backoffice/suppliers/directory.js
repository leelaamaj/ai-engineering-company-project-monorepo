import { fetchResponse, readJson, requestMessage } from "../api.js";

const categoryLabels = {
  carrier_last_mile: "Last-mile carriers",
  carrier_international: "International carriers",
  warehouse_supplies: "Warehouse supplies",
  packaging_materials: "Packaging materials",
  reverse_logistics: "Reverse logistics",
  fleet_maintenance: "Fleet maintenance",
  it_and_wms_software: "IT and WMS software",
  cleaning_and_facilities: "Cleaning and facilities",
};
const currencies = { USA: "USD", Spain: "EUR" };

const countryFilter = document.querySelector("#country-filter");
const categoryFilter = document.querySelector("#category-filter");
const categories = document.querySelector("#create-categories");
const rows = document.querySelector("#supplier-rows");
const count = document.querySelector("#supplier-count");
const emptyState = document.querySelector("#empty-state");
const directoryError = document.querySelector("#directory-error");
const retrySuppliers = document.querySelector("#retry-suppliers");
const confirmation = document.querySelector("#confirmation");
const createDialog = document.querySelector("#create-dialog");
const createForm = document.querySelector("#create-form");
const createError = document.querySelector("#create-error");
const rateDialog = document.querySelector("#rate-dialog");
const rateForm = document.querySelector("#rate-form");
const rateError = document.querySelector("#rate-error");
let editingSupplier;
let pendingList;

function showMessage(element, message = "") {
  element.textContent = message;
  element.hidden = !message;
}

function isSupplier(data) {
  return Number.isSafeInteger(data?.id) && typeof data.name === "string"
    && (data.currency == null || /^[A-Z]{3}$/.test(data.currency))
    && (data.categories == null || (Array.isArray(data.categories)
      && data.categories.every((category) => typeof category === "string")))
    && (data.status === "active" || data.status === "suspended");
}

async function request(path, { method = "GET", payload, signal } = {}) {
  const response = await fetchResponse(path, {
    method,
    signal,
    headers: payload ? { "Content-Type": "application/json" } : undefined,
    body: payload ? JSON.stringify(payload) : undefined,
  });
  return readJson(response, method === "GET"
    ? (data) => Array.isArray(data) && data.every(isSupplier)
    : isSupplier);
}

function cell(text, tag = "td") {
  const element = document.createElement(tag);
  element.textContent = text;
  return element;
}

function action(text, supplier, handler) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = text;
  button.setAttribute("aria-label", text + " for " + supplier.name);
  button.addEventListener("click", () => handler(supplier, button));
  return button;
}

function supplierRow(supplier) {
  const row = document.createElement("tr");
  row.dataset.supplierId = supplier.id;
  const name = cell(supplier.name, "th");
  name.scope = "row";
  const categoryCell = cell((supplier.categories ?? []).map((key) => categoryLabels[key] ?? "Unknown category").join(" · ") || "Unavailable");
  categoryCell.className = "categories";
  const amount = cell(Number.isFinite(supplier.rate_per_shipment) && supplier.currency ? new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: supplier.currency,
    currencyDisplay: "code",
    maximumFractionDigits: 20,
  }).format(supplier.rate_per_shipment) : "Unavailable");
  amount.className = "amount";
  const updatedAt = new Date(supplier.updated_at ?? "");
  if (Number.isFinite(updatedAt.valueOf())) amount.title = "Last rate update: " + updatedAt.toLocaleString();

  const suspended = supplier.status === "suspended";
  const status = cell("");
  const badge = cell(suspended ? "Suspended" : "Active", "span");
  badge.className = suspended ? "badge suspended" : "badge";
  status.append(badge);

  const actions = cell("");
  const controls = document.createElement("div");
  controls.className = "row-actions";
  const edit = action("Edit rate", supplier, openRate);
  edit.dataset.action = "rate";
  const changeStatus = action(suspended ? "Reactivate" : "Suspend", supplier, updateStatus);
  changeStatus.dataset.action = "status";
  controls.append(edit, changeStatus);
  actions.append(controls);
  row.append(name, cell(supplier.country ?? "Unavailable"), categoryCell, amount, status, actions);
  return row;
}

async function loadSuppliers() {
  pendingList?.abort();
  const controller = new AbortController();
  pendingList = controller;
  const params = new URLSearchParams();
  if (countryFilter.value) params.set("country", countryFilter.value);
  if (categoryFilter.value) params.set("category", categoryFilter.value);

  showMessage(directoryError);
  retrySuppliers.hidden = true;
  emptyState.hidden = true;
  rows.setAttribute("aria-busy", "true");
  count.textContent = "Loading suppliers…";
  let suppliers;
  try {
    suppliers = await request("/suppliers?" + params, { signal: controller.signal });
  } catch (error) {
    if (controller.signal.aborted) return;
    rows.replaceChildren();
    count.textContent = "Suppliers unavailable";
    showMessage(directoryError, requestMessage(error, "Could not load suppliers. Try loading them again."));
    retrySuppliers.hidden = false;
    return;
  } finally {
    if (pendingList === controller) {
      pendingList = undefined;
      rows.removeAttribute("aria-busy");
    }
  }
  if (controller.signal.aborted) return;

  const focused = rows.contains(document.activeElement) ? document.activeElement : null;
  const supplierId = focused?.closest("tr")?.dataset.supplierId;
  const actionName = focused?.dataset.action;
  rows.replaceChildren(...suppliers.map(supplierRow));
  if (supplierId && actionName) {
    const replacement = rows.querySelector(
      '[data-supplier-id="' + supplierId + '"] [data-action="' + actionName + '"]'
    );
    (replacement ?? countryFilter).focus();
  }
  emptyState.hidden = suppliers.length !== 0;
  count.textContent = suppliers.length + (suppliers.length === 1 ? " supplier" : " suppliers");
}

async function save(path, method, payload, successMessage) {
  const updated = await request(path, { method, payload });
  showMessage(confirmation, successMessage(updated));
  return updated;
}

function setFormBusy(form, busy, label) {
  const submit = form.querySelector("button[type='submit']");
  submit.dataset.idleLabel ??= submit.textContent;
  submit.textContent = busy ? label : submit.dataset.idleLabel;
  form.setAttribute("aria-busy", String(busy));
  form.querySelectorAll("button").forEach((button) => { button.disabled = busy; });
}

function openRate(supplier) {
  editingSupplier = supplier;
  rateForm.elements.rate_per_shipment.value = supplier.rate_per_shipment;
  rateForm.elements.rate_per_shipment.setCustomValidity("");
  document.querySelector("#rate-supplier").textContent = supplier.name + " · " + supplier.currency;
  showMessage(rateError);
  rateDialog.showModal();
}

async function updateStatus(supplier, button) {
  const status = supplier.status === "active" ? "suspended" : "active";
  const idleLabel = button.textContent;
  button.disabled = true;
  button.setAttribute("aria-busy", "true");
  button.textContent = "Updating status…";
  showMessage(directoryError);
  showMessage(confirmation);
  try {
    await save("/suppliers/" + supplier.id + "/status", "PATCH", { status },
      (updated) => updated.name + (updated.status === "active" ? " reactivated." : " suspended."));
  } catch (error) {
    showMessage(directoryError, requestMessage(error, "Could not update the status. Try the supplier action again."));
    return;
  } finally {
    button.disabled = false;
    button.removeAttribute("aria-busy");
    button.textContent = idleLabel;
  }
  button.focus();
  await loadSuppliers();
}

for (const [key, label] of Object.entries(categoryLabels)) {
  categoryFilter.add(new Option(label, key));
  const option = document.createElement("label");
  const checkbox = document.createElement("input");
  checkbox.type = "checkbox";
  checkbox.name = "categories";
  checkbox.value = key;
  option.append(checkbox, label);
  categories.append(option);
}

const categoryInputs = Array.from(categories.querySelectorAll("input"));
function checkCategories() {
  categoryInputs[0].setCustomValidity(
    categoryInputs.some((input) => input.checked) ? "" : "Select at least one category."
  );
}

categories.addEventListener("change", checkCategories);
createForm.elements.country.addEventListener("change", (event) => {
  createForm.elements.currency.value = currencies[event.target.value] || "";
});
createForm.elements.name.addEventListener("input", (event) => {
  const input = event.target;
  input.setCustomValidity(input.value && !input.value.trim() ? "Enter a supplier name." : "");
});
for (const form of [createForm, rateForm]) {
  form.elements.rate_per_shipment.addEventListener("input", (event) => {
    const input = event.target;
    input.setCustomValidity(input.value && input.valueAsNumber <= 0 ? "Enter a positive rate." : "");
  });
}
for (const dialog of [createDialog, rateDialog]) {
  dialog.querySelector("[data-close]").addEventListener("click", () => dialog.close());
  dialog.addEventListener("cancel", (event) => {
    if (dialog.querySelector("button[type='submit']").disabled) event.preventDefault();
  });
}

document.querySelector("#open-create").addEventListener("click", () => {
  createForm.reset();
  createForm.elements.name.setCustomValidity("");
  createForm.elements.rate_per_shipment.setCustomValidity("");
  checkCategories();
  showMessage(createError);
  createDialog.showModal();
});

createForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (createForm.getAttribute("aria-busy") === "true") return;
  const fields = new FormData(createForm);
  const payload = Object.fromEntries(fields);
  payload.name = payload.name.trim();
  payload.categories = fields.getAll("categories");
  payload.rate_per_shipment = createForm.elements.rate_per_shipment.valueAsNumber;
  for (const optional of ["service_zone", "contact_email", "notes"]) {
    if (!payload[optional]?.trim()) delete payload[optional];
  }

  showMessage(createError);
  showMessage(confirmation);
  setFormBusy(createForm, true, "Registering supplier…");
  try {
    await save("/suppliers", "POST", payload, (updated) => updated.name + " registered.");
  } catch (error) {
    showMessage(createError, requestMessage(error, "Could not register the supplier. Review the form and submit again."));
    return;
  } finally {
    setFormBusy(createForm, false);
  }
  createDialog.close();
  await loadSuppliers();
});

rateForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!editingSupplier || rateForm.getAttribute("aria-busy") === "true") return;
  showMessage(rateError);
  showMessage(confirmation);
  setFormBusy(rateForm, true, "Saving rate…");
  try {
    await save("/suppliers/" + editingSupplier.id + "/rate", "PATCH",
      { rate_per_shipment: rateForm.elements.rate_per_shipment.valueAsNumber },
      (updated) => "Rate updated for " + updated.name + ".");
  } catch (error) {
    showMessage(rateError, requestMessage(error, "Could not update the rate. Review the rate and submit again."));
    return;
  } finally {
    setFormBusy(rateForm, false);
  }
  rateDialog.close();
  await loadSuppliers();
});

for (const filter of [countryFilter, categoryFilter]) {
  filter.addEventListener("change", () => {
    showMessage(confirmation);
    loadSuppliers();
  });
}

retrySuppliers.addEventListener("click", loadSuppliers);
loadSuppliers();
