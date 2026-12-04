// Shim for scripts/altDropHint.ts
console.warn('[ComfyUI Notice] "scripts/altDropHint.js" is an internal module, not part of the public API. Future updates may break this import.');
export const showAltDropHint = window.comfyAPI.altDropHint.showAltDropHint;
export const markAltDropUsed = window.comfyAPI.altDropHint.markAltDropUsed;
