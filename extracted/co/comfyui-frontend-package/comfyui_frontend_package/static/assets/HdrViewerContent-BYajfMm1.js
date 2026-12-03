import"./rolldown-runtime-CM1DJQSe.js";import{Et as e,G as t,L as n,Ot as r,Ut as i,W as a,ct as o,f as s,gt as c,kt as l,nt as u,p as d,st as f,tt as p,ut as m,x as h,yt as g}from"./vendor-three-D96YW4ff.js";import{C as _,Et as v,F as y,G as b,Gt as x,H as S,It as C,L as w,O as T,P as E,R as D,S as O,Tt as k,U as A,Xt as j,b as M,bt as N,dt as P,lt as F,ot as I,qt as L,st as ee,xt as te,zt as R}from"./vendor-vue-core-k_I8bHBE.js";import{r as z}from"./vendor-i18n-DJjRmqmt.js";import{t as B}from"./Button-DhNTboR3.js";import{n as V}from"./downloadUtil-ClwICev8.js";import{r as H,s as U}from"./hdrFormatUtil-kbuILfla.js";import{t as W}from"./histogramUtil-ChFnB6_u.js";var G=[.3127,.329],K={sRGB:{red:[.64,.33],green:[.3,.6],blue:[.15,.06],white:G},"Rec.2020":{red:[.708,.292],green:[.17,.797],blue:[.131,.046],white:G}},q=Object.keys(K),J=[1,0,0,0,1,0,0,0,1];function rgbToXyz(e){let[t,n]=e.red,[r,i]=e.green,[a,o]=e.blue,[s,c]=e.white,l=s/c,u=(1-s-c)/c,d=t*(o-i)+a*(i-n)+r*(n-o),f=l*(o-i)-r*(o-1+o*(l+u))+a*(i-1+i*(l+u)),p=l*(n-o)+t*(o-1+o*(l+u))-a*(n-1+n*(l+u)),m=l*(i-n)-t*(i-1+i*(l+u))+r*(n-1+n*(l+u)),h=f/d,g=p/d,_=m/d;return[h*t,g*r,_*a,h*n,g*i,_*o,h*(1-t-n),g*(1-r-i),_*(1-a-o)]}function multiply(e,t){let n=Array.from({length:9},()=>0);for(let r=0;r<3;r++)for(let i=0;i<3;i++){let a=0;for(let n=0;n<3;n++)a+=e[r*3+n]*t[n*3+i];n[r*3+i]=a}return n}function invert(e){let[t,n,r,i,a,o,s,c,l]=e,u=t*(a*l-o*c)-n*(i*l-o*s)+r*(i*c-a*s);if(u===0)return J;let d=1/u;return[(a*l-o*c)*d,(r*c-n*l)*d,(n*o-r*a)*d,(o*s-i*l)*d,(t*l-r*s)*d,(r*i-t*o)*d,(i*c-a*s)*d,(n*s-t*c)*d,(t*a-n*i)*d]}var Y=invert(rgbToXyz(K.sRGB));function gamutToSrgbMatrix(e){return e===`sRGB`?J:multiply(Y,rgbToXyz(K[e]))}function matchesGamut(e,t){let n=K[t],r=.01;return Math.abs(e.redX-n.red[0])<r&&Math.abs(e.redY-n.red[1])<r&&Math.abs(e.greenX-n.green[0])<r&&Math.abs(e.greenY-n.green[1])<r&&Math.abs(e.blueX-n.blue[0])<r&&Math.abs(e.blueY-n.blue[1])<r&&Math.abs(e.whiteX-n.white[0])<r&&Math.abs(e.whiteY-n.white[1])<r}function detectGamutFromChromaticities(e){return e?q.find(t=>matchesGamut(e,t))??`sRGB`:`sRGB`}var X=`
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
`;function computeImageStats(e,t,n){let r=1/0,i=-1/0,a=0,o=0,s=0,c=0,l=0;for(let u=0;u<t;u++){let t=e(u);if(Number.isNaN(t)){c++;continue}if(!Number.isFinite(t)){l++;continue}(n!==4||u%n!==3)&&(t<r&&(r=t),t>i&&(i=t),a+=t,o+=t*t,s++)}if(s===0)return{min:0,max:0,mean:0,stdDev:0,nanCount:c,infCount:l};let u=a/s,d=Math.max(0,o/s-u*u);return{min:r,max:i,mean:u,stdDev:Math.sqrt(d),nanCount:c,infCount:l}}function computeChannelHistograms(e,t,n,r=256){let i=r-1,a=new Uint32Array(r),o=new Uint32Array(r),s=new Uint32Array(r),c=new Uint32Array(r),l=n===4?new Uint32Array(r):null,accumulate=(e,t)=>{if(Number.isNaN(t))return;let n=Math.floor(Math.max(0,t)*r);e[n>i?i:n]++};for(let r=0;r+n-1<t;r+=n){let t=e(r),i=n>=3?e(r+1):t,u=n>=3?e(r+2):t;accumulate(a,t),accumulate(o,i),accumulate(s,u),l&&accumulate(l,e(r+3)),accumulate(c,n>=3?.2126*t+.7152*i+.0722*u:t)}return{r:a,g:o,b:s,a:l,luminance:c}}var WebGLViewport=class{renderer;resizeObserver=null;constructor(e){this.renderer=e}observeResize(e,t){typeof ResizeObserver>`u`||(this.resizeObserver?.disconnect(),this.resizeObserver=new ResizeObserver(()=>t()),this.resizeObserver.observe(e))}disposeRenderer(){this.resizeObserver?.disconnect(),this.resizeObserver=null,this.renderer.forceContextLoss(),this.renderer.domElement.dispatchEvent(new Event(`webglcontextlost`,{bubbles:!0,cancelable:!0})),this.renderer.dispose(),this.renderer.domElement.remove()}},Q=.05,ne=64,re=8,ie=[`rgb`,`r`,`g`,`b`,`a`,`luminance`],ae={rgb:0,r:1,g:2,b:3,a:4,luminance:5};function createLoader(e){if(H(e)?.toLowerCase().endsWith(`.hdr`))return new s;let t=new d;return t.setDataType(a),t}function makeReader(e,t){return t===1016?t=>n.fromHalfFloat(e[t]):t=>e[t]}function loadHdrTexture(e){return new Promise((t,n)=>{createLoader(e).load(e,(e,n)=>{let r=n.header?.chromaticities;t({texture:e,gamut:detectGamutFromChromaticities(r)})},void 0,n)})}function useHdrViewer(){let n=C(0),a=C(!0),s=C(!1),d=C(!0),_=C(`sRGB`),v=C(`rgb`),y=C(!0),b=C(null),x=C(null),S=C(null),w=R(null),T=C(null),D=E(()=>{let e=w.value;if(!e)return null;switch(v.value){case`r`:return e.r;case`g`:return e.g;case`b`:return e.b;case`a`:return e.a;default:return e.luminance}}),O=R(null),k=null,A=null,j=null,M=null,N=null,P=null,F=null,I=1,L=!1,z=null,B=0,V=0,H=4,U=new e,W=new i;function requestRender(){!k||L||(L=!0,requestAnimationFrame(()=>{L=!1,k&&j&&M&&k.render(j,M)}))}function containerSize(){let e=O.value;return{width:e?.clientWidth||1,height:e?.clientHeight||1}}function updateProjection(){if(!M)return;let{width:e,height:t}=containerSize(),n=.5*e/t;M.left=-n,M.right=n,M.top=.5,M.bottom=-.5,M.updateProjectionMatrix()}function fitView(){if(!M)return;let{width:e,height:t}=containerSize(),n=e/t;M.zoom=Math.min(1,n/I),M.position.set(0,0,1),M.updateProjectionMatrix(),requestRender()}function applyUniforms(){if(!N)return;N.uniforms.uGain.value=2**n.value,N.uniforms.uDither.value=a.value,N.uniforms.uClipWarnings.value=s.value,N.uniforms.uCheckerboard.value=d.value,N.uniforms.uChannel.value=ae[v.value];let e=gamutToSrgbMatrix(_.value);N.uniforms.uGamutToSRGB.value.set(e[0],e[1],e[2],e[3],e[4],e[5],e[6],e[7],e[8]),requestRender()}function buildScene(){k=new h({antialias:!1,alpha:!1}),A=new WebGLViewport(k),k.outputColorSpace=u,k.setPixelRatio(window.devicePixelRatio),k.setClearColor(657930,1),j=new r,M=new c(-1,1,1,-1,.1,10),M.position.set(0,0,1),N=new l({glslVersion:t,vertexShader:X,fragmentShader:Z,uniforms:{uImage:{value:null},uGamutToSRGB:{value:new o},uGain:{value:1},uChannel:{value:0},uDither:{value:!0},uClipWarnings:{value:!1},uClipRange:{value:new i(0,1)},uCheckerboard:{value:!0},uCheckerSize:{value:re*k.getPixelRatio()}}}),P=new m(new g(1,1),N),j.add(P)}function resize(){if(!k)return;let{width:e,height:t}=containerSize();k.setSize(e,t,!1),updateProjection(),requestRender()}function setTexture(e){if(!N||!P)return;e.colorSpace=u,e.minFilter=p,e.magFilter=p,e.needsUpdate=!0;let{width:t,height:n,data:r}=e.image;F=e,I=t/n,P.scale.set(I,1,1),N.uniforms.uImage.value=e,x.value=`${t} x ${n}`,r&&(B=t,V=n,H=r.length/(t*n),z=makeReader(r,e.type),S.value=computeImageStats(z,r.length,H),w.value=computeChannelHistograms(z,r.length,H))}async function mount(e,t){O.value=e,y.value=!0,b.value=null;try{buildScene(),e.appendChild(k.domElement),k.domElement.classList.add(`block`,`size-full`),resize(),applyUniforms(),attachInteractions(k.domElement),A.observeResize(e,resize);let{texture:n,gamut:r}=await loadHdrTexture(t);if(!N||!P){n.dispose();return}_.value=r,setTexture(n),applyUniforms(),fitView()}catch(e){b.value=e instanceof Error?e.message:String(e),dispose()}finally{y.value=!1}}function normalizeExposure(){let e=S.value?.max??0;n.value=e>0?-Math.log2(e):0}function attachInteractions(e){e.addEventListener(`wheel`,onWheel,{passive:!1}),e.addEventListener(`pointerdown`,onPointerDown),e.addEventListener(`pointermove`,onHoverMove),e.addEventListener(`pointerleave`,onHoverLeave)}function onWheel(e){if(!M)return;e.preventDefault();let t=Math.exp(-e.deltaY*.001),n=f.clamp(M.zoom*t,Q,ne);M.zoom=n,M.updateProjectionMatrix(),requestRender()}let G=null;function onPointerDown(e){M&&(G={x:e.clientX,y:e.clientY,camX:M.position.x,camY:M.position.y},window.addEventListener(`pointermove`,onPointerMove),window.addEventListener(`pointerup`,onPointerUp))}function onPointerMove(e){if(!M||!G)return;let{height:t}=containerSize(),n=1/(t*M.zoom);M.position.x=G.camX-(e.clientX-G.x)*n,M.position.y=G.camY+(e.clientY-G.y)*n,requestRender()}function onPointerUp(){G=null,window.removeEventListener(`pointermove`,onPointerMove),window.removeEventListener(`pointerup`,onPointerUp)}function onHoverMove(e){if(!M||!P||!k||G||!z)return;let t=k.domElement.getBoundingClientRect();W.x=(e.clientX-t.left)/t.width*2-1,W.y=-((e.clientY-t.top)/t.height*2-1),U.setFromCamera(W,M);let n=U.intersectObject(P).at(0);if(!n?.uv){T.value=null;return}let r=f.clamp(Math.floor(n.uv.x*B),0,B-1),i=f.clamp(Math.floor(n.uv.y*V),0,V-1),a=(i*B+r)*H;T.value={x:r,y:V-1-i,r:z(a),g:z(a+1),b:z(a+2),a:H===4?z(a+3):null}}function onHoverLeave(){T.value=null}function dispose(){window.removeEventListener(`pointermove`,onPointerMove),window.removeEventListener(`pointerup`,onPointerUp),k&&(k.domElement.removeEventListener(`wheel`,onWheel),k.domElement.removeEventListener(`pointerdown`,onPointerDown),k.domElement.removeEventListener(`pointermove`,onHoverMove),k.domElement.removeEventListener(`pointerleave`,onHoverLeave)),A?.disposeRenderer(),F?.dispose(),N?.dispose(),P?.geometry.dispose(),k=null,A=null,j=null,M=null,N=null,P=null,F=null,z=null}return te([n,a,s,d,_,v],applyUniforms),ee(dispose),{exposureStops:n,dither:a,clipWarnings:s,checkerboard:d,gamut:_,channel:v,loading:y,error:b,dimensions:x,stats:S,histogram:D,pixel:T,mount,dispose,fitView,normalizeExposure}}var oe={class:`flex size-full bg-background`},se={class:`relative flex-1`},ce={key:0,class:`absolute inset-0 flex items-center justify-center`},le={key:1,role:`alert`,class:`absolute inset-0 flex flex-col items-center justify-center gap-2`},ue={class:`text-sm`},de={key:2,class:`absolute top-2 left-2 rounded-sm bg-background/80 px-2 py-1 font-mono text-xs`,"data-testid":`hdr-pixel-readout`},fe={class:`flex w-72 flex-col`,"data-testid":`hdr-viewer-sidebar`},pe={class:`flex-1 overflow-y-auto p-4`},me={class:`space-y-2`},he={class:`space-y-4 p-2`},ge={class:`flex flex-col gap-2`},_e=[`aria-label`],ve={class:`space-y-4 p-2`},ye={class:`flex flex-col gap-2`},be=[`aria-label`],xe=[`value`],Se={class:`flex flex-col gap-2`},Ce=[`aria-label`],we=[`value`],Te={class:`space-y-4 p-2`},Ee={class:`flex items-center gap-2`},De={for:`hdr-dither`,class:`cursor-pointer`},Oe={class:`flex items-center gap-2`},ke={for:`hdr-clip`,class:`cursor-pointer`},Ae={class:`flex items-center gap-2`},je={for:`hdr-checkerboard`,class:`cursor-pointer`},Me={key:0,class:`space-y-2 p-2`},Ne={viewBox:`0 0 1 1`,preserveAspectRatio:`none`,class:`aspect-3/2 w-full rounded-sm bg-secondary`},Pe=[`d`],$={key:1,class:`space-y-1 p-2 text-xs tabular-nums`},Fe={key:0,class:`flex justify-between`},Ie={class:`flex justify-between`},Le={class:`flex justify-between`},Re={class:`flex justify-between`},ze={class:`flex justify-between`},Be={key:1,class:`flex justify-between text-destructive`},Ve={key:2,class:`flex justify-between text-destructive`},He={class:`p-4`},Ue={class:`flex gap-2`},We=b({__name:`HdrViewerContent`,props:{imageUrl:{}},setup(e){let{t}=z(),n=useHdrViewer(),r=q,i=ie,a=N(`containerRef`),o=E(()=>{let e=n.exposureStops.value;return`${e>0?`+`:``}${e.toFixed(1)}`}),s=E(()=>n.histogram.value?W(n.histogram.value):``),c=E(()=>{switch(n.channel.value){case`r`:return`text-red-500`;case`g`:return`text-green-500`;case`b`:return`text-blue-500`;default:return`text-foreground`}}),l=E(()=>({rgb:t(`hdrViewer.channels.rgb`),r:t(`hdrViewer.channels.r`),g:t(`hdrViewer.channels.g`),b:t(`hdrViewer.channels.b`),a:t(`hdrViewer.channels.a`),luminance:t(`hdrViewer.channels.luminance`)}));function formatNum(e){return Number.isFinite(e)?Math.abs(e)>=1e3||e!==0&&Math.abs(e)<.001?e.toExponential(3):e.toFixed(4):String(e)}function handleDownload(){V(U(e.imageUrl))}return I(()=>{a.value&&n.mount(a.value,e.imageUrl)}),(e,t)=>(F(),D(`div`,oe,[y(`div`,se,[y(`div`,{ref_key:`containerRef`,ref:a,class:`absolute size-full`,"data-testid":`hdr-viewer-canvas`},null,512),x(n).loading.value?(F(),D(`div`,ce,j(e.$t(`g.loading`))+`... `,1)):x(n).error.value?(F(),D(`div`,le,[t[6]||=y(`i`,{class:`icon-[lucide--image-off] size-12`},null,-1),y(`p`,ue,j(e.$t(`hdrViewer.failedToLoad`)),1)])):w(``,!0),x(n).pixel.value?(F(),D(`div`,de,[y(`div`,null,j(x(n).pixel.value.x)+`, `+j(x(n).pixel.value.y),1),y(`div`,null,[S(j(formatNum(x(n).pixel.value.r))+` `+j(formatNum(x(n).pixel.value.g))+` `+j(formatNum(x(n).pixel.value.b))+` `,1),x(n).pixel.value.a===null?w(``,!0):(F(),D(T,{key:0},[S(j(formatNum(x(n).pixel.value.a)),1)],64))])])):w(``,!0)]),y(`div`,fe,[y(`div`,pe,[y(`div`,me,[y(`div`,he,[y(`div`,ge,[y(`label`,null,j(e.$t(`hdrViewer.exposure`))+`: `+j(o.value),1),v(y(`input`,{"onUpdate:modelValue":t[0]||=e=>x(n).exposureStops.value=e,type:`range`,min:`-10`,max:`10`,step:`0.1`,class:`w-full`,"aria-label":e.$t(`hdrViewer.exposure`)},null,8,_e),[[_,x(n).exposureStops.value,void 0,{number:!0}]])]),A(x(B),{variant:`secondary`,class:`w-full`,onClick:x(n).normalizeExposure},{default:k(()=>[S(j(e.$t(`hdrViewer.normalizeExposure`)),1)]),_:1},8,[`onClick`])]),y(`div`,ve,[y(`div`,ye,[y(`label`,null,j(e.$t(`hdrViewer.channel`)),1),v(y(`select`,{"onUpdate:modelValue":t[1]||=e=>x(n).channel.value=e,class:`w-full rounded-sm bg-secondary px-2 py-1`,"aria-label":e.$t(`hdrViewer.channel`)},[(F(!0),D(T,null,P(x(i),e=>(F(),D(`option`,{key:e,value:e},j(l.value[e]),9,xe))),128))],8,be),[[O,x(n).channel.value]])]),y(`div`,Se,[y(`label`,null,j(e.$t(`hdrViewer.sourceGamut`)),1),v(y(`select`,{"onUpdate:modelValue":t[2]||=e=>x(n).gamut.value=e,class:`w-full rounded-sm bg-secondary px-2 py-1`,"aria-label":e.$t(`hdrViewer.sourceGamut`)},[(F(!0),D(T,null,P(x(r),e=>(F(),D(`option`,{key:e,value:e},j(e),9,we))),128))],8,Ce),[[O,x(n).gamut.value]])])]),y(`div`,Te,[y(`div`,Ee,[v(y(`input`,{id:`hdr-dither`,"onUpdate:modelValue":t[3]||=e=>x(n).dither.value=e,type:`checkbox`,class:`size-4 cursor-pointer accent-muted-foreground`},null,512),[[M,x(n).dither.value]]),y(`label`,De,j(e.$t(`hdrViewer.dither`)),1)]),y(`div`,Oe,[v(y(`input`,{id:`hdr-clip`,"onUpdate:modelValue":t[4]||=e=>x(n).clipWarnings.value=e,type:`checkbox`,class:`size-4 cursor-pointer accent-muted-foreground`},null,512),[[M,x(n).clipWarnings.value]]),y(`label`,ke,j(e.$t(`hdrViewer.clipWarnings`)),1)]),y(`div`,Ae,[v(y(`input`,{id:`hdr-checkerboard`,"onUpdate:modelValue":t[5]||=e=>x(n).checkerboard.value=e,type:`checkbox`,class:`size-4 cursor-pointer accent-muted-foreground`},null,512),[[M,x(n).checkerboard.value]]),y(`label`,je,j(e.$t(`hdrViewer.checkerboard`)),1)])]),s.value?(F(),D(`div`,Me,[y(`label`,null,j(e.$t(`hdrViewer.histogram`)),1),(F(),D(`svg`,Ne,[y(`path`,{d:s.value,class:L(c.value),fill:`currentColor`,"fill-opacity":`0.5`,stroke:`none`},null,10,Pe)]))])):w(``,!0),x(n).stats.value?(F(),D(`div`,$,[x(n).dimensions.value?(F(),D(`div`,Fe,[y(`span`,null,j(e.$t(`hdrViewer.resolution`)),1),y(`span`,null,j(x(n).dimensions.value),1)])):w(``,!0),y(`div`,Ie,[y(`span`,null,j(e.$t(`hdrViewer.min`)),1),y(`span`,null,j(formatNum(x(n).stats.value.min)),1)]),y(`div`,Le,[y(`span`,null,j(e.$t(`hdrViewer.max`)),1),y(`span`,null,j(formatNum(x(n).stats.value.max)),1)]),y(`div`,Re,[y(`span`,null,j(e.$t(`hdrViewer.mean`)),1),y(`span`,null,j(formatNum(x(n).stats.value.mean)),1)]),y(`div`,ze,[y(`span`,null,j(e.$t(`hdrViewer.stdDev`)),1),y(`span`,null,j(formatNum(x(n).stats.value.stdDev)),1)]),x(n).stats.value.nanCount?(F(),D(`div`,Be,[y(`span`,null,j(e.$t(`hdrViewer.nan`)),1),y(`span`,null,j(x(n).stats.value.nanCount),1)])):w(``,!0),x(n).stats.value.infCount?(F(),D(`div`,Ve,[y(`span`,null,j(e.$t(`hdrViewer.inf`)),1),y(`span`,null,j(x(n).stats.value.infCount),1)])):w(``,!0)])):w(``,!0)])]),y(`div`,He,[y(`div`,Ue,[A(x(B),{variant:`secondary`,class:`flex-1`,onClick:x(n).fitView},{default:k(()=>[S(j(e.$t(`hdrViewer.fitView`)),1)]),_:1},8,[`onClick`]),A(x(B),{variant:`secondary`,class:`flex-1`,onClick:handleDownload},{default:k(()=>[S(j(e.$t(`g.downloadImage`)),1)]),_:1})])])])]))}});export{We as default};