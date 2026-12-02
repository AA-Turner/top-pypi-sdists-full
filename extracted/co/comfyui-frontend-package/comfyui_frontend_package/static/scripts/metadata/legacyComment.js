// Shim for scripts/metadata/legacyComment.ts
console.warn('[ComfyUI Notice] "scripts/metadata/legacyComment.js" is an internal module, not part of the public API. Future updates may break this import.');
export const getFromLegacyComment = window.comfyAPI.legacyComment.getFromLegacyComment;
export const withLegacyCommentFallback = window.comfyAPI.legacyComment.withLegacyCommentFallback;
