import"./rolldown-runtime-CWfV2p-C.js";import{Bt as e,C as t,Dt as n,Et as r,F as i,G as a,H as o,Jt as s,Kt as c,L as l,Lt as u,O as d,P as f,R as p,S as m,St as h,U as g,Zt as _,b as v,ct as y,ft as b,st as x,ut as S,xt as C}from"./vendor-vue-core-C8iMKLmT.js";import{r as w}from"./vendor-i18n-CUdSLWBn.js";import{n as T}from"./downloadUtil-RL-FDAl9.js";import{t as E}from"./Button-Bg1_fbWb.js";import{At as D,Dt as O,G as k,Gt as A,L as j,W as M,_t as ee,bt as N,ct as P,dt as F,f as I,kt as L,lt as te,nt as R,p as z,rt as B,x as V}from"./vendor-three-CAmSSdaQ.js";import{i as H,s as U}from"./hdrFormatUtil-9hP3INUk.js";import{t as W}from"./histogramUtil-BGUu0Pk0.js";var G=[.3127,.329],K={sRGB:{red:[.64,.33],green:[.3,.6],blue:[.15,.06],white:G},"Rec.2020":{red:[.708,.292],green:[.17,.797],blue:[.131,.046],white:G}},q=Object.keys(K),J=[1,0,0,0,1,0,0,0,1];function rgbToXyz(e){let[t,n]=e.red,[r,i]=e.green,[a,o]=e.blue,[s,c]=e.white,l=s/c,u=(1-s-c)/c,d=t*(o-i)+a*(i-n)+r*(n-o),f=l*(o-i)-r*(o-1+o*(l+u))+a*(i-1+i*(l+u)),p=l*(n-o)+t*(o-1+o*(l+u))-a*(n-1+n*(l+u)),m=l*(i-n)-t*(i-1+i*(l+u))+r*(n-1+n*(l+u)),h=f/d,g=p/d,_=m/d;return[h*t,g*r,_*a,h*n,g*i,_*o,h*(1-t-n),g*(1-r-i),_*(1-a-o)]}function multiply(e,t){let n=Array.from({length:9},()=>0);for(let r=0;r<3;r++)for(let i=0;i<3;i++){let a=0;for(let n=0;n<3;n++)a+=e[r*3+n]*t[n*3+i];n[r*3+i]=a}return n}function invert(e){let[t,n,r,i,a,o,s,c,l]=e,u=t*(a*l-o*c)-n*(i*l-o*s)+r*(i*c-a*s);if(u===0)return J;let d=1/u;return[(a*l-o*c)*d,(r*c-n*l)*d,(n*o-r*a)*d,(o*s-i*l)*d,(t*l-r*s)*d,(r*i-t*o)*d,(i*c-a*s)*d,(n*s-t*c)*d,(t*a-n*i)*d]}var Y=invert(rgbToXyz(K.sRGB));function gamutToSrgbMatrix(e){return e===`sRGB`?J:multiply(Y,rgbToXyz(K[e]))}function matchesGamut(e,t){let n=K[t],r=.01;return Math.abs(e.redX-n.red[0])<r&&Math.abs(e.redY-n.red[1])<r&&Math.abs(e.greenX-n.green[0])<r&&Math.abs(e.greenY-n.green[1])<r&&Math.abs(e.blueX-n.blue[0])<r&&Math.abs(e.blueY-n.blue[1])<r&&Math.abs(e.whiteX-n.white[0])<r&&Math.abs(e.whiteY-n.white[1])<r}function detectGamutFromChromaticities(e){return e?q.find(t=>matchesGamut(e,t))??`sRGB`:`sRGB`}var X=`
out vec2 vUv;

void main() {
  vUv = uv;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`,Z=`
in vec2 vUv;
out vec4 frag_color;

uniform sampler2D uImage;
uniform mat3 uGamutToSRGB;
uniform float uGain;
uniform int uChannel;
uniform bool uDither;
uniform bool uClipWarnings;
uniform vec2 uClipRange;
uniform bool uCheckerboard;
uniform float uCheckerSize;

const float CHECK_DARK_LINEAR = 0.1329;
const float CHECK_LIGHT_LINEAR = 0.3185;

float linearToS(float a) {
  float s = sign(a);
  a = abs(a);
  return s * (a < 0.0031308 ? 12.92 * a : 1.055 * pow(a, 1.0 / 2.4) - 0.055);
}

vec3 linearToSRGB(vec3 c) {
  return vec3(linearToS(c.r), linearToS(c.g), linearToS(c.b));
}

float ign(vec2 p) {
  return fract(52.9829189 * fract(0.06711056 * p.x + 0.00583715 * p.y));
}

float tent(float r) {
  float rp = sqrt(2.0 * r);
  float rn = sqrt(2.0 * r + 1.0) - 1.0;
  return (r < 0.0) ? 0.5 * rn : 0.5 * rp;
}

void main() {
  vec4 texel = texture(uImage, vUv);
  vec3 mapped = uGamutToSRGB * texel.rgb;

  vec3 selected;
  if (uChannel == 1) selected = vec3(mapped.r);
  else if (uChannel == 2) selected = vec3(mapped.g);
  else if (uChannel == 3) selected = vec3(mapped.b);
  else if (uChannel == 4) selected = vec3(texel.a);
  else if (uChannel == 5)
    selected = vec3(dot(mapped, vec3(0.2126, 0.7152, 0.0722)));
  else selected = mapped;

  vec3 exposed = selected * uGain;

  vec3 composited = exposed;
  if (uCheckerboard && uChannel == 0) {
    vec2 cell = floor(gl_FragCoord.xy / uCheckerSize);
    float check = mod(cell.x + cell.y, 2.0) == 0.0
      ? CHECK_DARK_LINEAR
      : CHECK_LIGHT_LINEAR;
    composited += (1.0 - clamp(texel.a, 0.0, 1.0)) * vec3(check);
  }

  vec3 display = linearToSRGB(composited);

  if (uDither) {
    float r = ign(gl_FragCoord.xy) - 0.5;
    display += vec3(tent(r) / 255.0);
  }

  display = clamp(display, 0.0, 1.0);

  if (uClipWarnings) {
    float zebra1 =
      mod(floor((gl_FragCoord.x + gl_FragCoord.y) / 8.0), 2.0) == 0.0 ? 0.0 : 1.0;
    float zebra2 =
      mod(floor((gl_FragCoord.x - gl_FragCoord.y) / 8.0), 2.0) == 0.0 ? 0.0 : 1.0;
    bvec3 over = greaterThan(exposed, vec3(uClipRange.y));
    bvec3 under = lessThan(exposed, vec3(uClipRange.x));
    display = mix(display, vec3(zebra1), vec3(over));
    display = mix(display, vec3(zebra2), vec3(under));
  }

  frag_color = vec4(display, 1.0);
}
`;function computeImageStats(e,t,n){let r=1/0,i=-1/0,a=0,o=0,s=0,c=0,l=0;for(let u=0;u<t;u++){let t=e(u);Number.isNaN(t)?c++:Number.isFinite(t)?(n!==4||u%n!==3)&&(t<r&&(r=t),t>i&&(i=t),a+=t,o+=t*t,s++):l++}if(s===0)return{min:0,max:0,mean:0,stdDev:0,nanCount:c,infCount:l};let u=a/s,d=Math.max(0,o/s-u*u);return{min:r,max:i,mean:u,stdDev:Math.sqrt(d),nanCount:c,infCount:l}}function computeChannelHistograms(e,t,n,r=256){let i=r-1,a=new Uint32Array(r),o=new Uint32Array(r),s=new Uint32Array(r),c=new Uint32Array(r),l=n===4?new Uint32Array(r):null,accumulate=(e,t)=>{if(Number.isNaN(t))return;let n=Math.floor(Math.max(0,t)*r);e[n>i?i:n]++};for(let r=0;r+n-1<t;r+=n){let t=e(r),i=n>=3?e(r+1):t,u=n>=3?e(r+2):t;accumulate(a,t),accumulate(o,i),accumulate(s,u),l&&accumulate(l,e(r+3)),accumulate(c,n>=3?.2126*t+.7152*i+.0722*u:t)}return{r:a,g:o,b:s,a:l,luminance:c}}var WebGLViewport=class{renderer;resizeObserver=null;constructor(e){this.renderer=e}observeResize(e,t){typeof ResizeObserver<`u`&&(this.resizeObserver?.disconnect(),this.resizeObserver=new ResizeObserver(()=>t()),this.resizeObserver.observe(e))}disposeRenderer(){this.resizeObserver?.disconnect(),this.resizeObserver=null,this.renderer.forceContextLoss(),this.renderer.domElement.dispatchEvent(new Event(`webglcontextlost`,{bubbles:!0,cancelable:!0})),this.renderer.dispose(),this.renderer.domElement.remove()}},Q=.05,ne=64,re=8,ie=[`rgb`,`r`,`g`,`b`,`a`,`luminance`],ae={rgb:0,r:1,g:2,b:3,a:4,luminance:5};function createLoader(e){if(H(e)?.toLowerCase().endsWith(`.hdr`))return new I;let t=new z;return t.setDataType(M),t}function makeReader(e,t){return t===1016?t=>j.fromHalfFloat(e[t]):t=>e[t]}function loadHdrTexture(e){return new Promise((t,n)=>{createLoader(e).load(e,(e,n)=>{let r=n.header?.chromaticities;t({texture:e,gamut:detectGamutFromChromaticities(r)})},void 0,n)})}function useHdrViewer(){let t=u(0),n=u(!0),r=u(!1),i=u(!0),a=u(`sRGB`),o=u(`rgb`),s=u(!0),c=u(null),l=u(null),d=u(null),p=e(null),m=u(null),g=f(()=>{let e=p.value;if(!e)return null;switch(o.value){case`r`:return e.r;case`g`:return e.g;case`b`:return e.b;case`a`:return e.a;default:return e.luminance}}),_=e(null),v=null,b=null,x=null,S=null,C=null,w=null,T=null,E=1,j=!1,M=null,I=0,z=0,H=4,U=new O,W=new A;function requestRender(){v&&!j&&(j=!0,requestAnimationFrame(()=>{j=!1,v&&x&&S&&v.render(x,S)}))}function containerSize(){let e=_.value;return{width:e?.clientWidth||1,height:e?.clientHeight||1}}function updateProjection(){if(!S)return;let{width:e,height:t}=containerSize(),n=.5*e/t;S.left=-n,S.right=n,S.top=.5,S.bottom=-.5,S.updateProjectionMatrix()}function fitView(){if(!S)return;let{width:e,height:t}=containerSize(),n=e/t;S.zoom=Math.min(1,n/E),S.position.set(0,0,1),S.updateProjectionMatrix(),requestRender()}function applyUniforms(){if(!C)return;C.uniforms.uGain.value=2**t.value,C.uniforms.uDither.value=n.value,C.uniforms.uClipWarnings.value=r.value,C.uniforms.uCheckerboard.value=i.value,C.uniforms.uChannel.value=ae[o.value];let e=gamutToSrgbMatrix(a.value);C.uniforms.uGamutToSRGB.value.set(e[0],e[1],e[2],e[3],e[4],e[5],e[6],e[7],e[8]),requestRender()}function buildScene(){v=new V({antialias:!1,alpha:!1}),b=new WebGLViewport(v),v.outputColorSpace=B,v.setPixelRatio(window.devicePixelRatio),v.setClearColor(657930,1),x=new L,S=new ee(-1,1,1,-1,.1,10),S.position.set(0,0,1),C=new D({glslVersion:k,vertexShader:X,fragmentShader:Z,uniforms:{uImage:{value:null},uGamutToSRGB:{value:new te},uGain:{value:1},uChannel:{value:0},uDither:{value:!0},uClipWarnings:{value:!1},uClipRange:{value:new A(0,1)},uCheckerboard:{value:!0},uCheckerSize:{value:re*v.getPixelRatio()}}}),w=new F(new N(1,1),C),x.add(w)}function resize(){if(!v)return;let{width:e,height:t}=containerSize();v.setSize(e,t,!1),updateProjection(),requestRender()}function setTexture(e){if(!C||!w)return;e.colorSpace=B,e.minFilter=R,e.magFilter=R,e.needsUpdate=!0;let{width:t,height:n,data:r}=e.image;T=e,E=t/n,w.scale.set(E,1,1),C.uniforms.uImage.value=e,l.value=`${t} x ${n}`,r&&(I=t,z=n,H=r.length/(t*n),M=makeReader(r,e.type),d.value=computeImageStats(M,r.length,H),p.value=computeChannelHistograms(M,r.length,H))}async function mount(e,t){_.value=e,s.value=!0,c.value=null;try{buildScene(),e.appendChild(v.domElement),v.domElement.classList.add(`block`,`size-full`),resize(),applyUniforms(),attachInteractions(v.domElement),b.observeResize(e,resize);let{texture:n,gamut:r}=await loadHdrTexture(t);if(!C||!w){n.dispose();return}a.value=r,setTexture(n),applyUniforms(),fitView()}catch(e){c.value=e instanceof Error?e.message:String(e),dispose()}finally{s.value=!1}}function normalizeExposure(){let e=d.value?.max??0;t.value=e>0?-Math.log2(e):0}function attachInteractions(e){e.addEventListener(`wheel`,onWheel,{passive:!1}),e.addEventListener(`pointerdown`,onPointerDown),e.addEventListener(`pointermove`,onHoverMove),e.addEventListener(`pointerleave`,onHoverLeave)}function onWheel(e){if(!S)return;e.preventDefault();let t=Math.exp(-e.deltaY*.001),n=P.clamp(S.zoom*t,Q,ne);S.zoom=n,S.updateProjectionMatrix(),requestRender()}let G=null;function onPointerDown(e){S&&(G={x:e.clientX,y:e.clientY,camX:S.position.x,camY:S.position.y},window.addEventListener(`pointermove`,onPointerMove),window.addEventListener(`pointerup`,onPointerUp))}function onPointerMove(e){if(!S||!G)return;let{height:t}=containerSize(),n=1/(t*S.zoom);S.position.x=G.camX-(e.clientX-G.x)*n,S.position.y=G.camY+(e.clientY-G.y)*n,requestRender()}function onPointerUp(){G=null,window.removeEventListener(`pointermove`,onPointerMove),window.removeEventListener(`pointerup`,onPointerUp)}function onHoverMove(e){if(!S||!w||!v||G||!M)return;let t=v.domElement.getBoundingClientRect();W.x=(e.clientX-t.left)/t.width*2-1,W.y=-((e.clientY-t.top)/t.height*2-1),U.setFromCamera(W,S);let n=U.intersectObject(w).at(0);if(!n?.uv){m.value=null;return}let r=P.clamp(Math.floor(n.uv.x*I),0,I-1),i=P.clamp(Math.floor(n.uv.y*z),0,z-1),a=(i*I+r)*H;m.value={x:r,y:z-1-i,r:M(a),g:M(a+1),b:M(a+2),a:H===4?M(a+3):null}}function onHoverLeave(){m.value=null}function dispose(){window.removeEventListener(`pointermove`,onPointerMove),window.removeEventListener(`pointerup`,onPointerUp),v&&(v.domElement.removeEventListener(`wheel`,onWheel),v.domElement.removeEventListener(`pointerdown`,onPointerDown),v.domElement.removeEventListener(`pointermove`,onHoverMove),v.domElement.removeEventListener(`pointerleave`,onHoverLeave)),b?.disposeRenderer(),T?.dispose(),C?.dispose(),w?.geometry.dispose(),v=null,b=null,x=null,S=null,C=null,w=null,T=null,M=null}return h([t,n,r,i,a,o],applyUniforms),y(dispose),{exposureStops:t,dither:n,clipWarnings:r,checkerboard:i,gamut:a,channel:o,loading:s,error:c,dimensions:l,stats:d,histogram:g,pixel:m,mount,dispose,fitView,normalizeExposure}}var oe={class:`flex size-full bg-background`},se={class:`relative flex-1`},ce={key:0,class:`absolute inset-0 flex items-center justify-center`},le={key:1,role:`alert`,class:`absolute inset-0 flex flex-col items-center justify-center gap-2`},ue={class:`text-sm`},de={key:2,class:`absolute top-2 left-2 rounded-sm bg-background/80 px-2 py-1 font-mono text-xs`,"data-testid":`hdr-pixel-readout`},fe={class:`flex w-72 flex-col`,"data-testid":`hdr-viewer-sidebar`},pe={class:`flex-1 overflow-y-auto p-4`},me={class:`space-y-2`},he={class:`space-y-4 p-2`},ge={class:`flex flex-col gap-2`},_e=[`aria-label`],ve={class:`space-y-4 p-2`},ye={class:`flex flex-col gap-2`},be=[`aria-label`],xe=[`value`],Se={class:`flex flex-col gap-2`},Ce=[`aria-label`],we=[`value`],Te={class:`space-y-4 p-2`},Ee={class:`flex items-center gap-2`},De={for:`hdr-dither`,class:`cursor-pointer`},Oe={class:`flex items-center gap-2`},ke={for:`hdr-clip`,class:`cursor-pointer`},Ae={class:`flex items-center gap-2`},je={for:`hdr-checkerboard`,class:`cursor-pointer`},Me={key:0,class:`space-y-2 p-2`},Ne={viewBox:`0 0 1 1`,preserveAspectRatio:`none`,class:`aspect-3/2 w-full rounded-sm bg-secondary`},Pe=[`d`],$={key:1,class:`space-y-1 p-2 text-xs tabular-nums`},Fe={key:0,class:`flex justify-between`},Ie={class:`flex justify-between`},Le={class:`flex justify-between`},Re={class:`flex justify-between`},ze={class:`flex justify-between`},Be={key:1,class:`flex justify-between text-destructive`},Ve={key:2,class:`flex justify-between text-destructive`},He={class:`p-4`},Ue={class:`flex gap-2`},We=a({__name:`HdrViewerContent`,props:{imageUrl:{}},setup(e){let{t:a}=w(),u=useHdrViewer(),h=q,y=ie,D=C(`containerRef`),O=f(()=>{let e=u.exposureStops.value;return`${e>0?`+`:``}${e.toFixed(1)}`}),k=f(()=>u.histogram.value?W(u.histogram.value):``),A=f(()=>{switch(u.channel.value){case`r`:return`text-red-500`;case`g`:return`text-green-500`;case`b`:return`text-blue-500`;default:return`text-foreground`}}),j=f(()=>({rgb:a(`hdrViewer.channels.rgb`),r:a(`hdrViewer.channels.r`),g:a(`hdrViewer.channels.g`),b:a(`hdrViewer.channels.b`),a:a(`hdrViewer.channels.a`),luminance:a(`hdrViewer.channels.luminance`)}));function formatNum(e){return Number.isFinite(e)?Math.abs(e)>=1e3||e!==0&&Math.abs(e)<.001?e.toExponential(3):e.toFixed(4):String(e)}function handleDownload(){T(U(e.imageUrl),void 0,`hdr`)}return x(()=>{D.value&&u.mount(D.value,e.imageUrl)}),(e,a)=>(S(),p(`div`,oe,[i(`div`,se,[i(`div`,{ref_key:`containerRef`,ref:D,class:`absolute size-full`,"data-testid":`hdr-viewer-canvas`},null,512),c(u).loading.value?(S(),p(`div`,ce,_(e.$t(`g.loading`))+`... `,1)):c(u).error.value?(S(),p(`div`,le,[a[6]||=i(`i`,{class:`icon-[lucide--image-off] size-12`},null,-1),i(`p`,ue,_(e.$t(`hdrViewer.failedToLoad`)),1)])):l(``,!0),c(u).pixel.value?(S(),p(`div`,de,[i(`div`,null,_(c(u).pixel.value.x)+`, `+_(c(u).pixel.value.y),1),i(`div`,null,[o(_(formatNum(c(u).pixel.value.r))+` `+_(formatNum(c(u).pixel.value.g))+` `+_(formatNum(c(u).pixel.value.b))+` `,1),c(u).pixel.value.a===null?l(``,!0):(S(),p(d,{key:0},[o(_(formatNum(c(u).pixel.value.a)),1)],64))])])):l(``,!0)]),i(`div`,fe,[i(`div`,pe,[i(`div`,me,[i(`div`,he,[i(`div`,ge,[i(`label`,null,_(e.$t(`hdrViewer.exposure`))+`: `+_(O.value),1),n(i(`input`,{"onUpdate:modelValue":a[0]||=e=>c(u).exposureStops.value=e,type:`range`,min:`-10`,max:`10`,step:`0.1`,class:`w-full`,"aria-label":e.$t(`hdrViewer.exposure`)},null,8,_e),[[t,c(u).exposureStops.value,void 0,{number:!0}]])]),g(c(E),{variant:`secondary`,class:`w-full`,onClick:c(u).normalizeExposure},{default:r(()=>[o(_(e.$t(`hdrViewer.normalizeExposure`)),1)]),_:1},8,[`onClick`])]),i(`div`,ve,[i(`div`,ye,[i(`label`,null,_(e.$t(`hdrViewer.channel`)),1),n(i(`select`,{"onUpdate:modelValue":a[1]||=e=>c(u).channel.value=e,class:`w-full rounded-sm bg-secondary px-2 py-1`,"aria-label":e.$t(`hdrViewer.channel`)},[(S(!0),p(d,null,b(c(y),e=>(S(),p(`option`,{key:e,value:e},_(j.value[e]),9,xe))),128))],8,be),[[m,c(u).channel.value]])]),i(`div`,Se,[i(`label`,null,_(e.$t(`hdrViewer.sourceGamut`)),1),n(i(`select`,{"onUpdate:modelValue":a[2]||=e=>c(u).gamut.value=e,class:`w-full rounded-sm bg-secondary px-2 py-1`,"aria-label":e.$t(`hdrViewer.sourceGamut`)},[(S(!0),p(d,null,b(c(h),e=>(S(),p(`option`,{key:e,value:e},_(e),9,we))),128))],8,Ce),[[m,c(u).gamut.value]])])]),i(`div`,Te,[i(`div`,Ee,[n(i(`input`,{id:`hdr-dither`,"onUpdate:modelValue":a[3]||=e=>c(u).dither.value=e,type:`checkbox`,class:`size-4 cursor-pointer accent-muted-foreground`},null,512),[[v,c(u).dither.value]]),i(`label`,De,_(e.$t(`hdrViewer.dither`)),1)]),i(`div`,Oe,[n(i(`input`,{id:`hdr-clip`,"onUpdate:modelValue":a[4]||=e=>c(u).clipWarnings.value=e,type:`checkbox`,class:`size-4 cursor-pointer accent-muted-foreground`},null,512),[[v,c(u).clipWarnings.value]]),i(`label`,ke,_(e.$t(`hdrViewer.clipWarnings`)),1)]),i(`div`,Ae,[n(i(`input`,{id:`hdr-checkerboard`,"onUpdate:modelValue":a[5]||=e=>c(u).checkerboard.value=e,type:`checkbox`,class:`size-4 cursor-pointer accent-muted-foreground`},null,512),[[v,c(u).checkerboard.value]]),i(`label`,je,_(e.$t(`hdrViewer.checkerboard`)),1)])]),k.value?(S(),p(`div`,Me,[i(`label`,null,_(e.$t(`hdrViewer.histogram`)),1),(S(),p(`svg`,Ne,[i(`path`,{d:k.value,class:s(A.value),fill:`currentColor`,"fill-opacity":`0.5`,stroke:`none`},null,10,Pe)]))])):l(``,!0),c(u).stats.value?(S(),p(`div`,$,[c(u).dimensions.value?(S(),p(`div`,Fe,[i(`span`,null,_(e.$t(`hdrViewer.resolution`)),1),i(`span`,null,_(c(u).dimensions.value),1)])):l(``,!0),i(`div`,Ie,[i(`span`,null,_(e.$t(`hdrViewer.min`)),1),i(`span`,null,_(formatNum(c(u).stats.value.min)),1)]),i(`div`,Le,[i(`span`,null,_(e.$t(`hdrViewer.max`)),1),i(`span`,null,_(formatNum(c(u).stats.value.max)),1)]),i(`div`,Re,[i(`span`,null,_(e.$t(`hdrViewer.mean`)),1),i(`span`,null,_(formatNum(c(u).stats.value.mean)),1)]),i(`div`,ze,[i(`span`,null,_(e.$t(`hdrViewer.stdDev`)),1),i(`span`,null,_(formatNum(c(u).stats.value.stdDev)),1)]),c(u).stats.value.nanCount?(S(),p(`div`,Be,[i(`span`,null,_(e.$t(`hdrViewer.nan`)),1),i(`span`,null,_(c(u).stats.value.nanCount),1)])):l(``,!0),c(u).stats.value.infCount?(S(),p(`div`,Ve,[i(`span`,null,_(e.$t(`hdrViewer.inf`)),1),i(`span`,null,_(c(u).stats.value.infCount),1)])):l(``,!0)])):l(``,!0)])]),i(`div`,He,[i(`div`,Ue,[g(c(E),{variant:`secondary`,class:`flex-1`,onClick:c(u).fitView},{default:r(()=>[o(_(e.$t(`hdrViewer.fitView`)),1)]),_:1},8,[`onClick`]),g(c(E),{variant:`secondary`,class:`flex-1`,onClick:handleDownload},{default:r(()=>[o(_(e.$t(`g.downloadImage`)),1)]),_:1})])])])]))}});export{We as default};