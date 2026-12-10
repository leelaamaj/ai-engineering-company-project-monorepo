import { fetchResponse, readJson, requestMessage } from "../api.js";

const form = document.querySelector("#upload");
const fileInput = document.querySelector("#file");
const analyzeButton = document.querySelector("#analyze");
const downloadButton = document.querySelector("#download");
const results = document.querySelector("#results");
const statusMessage = document.querySelector("#status");
const errorMessage = document.querySelector("#error");
const numberFormat = new Intl.NumberFormat("en-US");
const percentFormat = new Intl.NumberFormat("en-US", {
  style: "percent",
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

function showList(id, rows, denominator) {
  const items = rows.map(([label, count]) => {
    const item = document.createElement("li");
    const name = document.createElement("span");
    name.textContent = label;
    const value = document.createElement("strong");
    value.textContent = numberFormat.format(count);
    if (denominator !== undefined) {
      value.textContent += ` · ${percentFormat.format(denominator ? count / denominator : 0)}`;
    }
    item.append(name, value);
    return item;
  });
  document.getElementById(id).replaceChildren(...items);
}

function showSummary(summary) {
  for (const metric of ["total", "valid", "invalid"]) {
    document.getElementById(metric).textContent = numberFormat.format(summary[metric] ?? 0);
  }
  const { average = null, scored = 0, scores = {} } = summary.satisfaction ?? {};
  document.getElementById("average").textContent = !Number.isFinite(average) ? "Unavailable" : `${average.toFixed(2)} / 5`;
  document.getElementById("scored").textContent = `${numberFormat.format(scored ?? 0)} closed cases scored`;
  for (const key of ["categories", "statuses", "countries"]) {
    showList(key, Object.entries(summary[key] ?? {}), summary.valid);
  }
  showList("scores", Object.entries(scores ?? {}).map(([score, count]) => [`Score ${score}`, count]));
  document.getElementById("issue-note").textContent = summary.invalid
    ? "An invalid record may appear under more than one reason."
    : "No invalid records found.";
  showList("invalid-reasons", (summary.invalid_reasons ?? []).map(({ label, count }) => [label, count]));
  results.hidden = false;
}

function isCountMap(value) {
  return value == null || (typeof value === "object" && !Array.isArray(value)
    && Object.values(value).every(Number.isFinite));
}

function isSummary(summary) {
  const satisfaction = summary?.satisfaction;
  return Number.isFinite(summary?.total) && Number.isFinite(summary?.valid)
    && Number.isFinite(summary?.invalid)
    && [summary.categories, summary.statuses, summary.countries, satisfaction?.scores].every(isCountMap)
    && (satisfaction?.scored == null || Number.isFinite(satisfaction.scored))
    && (summary.invalid_reasons == null || (Array.isArray(summary.invalid_reasons)
      && summary.invalid_reasons.every((issue) => typeof issue?.label === "string" && Number.isFinite(issue.count))));
}

function setBusy(busy) {
  analyzeButton.disabled = busy;
  fileInput.disabled = busy;
  downloadButton.disabled = busy || results.hidden;
  form.setAttribute("aria-busy", String(busy));
}

async function analyzeFile(data) {
  const response = await fetchResponse("/api/incidents/analyze", { method: "POST", body: data }, {
    400: "The CSV could not be read. Choose a valid UTF-8 TrackFlow CSV and try again.",
    413: "This file is too large. Choose a CSV smaller than 512 MiB.",
  });
  return readJson(response, isSummary);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (analyzeButton.disabled) return;
  const data = new FormData(form);
  setBusy(true);
  errorMessage.textContent = "";
  statusMessage.textContent = "Uploading and analyzing the CSV…";
  let summary;
  try {
    summary = await analyzeFile(data);
  } catch (error) {
    statusMessage.textContent = results.hidden ? "" : "Showing the previous analysis.";
    errorMessage.textContent = requestMessage(error, "The CSV could not be analyzed. Choose a file and try again.");
    return;
  } finally {
    setBusy(false);
  }
  showSummary(summary);
  statusMessage.textContent = "Analysis complete.";
  downloadButton.disabled = false;
});

async function exportFile() {
  const response = await fetchResponse("/api/incidents/results/export", undefined, {
    404: "This report has expired. Analyze the CSV again before downloading.",
  });
  if (!response.headers.get("Content-Type")?.startsWith("text/csv")) {
    throw new Error("Unexpected export format");
  }
  return response.blob();
}

downloadButton.addEventListener("click", async () => {
  if (downloadButton.disabled) return;
  setBusy(true);
  errorMessage.textContent = "";
  statusMessage.textContent = "Preparing your download…";
  try {
    const url = URL.createObjectURL(await exportFile());
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "results.csv";
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    statusMessage.textContent = "Download started.";
  } catch (error) {
    statusMessage.textContent = "";
    errorMessage.textContent = requestMessage(error, "The report could not be downloaded. Try Download results CSV again.");
  } finally {
    setBusy(false);
  }
});
