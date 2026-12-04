// Shim for scripts/graphRestore.ts
console.warn('[ComfyUI Notice] "scripts/graphRestore.js" is an internal module, not part of the public API. Future updates may break this import.');
export const onGraphRestored = window.comfyAPI.graphRestore.onGraphRestored;
export const emitGraphRestored = window.comfyAPI.graphRestore.emitGraphRestored;
