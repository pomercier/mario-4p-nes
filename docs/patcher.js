"use strict";

const originalSize = 40976;
const patchSize = 36342;
const originalHash = "0b3d9e1f01ed1668205bab34d6c82b0e281456e137352e4f36a9b2cfa3b66dea";
const patchHash = "08c512ef8d7a1f3a04e93142c90d0e156c4e1b004a671eeab46f97ac00b74bd8";
const outputHash = "93d390a353e0f72a3226ee3e6febbdadcd7ce5e27d70ded3f7af69d920df31dd";
const input = document.querySelector("#rom-file");
const localPatch = document.querySelector("#patch-file");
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

async function loadPatch() {
  const file = localPatch.files[0];
  let bytes;
  if (file) {
    bytes = file.size === patchSize ? await file.arrayBuffer() : null;
  } else {
    const unavailable = "The public V70 patch is unavailable. Use a local V70 patch if you have one.";
    let response;
    try {
      response = await fetch("./Mario_4P.xdelta", {
        credentials: "omit",
        redirect: "error",
      });
    } catch {
      throw new Error(unavailable);
    }
    if (!response.ok) throw new Error(unavailable);
    bytes = await response.arrayBuffer();
  }
  if (!bytes || bytes.byteLength !== patchSize || await sha256(bytes) !== patchHash) {
    throw new Error("The V70 patch failed its integrity check.");
  }
  return bytes;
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
  localPatch.disabled = true;
  dropZone.setAttribute("aria-busy", "true");
  try {
    showStatus("Checking the original ROM…");
    const file = files[0];
    const original = file.size === originalSize ? await file.arrayBuffer() : null;
    if (!original || await sha256(original) !== originalHash) {
      showStatus("Incompatible ROM. Choose an unmodified Super Mario Bros. (World) iNES ROM with the expected SHA-256.", "error");
      return;
    }

    showStatus("Loading the V70 patch…");
    const patch = await loadPatch();
    showStatus("Converting your ROM…");
    // SHA-256 validates all output bytes, including the VCDIFF windows.
    const output = VCDIFF.fromFile(new BinFile(patch)).apply(new BinFile(original), false)._u8array;
    if (await sha256(output) !== outputHash) {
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
    localPatch.disabled = false;
    dropZone.removeAttribute("aria-busy");
  }
}

if (globalThis.crypto?.subtle) {
  choose.disabled = false;
  localPatch.disabled = false;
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
