"use strict";(self.rspackChunk_jupyter_server_resource_usage=self.rspackChunk_jupyter_server_resource_usage||[]).push([[232],{296(e,t,r){var n=r(758),o=r.n(n),a=r(935),i=(r.n(a))()(o());i.push([e.id,`.jp-KernelUsage-view {
  min-width: var(--jp-sidebar-min-width);
  color: var(--jp-ui-font-color1);
  background: var(--jp-layout-color1);
  display: flex;
  flex-direction: column;
  font-size: var(--jp-ui-font-size1);
}

.jp-KernelUsage-section-separator {
  margin-top: var(--jp-content-heading-margin-top);
  margin-bottom: var(--jp-content-heading-margin-bottom);
}

.jp-KernelUsage-separator {
  margin-top: 10px;
  margin-bottom: 10px;
}

.jp-KernelUsage-timedOut {
  color: var(--jp-ui-font-color3);
}

.jp-KernelUsage-content {
  padding: 10px;
  overflow-y: auto;
}

.jp-IndicatorContainer {
  display: flex;
  flex-direction: row;
  margin-left: 1em;
}

.jp-IndicatorFiller {
  height: 100%;
}

.jp-IndicatorText {
  display: flex;
  min-width: 35px;
  flex-direction: column;
  justify-content: center;
  text-align: right;
  white-space: nowrap;
  overflow: hidden;
}

.jp-IndicatorWrapper {
  display: flex;
  flex-direction: column;
  justify-content: center;
  margin-left: 5px;
  margin-right: 5px;
  width: 75px;
}

.jp-IndicatorBar {
  height: 75%;
  outline: 1px solid black;
}

.jp-IndicatorBar svg {
  max-width: 100%;
  height: 100%;
}

.jp-TopBar-item .jp-IndicatorContainer {
  max-width: 500px;
}
`,""]),r.d(t,{},{A:i})},935(e){e.exports=function(e){var t=[];return t.toString=function(){return this.map(function(t){var r="",n=void 0!==t[5];return t[4]&&(r+="@supports (".concat(t[4],") {")),t[2]&&(r+="@media ".concat(t[2]," {")),n&&(r+="@layer".concat(t[5].length>0?" ".concat(t[5]):""," {")),r+=e(t),n&&(r+="}"),t[2]&&(r+="}"),t[4]&&(r+="}"),r}).join("")},t.i=function(e,r,n,o,a){"string"==typeof e&&(e=[[null,e,void 0]]);var i={};if(n)for(var c=0;c<this.length;c++){var s=this[c][0];null!=s&&(i[s]=!0)}for(var p=0;p<e.length;p++){var u=[].concat(e[p]);n&&i[u[0]]||(void 0!==a&&(void 0===u[5]||(u[1]="@layer".concat(u[5].length>0?" ".concat(u[5]):""," {").concat(u[1],"}")),u[5]=a),r&&(u[2]&&(u[1]="@media ".concat(u[2]," {").concat(u[1],"}")),u[2]=r),o&&(u[4]?(u[1]="@supports (".concat(u[4],") {").concat(u[1],"}"),u[4]=o):u[4]="".concat(o)),t.push(u))}},t}},758(e){e.exports=function(e){return e[1]}},591(e){var t=[];function r(e){for(var r=-1,n=0;n<t.length;n++)if(t[n].identifier===e){r=n;break}return r}function n(e,n){for(var o={},a=[],i=0;i<e.length;i++){var c=e[i],s=n.base?c[0]+n.base:c[0],p=o[s]||0,u="".concat(s," ").concat(p);o[s]=p+1;var l=r(u),d={css:c[1],media:c[2],sourceMap:c[3],supports:c[4],layer:c[5]};if(-1!==l)t[l].references++,t[l].updater(d);else{var f=function(e,t){var r=t.domAPI(t);return r.update(e),function(t){t?(t.css!==e.css||t.media!==e.media||t.sourceMap!==e.sourceMap||t.supports!==e.supports||t.layer!==e.layer)&&r.update(e=t):r.remove()}}(d,n);n.byIndex=i,t.splice(i,0,{identifier:u,updater:f,references:1})}a.push(u)}return a}e.exports=function(e,o){var a=n(e=e||[],o=o||{});return function(e){e=e||[];for(var i=0;i<a.length;i++){var c=r(a[i]);t[c].references--}for(var s=n(e,o),p=0;p<a.length;p++){var u=r(a[p]);0===t[u].references&&(t[u].updater(),t.splice(u,1))}a=s}}},128(e){var t={};e.exports=function(e,r){var n=function(e){if(void 0===t[e]){var r=document.querySelector(e);if(window.HTMLIFrameElement&&r instanceof window.HTMLIFrameElement)try{r=r.contentDocument.head}catch(e){r=null}t[e]=r}return t[e]}(e);if(!n)throw Error("Couldn't find a style target. This probably means that the value for the 'insert' parameter is invalid.");n.appendChild(r)}},51(e){e.exports=function(e){var t=document.createElement("style");return e.setAttributes(t,e.attributes),e.insert(t,e.options),t}},855(e,t,r){e.exports=function(e){var t=r.nc;t&&e.setAttribute("nonce",t)}},740(e){e.exports=function(e){if("u"<typeof document)return{update:function(){},remove:function(){}};var t=e.insertStyleElement(e);return{update:function(r){var n,o,a;n="",r.supports&&(n+="@supports (".concat(r.supports,") {")),r.media&&(n+="@media ".concat(r.media," {")),(o=void 0!==r.layer)&&(n+="@layer".concat(r.layer.length>0?" ".concat(r.layer):""," {")),n+=r.css,o&&(n+="}"),r.media&&(n+="}"),r.supports&&(n+="}"),(a=r.sourceMap)&&"u">typeof btoa&&(n+="\n/*# sourceMappingURL=data:application/json;base64,".concat(btoa(unescape(encodeURIComponent(JSON.stringify(a))))," */")),e.styleTagTransform(n,t,e.options)},remove:function(){var e;null===(e=t).parentNode||e.parentNode.removeChild(e)}}}},275(e){e.exports=function(e,t){if(t.styleSheet)t.styleSheet.cssText=e;else{for(;t.firstChild;)t.removeChild(t.firstChild);t.appendChild(document.createTextNode(e))}}},579(e,t,r){var n=r(591),o=r.n(n),a=r(740),i=r.n(a),c=r(128),s=r.n(c),p=r(855),u=r.n(p),l=r(51),d=r.n(l),f=r(275),m=r.n(f),v=r(296),h={};h.styleTagTransform=m(),h.setAttributes=u(),h.insert=s().bind(null,"head"),h.domAPI=i(),h.insertStyleElement=d(),o()(v.A,h),v.A&&v.A.locals&&v.A.locals}}]);