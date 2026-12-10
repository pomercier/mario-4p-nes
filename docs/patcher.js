"use strict";

const input = document.querySelector("#rom-file");
const choose = document.querySelector("#choose");
const dropZone = document.querySelector("#drop-zone");
const status = document.querySelector("#status");
const download = document.querySelector("#download");
let busy = false;

async function sha256(bytes) {
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  return Array.from(hash, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

function showStatus(message, state = "") {
  status.textContent = message;
  status.dataset.state = state;
}

async function fetchDistributionFile(path, error) {
  try {
    const response = await fetch(path, { credentials: "omit", redirect: "error", cache: "no-cache" });
    if (response.ok) return response;
  } catch {
    throw new Error(error);
  }
  throw new Error(error);
}

async function loadManifest() {
  const response = await fetchDistributionFile("./release-manifest.json", "The release manifest is unavailable.");
  const manifest = await response.json();
  const entries = [manifest?.original, manifest?.patch, manifest?.output];
  if (!entries.every((entry) => Number.isSafeInteger(entry?.size) && entry.size > 0 &&
      /^[a-f0-9]{64}$/.test(entry.sha256)) ||
      manifest.patch.name !== "Mario_4P.xdelta" || manifest.output.name !== "Mario_4P.nes") {
    throw new Error("The release manifest is invalid.");
  }
  return manifest;
}

async function convert(files) {
  if (busy || !files.length || !globalThis.crypto?.subtle) return;
  if (download.hasAttribute("href")) {
    URL.revokeObjectURL(download.href);
    download.removeAttribute("href");
  }
  download.hidden = true;
  if (files.length !== 1) {
    showStatus("Choose one original ROM at a time.", "error");
    return;
  }

  busy = true;
  choose.disabled = true;
  dropZone.setAttribute("aria-busy", "true");
  try {
    showStatus("Checking the original ROM…");
    const manifest = await loadManifest();
    const file = files[0];
    const original = file.size === manifest.original.size ? await file.arrayBuffer() : null;
    if (!original || await sha256(original) !== manifest.original.sha256) {
      showStatus("Incompatible ROM. Choose an unmodified Super Mario Bros. (USA) (Rev 1) iNES ROM with the expected SHA-256.", "error");
      return;
    }

    showStatus("Loading the Mario 4P patch…");
    const response = await fetchDistributionFile(`./${manifest.patch.name}`, "The public patch is unavailable.");
    const patch = await response.arrayBuffer();
    if (patch.byteLength !== manifest.patch.size || await sha256(patch) !== manifest.patch.sha256) {
      throw new Error("The patch failed its integrity check.");
    }
    showStatus("Converting your ROM…");
    // SHA-256 validates all output bytes, including the VCDIFF windows.
    const output = VCDIFF.fromFile(new BinFile(patch)).apply(new BinFile(original), false)._u8array;
    if (output.byteLength !== manifest.output.size || await sha256(output) !== manifest.output.sha256) {
      throw new Error("The converted ROM failed its SHA-256 check.");
    }
    download.href = URL.createObjectURL(new Blob([output], { type: "application/octet-stream" }));
    download.hidden = false;
    showStatus("Mario_4P.nes verified and ready to download.", "success");
  } catch (error) {
    showStatus(`Conversion failed. ${error.message}`, "error");
  } finally {
    busy = false;
    choose.disabled = false;
    dropZone.removeAttribute("aria-busy");
  }
}

if (globalThis.crypto?.subtle) {
  choose.disabled = false;
  choose.addEventListener("click", () => input.click());
  input.addEventListener("change", () => {
    void convert(Array.from(input.files));
    input.value = "";
  });
} else {
  showStatus("Open this patcher over HTTPS or localhost to verify your ROM.", "error");
}

for (const eventType of ["dragenter", "dragover", "dragleave", "drop"]) {
  dropZone.addEventListener(eventType, (event) => {
    event.preventDefault();
    const hovering = event.type === "dragenter" || event.type === "dragover";
    dropZone.classList.toggle("dragging", hovering);
    if (event.type === "drop") void convert(event.dataTransfer.files);
  });
}
