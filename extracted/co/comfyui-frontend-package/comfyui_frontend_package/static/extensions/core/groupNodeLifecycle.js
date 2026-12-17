// Shim for extensions/core/groupNodeLifecycle.ts
console.warn('[ComfyUI Deprecated] Importing from "extensions/core/groupNodeLifecycle.js" is deprecated and will be removed in v1.34.');
export const expandLegacyGroup = window.comfyAPI.groupNodeLifecycle.expandLegacyGroup;
export const completeGroupMigration = window.comfyAPI.groupNodeLifecycle.completeGroupMigration;
