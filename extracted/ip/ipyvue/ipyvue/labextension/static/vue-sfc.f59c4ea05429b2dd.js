(globalThis.rspackChunkjupyter_vue||=[]).push([[981],{198(e,r,t){"use strict";t.r(r);var n=t(821),o=t(914);function i(e){let r=0x811c9dc5;for(let t=0;t<e.length;t+=1)r^=e.charCodeAt(t),r=Math.imul(r,0x1000193);return`ipyvue-${(r>>>0).toString(36)}`}t.d(r,{},{compileSfc:async function(e,r,s={}){var a;await o.T();let p=i(e),u=s.sourceURL||s.filename||`${p}.vue`,d=s.filename||u,c=n.Z(e.replace(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi,(e,r,t)=>/\bsetup\b/.test(r)?e:`<script${r}>${function(e){let r=/modules?\.exports?\s*=/.exec(e);if(r)return`export default ${e.slice(r.index+r[0].length)}`;if(!/\b(import|export)\b/.test(e)){let r=e.indexOf("{");if(-1!==r)return`export default ${e.slice(r)}`}return e}(t)}<\/script>`)),{descriptor:{script:l,scriptSetup:f,template:g,styles:m}}=c,y=!!m&&m.some(({scoped:e})=>e);!function(e,{filename:r,ownerKey:t,scopeId:o}){let s=i(String(t||o)),a=new Set;e.forEach(({content:e,scoped:t,lang:i},p)=>{let u=`ipyvue-style-${s}-${p}`;a.add(u);let d=document.getElementById(u);d||((d=document.createElement("style")).id=u,d.dataset.ipyvueStyleOwner=s,document.head.appendChild(d));let c=n.f({filename:r,id:o,preprocessLang:i,scoped:t,source:e});c.errors.length&&console.warn(c.errors),d.innerHTML!==c.code&&(d.innerHTML=c.code)}),document.querySelectorAll(`style[data-ipyvue-style-owner="${s}"]`).forEach(e=>{a.has(e.id)||e.remove()})}(m||[],{filename:d,ownerKey:s.styleOwnerKey,scopeId:p});let v=(l||f)&&n.V(c.descriptor,{id:p}),_=v&&("ts"===v.lang?(await t.e(483).then(()=>t(58))).transform(v.content,{transforms:["typescript"]}).code:v.content),{setup:h,...P}=_?(await o.M(_,`${u}?script`)).default:{},w=g&&n.n({filename:d,id:p,scoped:y,source:g.content,compilerOptions:{bindingMetadata:v?v.bindings:{},prefixIdentifiers:!0}});w&&w.tips.length&&console.warn(w.tips);let x=w&&((a=w.code).includes("_normalizeProps(_guardReactiveProps(")||a.includes("_mergeProps(")?[`import { isRef as _ipyvueIsRef } from "vue"
function _ipyvueSanitizeBoundProps(props) {
    const guarded = typeof _guardReactiveProps === "function" ? _guardReactiveProps(props) : props;
    if (!guarded || typeof guarded !== "object") {
        return guarded;
    }
    if (_ipyvueIsRef(guarded.ref)) {
        const { ref, ...rest } = guarded;
        return rest;
    }
    return guarded;
}
function _ipyvueMergeProps(...args) {
    if (!args.length) {
        return _mergeProps();
    }
    return _mergeProps(...args.map((arg) => _ipyvueSanitizeBoundProps(arg)));
}`,a.replaceAll("_normalizeProps(_guardReactiveProps(","_normalizeProps(_ipyvueSanitizeBoundProps(").replaceAll("_mergeProps(","_ipyvueMergeProps(")].join(`
`):a),$=x&&await o.M(x,`${u}?template`);return{...g&&$,...h&&{setup:h},...y&&{__scopeId:`data-v-${p}`},mixins:[P||{},r]}}})},612(e){function r(e){var r=Error("Cannot find module '"+e+"'");throw r.code="MODULE_NOT_FOUND",r}r.keys=()=>[],r.resolve=r,r.id=612,e.exports=r}}]);