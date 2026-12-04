// Shim for scripts/rootGraphDomWidgets.ts
console.warn('[ComfyUI Notice] "scripts/rootGraphDomWidgets.js" is an internal module, not part of the public API. Future updates may break this import.');
export const registerDomWidgets = window.comfyAPI.rootGraphDomWidgets.registerDomWidgets;
export const unregisterDomWidgets = window.comfyAPI.rootGraphDomWidgets.unregisterDomWidgets;
