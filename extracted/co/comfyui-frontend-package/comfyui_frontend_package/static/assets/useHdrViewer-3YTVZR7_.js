import"./rolldown-runtime-CWfV2p-C.js";import{At as e,Dt as t,G as n,Gt as r,L as i,W as a,_t as o,bt as s,ct as c,dt as l,f as u,kt as d,lt as f,nt as p,p as m,rt as h,x as g}from"./vendor-three-CAmSSdaQ.js";import{Bt as _,Lt as v,P as y,St as b,ct as ee}from"./vendor-vue-core-C8iMKLmT.js";import{i as x}from"./hdrFormatUtil-DRIj7kyI.js";var S=[.3127,.329],C={sRGB:{red:[.64,.33],green:[.3,.6],blue:[.15,.06],white:S},"Rec.2020":{red:[.708,.292],green:[.17,.797],blue:[.131,.046],white:S}},w=Object.keys(C),T=[1,0,0,0,1,0,0,0,1];function rgbToXyz(e){let[t,n]=e.red,[r,i]=e.green,[a,o]=e.blue,[s,c]=e.white,l=s/c,u=(1-s-c)/c,d=t*(o-i)+a*(i-n)+r*(n-o),f=l*(o-i)-r*(o-1+o*(l+u))+a*(i-1+i*(l+u)),p=l*(n-o)+t*(o-1+o*(l+u))-a*(n-1+n*(l+u)),m=l*(i-n)-t*(i-1+i*(l+u))+r*(n-1+n*(l+u)),h=f/d,g=p/d,_=m/d;return[h*t,g*r,_*a,h*n,g*i,_*o,h*(1-t-n),g*(1-r-i),_*(1-a-o)]}function multiply(e,t){let n=Array.from({length:9},()=>0);for(let r=0;r<3;r++)for(let i=0;i<3;i++){let a=0;for(let n=0;n<3;n++)a+=e[r*3+n]*t[n*3+i];n[r*3+i]=a}return n}function invert(e){let[t,n,r,i,a,o,s,c,l]=e,u=t*(a*l-o*c)-n*(i*l-o*s)+r*(i*c-a*s);if(u===0)return T;let d=1/u;return[(a*l-o*c)*d,(r*c-n*l)*d,(n*o-r*a)*d,(o*s-i*l)*d,(t*l-r*s)*d,(r*i-t*o)*d,(i*c-a*s)*d,(n*s-t*c)*d,(t*a-n*i)*d]}var E=invert(rgbToXyz(C.sRGB));function gamutToSrgbMatrix(e){return e===`sRGB`?T:multiply(E,rgbToXyz(C[e]))}function matchesGamut(e,t){let n=C[t],r=.01;return Math.abs(e.redX-n.red[0])<r&&Math.abs(e.redY-n.red[1])<r&&Math.abs(e.greenX-n.green[0])<r&&Math.abs(e.greenY-n.green[1])<r&&Math.abs(e.blueX-n.blue[0])<r&&Math.abs(e.blueY-n.blue[1])<r&&Math.abs(e.whiteX-n.white[0])<r&&Math.abs(e.whiteY-n.white[1])<r}function detectGamutFromChromaticities(e){return e?w.find(t=>matchesGamut(e,t))??`sRGB`:`sRGB`}var te=`
out vec2 vUv;

void main() {
  vUv = uv;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`,D=`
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
`;function computeImageStats(e,t,n){let r=1/0,i=-1/0,a=0,o=0,s=0,c=0,l=0;for(let u=0;u<t;u++){let t=e(u);Number.isNaN(t)?c++:Number.isFinite(t)?(n!==4||u%n!==3)&&(t<r&&(r=t),t>i&&(i=t),a+=t,o+=t*t,s++):l++}if(s===0)return{min:0,max:0,mean:0,stdDev:0,nanCount:c,infCount:l};let u=a/s,d=Math.max(0,o/s-u*u);return{min:r,max:i,mean:u,stdDev:Math.sqrt(d),nanCount:c,infCount:l}}function computeChannelHistograms(e,t,n,r=256){let i=r-1,a=new Uint32Array(r),o=new Uint32Array(r),s=new Uint32Array(r),c=new Uint32Array(r),l=n===4?new Uint32Array(r):null,accumulate=(e,t)=>{if(Number.isNaN(t))return;let n=Math.floor(Math.max(0,t)*r);e[n>i?i:n]++};for(let r=0;r+n-1<t;r+=n){let t=e(r),i=n>=3?e(r+1):t,u=n>=3?e(r+2):t;accumulate(a,t),accumulate(o,i),accumulate(s,u),l&&accumulate(l,e(r+3)),accumulate(c,n>=3?.2126*t+.7152*i+.0722*u:t)}return{r:a,g:o,b:s,a:l,luminance:c}}var WebGLViewport=class{renderer;resizeObserver=null;constructor(e){this.renderer=e}observeResize(e,t){typeof ResizeObserver<`u`&&(this.resizeObserver?.disconnect(),this.resizeObserver=new ResizeObserver(()=>t()),this.resizeObserver.observe(e))}disposeRenderer(){this.resizeObserver?.disconnect(),this.resizeObserver=null,this.renderer.forceContextLoss(),this.renderer.domElement.dispatchEvent(new Event(`webglcontextlost`,{bubbles:!0,cancelable:!0})),this.renderer.dispose(),this.renderer.domElement.remove()}},O=.05,k=64,A=8,j=[`rgb`,`r`,`g`,`b`,`a`,`luminance`],M={rgb:0,r:1,g:2,b:3,a:4,luminance:5};function createLoader(e){if(x(e)?.toLowerCase().endsWith(`.hdr`))return new u;let t=new m;return t.setDataType(a),t}function makeReader(e,t){return t===1016?t=>i.fromHalfFloat(e[t]):t=>e[t]}function loadHdrTexture(e){return new Promise((t,n)=>{createLoader(e).load(e,(e,n)=>{let r=n.header?.chromaticities;t({texture:e,gamut:detectGamutFromChromaticities(r)})},void 0,n)})}function useHdrViewer(){let i=v(0),a=v(!0),u=v(!1),m=v(!0),x=v(`sRGB`),S=v(`rgb`),C=v(!0),w=v(null),T=v(null),E=v(null),j=_(null),N=v(null),P=v(!0),F=v(null),I=y(()=>{let e=j.value;if(!e)return null;switch(S.value){case`r`:return e.r;case`g`:return e.g;case`b`:return e.b;case`a`:return e.a;default:return e.luminance}}),L=_(null),R=null,z=null,B=null,V=null,H=null,U=null,W=null,G=1,K=!1,q=null,J=0,Y=0,X=4,Z=new t,Q=new r;function requestRender(){R&&!K&&(K=!0,requestAnimationFrame(()=>{K=!1,R&&B&&V&&R.render(B,V)}))}function containerSize(){let e=L.value;return{width:e?.clientWidth||1,height:e?.clientHeight||1}}function updateProjection(){if(!V)return;let{width:e,height:t}=containerSize(),n=.5*e/t;V.left=-n,V.right=n,V.top=.5,V.bottom=-.5,V.updateProjectionMatrix()}function syncPixelScale(){V&&Y&&(F.value=containerSize().height*V.zoom/Y)}function fitZoom(){let{width:e,height:t}=containerSize();return Math.min(1,e/t/G)}function setCameraZoom(e){if(!V)return;let t=Math.min(O,fitZoom());V.zoom=c.clamp(e,t,k),V.updateProjectionMatrix(),syncPixelScale(),requestRender()}function fitView(){V&&(V.position.set(0,0,1),P.value=!0,setCameraZoom(fitZoom()))}function leaveFit(e){if(!V)return;let t=V.zoom;setCameraZoom(e),V.zoom!==t&&(P.value=!1)}function zoomForPixelScale(e){return e*Y/containerSize().height}function zoomBy(e){V&&leaveFit(V.zoom*e)}function zoomToPixelScale(e){Y&&(P.value=!1,setCameraZoom(zoomForPixelScale(e)))}function applyUniforms(){if(!H)return;H.uniforms.uGain.value=2**i.value,H.uniforms.uDither.value=a.value,H.uniforms.uClipWarnings.value=u.value,H.uniforms.uCheckerboard.value=m.value,H.uniforms.uChannel.value=M[S.value];let e=gamutToSrgbMatrix(x.value);H.uniforms.uGamutToSRGB.value.set(e[0],e[1],e[2],e[3],e[4],e[5],e[6],e[7],e[8]),requestRender()}function buildScene(){R=new g({antialias:!1,alpha:!1}),z=new WebGLViewport(R),R.outputColorSpace=h,R.setPixelRatio(window.devicePixelRatio),R.setClearColor(657930,1),B=new d,V=new o(-1,1,1,-1,.1,10),V.position.set(0,0,1),H=new e({glslVersion:n,vertexShader:te,fragmentShader:D,uniforms:{uImage:{value:null},uGamutToSRGB:{value:new f},uGain:{value:1},uChannel:{value:0},uDither:{value:!0},uClipWarnings:{value:!1},uClipRange:{value:new r(0,1)},uCheckerboard:{value:!0},uCheckerSize:{value:A*R.getPixelRatio()}}}),U=new l(new s(1,1),H),B.add(U)}function resize(){let e=L.value;if(!R||!e?.clientWidth||!e.clientHeight)return;let{width:t,height:n}=containerSize();R.setSize(t,n,!1),updateProjection(),P.value?fitView():F.value!==null&&setCameraZoom(zoomForPixelScale(F.value)),requestRender()}function setTexture(e){if(!H||!U)return;e.colorSpace=h,e.minFilter=p,e.magFilter=p,e.needsUpdate=!0;let{width:t,height:n,data:r}=e.image;W=e,G=t/n,U.scale.set(G,1,1),H.uniforms.uImage.value=e,T.value=`${t} x ${n}`,r&&(J=t,Y=n,X=r.length/(t*n),q=makeReader(r,e.type),E.value=computeImageStats(q,r.length,X),j.value=computeChannelHistograms(q,r.length,X))}async function mount(e,t){L.value=e,C.value=!0,w.value=null;try{buildScene(),e.appendChild(R.domElement),R.domElement.classList.add(`block`,`size-full`),resize(),applyUniforms(),attachInteractions(R.domElement),z.observeResize(e,resize);let{texture:n,gamut:r}=await loadHdrTexture(t);if(!H||!U){n.dispose();return}x.value=r,setTexture(n),applyUniforms(),fitView()}catch(e){w.value=e instanceof Error?e.message:String(e),dispose()}finally{C.value=!1}}function normalizeExposure(){let e=E.value?.max??0;i.value=e>0?-Math.log2(e):0}function attachInteractions(e){e.addEventListener(`wheel`,onWheel,{passive:!1}),e.addEventListener(`pointerdown`,onPointerDown),e.addEventListener(`pointermove`,onHoverMove),e.addEventListener(`pointerleave`,onHoverLeave)}function onWheel(e){V&&(e.preventDefault(),zoomBy(Math.exp(-e.deltaY*.001)))}let $=null;function onPointerDown(e){V&&!$&&($={pointerId:e.pointerId,x:e.clientX,y:e.clientY,camX:V.position.x,camY:V.position.y},window.addEventListener(`pointermove`,onPointerMove),window.addEventListener(`pointerup`,onPointerUp),window.addEventListener(`pointercancel`,onPointerUp))}function onPointerMove(e){if(!V||e.pointerId!==$?.pointerId)return;if(e.buttons===0){endDrag();return}let{height:t}=containerSize(),n=1/(t*V.zoom);V.position.x=$.camX-(e.clientX-$.x)*n,V.position.y=$.camY+(e.clientY-$.y)*n,(e.clientX!==$.x||e.clientY!==$.y)&&(P.value=!1),requestRender()}function onPointerUp(e){e.pointerId===$?.pointerId&&endDrag()}function endDrag(){$=null,window.removeEventListener(`pointermove`,onPointerMove),window.removeEventListener(`pointerup`,onPointerUp),window.removeEventListener(`pointercancel`,onPointerUp)}function onHoverMove(e){if(!V||!U||!R||$||!q)return;let t=R.domElement.getBoundingClientRect();Q.x=(e.clientX-t.left)/t.width*2-1,Q.y=-((e.clientY-t.top)/t.height*2-1),Z.setFromCamera(Q,V);let n=Z.intersectObject(U).at(0);if(!n?.uv){N.value=null;return}let r=c.clamp(Math.floor(n.uv.x*J),0,J-1),i=c.clamp(Math.floor(n.uv.y*Y),0,Y-1),a=(i*J+r)*X;N.value={x:r,y:Y-1-i,r:q(a),g:q(a+1),b:q(a+2),a:X===4?q(a+3):null}}function onHoverLeave(){N.value=null}function dispose(){window.removeEventListener(`pointermove`,onPointerMove),window.removeEventListener(`pointerup`,onPointerUp),window.removeEventListener(`pointercancel`,onPointerUp),R&&(R.domElement.removeEventListener(`wheel`,onWheel),R.domElement.removeEventListener(`pointerdown`,onPointerDown),R.domElement.removeEventListener(`pointermove`,onHoverMove),R.domElement.removeEventListener(`pointerleave`,onHoverLeave)),z?.disposeRenderer(),W?.dispose(),H?.dispose(),U?.geometry.dispose(),R=null,z=null,B=null,V=null,H=null,U=null,W=null,q=null}return b([i,a,u,m,x,S],applyUniforms),ee(dispose),{exposureStops:i,dither:a,clipWarnings:u,checkerboard:m,gamut:x,channel:S,loading:C,error:w,dimensions:T,stats:E,histogram:I,pixel:N,fitted:P,pixelScale:F,mount,dispose,fitView,zoomBy,zoomToPixelScale,normalizeExposure}}export{useHdrViewer as n,w as r,j as t};