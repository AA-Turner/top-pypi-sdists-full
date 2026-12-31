"use strict";(self.rspackChunkhome_assistant_frontend=self.rspackChunkhome_assistant_frontend||[]).push([[85882],{42405(t,e,i){var a=i(39621),r=i(24781);const o=(t,e)=>{for(const i of t){const t=r.X(e,i);if(t&&!t.attributes.passive&&"number"==typeof t.attributes.latitude&&"number"==typeof t.attributes.longitude)return t}};i.d(e,{},{H:(t,e)=>{const{latitude:i,longitude:r,gps_accuracy:n}=t.attributes;if("number"==typeof i&&"number"==typeof r)return{latitude:i,longitude:r,gpsAccuracy:n};if("person"!==a.t(t))return;const s=t.attributes.in_zones;if(!Array.isArray(s)||0===s.length)return;const l=o(s,e);return l?{latitude:l.attributes.latitude,longitude:l.attributes.longitude}:void 0},_:o})},57927(t,e,i){i(34206),i(99671),i(65212),i(91313),i(37492),i(14790),i(81893),i(54620),i(19635),i(58262);var a=i(1628);const r={light:"/static/map/light.json",dark:"/static/map/dark.json"},o=`${a.Z}/raster/{z}/{x}/{y}.png?token={token}`;let n;const s=()=>new URL(/static/,location.href),l=t=>new URL(t,s()).href,d=new Map;let c=!1;i.d(e,{},{L:(t,e,i)=>{const r=t.tileLayer(a.b(o),{attribution:'<a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',maxZoom:20,maxNativeZoom:19,referrerPolicy:void 0,token:null!=i?i:""}).addTo(e);let n=!1,s=0;r.on("tileerror",()=>{n=!0,Date.now()-s<3e4||(s=Date.now(),a.O())});const l=a.X(t=>{r.options.token=t,n&&(n=!1,r.redraw())});e.on("unload",l)},M:async t=>{var e;const a=t.shipped&&r[t.shipped],o=a?JSON.parse(await(t=>{let e=d.get(t);return e||(e=fetch(t).then(t=>t.text()).finally(()=>d.delete(t)),d.set(t,e)),e})(a)):await(await i.e(41040).then(()=>i(22163))).buildMapStyle(t.palette,null!==(e=t.options)&&void 0!==e?e:{},t.styleOptions);return"string"==typeof o.sprite?o.sprite=l(o.sprite):Array.isArray(o.sprite)&&(o.sprite=o.sprite.map(t=>({...t,url:l(t.url)}))),o},W:t=>{c||(c=!0,t(new URL("/frontend_es5/maplibre-gl-worker.20261230.0.js",s()).href))},j:()=>(()=>{if(void 0===n)try{var t;const e=document.createElement("canvas").getContext("webgl2");n=Boolean(e),null==e||null===(t=e.getExtension("WEBGL_lose_context"))||void 0===t||t.loseContext()}catch{n=!1}return n})()})},52439(t,e,i){i.d(e,{},{r:t=>{const e=document.createElement("div");e.className="editable-circle-resize",e.tabIndex=0,e.setAttribute("role","slider"),e.setAttribute("aria-valuemin","1"),e.setAttribute("aria-valuemax",String(1e5)),t&&e.setAttribute("aria-label",t);const i=document.createElement("div");return i.className="editable-circle-resize-dot",e.appendChild(i),e},x:"\n  .editable-circle-center {\n    width: 16px;\n    height: 16px;\n    border-radius: 50%;\n    background: var(--primary-color);\n    border: 2px solid var(--card-background-color, #fff);\n    box-sizing: border-box;\n    box-shadow: var(--ha-box-shadow-s);\n  }\n  .editable-circle-resize {\n    width: 24px;\n    height: 24px;\n    display: flex;\n    align-items: center;\n    justify-content: center;\n    cursor: ew-resize;\n  }\n  .editable-circle-resize-dot {\n    width: 12px;\n    height: 12px;\n    border-radius: 50%;\n    background: var(--card-background-color, #fff);\n    border: 2px solid var(--primary-color);\n    box-sizing: border-box;\n    box-shadow: var(--ha-box-shadow-s);\n  }\n"})},23813(t,e,i){i(89087),i(34206),i(65212),i(71164),i(66257),i(94015),i(61282),i(84047),i(41288),i(28047),i(59571);const a=6371008.8,r=t=>t*Math.PI/180,o=t=>180*t/Math.PI,n=(t,e,i)=>{const n=e/a,s=r(t[0]),l=r(i),d=Math.asin(Math.sin(s)*Math.cos(n)+Math.cos(s)*Math.sin(n)*Math.cos(l)),c=Math.atan2(Math.sin(l)*Math.sin(n)*Math.cos(s),Math.cos(n)-Math.sin(s)*Math.sin(d));return[o(d),t[1]+o(c)]},s=85.051129,l=([t,e],i)=>{const a=Math.sin(r(Math.max(-85.051129,Math.min(s,t))));return{x:(e/360+.5)*i,y:(.5-Math.log((1+a)/(1-a))/(4*Math.PI))*i}};i.d(e,{},{I:(t,e)=>t+360*Math.round((e-t)/360),R:(t,e)=>{const i=e/a,n=Math.max(-90,t[0]-o(i)),s=Math.min(90,t[0]+o(i)),l=Math.sin(i)/Math.cos(r(t[0]));if(n<=-90||s>=90||Math.abs(l)>=1)return[[n,-180],[s,180]];const d=o(Math.asin(l));return[[n,t[1]-d],[s,t[1]+d]]},S:(t,e)=>{const i=r(e[0]-t[0]),a=r(e[1]-t[1]),o=Math.sin(i/2)**2+Math.cos(r(t[0]))*Math.cos(r(e[0]))*Math.sin(a/2)**2;return 12742017.6*Math.asin(Math.sqrt(o))},b:n,i:(t,e)=>n(t,e,90),k:(t,e,i)=>{const a=256*2**i,r=l(t,a),o=l(e,a),n=Math.abs(r.x-o.x);return Math.hypot(Math.min(n,a-n),r.y-o.y)},z:t=>{const e=[...new Set(t.map(([,t])=>t))].sort((t,e)=>t-e);if(e.length<2)return t;let i=e[0]+360-e[e.length-1],a=0;for(let t=1;t<e.length;t++){const r=e[t]-e[t-1];r>i&&(i=r,a=t)}if(0===a)return t;const r=e[a],o=e[a-1]+360,n=(r+o)/2>180?-360:0;return t.map(([t,e])=>[t,(e<r?e+360:e)+n])}})},59618(t,e,i){i.d(e,{j:()=>r,u:()=>a,l:()=>s,c:()=>d,k:()=>m,v:()=>p});i(6434),i(34206),i(65212),i(16950);const a=["default","colorful","natural","muted","gray","toner","neon"],r="default",o={default:{palette:"colorful",colors:{background:"#f5efe5",land:"#f5efe5",water:"#b8daec",labelWater:"#5487aa",natureWood:"#cfe4bc",natureGrass:"#e2eed8",naturePark:"#cfe4bc",natureLeisure:"#e2eed8",natureAgriculture:"#e8efe1",natureWetland:"#e5ecdf",natureSand:"#f3eadd",natureRock:"#f3eadd",glacier:"#faf6f0",areaResidential:"#f1e9da",areaCommercial:"#f7e0d8",areaIndustrial:"#f0e7cb",areaWaste:"#eee3d3",areaBurial:"#f1e9da",siteParking:"#efe7d6",siteSports:"#cfe4bc26",building:"#eadec7",buildingBg:"#e0cdae",roadStreet:"#fcfaf8",roadStreetBg:"#e9dbc4",roadTrunk:"#ffe7be",roadTrunkBg:"#ebd09f",roadMotorway:"#f1d6a5",roadMotorwayBg:"#e8bd6e",transitRail:"#ece0cb",transitSubway:"#ece2cf",transitCycle:"#f3eee2",transitFoot:"#f3eee2",boundary:"#dbc49f",boundaryDisputed:"#e5d7bd",label:"#4b473c",labelHalo:"#faf8f5cc",labelSymbol:"#8f8774",labelPoi:"#8f877466",labelShield:"#fbf8f3",labelHousenumber:"#8f87744d"},colorsDark:{background:"#191b2c",land:"#191b2c",water:"#27357a",labelWater:"#9cc0f0",natureWood:"#254948",natureGrass:"#213b39",naturePark:"#28504b",natureLeisure:"#213532",natureAgriculture:"#203233",natureWetland:"#253337",natureSand:"#2a2c3d",natureRock:"#2a2c3d",glacier:"#2a2c3d",areaResidential:"#1d2034",areaCommercial:"#29213a",areaIndustrial:"#242431",areaWaste:"#1d2034",areaBurial:"#1d2034",siteParking:"#1d2034",siteSports:"#25413926",building:"#21243c",buildingBg:"#2a2e4a",roadStreet:"#2b3052",roadStreetBg:"#1a1d33",roadTrunk:"#383e67",roadTrunkBg:"#22263f",roadMotorway:"#454d7d",roadMotorwayBg:"#2a2f4c",transitRail:"#2c3150",transitSubway:"#2c3150",transitCycle:"#2b3052",transitFoot:"#2b3052",boundary:"#3b4068",boundaryDisputed:"#3b4068",label:"#e7ecf8",labelHalo:"#12141fcc",labelSymbol:"#959dbd",labelPoi:"#959dbd66",labelShield:"#191b2c",labelHousenumber:"#959dbd4d"}},neon:{palette:"colorful",colorsDark:{background:"#07021a",land:"#07021a",water:"#13215e",labelWater:"#00e5ff",glacier:"#1b2a6b",natureWood:"#0d1f2e",natureGrass:"#101a33",naturePark:"#12203a",natureLeisure:"#111a30",natureAgriculture:"#0d1528",natureWetland:"#0e2440",natureSand:"#1a1230",natureRock:"#140c28",areaResidential:"#0c0524",areaCommercial:"#140430",areaIndustrial:"#10062a",areaWaste:"#160a2e",areaBurial:"#0d0a26",siteParking:"#0f0728",siteSports:"#0a1c2c",siteEducation:"#160a34",siteHospital:"#2a0a2a",siteDanger:"#ff1744",sitePrison:"#1c0a28",siteConstruction:"#3a1d5c",building:"#160a33",buildingBg:"#8a2be2",roadStreet:"#00e5ff",roadStreetBg:"#062b52",roadSecondary:"#8f7bff",roadSecondaryBg:"#241058",roadTrunk:"#ff6ec7",roadTrunkBg:"#4a0f38",roadMotorway:"#ff2d95",roadMotorwayBg:"#5c0033",transitRail:"#7b2cff",transitSubway:"#b14cff",transitCycle:"#00ffa3",transitFoot:"#2e2a55",boundary:"#39ff14",boundaryDisputed:"#1f7a0d",label:"#ff9ad5",labelHalo:"rgba(7,2,26,0.9)",labelSymbol:"#ff9ad5",labelPoi:"#00e5ff",labelShield:"#12002a",labelHousenumber:"rgba(0,229,255,0.35)"},options:{recolor:{saturate:.35,contrast:1.15},text:{transform:"uppercase",letterSpacing:.12,haloWidth:2,haloBlur:0}}},colorful:{palette:"colorful"},natural:{palette:"natural"},muted:{palette:"muted"},gray:{palette:"gray"},toner:{palette:"toner"}},n=t=>a.includes(t),s=t=>"object"==typeof t&&null!==t,l=t=>{const e=s(t)?t.base:t;return n(e)?e:r},d=(t,e)=>{const{colors:i,colorsDark:a}=o[l(t)];return Boolean(i)!==Boolean(a)?Boolean(a):e},c=["colors","recolor","text","icon","layers"],h=t=>t.replace(/_([a-z])/g,(t,e)=>e.toUpperCase()),u=t=>Array.isArray(t)?t.map(u):t&&"object"==typeof t?Object.fromEntries(Object.entries(t).map(([t,e])=>[h(t),u(e)])):t,p=(t,e)=>{const i=n(e)&&e!==r?e:void 0,a=s(t)?{...t}:{};return delete a.base,Object.keys(a).length?{...i&&{base:i},...a}:i},m=(t,e,i)=>{const a=s(t)?t:void 0,n=l(t),p=d(t,e),m=((t,e)=>{const{palette:i}=o[t];return e?`${i}-dark`:i})(n,p),b=a?((t,e)=>{const i=t,a={};for(const t of c){var r;const e=null!==(r=i[t])&&void 0!==r?r:i[h(t)];void 0!==e&&(a[h(t)]=u(e))}const o=i.colors_dark;return e&&void 0!==o&&(a.colors=u(o)),a})(a,p):{},g=Object.keys(b).length>0,{colors:f,colorsDark:v,options:_}=o[n];for(const[t,e]of Object.entries(null!=_?_:{}))b[t]={...e,...b[t]};const y=p?v:f;if((y||i)&&(b.colors={...y,...i,...b.colors}),!Object.keys(b).length)return{palette:m};const k=y||_?{styleOptions:{..._,...y&&{colors:y}}}:{};return n===r&&(!i&&!g)?{palette:m,options:b,...k,shipped:p?"dark":"light"}:{palette:m,options:b,...k}}},92836(t,e,i){i(34206),i(8613),i(82210),i(65212),i(89520);const a={"--ha-color-map-land":["background","land"],"--ha-color-map-water":["water"],"--ha-color-map-green":["naturePark","natureWood","natureGrass","natureLeisure","natureWetland","siteSports"],"--ha-color-map-area":["areaResidential","areaCommercial","areaIndustrial","areaWaste","areaBurial","siteParking","natureAgriculture","natureSand","natureRock"],"--ha-color-map-building":["building"],"--ha-color-map-building-outline":["buildingBg"],"--ha-color-map-road":["roadStreet"],"--ha-color-map-road-major":["roadMotorway","roadTrunk"],"--ha-color-map-road-outline":["roadStreetBg","roadTrunkBg","roadMotorwayBg"],"--ha-color-map-transit":["transitRail","transitSubway","transitCycle","transitFoot"],"--ha-color-map-boundary":["boundary","boundaryDisputed"],"--ha-color-map-label":["label"],"--ha-color-map-label-halo":["labelHalo"],"--ha-color-map-label-secondary":["labelSymbol","labelPoi","labelHousenumber"]},r={siteSports:.15,labelHalo:.8,labelPoi:.4,labelHousenumber:.3},o=/^#([0-9a-f]{3,8})$/i,n=/^rgba?\(([^)]+)\)$/i,s=/^color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*\/\s*([\d.]+))?\s*\)$/i,l=t=>{const e=t.match(o);if(e){const t=e[1],i=3===t.length||4===t.length,a=e=>i?parseInt(t[e]+t[e],16):parseInt(t.slice(2*e,2*e+2),16);if(3===t.length||4===t.length||6===t.length||8===t.length){const e=4===t.length||8===t.length?a(3)/255:1;return[a(0),a(1),a(2),e]}return}const i=t.match(n);if(i){var a;const t=i[1].split(/[,\s/]+/).filter(Boolean).map(Number);if(t.length<3||t.slice(0,3).some(Number.isNaN))return;return[t[0],t[1],t[2],null!==(a=t[3])&&void 0!==a?a:1]}const r=t.match(s);if(r){var l;const t=t=>Math.round(255*Number(t));return[t(r[1]),t(r[2]),t(r[3]),Number(null!==(l=r[4])&&void 0!==l?l:1)]}},d=[1,2,3,1],c=(t,e)=>{const i=document.createElement("span");i.style.cssText="display:none;color:rgb(1, 2, 3)";const a=document.createElement("span");a.style.color=`var(${e})`,i.append(a),t.append(i);const r=l(getComputedStyle(a).color);return i.remove(),r&&r.every((t,e)=>t===d[e])?void 0:r};i.d(e,{},{Q:t=>{const e=getComputedStyle(t);let i;for(const[s,d]of Object.entries(a)){var o;const a=e.getPropertyValue(s).trim();if(!a)continue;const h=null!==(o=l(a))&&void 0!==o?o:c(t,s);if(!h)continue;null!=i||(i={});const[u,p,m,b]=h;for(const t of d){var n;const e=Math.round(b*(null!==(n=r[t])&&void 0!==n?n:1)*1e3)/1e3;i[t]=`rgba(${u},${p},${m},${e})`}}return i}})},42913(t,e,i){i(98951),i(34206),i(82210),i(99671);const a="haMapA11y",r=t=>{const e=t.dataset[a];void 0!==e&&(e.split(" ").filter(Boolean).forEach(e=>t.removeAttribute(e)),delete t.dataset[a])};i.d(e,{},{I:r,l:(t,e,i)=>{r(t);const o=[];!e||t.hasAttribute("aria-label")||t.hasAttribute("aria-labelledby")||(t.setAttribute("aria-label",e),o.push("aria-label")),t.hasAttribute("role")||(i?(t.setAttribute("role","button"),o.push("role")):e?(t.setAttribute("role","img"),o.push("role")):(t.setAttribute("aria-hidden","true"),o.push("aria-hidden"))),i&&!t.hasAttribute("tabindex")&&(t.tabIndex=0,o.push("tabindex")),t.dataset[a]=o.join(" ")}})},10884(t,e,i){var a=i(10039),r=i.n(a);i.d(e,{},{D:t=>r()(t,{whiteList:{},stripIgnoreTag:!0,stripIgnoreTagBody:!0})})},21163(t,e,i){i.a(t,async function(t,a){try{var r=i(96250),o=i(44190),n=i(57775),s=i(10113),l=i(47853),d=i(77439),c=i(27063),h=t([c]);c=(h.then?(await h)():h)[0];const u=1.25,p=12,m=Math.round(p*Math.SQRT2/2),b=4,g=10,f=(t,e)=>{const i=e?Math.round(t*u):t,a=i+m+b+g;return{size:[i,a],anchor:[i/2,a-g/2]}};class v extends o.W{render(){return o.q` <div part="marker" class="marker ${this.entityPicture?"picture":""}" style="${(0,s.W)({"--ha-marker-selected-color":this.entityColor})} "> ${this.entityPicture?o.q`<div part="picture" class="entity-picture" style="${(0,s.W)({"background-image":`url(${this.entityPicture})`})} "></div>`:this.showIcon&&this.entityId?o.q`<ha-state-icon .stateObj=${this._stateObj} ></ha-state-icon>`:this.entityUnit?o.q` ${this.entityName} <span class="unit" style="display: ${this.entityUnit?"initial":"none"}">${this.entityUnit}</span> `:this.entityName} </div> ${this.floating?o.q`<div class="tail"></div> <div class="dot"></div>`:o.$} `}connectedCallback(){super.connectedCallback(),this.addEventListener("click",this._badgeTap),this.addEventListener("keydown",this._handleKeydown)}disconnectedCallback(){super.disconnectedCallback(),this.removeEventListener("click",this._badgeTap),this.removeEventListener("keydown",this._handleKeydown)}constructor(...t){super(...t),this.showIcon=!1,this.selected=!1,this.floating=!1,this._handleKeydown=t=>{"Enter"!==t.key&&" "!==t.key||(t.preventDefault(),this._badgeTap(t))},this._badgeTap=t=>{t.stopPropagation(),this.entityId&&d.r(this,"hass-more-info",{entityId:this.entityId})}}}v.styles=o.A`:host([floating]){filter:var(--ha-cluster-shadow,drop-shadow(0 1px 3px rgba(0,0,0,.12)));pointer-events:none;flex-direction:column;align-items:center;display:flex}:host([floating]) .marker,:host([floating]) .tail{pointer-events:auto}:host([floating]) .marker{z-index:1;position:relative}.marker{text-align:center;box-sizing:border-box;width:var(--ha-marker-size,48px);height:var(--ha-marker-size,48px);font-size:var(--ha-marker-font-size,var(--ha-font-size-xl));border-radius:var(--ha-picture-border-radius);border:var(--ha-marker-border-width,3px) solid var(--ha-marker-color,var(--card-background-color,#fff));color:var(--primary-text-color);background-color:var(--ha-marker-background,var(--card-background-color));justify-content:center;align-items:center;display:flex}.marker.picture{overflow:hidden}:host([selected]) .marker{width:calc(var(--ha-marker-size,48px) * var(--ha-marker-selected-scale,${u}));height:calc(var(--ha-marker-size,48px) * var(--ha-marker-selected-scale,${u}))}:host([selected]:not([floating])) .marker{outline:3px solid var(--ha-marker-selected-color,var(--primary-color))}.tail{width:${p}px;height:${p}px;margin-top:${-p/2}px;margin-bottom:${m-p/2}px;background:var(--ha-marker-color,var(--card-background-color,#fff));border-radius:2px;transform:rotate(45deg)}.dot{width:${g}px;height:${g}px;margin-top:${b}px;background:var(--ha-marker-color,var(--card-background-color,#fff));border-radius:50%}:host(:not([selected])) .dot{visibility:hidden}.entity-picture{background-position:50%;background-size:cover;width:100%;height:100%}.unit{margin-left:2px}`,r._([n.M({attribute:"entity-id",reflect:!0})],v.prototype,"entityId",void 0),r._([n.w(),l.f({entityIdPath:["entityId"]})],v.prototype,"_stateObj",void 0),r._([n.M({attribute:"entity-name"})],v.prototype,"entityName",void 0),r._([n.M({attribute:"entity-unit"})],v.prototype,"entityUnit",void 0),r._([n.M({attribute:"entity-picture"})],v.prototype,"entityPicture",void 0),r._([n.M({attribute:"entity-color"})],v.prototype,"entityColor",void 0),r._([n.M({attribute:"show-icon",type:Boolean})],v.prototype,"showIcon",void 0),r._([n.M({type:Boolean,reflect:!0})],v.prototype,"selected",void 0),r._([n.M({type:Boolean,reflect:!0})],v.prototype,"floating",void 0),v=r._([n.E("ha-entity-marker")],v),i.d(e,{},{i:f}),a()}catch(t){a(t)}})},1761(t,e,i){i.a(t,async function(t,a){try{i(36475),i(6434),i(98951),i(34206),i(82210),i(99671),i(65212),i(37492),i(14790),i(66257),i(94015),i(61282),i(84047),i(41288),i(28047),i(59571);var r=i(96250),o=i(76364),n=i(44190),s=i(57775),l=i(94768),d=i(33914),c=i(41283),h=i(89010),u=(i(95694),i(77439)),p=i(39621),m=i(42405),b=i(57927),g=i(23813),f=i(59618),v=i(92836),_=i(52439),y=i(81287),k=i(42913),w=i(48755),M=i(35),z=i(10884),x=i(42696),E=i(86195),P=i(1628),S=i(42127),C=i(16463),L=i(21163),A=t([S,c,h,L]);[S,c,h,L]=A.then?(await A)():A;const F=250,$=3e3,B=t=>"string"==typeof t?t:t.entity_id,R=["name","state","attribute","icon"],H=(t,e)=>{var i,a,r,o;return t.element===e.element&&t.title===e.title&&t.color===e.color&&t.locationEditable===e.locationEditable&&t.radiusEditable===e.radiusEditable&&t.activatable===e.activatable&&(null===(i=t.elementSize)||void 0===i?void 0:i[0])===(null===(a=e.elementSize)||void 0===a?void 0:a[0])&&(null===(r=t.elementSize)||void 0===r?void 0:r[1])===(null===(o=e.elementSize)||void 0===o?void 0:o[1])},T=t=>({addDraggableMarker:(e,i,a)=>{let r=i,o=t.addMarker(e,r,a);return{get location(){return r},clusterData:a.clusterData,setLocation:i=>{o.remove(),r=i,o=t.addMarker(e,r,a)},remove:()=>o.remove()}},addEditableCircle:(e,i)=>{var a;const r=null!==(a=i.centerElement)&&void 0!==a?a:document.createElement("div");let o;if(i.centerElement||(r.className="editable-circle-center"),i.onClick){const t=t=>{t.stopPropagation(),i.onClick()},e=t=>{"Enter"!==t.key&&" "!==t.key||(t.preventDefault(),i.onClick())};r.addEventListener("click",t),r.addEventListener("keydown",e),o=()=>{r.removeEventListener("click",t),r.removeEventListener("keydown",e)}}let n={center:e,radius:i.radius},s=[];const l=()=>{var e;s=[t.addCircle(n.center,{radius:n.radius,color:i.color}),t.addMarker(r,n.center,{size:null!==(e=i.centerSize)&&void 0!==e?e:[16,16],interactive:!!i.onClick,title:i.title,nativeTitle:i.nativeTitle})]};return l(),{get center(){return n.center},get radius(){return n.radius},update:(t,e)=>{s.forEach(t=>t.remove()),n={center:t,radius:e},l()},remove:()=>{null==o||o(),s.forEach(t=>t.remove())}}}}),I=32,D=6,O=4,j=12,N=4,U=28,W=99,Z=10,V=Math.round(Z*Math.SQRT2/2),q=2,K=40,X=160,G=2.5,Q=10,J=t=>{const e=t.replace(".","-");return`marker, picture, marker: marker-${e}, picture: picture-${e}`},Y=(t,e,i=!0)=>{const a=e&&i?t.get(e):void 0;if(a&&!a.isConnected)return a;const r=document.createElement("ha-entity-marker");return e&&(r.setAttribute("exportparts",J(e)),t.set(e,r)),r};class tt extends n.m{connectedCallback(){this._pauseAutoFit=!1,document.addEventListener("visibilitychange",this._handleVisibilityChange),this._handleVisibilityChange(),super.connectedCallback(),this._loadMap(),this._attachObserver()}_watchRegistry(){var t;!this._registryConsumer&&null!==(t=this.entities)&&void 0!==t&&t.length&&(this._registryConsumer=new d.T(this,x.d,t=>{this._entityReg=t}))}disconnectedCallback(){var t,e;super.disconnectedCallback(),this._unsubscribeStates(),this._hub=void 0,document.removeEventListener("visibilitychange",this._handleVisibilityChange),null===(t=this._engine)||void 0===t||t.destroy(),this._engine=void 0,this._setupAttempt++,null===(e=this._startingEngine)||void 0===e||e.destroy(),this._startingEngine=void 0,this._loading=!1,clearTimeout(this._drawnFallback),this._entityHandles=[],this._entityMarkers.clear(),this._clusterAvatars.clear(),this._zoneHandles=[],this._zoneCircleHandles=[],this._pathHandles=[],this._removeEditableLocations(),this._focusPoints=[],this._focusZonePoints=[],this._pendingFit=void 0,this._hasFitted=!1,this._loaded=!1,this._resizeObserver&&this._resizeObserver.unobserve(this)}_unsubscribeStates(){var t;null===(t=this._unsubStates)||void 0===t||t.call(this),this._unsubStates=void 0,this._trackedKey=void 0}_syncStatesSubscription(){const t=this._hub;if(!t)return;const e=new Set;for(const a of null!==(i=this.entities)&&void 0!==i?i:[]){var i;const r=B(a);e.add(r);const o=t.get(r),n=null==o?void 0:o.attributes.in_zones;o&&["person","device_tracker"].includes(p.t(o))&&Array.isArray(n)&&n.forEach(t=>e.add(t))}const a=[...e].join(",");a!==this._trackedKey&&(this._unsubscribeStates(),this._trackedKey=a,this._unsubStates=e.size?t.subscribeEntities(e,this._statesChanged):void 0)}willUpdate(t){super.willUpdate(t),(t.has("_statesRevision")||t.has("entities"))&&this._syncStatesSubscription()}update(t){var e,i;if(super.update(t),!this._loaded)return;let a=!1;var r;((t.has("_loaded")||t.has("entities")||t.has("_statesRevision"))&&(this._drawEntities(),a=!this._pauseAutoFit),(t.has("clusterMarkers")||t.has("_entityReg")||t.has("_formatters"))&&this._drawEntities(),t.has("fitPadding")&&!M.b(t.get("fitPadding"),this.fitPadding)&&(a=!this._pauseAutoFit),t.has("zoomPosition"))&&(null===(r=this._engine)||void 0===r||r.setZoomControlPosition(this.zoomPosition));const o=t.get("_config");if((t.has("_loaded")||t.has("scaleRuler")||t.has("_config")&&(null==o||null===(e=o.unit_system)||void 0===e?void 0:e.length)!==(null===(i=this._config)||void 0===i||null===(i=i.unit_system)||void 0===i?void 0:i.length))&&this._drawScaleRuler(),t.has("_loaded")||t.has("paths")){var n;this._drawPaths();const e=t.get("paths");var s;if(!(null==e||!e.length)!=!(null===(n=this.paths)||void 0===n||!n.length))null===(s=this._engine)||void 0===s||s.refreshClusters()}t.has("_loaded")||t.has("editableLocations")?this._drawEditableLocations()&&(a=!0):t.has("_i18n")&&this._editableHandles.size&&(this._removeEditableLocations(),this._drawEditableLocations()),t.has("_loaded")&&this._pendingFit?this._runPendingFit():(t.has("_loaded")||this.autoFit&&a)&&this.fitMap(),t.has("zoom")&&this._withProgrammaticFit(()=>{this._engine.setZoom(this.zoom)});const l=t.get("_ui");t.has("themeMode")||t.has("_ui")&&(!l||l.themes!==this._ui.themes)?(this._updateMapAppearance(),this._drawEntities(),this._drawPaths(),this._editableHandles.size&&(this._removeEditableLocations(),this._drawEditableLocations())):t.has("mapStyle")&&this._updateMapAppearance()}get _darkMode(){var t;return"dark"===this.themeMode||"auto"===this.themeMode&&Boolean(null===(t=this._ui)||void 0===t||null===(t=t.themes)||void 0===t?void 0:t.darkMode)}get _styleDark(){return f.c(this.mapStyle,this._darkMode)}_readThemeColors(){var t;const e=Boolean(null===(t=this._ui)||void 0===t||null===(t=t.themes)||void 0===t?void 0:t.darkMode),i=this._styleDark===e?v.Q(this):void 0;M.b(i,this._themeColors)||(this._themeColors=i)}get _resolvedMapStyle(){return this._resolveMapStyle(this.mapStyle,this._darkMode,this._themeColors)}_updateMapAppearance(){var t;this._readThemeColors();const e=this._mapElement;e&&(e.classList.toggle("clickable",this.clickable),e.classList.toggle("dark",this._styleDark),e.classList.toggle("drawn",this._mapDrawn),e.classList.toggle("space",this._vectorEngine&&this._mapDrawn),e.classList.toggle("forced-dark",this._styleDark&&("dark"===this.themeMode||!this._darkMode)),e.classList.toggle("forced-light",!this._styleDark&&("light"===this.themeMode||this._darkMode)),null===(t=this._engine)||void 0===t||t.setMapStyle(this._resolvedMapStyle))}_markDrawn(t){t!==this._setupAttempt||this._mapDrawn||(clearTimeout(this._drawnFallback),this._mapDrawn=!0,this._updateMapAppearance(),this.requestUpdate())}get _vectorEngine(){return!this._forceLeaflet&&b.j()}async _createEngine(){if(!this._vectorEngine){return new((await Promise.all([i.e(12426),i.e(62876)]).then(()=>i(43287))).LeafletMapEngine)}return new((await i.e(60393).then(()=>i(43120))).MapLibreMapEngine)}async _loadMap(){const t=this._forceLeaflet||!b.j();try{await this._setUpEngine()}catch(e){if(!this.isConnected)return;if(t)throw this._mapFailed=!0,this.requestUpdate(),e;this._forceLeaflet=!0,await this._loadMap()}}async _setUpEngine(){var t;if(this._loading)return;null===(t=this.shadowRoot.getElementById("map"))||void 0===t||t.remove();const e=document.createElement("div");e.id="map",e.classList.toggle("dark",this._styleDark),this.shadowRoot.append(e),this._loading=!0,this._mapDrawn=!1,this._mapFailed=!1,this.requestUpdate(),clearTimeout(this._drawnFallback);const i=++this._setupAttempt;let a;try{var r,o,n,s;const t=this._connection?await P.p(this._connection.connection):void 0;this._readThemeColors();const l=this._forceLeaflet;if(a=await this._createEngine(),i!==this._setupAttempt)return;if(this._startingEngine=a,this._drawnFallback=window.setTimeout(()=>this._markDrawn(i),$),await a.init(e,{center:[null!==(r=null===(o=this._config)||void 0===o?void 0:o.latitude)&&void 0!==r?r:52.3731339,null!==(n=null===(s=this._config)||void 0===s?void 0:s.longitude)&&void 0!==n?n:4.8903147],zoom:this.zoom,mapStyle:this._resolvedMapStyle,token:t,rasterOnly:this._forceLeaflet,zoomControlPosition:this.zoomPosition,events:{click:t=>this._handleEngineClick(t),zoomStart:()=>{this._isProgrammaticFit||(this._pauseAutoFit=!0)},moveStart:()=>{this._isProgrammaticFit||(this._pauseAutoFit=!0)},fatal:()=>this._handleEngineFatal(),drawn:()=>this._markDrawn(i)}}),!this.isConnected||i!==this._setupAttempt)return;if(this._forceLeaflet&&!l)throw new Error("Map engine failed during setup");this._engine=a,this._updateMapAppearance(),this._loaded=!0,u.r(this,"editing-available-changed",{available:!!a.editing})}finally{i===this._setupAttempt&&(this._loading=!1,this._startingEngine=void 0),a&&a!==this._engine&&a.destroy()}}_handleEngineFatal(){var t,e;this._forceLeaflet||(this._forceLeaflet=!0,this._loading?null===(e=this._startingEngine)||void 0===e||e.destroy():(null===(t=this._engine)||void 0===t||t.destroy(),this._engine=void 0,this._entityHandles=[],this._zoneHandles=[],this._zoneCircleHandles=[],this._pathHandles=[],this._removeEditableLocations(),this._focusPoints=[],this._focusZonePoints=[],this._pendingFit=void 0,this._hasFitted=!1,this._loaded=!1,this._loadMap()))}_handleEngineClick(t){0===this._clickCount&&setTimeout(()=>{1===this._clickCount&&u.r(this,"map-clicked",{location:t}),this._clickCount=0},250),this._clickCount++}_withProgrammaticFit(t){this._isProgrammaticFit=!0,t(),setTimeout(()=>{this._isProgrammaticFit=!1},F)}fitMap(t){var e,i;if(null!=t&&t.unpause_autofit&&(this._pauseAutoFit=!1),!this._engine||!this._config)return;if(this._deferIfUnsized(()=>this.fitMap(t)))return;const a=this.fitZones||!this._focusPoints.length?this._focusZonePoints:[];if(!(this._focusPoints.length||a.length||null!==(e=this.editableLocations)&&void 0!==e&&e.length))return this._withProgrammaticFit(()=>{this._engine.setView([this._config.latitude,this._config.longitude],(null==t?void 0:t.zoom)||this.zoom)}),void(this._hasFitted=!0);const r=[...this._focusPoints,...a];let o=a.length>0;const n=null!==(i=this.editableLocations)&&void 0!==i?i:[],s=n.filter(t=>!1!==t.fit);(s.length?s:n).forEach(t=>{t.radius?(o=!0,r.push(...g.R(t.location,t.radius))):r.push(t.location)});const l=o?r:g.z(r);this._withProgrammaticFit(()=>{var e,i;this._engine.fitBounds(l,{maxZoom:(null==t?void 0:t.zoom)||this.zoom,pad:null!==(e=null==t?void 0:t.pad)&&void 0!==e?e:.5,padding:null!==(i=null==t?void 0:t.padding)&&void 0!==i?i:this.fitPadding,animate:this._hasFitted})}),this._hasFitted=!0}_deferIfUnsized(t){return this._engine.hasUsableSize()?(this._pendingFit=void 0,!1):(this._pendingFit=t,!0)}_runPendingFit(){if(this._pendingFit&&this._engine&&this._engine.hasUsableSize()){const t=this._pendingFit;this._pendingFit=void 0,t()}}panTo(t){var e;null===(e=this._engine)||void 0===e||e.panTo(t)}containsLocation(t){var e,i;return null!==(e=null===(i=this._engine)||void 0===i?void 0:i.containsLocation(t))&&void 0!==e&&e}setView(t,e){this._engine?(this._pendingFit=void 0,this._engine.setView(t,e)):this._pendingFit=()=>this.setView(t,e)}getView(){var t;return null===(t=this._engine)||void 0===t?void 0:t.getView()}fitBounds(t,e){this._pauseAutoFit=!0,this._engine?this._deferIfUnsized(()=>this.fitBounds(t,e))||(this._withProgrammaticFit(()=>{var i;this._engine.fitBounds(t,{maxZoom:(null==e?void 0:e.zoom)||this.zoom,pad:null!==(i=null==e?void 0:e.pad)&&void 0!==i?i:.5,animate:this._hasFitted,padding:null==e?void 0:e.padding,fly:null==e?void 0:e.fly})}),this._hasFitted=!0):this._pendingFit=()=>this.fitBounds(t,e)}_drawEditableLocations(){var t,e;const i=this._engine;if(!i)return!1;const a=T(i),r=null!==(t=i.editing)&&void 0!==t?t:a,o=new Set((null!==(e=this.editableLocations)&&void 0!==e?e:[]).map(t=>t.id));let n=!1;for(const[t,e]of this._editableHandles){var s;if(!o.has(t))null===(s=e.cleanup)||void 0===s||s.call(e),e.handle.remove(),this._editableHandles.delete(t),n=!0}if(!this.editableLocations)return n;const l=getComputedStyle(this).getPropertyValue("--accent-color");for(const t of this.editableLocations){var d,c,h,p;const{id:e}=t,i=null!==(d=t.title)&&void 0!==d?d:null===(c=this._i18n)||void 0===c?void 0:c.localize("ui.components.map.location"),o=!!t.element&&!!t.title,s=this._editableHandles.get(e),f=t.radius?"circle":"marker";if(s&&s.kind===f&&H(s.source,t)){"circle"===s.kind?s.handle.update(t.location,t.radius):s.handle.setLocation(t.location),s.source=t;continue}var m;if(s)null===(m=s.cleanup)||void 0===m||m.call(s),s.handle.remove();else n=!0;if("circle"===f){var b,g;const a=r.addEditableCircle(t.location,{radius:t.radius,color:t.color||l,centerElement:t.element,centerSize:t.elementSize,title:i,nativeTitle:!o,moveable:t.locationEditable,resizable:t.radiusEditable,resizeLabel:t.title?null===(b=this._i18n)||void 0===b?void 0:b.localize("ui.components.map.radius_of",{name:t.title}):null===(g=this._i18n)||void 0===g?void 0:g.localize("ui.components.map.radius"),onMove:t=>u.r(this,"editable-location-moved",{id:e,location:t}),onResize:t=>u.r(this,"editable-location-resized",{id:e,radius:t}),onClick:t.activatable?()=>u.r(this,"editable-location-clicked",{id:e}):void 0});this._editableHandles.set(e,{kind:f,source:t,handle:a,cleanup:o?this._attachTooltip(t.element,t.title):void 0});continue}const v=null!==(h=t.element)&&void 0!==h?h:document.createElement("div");t.element||(v.className="editable-circle-center");let _,y=!1;if(t.activatable){const t=()=>{y=!1},i=t=>{t.stopPropagation(),y||u.r(this,"editable-location-clicked",{id:e})},a=t=>{"Enter"!==t.key&&" "!==t.key||(t.preventDefault(),u.r(this,"editable-location-clicked",{id:e}))};v.addEventListener("pointerdown",t),v.addEventListener("click",i),v.addEventListener("keydown",a),_=()=>{v.removeEventListener("pointerdown",t),v.removeEventListener("click",i),v.removeEventListener("keydown",a)}}const k=(t.locationEditable?r:a).addDraggableMarker(v,t.location,{size:null!==(p=t.elementSize)&&void 0!==p?p:[16,16],interactive:!0,focusable:!!t.activatable,title:i,nativeTitle:!o,onDragEnd:t=>{y=!0,u.r(this,"editable-location-moved",{id:e,location:t})}}),w=o?this._attachTooltip(t.element,t.title):void 0;this._editableHandles.set(e,{kind:f,source:t,cleanup:()=>{null==_||_(),null==w||w()},handle:k})}return n}_attachTooltip(t,e){t.id||(t.id="ha-map-editable-"+this._tooltipCount++);const i=document.createElement("ha-tooltip");return i.for=t.id,i.textContent=e,this.shadowRoot.append(i),()=>i.remove()}_removeEditableLocations(){for(const e of this._editableHandles.values()){var t;null===(t=e.cleanup)||void 0===t||t.call(e),e.handle.remove()}this._editableHandles.clear()}_computePathTooltip(t,e){var i;let a;return a=t.fullDatetime?c.r(e.timestamp,this._i18n.locale,this._config):o.c(e.timestamp)?h.i(e.timestamp,this._i18n.locale,this._config):h.X(e.timestamp,this._i18n.locale,this._config),`${z.D(null!==(i=t.name)&&void 0!==i?i:"")}<br>${a}`}_drawPaths(){var t;if(!this._i18n||!this._config||!this._engine)return;const e=null!==(t=this.paths)&&void 0!==t?t:[];if(this._pathHandles.splice(e.length).forEach(t=>t.remove()),!e.length)return;const i=getComputedStyle(this).getPropertyValue("--dark-primary-color");e.forEach((t,e)=>{let a,r;t.gradualOpacity&&(a=t.gradualOpacity/(t.points.length-2),r=1-t.gradualOpacity);const o=[],n=[];for(let e=0;e<t.points.length-1;e++){const i=t.gradualOpacity?r+e*a:void 0,s=t.points[e],l=t.points[e+1];if(n.push({location:s.point,opacity:i,tooltipHtml:this._computePathTooltip(t,s)}),Math.abs(s.point[1]-l.point[1])<=180)o.push({points:[s.point,l.point],opacity:i});else{const t=(l.point[1]-s.point[1]+540)%360-180;let e;e=0===t?(s.point[0]+l.point[0])/2:s.point[0]+(l.point[0]-s.point[0])*(s.point[1]>0?180-s.point[1]:-180-s.point[1])/t;const a=[e,s.point[1]>0?180:-180],r=[e,l.point[1]>0?180:-180];o.push({points:[s.point,a],opacity:i}),o.push({points:[r,l.point],opacity:i})}}const s=t.points.length-1;if(s>=0){const e=t.gradualOpacity?r+s*a:void 0;n.push({location:t.points[s].point,opacity:e,tooltipHtml:this._computePathTooltip(t,t.points[s])})}const l={color:t.color||i,segments:o,markers:n},d=this._pathHandles[e];d?d.update(l):this._pathHandles.push(this._engine.addPath(l))})}_drawEntities(){var t;const e=null===(t=this._hub)||void 0===t?void 0:t.states,i=this._engine;if(!e||!i||!this._formatters)return;this._entityHandles.forEach(t=>t.remove()),this._entityHandles=[],this._focusPoints=[],this._zoneHandles.forEach(t=>t.remove()),this._zoneHandles=[],this._focusZonePoints=[];let a=0;if(!this.entities)return this._zoneCircleHandles.splice(0).forEach(t=>t.remove()),this._entityMarkers.clear(),this._clusterAvatars.clear(),void i.setClustering(null);this._watchRegistry();const r=getComputedStyle(this);this._zonePositions={},this._zoneRadii={};for(const t of this.entities){const i=e.get(B(t));!i||"zone"!==p.t(i)||!this.renderPassive&&i.attributes.passive||"number"==typeof i.attributes.latitude&&"number"==typeof i.attributes.longitude&&(this._zonePositions[i.entity_id]=[i.attributes.latitude,i.attributes.longitude],"number"==typeof i.attributes.radius&&(this._zoneRadii[i.entity_id]=i.attributes.radius))}const o=new Set;for(const t of this.entities){var n,s;const l=e.get(B(t));if(!l)continue;const d="string"!=typeof t?t.name:void 0,c=null!=d?d:this._formatters.formatEntityName(l),{passive:h,icon:b,radius:f,entity_picture:v}=l.attributes,_=m.H(l,e);if(!_)continue;const{latitude:k,longitude:M,gpsAccuracy:z}=_,x=[k,M];if("zone"===p.t(l)){if(h&&!this.renderPassive)continue;const e="string"!=typeof t&&t.hide_radius,o=!h&&"string"!=typeof t&&t.color?t.color:y.Y(l.entity_id,!!h,this._entityReg,r);if(!e&&f){const t={radius:f,color:o},e=this._zoneCircleHandles[a];e?e.update(x,t):this._zoneCircleHandles.push(i.addCircle(x,t)),a++}const n=w.x({color:o,icon:b,name:c});if(this.interactiveZones){const t=t=>{t.stopPropagation(),u.r(this,"hass-more-info",{entityId:l.entity_id})};n.addEventListener("click",t),n.addEventListener("keydown",e=>{"Enter"!==e.key&&" "!==e.key||(e.preventDefault(),t(e))})}this._zoneHandles.push(i.addMarker(n,x,{size:[36,36],interactive:this.interactiveZones,title:c})),"string"!=typeof t&&!1===t.focus||(!e&&f?this._focusZonePoints.push(...g.R(x,f)):this._focusZonePoints.push(x));continue}const P="string"!=typeof t&&"state"===t.label_mode?this._formatters.formatEntityState(l):"string"!=typeof t&&"attribute"===t.label_mode&&void 0!==t.attribute?this._formatters.formatEntityAttributeValue(l,t.attribute):null!=d?d:c.split(" ").map(t=>t[0]).join("").substr(0,3),S=B(t),C=Y(this._entityMarkers,S,!o.has(S));o.add(S),C.showIcon="string"!=typeof t&&"icon"===t.label_mode,C.entityId=S,C.entityName=P,C.entityUnit="string"!=typeof t&&t.unit&&"attribute"===t.label_mode?t.unit:"",C.entityPicture=!v||"string"!=typeof t&&t.label_mode?"":this._connection.hassUrl(v);const A=("string"!=typeof t?t.color:void 0)||y.l(S,this._entityReg,r);let F;if(C.entityColor=A,C.selected="string"!=typeof t&&null!==(n=t.selected)&&void 0!==n&&n,C.floating=!0,["person","device_tracker"].includes(p.t(l))){const t=l.attributes.in_zones;if(Array.isArray(t)&&t.length>0){const i=m._(t,e);i&&this._zonePositions[i.entity_id]&&(F=i.entity_id)}else Array.isArray(t)&&["not_home",E.X,E._].includes(l.state)||(F=this._zoneContaining(x,z))}const $={entityId:S,title:c,picture:C.entityPicture||void 0,label:P,showIcon:C.showIcon,unit:null!==(s=C.entityUnit)&&void 0!==s?s:"",color:A,selected:C.selected,zoneId:F},R=z||(C.selected?G:0),H=R>0&&!("string"!=typeof t&&t.hide_accuracy);this._entityHandles.push(i.addMarker(C,x,{...L.i(this._getMarkerSize(r),C.selected),title:c,cluster:!C.selected,raised:C.selected,clusterData:$,decoration:H?{radius:R,color:A,outline:R>Q}:void 0})),"string"!=typeof t&&!1===t.focus||this._focusPoints.push(x)}this._zoneCircleHandles.splice(a).forEach(t=>t.remove());const l=new Set(this.entities.map(B));for(const t of[this._entityMarkers,this._clusterAvatars])for(const e of t.keys())l.has(e)||t.delete(e);i.setClustering(this.clusterMarkers?{radius:K,iconBuilder:this._createClusterBubble,groupKey:t=>{var e;return null===(e=t.clusterData)||void 0===e?void 0:e.zoneId},groupRadius:X}:null)}_zoneContaining(t,e=0){let i,a=1/0,r=1/0;for(const[n,s]of Object.entries(this._zoneRadii)){var o;if(null!==(o=this._hub)&&void 0!==o&&null!==(o=o.get(n))&&void 0!==o&&o.attributes.passive)continue;const l=g.S(t,this._zonePositions[n]);l-e<s&&(s<a||s===a&&l<r)&&(i=n,a=s,r=l)}return i}_drawScaleRuler(){var t,e;null===(t=this._engine)||void 0===t||t.setScaleRuler(this.scaleRuler?{metric:"km"===(null===(e=this._config)||void 0===e||null===(e=e.unit_system)||void 0===e?void 0:e.length)}:null)}_getMarkerSize(t){const e=t.getPropertyValue("--ha-marker-size"),i=parseFloat(e);return Number.isNaN(i)?48:i}async _attachObserver(){this._resizeObserver||(this._resizeObserver=new ResizeObserver(()=>{var t;null===(t=this._engine)||void 0===t||t.invalidateSize(),this._runPendingFit()})),this._resizeObserver.observe(this)}constructor(){super(),this._statesRevision=0,this.clickable=!1,this.autoFit=!1,this.renderPassive=!1,this.interactiveZones=!1,this.fitZones=!1,this.zoomPosition="topleft",this._zonePositions={},this._zoneRadii={},this.themeMode="auto",this.zoom=14,this.clusterMarkers=!0,this.scaleRuler=!1,this._loaded=!1,this._editableHandles=new Map,this._entityReg=[],this._entityHandles=[],this._tooltipCount=0,this._entityMarkers=new Map,this._clusterAvatars=new Map,this._zoneHandles=[],this._zoneCircleHandles=[],this._pathHandles=[],this._focusPoints=[],this._focusZonePoints=[],this._clickCount=0,this._isProgrammaticFit=!1,this._pauseAutoFit=!1,this._handleVisibilityChange=async()=>{document.hidden||setTimeout(()=>{this._pauseAutoFit=!1},500)},this._statesChanged=()=>{this._statesRevision++},this._resolveMapStyle=l.A(f.k),this._mapDrawn=!1,this._mapFailed=!1,this._skeletonLoading=new C.A(this,()=>this.isConnected&&!this._mapDrawn&&!this._mapFailed),this._loading=!1,this._forceLeaflet=!1,this._setupAttempt=0,this._hasFitted=!1,this._createClusterBubble=(t,e,i,a=!1)=>{var r;const o=t.map(t=>t.clusterData),n=a||o.length<=N?o:o.slice(0,N-1),s=o.length-n.length,l=!(null===(r=this.paths)||void 0===r||!r.length),d=document.createElement("div");d.className="cluster-bubble";const c=new Set;for(const t of n){var h,u,p,m,b,g;const e=Y(this._clusterAvatars,null==t?void 0:t.entityId,!c.has(null!==(h=null==t?void 0:t.entityId)&&void 0!==h?h:""));var f;if(null!=t&&t.entityId&&c.add(t.entityId),e.entityId=null==t?void 0:t.entityId,e.entityName=null!==(u=null==t?void 0:t.label)&&void 0!==u?u:"",e.entityUnit=null!==(p=null==t?void 0:t.unit)&&void 0!==p?p:"",e.showIcon=null!==(m=null==t?void 0:t.showIcon)&&void 0!==m&&m,e.entityPicture=null!==(b=null==t?void 0:t.picture)&&void 0!==b?b:"",e.entityColor=null==t?void 0:t.color,l)e.style.setProperty("--ha-marker-color",null!==(f=null==t?void 0:t.color)&&void 0!==f?f:"var(--primary-color)"),e.style.setProperty("--ha-marker-border-width","2px");else e.style.removeProperty("--ha-marker-color"),e.style.removeProperty("--ha-marker-border-width");e.selected=null!==(g=null==t?void 0:t.selected)&&void 0!==g&&g,k.I(e),a&&k.l(e,null==t?void 0:t.title,!0),d.appendChild(e)}const v=a?Math.max(1,Math.floor((this.offsetWidth-2*j-2*D+O)/(I+O))):n.length,_=Math.min(n.length,v),y=Math.ceil(n.length/v);let w=_*I+(_-1)*O+2*D;if(s>0){const t=document.createElement("span");t.className="more",t.textContent=s>W?`${W}+`:`+${s}`,d.appendChild(t),w+=U+O}const M=y*I+(y-1)*O+2*D+V,z=document.createElement("div");z.className="cluster-marker";const x=document.createElement("div");x.className="cluster-bubble-tail",z.append(d,x);const E=i?this._zonePositions[i]:void 0;return{element:z,size:[w,M],location:E,anchor:[w/2,M+(E?18+q:9)]}},new d.T(this,x.K,t=>{t!==this._hub&&(this._unsubscribeStates(),this._hub=t,this._statesChanged())})}}tt.styles=n.A`
    :host {
      display: block;
      height: 300px;
    }
    #map {
      height: 100%;
      /* The map arrives in one piece: the container carries the cartography's
         own ground, and fades in with the markers once a frame is drawn */
      background-color: #f4efe6;
      /* Hidden rather than transparent: the controls and markers in here are
         not to be clicked or tabbed to before they are on screen */
      visibility: hidden;
      opacity: 0;
      transition: opacity var(--ha-animation-duration-fast, 150ms) ease-in;
      /* A cluster bubble and its tail cast a single shadow around their
         combined silhouette (drop-shadow on the wrapper), so no shadow seam
         appears between the bubble and its tail. */
      --ha-cluster-shadow: drop-shadow(0 1px 2px rgba(0, 0, 0, 0.08))
        drop-shadow(0 1px 3px rgba(0, 0, 0, 0.12));
    }
    #map.drawn {
      visibility: visible;
      opacity: 1;
    }
    #map.clickable {
      cursor: pointer;
    }
    /* Bubble avatars open their entity; the expanded bubble around them
       takes no click of its own */
    .maplibregl-marker ha-entity-marker {
      cursor: pointer;
    }
    /* A drag that starts on a marker pans the map like anywhere else;
       markers that drag themselves keep their own cursor */
    .maplibregl-canvas-container.maplibregl-interactive:active
      .maplibregl-marker:not(.maplibregl-marker-draggable),
    .maplibregl-canvas-container.maplibregl-interactive:active
      .maplibregl-marker:not(.maplibregl-marker-draggable)
      ha-entity-marker {
      cursor: grabbing !important;
    }
    .maplibregl-marker {
      transition:
        opacity var(--ha-animation-duration-fast),
        visibility var(--ha-animation-duration-fast);
    }
    .maplibregl-marker-covered {
      visibility: hidden;
      pointer-events: none;
    }
    /* A zone fades in once the bubble over it is opaque, not through it */
    .zone-circle:not(.maplibregl-marker-covered) {
      transition-delay: var(--ha-animation-duration-fast);
    }
    #map.dark {
      background: #191b2c;
      --ha-cluster-shadow: drop-shadow(0 1px 2px rgba(0, 0, 0, 0.4))
        drop-shadow(0 1px 3px rgba(0, 0, 0, 0.5));
    }
    #map.forced-dark {
      color: #ffffff;
      --map-filter: invert(0.9) hue-rotate(170deg) brightness(1.5) contrast(1.2)
        saturate(0.3);
    }
    #map.forced-light {
      background: #ffffff;
      color: #000000;
      --map-filter: invert(0);
    }
    /* Zoomed out the sky fades out and the globe is left on a transparent
       canvas, so what surrounds it is this element. The same sky in both
       themes, day or night: a glow where the sphere sits at the widest zoom
       out -- MapLibre's own atmosphere carries the edge from there in -- over
       a gradient that lightens towards the top. */
    #map.space {
      --ha-map-space-glow: rgba(255, 255, 255, 0.95);
      --ha-map-space-haze: rgba(255, 255, 255, 0.45);
      --ha-map-space-fade: rgba(255, 255, 255, 0);
      --ha-map-space-high: #dbe8f8;
      --ha-map-space-low: #7aa5d3;
      background-color: var(--ha-map-space-low);
      background-image:
        radial-gradient(
          circle at 50% 50%,
          var(--ha-map-space-glow) 18%,
          var(--ha-map-space-haze) 24%,
          var(--ha-map-space-fade) 34%
        ),
        linear-gradient(
          180deg,
          var(--ha-map-space-high) 0%,
          var(--ha-map-space-low) 100%
        );
      background-repeat: no-repeat;
    }
    #map.space.dark {
      --ha-map-space-glow: rgba(126, 158, 224, 0.5);
      --ha-map-space-haze: rgba(86, 110, 170, 0.22);
      --ha-map-space-fade: rgba(86, 110, 170, 0);
      --ha-map-space-high: #141a30;
      --ha-map-space-low: #05060f;
    }
    #map.clickable:active,
    #map:active {
      cursor: grabbing;
    }
    /* The tail is a rotated square whose upper half sits under the bubble;
       drawn behind it, so it never covers an avatar's frame or selected ring */
    .cluster-bubble-tail {
      position: relative;
      z-index: -1;
    }
    /* Only the raster fallback is inverted for dark mode, the vector style
       ships its own dark cartography. */
    .leaflet-tile-pane .leaflet-tile {
      filter: var(--map-filter);
    }
    /* MapLibre's stylesheet loads after the map shows; until then these are
       the rules its canvas needs. */
    .maplibregl-map {
      position: relative;
      overflow: hidden;
    }
    .maplibregl-canvas {
      position: absolute;
      top: 0;
      left: 0;
    }
    .maplibregl-ctrl-bottom-left,
    .maplibregl-ctrl-bottom-right {
      /* Lets a card keep the attribution and scale clear of an overlay */
      margin-bottom: var(--ha-map-bottom-inset, 0);
    }
    .maplibregl-ctrl-top-left,
    .maplibregl-ctrl-bottom-left {
      margin-left: var(--ha-map-left-inset, 0);
    }
    .maplibregl-ctrl-top-right,
    .maplibregl-ctrl-bottom-right {
      margin-right: var(--ha-map-right-inset, 0);
    }
    .dark .maplibregl-ctrl.maplibregl-ctrl-group {
      background-color: #1c1c1c;
    }
    .dark .maplibregl-ctrl-group button + button {
      border-top-color: #313131;
    }
    .dark .maplibregl-ctrl button .maplibregl-ctrl-icon {
      filter: invert(1);
    }
    /* Not inherited from the page, which may be in the other mode */
    .maplibregl-ctrl.maplibregl-ctrl-attrib {
      color: #000000;
    }
    .dark .maplibregl-ctrl.maplibregl-ctrl-attrib {
      background-color: rgba(28, 28, 28, 0.6);
      color: #ffffff;
    }
    .dark .maplibregl-ctrl-attrib.maplibregl-compact {
      background-color: #1c1c1c;
    }
    .dark .maplibregl-ctrl-attrib a {
      color: rgba(255, 255, 255, 0.85);
    }
    .dark .maplibregl-ctrl-attrib-button {
      filter: invert(1);
    }
    /* MapLibre's stylesheet, linked into this root, wins on equal specificity */
    .maplibregl-popup-content {
      padding: 8px !important;
      font-size: var(--ha-font-size-s);
      font-family: var(--ha-font-family-body);
      background: rgba(80, 80, 80, 0.9) !important;
      color: white !important;
      border-radius: var(--ha-border-radius-sm) !important;
      box-shadow: none !important;
      text-align: center;
    }
    .maplibregl-popup-anchor-bottom .maplibregl-popup-tip {
      border-top-color: rgba(80, 80, 80, 0.9) !important;
    }
    .maplibregl-popup-anchor-top .maplibregl-popup-tip {
      border-bottom-color: rgba(80, 80, 80, 0.9) !important;
    }
    .maplibregl-ctrl-bottom-left {
      direction: ltr;
    }
    .dark .leaflet-bar a {
      background-color: #1c1c1c;
      color: #ffffff;
    }
    .dark .leaflet-bar a:hover {
      background-color: #313131;
    }
    ${n.i(_.x)}
    .named-icon {
      display: flex;
      align-items: center;
      justify-content: center;
      flex-direction: column;
      text-align: center;
      color: var(--primary-text-color);
    }
    .leaflet-pane {
      z-index: 0 !important;
    }
    .cluster-marker {
      display: flex;
      flex-direction: column;
      align-items: center;
      isolation: isolate;
      filter: var(--ha-cluster-shadow);
    }
    /* The wrapper carries the shadow around the bubble-plus-tail outline, so
       the bubble itself drops its own to avoid a seam at the tail. */
    .cluster-marker .cluster-bubble {
      filter: none;
    }
    .cluster-bubble-tail {
      width: ${Z}px;
      height: ${Z}px;
      margin-top: ${-Z/2}px;
      border-radius: 2px;
      background: var(--card-background-color, #fff);
      transform: rotate(45deg);
    }
    .cluster-bubble {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: center;
      max-width: 100%;
      gap: ${O}px;
      padding: ${D}px;
      box-sizing: border-box;
      background: var(--card-background-color, #fff);
      border-radius: 14px;
      filter: var(--ha-cluster-shadow);
      --ha-marker-size: ${I}px;
      --ha-marker-selected-scale: 1;
      --ha-marker-color: transparent;
      --ha-marker-border-width: 1px;
      --ha-marker-font-size: var(--ha-font-size-s);
      /* distinguish letter tiles from the bubble background */
      --ha-marker-background: var(--ha-color-fill-neutral-quiet-resting);
    }
    .cluster-bubble .more {
      flex: none;
      width: ${U}px;
      height: ${I}px;
      display: flex;
      align-items: center;
      justify-content: center;
      border-radius: 10px;
      background: var(--ha-color-fill-neutral-quiet-resting, #f0f0f0);
      color: var(--primary-text-color, #212121);
      font-size: var(--ha-font-size-s);
      font-weight: var(--ha-font-weight-medium);
    }
    .cluster-bubble ha-entity-marker {
      flex: none;
    }
    ${n.i(w.N)}
    .leaflet-bottom {
      /* Lets a card keep the attribution and scale clear of an overlay */
      margin-bottom: var(--ha-map-bottom-inset, 0);
    }
    .leaflet-left {
      margin-left: var(--ha-map-left-inset, 0);
    }
    .leaflet-right {
      margin-right: var(--ha-map-right-inset, 0);
    }
    .leaflet-control,
    .leaflet-top,
    .leaflet-bottom {
      z-index: 1 !important;
    }
    .leaflet-control-scale {
      cursor: unset !important;
    }
    .leaflet-control-scale-line {
      --scale-ruler-color: var(--ha-color-on-surface-default);
      --scale-ruler-surface: var(--ha-color-surface-default);
      font-size: var(--ha-font-size-s);
      font-family: var(--ha-font-family-body);
      color: var(--scale-ruler-color) !important;
      background: color-mix(
        in srgb,
        var(--scale-ruler-surface) 80%,
        transparent
      ) !important;
      text-shadow: none !important;
      direction: ltr;
    }
    /* the theme tokens follow the page, so forced modes need the opposite values */
    #map.forced-light .leaflet-control-scale-line {
      --scale-ruler-color: var(--ha-color-neutral-05);
      --scale-ruler-surface: var(--ha-color-white);
    }
    #map.forced-dark .leaflet-control-scale-line {
      --scale-ruler-color: var(--ha-color-neutral-95);
      --scale-ruler-surface: var(--ha-color-neutral-10);
    }
    .leaflet-left .leaflet-control-scale {
      margin-left: 10px !important;
    }
    .leaflet-bottom .leaflet-control-scale {
      margin-bottom: 10px !important;
    }
    .leaflet-tooltip {
      padding: 8px;
      font-size: var(--ha-font-size-s);
      background: rgba(80, 80, 80, 0.9) !important;
      color: white !important;
      border-radius: var(--ha-border-radius-sm);
      box-shadow: none !important;
      text-align: center;
    }
  `,r._([s.w()],tt.prototype,"_statesRevision",void 0),r._([s.w(),d.F({context:x.W,subscribe:!0,transform:({config:t})=>t})],tt.prototype,"_config",void 0),r._([s.w(),d.F({context:x.v,subscribe:!0})],tt.prototype,"_ui",void 0),r._([s.w(),d.F({context:x.k,subscribe:!0})],tt.prototype,"_i18n",void 0),r._([s.w(),d.F({context:x.F,subscribe:!0})],tt.prototype,"_formatters",void 0),r._([s.w(),d.F({context:x.D,subscribe:!0})],tt.prototype,"_connection",void 0),r._([s.M({attribute:!1})],tt.prototype,"entities",void 0),r._([s.M({attribute:!1})],tt.prototype,"paths",void 0),r._([s.M({attribute:!1})],tt.prototype,"editableLocations",void 0),r._([s.M({type:Boolean})],tt.prototype,"clickable",void 0),r._([s.M({attribute:"auto-fit",type:Boolean})],tt.prototype,"autoFit",void 0),r._([s.M({attribute:"render-passive",type:Boolean})],tt.prototype,"renderPassive",void 0),r._([s.M({attribute:"interactive-zones",type:Boolean})],tt.prototype,"interactiveZones",void 0),r._([s.M({attribute:"fit-zones",type:Boolean})],tt.prototype,"fitZones",void 0),r._([s.M({attribute:!1})],tt.prototype,"fitPadding",void 0),r._([s.M({attribute:"zoom-position"})],tt.prototype,"zoomPosition",void 0),r._([s.M({attribute:"theme-mode",type:String})],tt.prototype,"themeMode",void 0),r._([s.M({attribute:!1})],tt.prototype,"mapStyle",void 0),r._([s.M({type:Number})],tt.prototype,"zoom",void 0),r._([s.M({attribute:"cluster-markers",type:Boolean})],tt.prototype,"clusterMarkers",void 0),r._([s.M({attribute:"scale-ruler",type:Boolean})],tt.prototype,"scaleRuler",void 0),r._([s.w()],tt.prototype,"_loaded",void 0),r._([s.P("#map")],tt.prototype,"_mapElement",void 0),r._([s.w()],tt.prototype,"_entityReg",void 0),tt=r._([s.E("ha-map")],tt),i.d(e,{},{$:R}),a()}catch(t){a(t)}})},1628(t,e,i){i(66257),i(94015),i(61282),i(84047),i(41288),i(28047),i(59571),i(81893),i(54620),i(19635),i(58262);var a=i(73138),r=i(32033);const o="X-Map-Tiles-Token",n=[0,400,1e3],s=[2e3,5e3,1e4,15e3];let l,d,c,h,u,p,m,b;const g=new Set,f=async t=>{const e=await t.sendMessagePromise({type:"map_tiles/access_token"});e.token!==l&&(l=e.token,g.forEach(t=>t(l)))},v=async(t,e)=>{for(const i of e){if(l)return;i&&await r.l(i);try{return void await f(t)}catch{}}},_=()=>{if(!m)return;const t=m;f(t).then(()=>y(t)).catch(()=>{})},y=t=>{l&&!u&&(u=setInterval(()=>{f(null!=m?m:t).catch(()=>{})},12e5)),p!==t&&(null==p||p.removeEventListener("ready",_),p=t,t.addEventListener("ready",_))},k=()=>m?(null!=b||(b=f(m).catch(()=>{}).finally(()=>{b=void 0})),b):Promise.resolve(),w=t=>(g.add(t),()=>g.delete(t)),M=()=>(null!=d?d:location.origin).replace(/\/+$/,"");i.d(e,{O:()=>k,X:()=>w,Z:()=>a.Z},{b:t=>t.startsWith("/")?`${M()}${t}`:t,p:async t=>{var e;if(m=t,d=null===(e=t.options.auth)||void 0===e?void 0:e.data.hassUrl,l||(null!=c||(c=v(t,n).finally(()=>{c=void 0})),await c),l)return y(t),l;null!=h||(h=v(t,s).then(()=>y(t)).finally(()=>{h=void 0}))},r:t=>{let e;try{e=new URL(t,M())}catch{return{url:t}}if(!e.pathname.startsWith(`${a.Z}/`))return{url:e.href};const i=new URL(`${M()}${e.pathname}${e.search}`);return l?i.origin===location.origin?{url:i.href,headers:{[o]:l}}:(i.searchParams.set("token",l),{url:i.href}):{url:i.href}}})}}]);
//# sourceMappingURL=85882.074cd707b8485b84.js.map