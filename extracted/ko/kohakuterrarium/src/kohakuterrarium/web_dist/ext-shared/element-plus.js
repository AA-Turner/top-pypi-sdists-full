const href = new URL("./vendor/element-plus.css?v=7db2b534", import.meta.url).href
if (typeof document !== "undefined" && !document.querySelector("link[data-kt-shared=element-plus]")) {
  const link = document.createElement("link")
  link.rel = "stylesheet"
  link.href = href
  link.dataset.ktShared = "element-plus"
  document.head.prepend(link)
}
export * from "./vendor/element-plus.mjs?v=0eaa680f"
export { default } from "./vendor/element-plus.mjs?v=0eaa680f"
