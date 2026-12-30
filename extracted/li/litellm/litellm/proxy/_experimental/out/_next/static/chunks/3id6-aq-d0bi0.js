(globalThis.TURBOPACK||(globalThis.TURBOPACK=[])).push(["object"==typeof document?document.currentScript:void 0,760620,e=>{"use strict";var t=e.i(292639),i=e.i(731565),a=e.i(699511);e.s(["f",0,function(){let e=(0,i.f)(),r=(0,a.J)(),{data:l}=(0,t.f)({retryOnMount:!1});return!!e||!r&&(void 0===l||l.values?.disable_blog_posts===!0)}])},731565,e=>{"use strict";var t=e.i(115571),i=e.i(271645);function a(e){let i=t=>{"disableBlogPosts"===t.key&&e()},a=t=>{let{key:i}=t.detail;"disableBlogPosts"===i&&e()};return window.addEventListener("storage",i),window.addEventListener(t.M,a),()=>{window.removeEventListener("storage",i),window.removeEventListener(t.M,a)}}function r(){return"true"===(0,t.t)("disableBlogPosts")}e.s(["f",0,function(){return(0,i.useSyncExternalStore)(a,r,()=>!1)}])},636772,e=>{"use strict";var t=e.i(271645),i=e.i(115571);function a(e){let t=t=>{"disableShowPrompts"===t.key&&e()},a=t=>{let{key:i}=t.detail;"disableShowPrompts"===i&&e()};return window.addEventListener("storage",t),window.addEventListener(i.M,a),()=>{window.removeEventListener("storage",t),window.removeEventListener(i.M,a)}}function r(){return"true"===(0,i.t)("disableShowPrompts")}e.s(["f",0,function(){return(0,t.useSyncExternalStore)(a,r,()=>!1)}])},324694,e=>{"use strict";var t=e.i(843476),i=e.i(325164),a=e.i(271645),r=e.i(322831),l=e.i(916925),s=e.i(967489),o=e.i(196631);function n({provider:e,className:r}){let{logo:s,displayName:u}=(0,l.h)(e),[c,d]=(0,a.useState)(null),p=s&&c!==s;return(0,t.jsx)("span",{"aria-hidden":"true",className:(0,o.c)("chat-model-provider-logo",r),children:p?(0,t.jsx)(i.default,{src:s,alt:"",width:32,height:32,unoptimized:!0,className:"h-full w-full object-contain",onError:()=>d(s)}):(0,t.jsx)("span",{className:"text-xs font-medium",children:u.trim().charAt(0).toUpperCase()||"?"})})}e.s(["z",0,n,"U",0,function({providers:e,selectedProviders:i,onSelect:a,loading:o=!1}){let{t:u}=(0,r.f)(),c=Array.from(new Set(e)).filter(Boolean),d=i[0]??"",p=o&&0===c.length,m=u(p?"aiHub.modelHubProviders.loading":"aiHub.modelHubProviders.allProviders"),g=[{value:"",label:u("aiHub.modelHubProviders.allProviders")},...c.map(e=>({value:e,label:(0,l.h)(e).displayName}))];return(0,t.jsxs)(s.d,{value:d,items:g,onValueChange:e=>a(e||null),disabled:p,children:[(0,t.jsx)(s.P,{"aria-label":u("aiHub.modelHubProviders.ariaLabel"),"aria-busy":o,className:"chat-model-filter-select chat-model-provider-select",children:(0,t.jsx)(s.U,{children:d?(0,t.jsxs)("span",{className:"flex min-w-0 items-center gap-2",children:[(0,t.jsx)(n,{provider:d,className:"chat-model-provider-logo-option"}),(0,t.jsx)("span",{className:"truncate",children:(0,l.h)(d).displayName})]}):m})}),(0,t.jsx)(s.r,{className:"chat-theme",align:"start",children:g.map(e=>(0,t.jsxs)(s.T,{value:e.value,children:[e.value&&(0,t.jsx)(n,{provider:e.value,className:"chat-model-provider-logo-option"}),(0,t.jsx)("span",{children:e.label})]},e.value))})]})},"h",0,function(e){let t=(e??"chat").replaceAll("_"," ");return t.charAt(0).toUpperCase()+t.slice(1)}])},66330,e=>{"use strict";var t=e.i(735450);e.s(["f",0,(e,i,a,r)=>{if("extraction"===e)return`import requests

response = requests.post(
    ${JSON.stringify(`${i}/v1/extraction`)},  # Your LiteLLM Proxy URL
    headers={${JSON.stringify(r)}: "Bearer your_api_key"},
    json={
        "model": ${JSON.stringify(a)},
        "state": "Invoice #4471 from Acme Tools. Total $174.00, due in 30 days.",
        "fields": {
            "vendor": {"type": "text", "instructions": "Who sent the invoice?"},
            "total": {"type": "number", "unit": "USD"}
        }
    }
)

print(response.json()["answers"])`;return(0,t._)(e)?`import requests

response = requests.post(
    ${JSON.stringify(`${i}/v1/systemone`)},  # Your LiteLLM Proxy URL
    headers={${JSON.stringify(r)}: "Bearer your_api_key"},
    json={
        "model": ${JSON.stringify(a)},
        "state": "I was charged twice for my subscription this month.",
        "questions": {
            "wants_refund": {
                "type": "noul",
                "instructions": "Is the customer asking for money back?"
            }
        }
    }
)

print(response.json()["answers"])`:`import openai

client = openai.OpenAI(
    api_key="your_api_key",
    base_url=${JSON.stringify(i)}  # Your LiteLLM Proxy URL
)

response = client.chat.completions.create(
    model=${JSON.stringify(a)},
    messages=[
        {
            "role": "user",
            "content": "Hello, how are you?"
        }
    ]
)

print(response.choices[0].message.content)`}])},423680,276701,e=>{"use strict";var t=e.i(843476);let i="inline-flex h-9 shrink-0 items-center justify-center gap-1 rounded-md px-2 text-sm font-medium leading-none text-foreground outline-none transition-colors hover:bg-accent focus-visible:ring-3 focus-visible:ring-ring/50 ";e.s(["f",0,i],276701);var a=e.i(664659),r=e.i(322831);let l="https://docs.litellm.ai/docs/",s=()=>(0,t.jsx)(a.f,{className:"pointer-events-none size-2.5 opacity-0","aria-hidden":!0});e.s(["k",0,l,"E",0,()=>{let{t:e}=(0,r.f)();return(0,t.jsxs)("a",{href:l,target:"_blank",rel:"noopener noreferrer",className:i,children:[e("shell.docsLink.label"),(0,t.jsx)(s,{})]})}],423680)},565222,e=>{"use strict";var t=e.i(843476),i=e.i(383233);e.i(707701);var a=e.i(494862);e.i(622826);var r=e.i(581070),l=e.i(997422),s=e.i(112179),o=e.i(487486),n=e.i(916925),u=e.i(348594),c=e.i(201787),d=e.i(324694);let p=(e,t)=>e.pass_through_path?"n/a":t?`$${(1e6*t).toFixed(4)}`:c.f.t("aiHub.publicModelHubColumns.free"),m=e=>e?e>=1e3?`${(e/1e3).toFixed(0)}K`:e.toString():c.f.t("aiHub.publicModelHubColumns.notAvailable"),g={healthy:"success",unhealthy:"error"};function h({providers:e}){return(0,t.jsx)("div",{className:"flex flex-wrap gap-1",children:e.map(e=>{let{logo:i}=(0,n.h)(e);return(0,t.jsxs)("span",{className:"flex items-center gap-1 rounded-md bg-muted px-2 py-1 text-xs",children:[i&&(0,t.jsx)("img",{src:i,alt:e,className:"size-3 shrink-0 object-contain",onError:e=>{e.target.style.display="none"}}),(0,t.jsx)("span",{className:"capitalize",children:e})]},e)})})}function f({items:e}){return 0===e.length?(0,t.jsx)("span",{className:"text-xs text-muted-foreground",children:"-"}):(0,t.jsxs)("div",{className:"flex items-center gap-1",children:[(0,t.jsx)(o.f,{variant:"secondary",children:e[0]}),e.length>1&&(0,t.jsx)(r.f,{content:(0,t.jsx)("div",{className:"space-y-1",children:e.map(e=>(0,t.jsxs)("div",{className:"text-xs",children:["• ",e]},e))}),trigger:(0,t.jsxs)("span",{className:"cursor-default text-xs text-muted-foreground",children:["+",e.length-1]})})]})}e.s(["a",0,()=>[{id:"name",accessorKey:"name",meta:{title:c.f.t("aiHub.publicModelHubColumns.agents.name")},header:({column:e})=>(0,t.jsx)(a.v,{column:e,title:c.f.t("aiHub.publicModelHubColumns.agents.name")}),size:200,enableSorting:!0,sortingFn:"alphanumeric",cell:({row:e})=>(0,t.jsx)(l.f,{title:e.original.name,titleClassName:"font-mono text-xs font-normal",className:"max-w-72"})},{id:"description",accessorKey:"description",meta:{title:c.f.t("aiHub.publicModelHubColumns.agents.description")},header:c.f.t("aiHub.publicModelHubColumns.agents.description"),size:260,enableSorting:!1,cell:({row:e})=>(0,t.jsx)("span",{className:"block max-w-72 truncate text-sm",title:e.original.description||void 0,children:e.original.description||"-"})},{id:"version",accessorKey:"version",meta:{title:c.f.t("aiHub.publicModelHubColumns.agents.version")},header:({column:e})=>(0,t.jsx)(a.v,{column:e,title:c.f.t("aiHub.publicModelHubColumns.agents.version")}),size:90,enableSorting:!0,sortingFn:"alphanumeric",cell:({row:e})=>(0,t.jsx)("span",{className:"text-sm",children:e.original.version})},{id:"provider",meta:{title:c.f.t("aiHub.publicModelHubColumns.agents.provider")},header:c.f.t("aiHub.publicModelHubColumns.agents.provider"),size:130,enableSorting:!1,cell:({row:e})=>e.original.provider?(0,t.jsx)("span",{className:"text-sm font-medium",children:e.original.provider.organization}):(0,t.jsx)("span",{className:"text-xs text-muted-foreground",children:"-"})},{id:"skills",meta:{title:c.f.t("aiHub.publicModelHubColumns.agents.skills"),skeleton:"chips"},header:c.f.t("aiHub.publicModelHubColumns.agents.skills"),size:160,enableSorting:!1,cell:({row:e})=>(0,t.jsx)(f,{items:(e.original.skills||[]).map(e=>e.name)})},{id:"capabilities",meta:{title:c.f.t("aiHub.publicModelHubColumns.agents.capabilities"),skeleton:"chips"},header:c.f.t("aiHub.publicModelHubColumns.agents.capabilities"),size:160,enableSorting:!1,cell:({row:e})=>{let i=Object.entries(e.original.capabilities||{}).filter(([,e])=>!0===e).map(([e])=>e);return 0===i.length?(0,t.jsx)("span",{className:"text-xs text-muted-foreground",children:"-"}):(0,t.jsx)("div",{className:"flex flex-wrap gap-1",children:i.map(e=>(0,t.jsx)(o.f,{variant:"outline",className:"capitalize",children:e},e))})}}],"k",0,(e=e=>e)=>[{id:"server_name",accessorKey:"server_name",meta:{title:c.f.t("aiHub.publicModelHubColumns.mcp.serverName")},header:({column:e})=>(0,t.jsx)(a.v,{column:e,title:c.f.t("aiHub.publicModelHubColumns.mcp.serverName")}),size:180,enableSorting:!0,sortingFn:"alphanumeric",cell:({row:e})=>(0,t.jsx)(l.f,{title:e.original.server_name,titleClassName:"font-mono text-xs font-normal",className:"max-w-72"})},{id:"description",meta:{title:c.f.t("aiHub.publicModelHubColumns.mcp.description")},header:c.f.t("aiHub.publicModelHubColumns.mcp.description"),size:260,enableSorting:!1,cell:({row:e})=>{let i=String(e.original.mcp_info?.description??"-");return(0,t.jsx)("span",{className:"block max-w-72 truncate text-sm",title:i,children:i})}},{id:"transport",accessorKey:"transport",meta:{title:c.f.t("aiHub.publicModelHubColumns.mcp.transport"),skeleton:"badge"},header:({column:e})=>(0,t.jsx)(a.v,{column:e,title:c.f.t("aiHub.publicModelHubColumns.mcp.transport")}),size:110,enableSorting:!0,sortingFn:"alphanumeric",cell:({row:e})=>(0,t.jsx)(o.f,{variant:"secondary",className:"font-mono font-normal uppercase",children:e.original.transport})},{id:"auth_type",accessorKey:"auth_type",meta:{title:c.f.t("aiHub.publicModelHubColumns.mcp.authType"),skeleton:"badge"},header:({column:e})=>(0,t.jsx)(a.v,{column:e,title:c.f.t("aiHub.publicModelHubColumns.mcp.authType")}),size:110,enableSorting:!0,sortingFn:"alphanumeric",cell:({row:i})=>(0,t.jsx)(s.f,{tone:"none"===i.original.auth_type?"neutral":"success",label:e(i.original.auth_type)})}],"I",0,({showProviderLogos:e=!1})=>[{id:"model_group",accessorKey:"model_group",meta:{title:e?c.f.t("aiHub.publicModelHubColumns.models.modelChat"):c.f.t("aiHub.publicModelHubColumns.models.modelName")},header:({column:i})=>(0,t.jsx)(a.v,{column:i,title:e?c.f.t("aiHub.publicModelHubColumns.models.modelChat"):c.f.t("aiHub.publicModelHubColumns.models.modelName")}),size:200,sortingFn:"alphanumeric",cell:({row:i})=>(0,t.jsx)(l.f,{title:e&&i.original.providers?.[0]?(0,t.jsxs)("span",{className:"flex min-w-0 items-center gap-2",children:[(0,t.jsx)(d.z,{provider:i.original.providers[0],className:"chat-model-provider-logo-small"}),(0,t.jsxs)("span",{className:"flex min-w-0 flex-col gap-0.5",children:[(0,t.jsx)("span",{className:"truncate",children:i.original.model_group})," ",(0,t.jsx)("span",{className:"truncate font-sans text-[11px] font-normal text-muted-foreground",children:(i.original.providers??[]).map(e=>(0,n.h)(e).displayName).join(", ")})]})]}):i.original.model_group,titleClassName:"font-mono text-xs font-normal",className:"max-w-72"})},{id:"providers",accessorKey:"providers",meta:{title:c.f.t("aiHub.publicModelHubColumns.models.providers"),skeleton:"chips"},header:({column:e})=>(0,t.jsx)(a.v,{column:e,title:c.f.t("aiHub.publicModelHubColumns.models.providers")}),size:150,sortingFn:(e,t)=>(e.original.providers??[]).join(", ").localeCompare((t.original.providers??[]).join(", ")),cell:({row:e})=>(0,t.jsx)(h,{providers:e.original.providers??[]})},{id:"mode",accessorKey:"mode",meta:{title:c.f.t("aiHub.publicModelHubColumns.models.mode")},header:({column:e})=>(0,t.jsx)(a.v,{column:e,title:c.f.t("aiHub.publicModelHubColumns.models.mode")}),size:110,sortingFn:"alphanumeric",cell:({row:i})=>(0,t.jsxs)("span",{className:"flex items-center gap-2 text-sm",children:[!e&&(0,t.jsx)("span",{children:(e=>{switch(e?.toLowerCase()){case"chat":return"💬";case"rerank":return"🔄";case"embedding":return"📄";case"passthrough":return"🔀";default:return"🤖"}})(i.original.mode||"")}),(0,t.jsx)("span",{children:e?(0,d.h)(i.original.mode):i.original.mode??c.f.t("aiHub.publicModelHubColumns.chatMode")})]})},{id:"max_input_tokens",accessorKey:"max_input_tokens",meta:{title:c.f.t("aiHub.publicModelHubColumns.models.maxInput"),numeric:!0},header:({column:e})=>(0,t.jsx)(a.v,{column:e,title:c.f.t("aiHub.publicModelHubColumns.models.maxInput")}),size:100,cell:({row:e})=>(0,t.jsx)("span",{className:"text-sm",children:m(e.original.max_input_tokens)})},{id:"max_output_tokens",accessorKey:"max_output_tokens",meta:{title:c.f.t("aiHub.publicModelHubColumns.models.maxOutput"),numeric:!0},header:({column:e})=>(0,t.jsx)(a.v,{column:e,title:c.f.t("aiHub.publicModelHubColumns.models.maxOutput")}),size:100,cell:({row:e})=>(0,t.jsx)("span",{className:"text-sm",children:m(e.original.max_output_tokens)})},{id:"input_cost_per_token",accessorKey:"input_cost_per_token",meta:{title:e?c.f.t("aiHub.publicModelHubColumns.models.costChat"):c.f.t("aiHub.publicModelHubColumns.models.inputCost"),numeric:!0},header:({column:i})=>(0,t.jsx)(a.v,{column:i,title:e?c.f.t("aiHub.publicModelHubColumns.models.costChat"):c.f.t("aiHub.publicModelHubColumns.models.inputCost")}),size:110,cell:({row:i})=>e?(0,t.jsxs)("div",{className:"flex flex-col gap-0.5 text-xs tabular-nums",children:[(0,t.jsx)("span",{children:c.f.t("aiHub.publicModelHubColumns.inputCost",{cost:p(i.original,i.original.input_cost_per_token)})}),(0,t.jsx)("span",{className:"text-muted-foreground",children:c.f.t("aiHub.publicModelHubColumns.outputCost",{cost:p(i.original,i.original.output_cost_per_token)})})]}):(0,t.jsx)("span",{className:"text-sm",children:p(i.original,i.original.input_cost_per_token)})},{id:"output_cost_per_token",accessorKey:"output_cost_per_token",meta:{title:c.f.t("aiHub.publicModelHubColumns.models.outputCost"),numeric:!0},header:({column:e})=>(0,t.jsx)(a.v,{column:e,title:c.f.t("aiHub.publicModelHubColumns.models.outputCost")}),size:110,cell:({row:e})=>(0,t.jsx)("span",{className:"text-sm",children:p(e.original,e.original.output_cost_per_token)})},{id:"features",meta:{title:c.f.t("aiHub.publicModelHubColumns.models.features"),skeleton:"chips"},header:c.f.t("aiHub.publicModelHubColumns.models.features"),size:140,cell:({row:e})=>{let i=Object.entries(e.original).filter(([e,t])=>e.startsWith("supports_")&&!0===t).map(([e])=>e.replace(/^supports_/,"").split("_").map(e=>e.charAt(0).toUpperCase()+e.slice(1)).join(" "));return(0,t.jsx)(f,{items:i})}},{id:"custom_tags",meta:{title:c.f.t("aiHub.publicModelHubColumns.models.tags"),skeleton:"chips"},header:c.f.t("aiHub.publicModelHubColumns.models.tags"),size:140,cell:({row:e})=>(0,t.jsx)(f,{items:e.original.custom_tags??[]})},{id:"health_status",accessorKey:"health_status",meta:{title:c.f.t("aiHub.publicModelHubColumns.models.healthStatus"),skeleton:"badge"},header:({column:e})=>(0,t.jsx)(a.v,{column:e,title:c.f.t("aiHub.publicModelHubColumns.models.healthStatus")}),size:130,cell:({row:e})=>{let a=e.original,l=a.health_response_time?c.f.t("aiHub.publicModelHubColumns.responseTime",{ms:Number(a.health_response_time).toFixed(2)}):c.f.t("aiHub.publicModelHubColumns.notAvailable"),o=a.health_checked_at?c.f.t("aiHub.publicModelHubColumns.lastChecked",{date:(0,i.a)(new Date(a.health_checked_at))}):c.f.t("aiHub.publicModelHubColumns.notAvailable");return(0,t.jsx)(r.f,{content:(0,t.jsxs)(t.Fragment,{children:[(0,t.jsx)("div",{children:l}),(0,t.jsx)("div",{children:o})]}),trigger:(0,t.jsx)("span",{className:"capitalize",children:(0,t.jsx)(s.f,{tone:g[a.health_status??""]||"neutral",label:a.health_status??c.f.t("aiHub.publicModelHubColumns.healthUnknown")})})})}},{id:"rpm",accessorKey:"rpm",meta:{title:c.f.t("aiHub.publicModelHubColumns.models.limits")},header:({column:e})=>(0,t.jsx)(a.v,{column:e,title:c.f.t("aiHub.publicModelHubColumns.models.limits")}),size:150,cell:({row:e})=>{var i,a;let r;return(0,t.jsx)("span",{className:"text-xs text-muted-foreground",children:(i=e.original.rpm,a=e.original.tpm,(r=[...i?[c.f.t("aiHub.publicModelHubColumns.rpmLimit",{value:i.toLocaleString()})]:[],...a?[c.f.t("aiHub.publicModelHubColumns.tpmLimit",{value:a.toLocaleString()})]:[]]).length>0?r.join(", "):c.f.t("aiHub.publicModelHubColumns.notAvailable"))})}}].filter(t=>!e||!["providers","custom_tags","output_cost_per_token"].includes(String(t.id))).map(t=>({...t,meta:{...t.meta,className:e&&!["model_group","input_cost_per_token"].includes(String(t.id))?"hidden md:table-cell":t.meta?.className},enableSorting:u.i.includes(String(t.id))}))])},455880,e=>{"use strict";var t=e.i(843476),i=e.i(475254);let a=(0,i.f)("moon",[["path",{d:"M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z",key:"a7tn18"}]]),r=(0,i.f)("sun",[["circle",{cx:"12",cy:"12",r:"4",key:"4exip2"}],["path",{d:"M12 2v2",key:"tus03m"}],["path",{d:"M12 20v2",key:"1lh1kg"}],["path",{d:"m4.93 4.93 1.41 1.41",key:"149t6j"}],["path",{d:"m17.66 17.66 1.41 1.41",key:"ptbguv"}],["path",{d:"M2 12h2",key:"1t8f8n"}],["path",{d:"M20 12h2",key:"1q8mjw"}],["path",{d:"m6.34 17.66-1.41 1.41",key:"1m8zz5"}],["path",{d:"m19.07 4.93-1.41 1.41",key:"1shlcs"}]]);var l=e.i(363178),s=e.i(271645),o=e.i(322831),n=e.i(519455);let u=()=>()=>{};function c(){let{t:e}=(0,o.f)(),{setTheme:t,resolvedTheme:i}=(0,l.useTheme)(),a=s.default.useSyncExternalStore(u,()=>!0,()=>!1)&&"dark"===i,r=e(a?"themeToggle.switchToLight":"themeToggle.switchToDark");return{isDark:a,label:r,toggleTheme:()=>t(a?"light":"dark")}}e.s(["U",0,()=>{let{isDark:e,label:i,toggleTheme:l}=c();return(0,t.jsx)(n.K,{variant:"ghost",size:"icon-sm","aria-label":i,title:i,className:"text-muted-foreground",onClick:l,children:e?(0,t.jsx)(a,{}):(0,t.jsx)(r,{})})},"X",0,c],455880)},909947,e=>{"use strict";var t=e.i(865361);e.s(["f",0,e=>{let i,{apiKeySource:a,accessToken:r,apiKey:l,inputMessage:s,chatHistory:o,selectedTags:n,selectedVectorStores:u,selectedGuardrails:c,selectedPolicies:d,selectedVoice:p,endpointType:m,selectedModel:g,selectedSdk:h,proxySettings:f,customHeaders:b}=e,_="session"===a?r:l,x=window.location.origin,y=f?.LITELLM_UI_API_DOC_BASE_URL;y&&y.trim()?x=y:f?.PROXY_BASE_URL&&(x=f.PROXY_BASE_URL);let v=s||"Your prompt here",j=v.replace(/\\/g,"\\\\").replace(/"/g,'\\"').replace(/\n/g,"\\n"),w=o.filter(e=>!e.isImage).map(({role:e,content:t})=>({role:e,content:t})),k={};n.length>0&&(k.tags=n),u.length>0&&(k.vector_stores=u),c.length>0&&(k.guardrails=c),d.length>0&&(k.policies=d);let H=g||"your-model-name",$=b&&Object.keys(b).length>0?`,
	default_headers=${JSON.stringify(b,null,2).replace(/\n/g,"\n	")}`:"",C="azure"===h?`import openai

client = openai.AzureOpenAI(
	api_key="${_||"YOUR_LITELLM_API_KEY"}",
	azure_endpoint="${x}",
	api_version="2024-02-01"${$}
)`:`import openai

client = openai.OpenAI(
	api_key="${_||"YOUR_LITELLM_API_KEY"}",
	base_url="${x}"${$}
)`;switch(m){case t.Q.CHAT:{let e=Object.keys(k).length>0,t="";if(e){let e=JSON.stringify({metadata:k},null,2).split("\n").map(e=>" ".repeat(4)+e).join("\n").trim();t=`,
    extra_body=${e}`}let a=w.length>0?w:[{role:"user",content:v}];i=`
import base64

# Helper function to encode images to base64
def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

# Example with text only
response = client.chat.completions.create(
    model="${H}",
    messages=${JSON.stringify(a,null,4)}${t}
)

print(response)

# Example with image or PDF (uncomment and provide file path to use)
# base64_file = encode_image("path/to/your/file.jpg")  # or .pdf
# response_with_file = client.chat.completions.create(
#     model="${H}",
#     messages=[
#         {
#             "role": "user",
#             "content": [
#                 {
#                     "type": "text",
#                     "text": "${j}"
#                 },
#                 {
#                     "type": "image_url",
#                     "image_url": {
#                         "url": f"data:image/jpeg;base64,{base64_file}"  # or data:application/pdf;base64,{base64_file}
#                     }
#                 }
#             ]
#         }
#     ]${t}
# )
# print(response_with_file)
`;break}case t.Q.RESPONSES:{let e=Object.keys(k).length>0,t="";if(e){let e=JSON.stringify({metadata:k},null,2).split("\n").map(e=>" ".repeat(4)+e).join("\n").trim();t=`,
    extra_body=${e}`}let a=w.length>0?w:[{role:"user",content:v}];i=`
import base64

# Helper function to encode images to base64
def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

# Example with text only
response = client.responses.create(
    model="${H}",
    input=${JSON.stringify(a,null,4)}${t}
)

print(response.output_text)

# Example with image or PDF (uncomment and provide file path to use)
# base64_file = encode_image("path/to/your/file.jpg")  # or .pdf
# response_with_file = client.responses.create(
#     model="${H}",
#     input=[
#         {
#             "role": "user",
#             "content": [
#                 {"type": "input_text", "text": "${j}"},
#                 {
#                     "type": "input_image",
#                     "image_url": f"data:image/jpeg;base64,{base64_file}",  # or data:application/pdf;base64,{base64_file}
#                     "detail": "auto",
#                 },
#             ],
#         }
#     ]${t}
# )
# print(response_with_file.output_text)
`;break}case t.Q.IMAGE:i="azure"===h?`
# NOTE: The Azure SDK does not have a direct equivalent to the multi-modal 'responses.create' method shown for OpenAI.
# This snippet uses 'client.images.generate' and will create a new image based on your prompt.
# It does not use the uploaded image, as 'client.images.generate' does not support image inputs in this context.
import os
import requests
import json
import time
from PIL import Image

result = client.images.generate(
	model="${H}",
	prompt="${s}",
	n=1
)

json_response = json.loads(result.model_dump_json())

# Set the directory for the stored image
image_dir = os.path.join(os.curdir, 'images')

# If the directory doesn't exist, create it
if not os.path.isdir(image_dir):
	os.mkdir(image_dir)

# Initialize the image path
image_filename = f"generated_image_{int(time.time())}.png"
image_path = os.path.join(image_dir, image_filename)

try:
	# Retrieve the generated image
	if json_response.get("data") && len(json_response["data"]) > 0 && json_response["data"][0].get("url"):
			image_url = json_response["data"][0]["url"]
			generated_image = requests.get(image_url).content
			with open(image_path, "wb") as image_file:
					image_file.write(generated_image)

			print(f"Image saved to {image_path}")
			# Display the image
			image = Image.open(image_path)
			image.show()
	else:
			print("Could not find image URL in response.")
			print("Full response:", json_response)
except Exception as e:
	print(f"An error occurred: {e}")
	print("Full response:", json_response)
`:`
import base64
import os
import time
import json
from PIL import Image
import requests

# Helper function to encode images to base64
def encode_image(image_path):
	with open(image_path, "rb") as image_file:
			return base64.b64encode(image_file.read()).decode('utf-8')

# Helper function to create a file (simplified for this example)
def create_file(image_path):
	# In a real implementation, this would upload the file to OpenAI
	# For this example, we'll just return a placeholder ID
	return f"file_{os.path.basename(image_path).replace('.', '_')}"

# The prompt entered by the user
prompt = "${j}"

# Encode images to base64
base64_image1 = encode_image("body-lotion.png")
base64_image2 = encode_image("soap.png")

# Create file IDs
file_id1 = create_file("body-lotion.png")
file_id2 = create_file("incense-kit.png")

response = client.responses.create(
	model="${H}",
	input=[
			{
					"role": "user",
					"content": [
							{"type": "input_text", "text": prompt},
							{
									"type": "input_image",
									"image_url": f"data:image/jpeg;base64,{base64_image1}",
									"detail": "auto",
							},
							{
									"type": "input_image",
									"image_url": f"data:image/jpeg;base64,{base64_image2}",
									"detail": "auto",
							},
							{
									"type": "input_image",
									"file_id": file_id1,
									"detail": "auto",
							},
							{
									"type": "input_image",
									"file_id": file_id2,
									"detail": "auto",
							}
					],
			}
	],
	tools=[{"type": "image_generation"}],
)

# Process the response
image_generation_calls = [
	output
	for output in response.output
	if output.type == "image_generation_call"
]

image_data = [output.result for output in image_generation_calls]

if image_data:
	image_base64 = image_data[0]
	image_filename = f"edited_image_{int(time.time())}.png"
	with open(image_filename, "wb") as f:
			f.write(base64.b64decode(image_base64))
	print(f"Image saved to {image_filename}")
else:
	# If no image is generated, there might be a text response with an explanation
	text_response = [output.text for output in response.output if hasattr(output, 'text')]
	if text_response:
			print("No image generated. Model response:")
			print("\\n".join(text_response))
	else:
			print("No image data found in response.")
	print("Full response for debugging:")
	print(response)
`;break;case t.Q.IMAGE_EDITS:i="azure"===h?`
import base64
import os
import time
import json
from PIL import Image
import requests

# Helper function to encode images to base64
def encode_image(image_path):
	with open(image_path, "rb") as image_file:
			return base64.b64encode(image_file.read()).decode('utf-8')

# The prompt entered by the user
prompt = "${j}"

# Encode images to base64
base64_image1 = encode_image("body-lotion.png")
base64_image2 = encode_image("soap.png")

# Create file IDs
file_id1 = create_file("body-lotion.png")
file_id2 = create_file("incense-kit.png")

response = client.responses.create(
	model="${H}",
	input=[
			{
					"role": "user",
					"content": [
							{"type": "input_text", "text": prompt},
							{
									"type": "input_image",
									"image_url": f"data:image/jpeg;base64,{base64_image1}",
									"detail": "auto",
							},
							{
									"type": "input_image",
									"image_url": f"data:image/jpeg;base64,{base64_image2}",
									"detail": "auto",
							},
							{
									"type": "input_image",
									"file_id": file_id1,
									"detail": "auto",
							},
							{
									"type": "input_image",
									"file_id": file_id2,
									"detail": "auto",
							}
					],
			}
	],
	tools=[{"type": "image_generation"}],
)

# Process the response
image_generation_calls = [
	output
	for output in response.output
	if output.type == "image_generation_call"
]

image_data = [output.result for output in image_generation_calls]

if image_data:
	image_base64 = image_data[0]
	image_filename = f"edited_image_{int(time.time())}.png"
	with open(image_filename, "wb") as f:
			f.write(base64.b64decode(image_base64))
	print(f"Image saved to {image_filename}")
else:
	# If no image is generated, there might be a text response with an explanation
	text_response = [output.text for output in response.output if hasattr(output, 'text')]
	if text_response:
			print("No image generated. Model response:")
			print("\\n".join(text_response))
	else:
			print("No image data found in response.")
	print("Full response for debugging:")
	print(response)
`:`
import base64
import os
import time

# Helper function to encode images to base64
def encode_image(image_path):
	with open(image_path, "rb") as image_file:
			return base64.b64encode(image_file.read()).decode('utf-8')

# Helper function to create a file (simplified for this example)
def create_file(image_path):
	# In a real implementation, this would upload the file to OpenAI
	# For this example, we'll just return a placeholder ID
	return f"file_{os.path.basename(image_path).replace('.', '_')}"

# The prompt entered by the user
prompt = "${j}"

# Encode images to base64
base64_image1 = encode_image("body-lotion.png")
base64_image2 = encode_image("soap.png")

# Create file IDs
file_id1 = create_file("body-lotion.png")
file_id2 = create_file("incense-kit.png")

response = client.responses.create(
	model="${H}",
	input=[
			{
					"role": "user",
					"content": [
							{"type": "input_text", "text": prompt},
							{
									"type": "input_image",
									"image_url": f"data:image/jpeg;base64,{base64_image1}",
									"detail": "auto",
							},
							{
									"type": "input_image",
									"image_url": f"data:image/jpeg;base64,{base64_image2}",
									"detail": "auto",
							},
							{
									"type": "input_image",
									"file_id": file_id1,
									"detail": "auto",
							},
							{
									"type": "input_image",
									"file_id": file_id2,
									"detail": "auto",
							}
					],
			}
	],
	tools=[{"type": "image_generation"}],
)

# Process the response
image_generation_calls = [
	output
	for output in response.output
	if output.type == "image_generation_call"
]

image_data = [output.result for output in image_generation_calls]

if image_data:
	image_base64 = image_data[0]
	image_filename = f"edited_image_{int(time.time())}.png"
	with open(image_filename, "wb") as f:
			f.write(base64.b64decode(image_base64))
	print(f"Image saved to {image_filename}")
else:
	# If no image is generated, there might be a text response with an explanation
	text_response = [output.text for output in response.output if hasattr(output, 'text')]
	if text_response:
			print("No image generated. Model response:")
			print("\\n".join(text_response))
	else:
			print("No image data found in response.")
	print("Full response for debugging:")
	print(response)
`;break;case t.Q.EMBEDDINGS:i=`
response = client.embeddings.create(
	input="${s||"Your string here"}",
	model="${H}",
	encoding_format="base64" # or "float"
)

print(response.data[0].embedding)
`;break;case t.Q.TRANSCRIPTION:i=`
# Open the audio file
audio_file = open("path/to/your/audio/file.mp3", "rb")

# Make the transcription request
response = client.audio.transcriptions.create(
	model="${H}",
	file=audio_file${s?`,
	prompt="${s.replace(/\\/g,"\\\\").replace(/"/g,'\\"')}"`:""}
)

print(response.text)
`;break;case t.Q.SPEECH:i=`
# Make the text-to-speech request
response = client.audio.speech.create(
	model="${H}",
	input="${s||"Your text to convert to speech here"}",
	voice="${p}"  # Options: alloy, ash, ballad, coral, echo, fable, nova, onyx, sage, shimmer
)

# Save the audio to a file
output_filename = "output_speech.mp3"
response.stream_to_file(output_filename)
print(f"Audio saved to {output_filename}")

# Optional: Customize response format and speed
# response = client.audio.speech.create(
#     model="${H}",
#     input="${s||"Your text to convert to speech here"}",
#     voice="alloy",
#     response_format="mp3",  # Options: mp3, opus, aac, flac, wav, pcm
#     speed=1.0  # Range: 0.25 to 4.0
# )
# response.stream_to_file("output_speech.mp3")
`;break;default:i="\n# Code generation for this endpoint is not implemented yet."}return`${C}
${i}`}])},583408,e=>{"use strict";var t=e.i(843476),i=e.i(555436),a=e.i(322831),r=e.i(519455),l=e.i(950594),s=e.i(967489);e.s(["f",0,function({search:e,tag:o,scan:n,tags:u,active:c,setSearch:d,setTag:p,setScan:m,clear:g}){let{t:h}=(0,a.f)(),f=[{value:"",label:h("skills.filters.allTags")},...[...new Set([...u,...o?[o]:[]])].map(e=>({value:e,label:e}))],b=[{value:"all",label:h("skills.filters.allScans")},{value:"yes",label:h("skills.filters.scanned")},{value:"no",label:h("skills.filters.notScanned")}];return(0,t.jsxs)("div",{className:"flex flex-wrap items-center gap-2",children:[(0,t.jsxs)(l.H,{className:"w-full sm:w-80",children:[(0,t.jsx)(l.B,{children:(0,t.jsx)(i.f,{className:"size-4"})}),(0,t.jsx)(l.M,{"aria-label":h("skills.filters.search"),placeholder:h("skills.filters.search"),value:e,onChange:e=>d(e.target.value)})]}),(0,t.jsxs)(s.d,{items:f,value:o,onValueChange:e=>p(e??""),children:[(0,t.jsx)(s.P,{className:"w-44","aria-label":h("skills.filters.tag"),children:(0,t.jsx)(s.U,{})}),(0,t.jsx)(s.r,{children:f.map(e=>(0,t.jsx)(s.T,{value:e.value,children:e.label},e.value))})]}),(0,t.jsxs)(s.d,{items:b,value:n,onValueChange:e=>m("yes"===e||"no"===e?e:"all"),children:[(0,t.jsx)(s.P,{className:"w-48","aria-label":h("skills.table.columns.securityScan"),children:(0,t.jsx)(s.U,{})}),(0,t.jsx)(s.r,{children:b.map(e=>(0,t.jsx)(s.T,{value:e.value,children:e.label},e.value))})]}),c&&(0,t.jsx)(r.K,{variant:"ghost",size:"sm",onClick:g,children:h("skills.filters.clear")})]})}])},594107,e=>{"use strict";var t=e.i(843476),i=e.i(494862);e.i(622826);var a=e.i(200208),r=e.i(112179),l=e.i(487486),s=e.i(201787),o=e.i(617885);let n={created_by:"skills.table.columns.createdBy",approved_by:"skills.table.columns.approvedBy"};e.s(["f",0,function(e={}){return[{id:"download_count",accessorKey:"download_count",header:({column:e})=>(0,t.jsx)(i.v,{column:e,title:s.f.t("skills.table.columns.downloads")}),size:120,sortUndefined:"last",accessorFn:e=>e.download_count??void 0,cell:({row:e})=>(0,t.jsx)("span",{className:"tabular-nums",children:e.original.download_count?.toLocaleString(s.f.language)??"—"})},{id:"keywords",header:s.f.t("skills.table.columns.tags"),size:180,enableSorting:!1,cell:({row:e})=>(0,t.jsx)("div",{className:"flex max-w-52 flex-wrap gap-1",children:e.original.keywords?.length?e.original.keywords.map(e=>(0,t.jsx)(l.f,{variant:"secondary",children:e},e)):"—"})},...["created_by","approved_by"].map(a=>({id:a,accessorKey:a,size:190,enableSorting:!0,header:({column:e})=>(0,t.jsx)(i.v,{column:e,title:(0,t.jsx)("span",{title:s.f.t("skills.table.identitySortHelp"),children:s.f.t(n[a])})}),cell:({row:i})=>(0,t.jsx)("span",{className:"block max-w-48 truncate text-xs",title:i.original[a]??void 0,children:(0,o.b)(i.original[a],e)||s.f.t("skills.table.notRecorded")})})),...["created_at","updated_at"].map(e=>({id:e,accessorKey:e,size:140,enableSorting:!0,accessorFn:t=>t[e]?new Date(t[e]).getTime():void 0,sortUndefined:"last",header:({column:a})=>(0,t.jsx)(i.v,{column:a,title:s.f.t("created_at"===e?"skills.table.columns.createdAt":"skills.table.columns.updatedAt")}),cell:({row:i})=>(0,t.jsx)(a.S,{value:i.original[e],precision:"date"})})),{id:"security_scan_passed",accessorKey:"security_scan_passed",size:130,enableSorting:!0,header:({column:e})=>(0,t.jsx)(i.v,{column:e,title:(0,t.jsx)("span",{title:s.f.t("skills.table.scanHelp"),children:s.f.t("skills.table.columns.securityScan")})}),cell:({row:e})=>(0,t.jsx)("span",{title:s.f.t("skills.table.scanHelp"),children:(0,t.jsx)(r.f,{tone:"neutral",label:s.f.t(e.original.security_scan_passed?"skills.table.publicYes":"skills.table.publicNo")})})}]}])},209261,e=>{"use strict";var t=e.i(201787);let i=/^[a-zA-Z0-9][a-zA-Z0-9._-]*(\/[a-zA-Z0-9][a-zA-Z0-9._-]*)*$/,a=e=>e.trim().replace(/\/+$/,""),r="github.com",l=/\.zip$/i,s=/^[0-9a-fA-F]{64}$/,o=/^\d{1,3}(\.\d{1,3}){3}$/,n=/^[A-Za-z0-9-]+$/,u=/^[A-Za-z0-9._-]+$/,c=/^https?:\/\//i,d="ssh://",p=/^([a-z0-9._-]+)@([^:/@]+):(?!\/)(.+)$/i,m=e=>`${e.protocol}//${e.host}${e.pathname.replace(/\/+$/,"")}`,g=e=>e.pathname.split("/").filter(e=>""!==e),h=e=>{try{return new URL(e)}catch{return null}},f=e=>e.hostname.includes(".")&&!e.hostname.startsWith("[")&&!o.test(e.hostname),b=e=>{let t=e.trim();if(""===t||t.startsWith("//"))return null;let i=h(/^[a-z][a-z0-9+.-]*:\/\//i.test(t)?t:`https://${t}`),a=!!(i&&"https:"===i.protocol&&f(i)),r=!!(i&&(""!==i.username||""!==i.password));return i&&a&&!r?i:null},_=e=>{let t=e.split("/").filter(e=>""!==e);return t[t.length-1]??""},x=e=>e.toLowerCase().replace(/[^a-z0-9-]+/g,"-").replace(/-+/g,"-").replace(/^-+|-+$/g,""),y=(e,t)=>{let i=t?.trim();return e&&i?{...e,parsed:{...e.parsed,.../^[a-fA-F0-9]{40}$/.test(i)?{sha:i.toLowerCase()}:{ref:i}},label:`${e.label} (${i})`}:e},v=(e,t,i,r)=>{if(!e.length)return null;try{let l=i?.trim()||decodeURIComponent(e[0]),s=i?.trim()?e.findIndex((t,i)=>decodeURIComponent(e.slice(0,i+1).join("/"))===l)+1:1;if(!s||"blob"===t&&e.length===s)return null;let o=e.slice(s,"blob"===t?-1:void 0).map(decodeURIComponent).join("/"),n="blob"===t?decodeURIComponent(e[e.length-1]):void 0,u=!!(o||n);return{ref:l,path:u?o:a(r??""),pathFromUrl:u,fileFromUrl:n}}catch{return null}},j=(e,l,s,o="reference")=>{var c,d,p;let m,h,f=g(e);if(f.length<2)return null;let b=f[0],j=f[1].replace(/\.git$/,"");if(!n.test(b)||!u.test(j))return null;let w=`${b}/${j}`,{repoUrl:k,repoPreview:H}=(c=e,d=w,p=j,m=c.host.replace(/^www\./,""),h=`${c.protocol}//${m}/${d}`,m===r?{repoUrl:h,repoPreview:{parsed:{source:"github",repo:d},label:t.f.t("claudeCodePlugins.sources.githubRepo",{repo:d}),suggestedName:x(p)}}:{repoUrl:h,repoPreview:{parsed:{source:"url",url:h},label:t.f.t("claudeCodePlugins.sources.gitRepo",{kind:"Git",url:h}),suggestedName:x(p)}}),$=f[2],C="tree"===$||"blob"===$?v(f.slice(3),$,s,l):void 0;if(null===C||void 0===C&&2!==f.length)return null;let M=C?.path??a(l??"");return"reference"===o&&M&&!i.test(M)?null:y({...M?{parsed:{source:"git-subdir",url:k,path:M},label:t.f.t("claudeCodePlugins.sources.githubSubdir",{repo:w,path:M}),suggestedName:x(_(M))}:H,...C?{pathFromUrl:C.pathFromUrl,fileFromUrl:C.fileFromUrl}:{}},C?.ref??s)},w=(e,r,l,s)=>{let o=a(s??"");return""!==o?i.test(o)?{parsed:{source:"git-subdir",url:r,path:o},label:t.f.t("claudeCodePlugins.sources.gitSubdir",{kind:e,url:r,path:o}),suggestedName:x(_(o))}:null:{parsed:{source:"url",url:r},label:t.f.t("claudeCodePlugins.sources.gitRepo",{kind:e,url:r}),suggestedName:x(l)}},k=(e,t)=>{if(g(e).length<2)return null;let i=_(e.pathname).replace(/\.git$/,"");return w("Git",m(e),i,t)},H=(e,t,i)=>{let a=g(e),r=a.findIndex((e,t)=>"-"===e&&["tree","blob"].includes(a[t+1])),l=a[r+1];if(r<2||"tree"!==l&&"blob"!==l)return null;let s=v(a.slice(r+2),l,i,t);if(!s)return null;let o=w("Git",`${e.protocol}//${e.host.replace(/^www\./,"")}/${a.slice(0,r).join("/")}`,a[r-1].replace(/\.git$/,""),s.path);return y(o?{...o,pathFromUrl:s.pathFromUrl,fileFromUrl:s.fileFromUrl}:null,s.ref)},$=new Set([r,"gitlab.com","skills.sh"]),C=e=>{let t=b(e);if(!t||l.test(t.pathname))return null;let i=t.hostname.replace(/^www\./,""),a=$.has(i);if(a&&t.port&&"443"!==t.port||g(t).length<2)return null;let r=a?i:t.host;return h(`${t.protocol}//${r}${t.pathname}${t.search}${t.hash}`)},M="<your-litellm-key>",N=e=>!!e&&""!==e.trim()&&/^[a-z0-9-]+$/.test(e);e.s(["i",0,M,"x",0,e=>{let t=C(e);return t?.host==="skills.sh"?["import"]:t?["register","import"]:["register"]},"U",0,(e,t)=>JSON.stringify({extraKnownMarketplaces:{litellm:{source:{source:"url",url:`${e}/claude-code/marketplace.json`,...t?{headers:{Authorization:`Bearer ${M}`}}:{}}}}},null,2),"a",0,e=>`/plugin install ${e.name}@litellm`,"v",0,(e,t,i,a)=>{if("archive"!==t.source||!N(e)||t.sha256&&!s.test(t.sha256))return null;let r=t.sha256?`/claude-code/plugins/${e}/archive/${t.sha256}.zip`:`/skill-hub/skills/${e}/archive`;try{let e=new URL(`${i.replace(/\/+$/,"")}${r}`,a);return/^https?:$/.test(e.protocol)&&t.url===e.href?r:null}catch{return null}},"_",0,e=>"github"===e.source&&e.repo?t.f.t("claudeCodePlugins.sources.githubDisplay",{repo:e.repo}):"git-subdir"===e.source&&e.url&&e.path?`${e.url} @ ${e.path}`:("url"===e.source||"archive"===e.source)&&e.url?e.url:t.f.t("claudeCodePlugins.sources.unknown"),"E",0,e=>{if(!["github","url","git-subdir","archive"].includes(e.source))return null;let t="github"===e.source?e.repo&&`https://github.com/${e.repo}`:e.url;if(!t||!c.test(t))return null;if("archive"===e.source)return t;let i=h(t),a=i&&i.hostname.replace(/^www\./,"");if(!i||a!==r&&"gitlab.com"!==a)return t;let l=g(i);if(!(a===r?2===l.length:l.length>=2&&!l.includes("-")))return t;let s=m(i).replace(/\.git$/,""),o=e.sha||e.ref;if(!o)return s;let n="git-subdir"===e.source&&e.path?`/${e.path.split("/").map(encodeURIComponent).join("/")}`:"";return`${s}/${a===r?"tree":"-/tree"}/${encodeURIComponent(o)}${n}`},"J",0,e=>{let t=C(e);return!!t&&!$.has(t.hostname.replace(/^www\./,""))},"r",0,e=>!e||/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e),"R",0,e=>!e||/^\d+\.\d+\.\d+(-[a-zA-Z0-9.-]+)?(\+[a-zA-Z0-9.-]+)?$/.test(e),"b",0,e=>""===e.trim()||s.test(e.trim()),"D",0,e=>e&&""!==e.trim()?e.split(",").map(e=>e.trim()).filter(e=>""!==e):[],"C",0,(e,t,i,a)=>{let l,s,o,n="string"==typeof a?a:a?.skill,c="string"==typeof a?void 0:a?.gitHost,d=C(e);if(!d||d.search||d.hash)return null;let p=d.hostname.replace(/^www\./,"");if("skills.sh"===p){var m;try{let e=d.pathname.replace(/^\/+|\/+$/g,"").split("/").map(decodeURIComponent);if(3!==e.length||e.slice(0,2).some(e=>!u.test(e)))return null;let a=e[2];if(!a)return null;return{selection:{url:d.href,...i?.trim()?{ref:i.trim()}:{},...t?.trim()?{path:t.trim()}:{}},preview:null,skillFromUrl:a}}catch{return null}}let g=((e,t,i)=>{let{path:a,ref:l,gitHost:s}=i,o=$.has(t)?void 0:s,n=/\/-\/(?:tree|blob)(?:\/|$)/.test(e.pathname);return n&&"github"===o?null:t===r||"github"===o?j(e,a,l,"portable"):n?H(e,a,l):y(k(e,a),l)})(d,p,{path:t,ref:i,gitHost:c});return!g||g.fileFromUrl&&"SKILL.md"!==g.fileFromUrl?null:{selection:(m={skill:n,gitHost:!$.has(p)&&c?c:void 0},s=(l=g.parsed).sha??l.ref,o={url:"github"===l.source?`https://github.com/${l.repo}`:l.url??d.href},m.skill?.trim()&&(o.skill=m.skill.trim()),s&&(o.ref=s),(l.path||g.fileFromUrl)&&(o.path=l.path??""),m.gitHost&&(o.git_host=m.gitHost),o),preview:g}},"Z",0,(e,i,a)=>{let s=((e,t)=>{let i=e.trim(),a=p.exec(i),r=a?`${d}${a[1]}@${a[2]}/${a[3]}`:i;if(!r.toLowerCase().startsWith(d))return null;let l=h(r),s=!!(l&&""!==l.username&&""===l.password);if(!l||!s||!f(l))return null;let o=r.indexOf("/",d.length);return -1===o||l.pathname!==r.slice(o)||g(l).length<2?null:w("SSH",i,_(l.pathname).replace(/\.git$/i,""),t)})(e,i);if(s)return y(s,a);let o=b(e);if(!o)return null;let n=o.hostname.replace(/^www\./,"");if(n===r&&["tree","blob"].includes(g(o)[2]))return j(o,i,a);if("gitlab.com"===n&&/\/-\/(?:tree|blob)(?:\/|$)/.test(o.pathname))return H(o,i,a);if(l.test(o.pathname))return{parsed:{source:"archive",url:o.href},label:t.f.t("claudeCodePlugins.sources.zipArchive",{location:`${o.host}${o.pathname}`}),suggestedName:x(_(o.pathname).replace(l,""))};return n===r?j(o,i,a):y(k(o,i),a)},"c",0,(e,t)=>!!(e?.pathFromUrl&&e.parsed.path&&!(t.trim()||e.parsed.sha||e.parsed.ref?.includes("/"))),"e",0,N])},962600,e=>{"use strict";var t=e.i(438847),i=e.i(45570),a=e.i(899426);let r=["name","download_count","created_at","updated_at","created_by","approved_by","security_scan_passed"],l={keyPrefix:"skills_",defaultPageSize:50,maxPageSize:100,sortFields:r,defaultSort:{id:"name",desc:!1},filterColumns:[]},s={tag:t.d.withDefault(""),scan:(0,t.b)(["all","yes","no"]).withDefault("all")},o={urlKeys:{tag:"skills_filter_tag",scan:"skills_filter_scan"}};e.s(["O",0,r,"W",0,function(e,t){let i=(0,a.h)(t.search,[e.name,e.description,e.domain,e.namespace,e.created_by,e.approved_by,e.published_by,...e.keywords??[]]),r=!t.tag||(e.keywords??[]).some(e=>e.toLowerCase()===t.tag.toLowerCase()),l="all"===t.scan||!!e.security_scan_passed==("yes"===t.scan);return i&&r&&l},"n",0,function(e){return{sort_by:r.find(t=>t===e[0]?.id)??"name",sort_order:e[0]?.desc?"desc":"asc"}},"f",0,function(e){return[...new Set(e.flatMap(e=>e.keywords??[]))].sort((e,t)=>e.localeCompare(t))},"a",0,function(e=r){let a=(0,i.f)({...l,sortFields:e}),[n,u]=(0,t.i)(s,o),c=e=>{u(e),a.onPaginationChange({...a.pagination,pageIndex:0})};return{...a,...n,setTag:e=>c({tag:e}),setScan:e=>c({scan:e}),clear:()=>{c(null),a.setSearch("")},active:!!(a.search.trim()||n.tag||"all"!==n.scan)}}])},33355,e=>{"use strict";var t=e.i(843476),i=e.i(322831),a=e.i(418371),r=e.i(916925),l=e.i(196631),s=e.i(784774),o=e.i(201787);let n=["standard","flex","balanced","priority","ultrafast","batches"],u={standard:"deploymentPricing.tiers.standard",flex:"deploymentPricing.tiers.flex",balanced:"deploymentPricing.tiers.balanced",priority:"deploymentPricing.tiers.priority",ultrafast:"deploymentPricing.tiers.ultrafast",batches:"deploymentPricing.tiers.batches"},c=["token","second","image","pixel","character","query","request"],d=["input","cache_read","explicit_cache_read","cache_write","output"],p=["","text","image","audio","video","reasoning"],m=/^(.+)_(flex|balanced|priority|ultrafast|batches)$/,g=/^(.+)_above_(\d+)k_tokens$/,h=/^(.+)_above_(\d+hr)$/,f=/^(input|output)_cost_per_(?:(text|image|audio|video|reasoning)_(?:per_)?)?([a-z]+)$/,b=/^(explicit_)?cache_(read|creation)_input_(?:(image|audio)_)?token_cost$/,_=(e,t)=>{let i=t.exec(e);return i?[i[1],i[2]]:[e,null]},x={start:{input:"deploymentPricing.charges.input",cache_read:"deploymentPricing.charges.cacheRead",explicit_cache_read:"deploymentPricing.charges.explicitCacheRead",cache_write:"deploymentPricing.charges.cacheWrite",output:"deploymentPricing.charges.output"},inline:{input:"deploymentPricing.chargesInline.input",cache_read:"deploymentPricing.chargesInline.cacheRead",explicit_cache_read:"deploymentPricing.chargesInline.explicitCacheRead",cache_write:"deploymentPricing.chargesInline.cacheWrite",output:"deploymentPricing.chargesInline.output"}},y={start:{text:"deploymentPricing.modalities.text",image:"deploymentPricing.modalities.image",audio:"deploymentPricing.modalities.audio",video:"deploymentPricing.modalities.video",reasoning:"deploymentPricing.modalities.reasoning"},inline:{text:"deploymentPricing.modalitiesInline.text",image:"deploymentPricing.modalitiesInline.image",audio:"deploymentPricing.modalitiesInline.audio",video:"deploymentPricing.modalitiesInline.video",reasoning:"deploymentPricing.modalitiesInline.reasoning"}},v={token:"deploymentPricing.units.token",second:"deploymentPricing.units.second",image:"deploymentPricing.units.image",pixel:"deploymentPricing.units.pixel",character:"deploymentPricing.units.character",query:"deploymentPricing.units.query",request:"deploymentPricing.units.request"},j=({charge:e,modality:t},i)=>t?o.f.t("deploymentPricing.withModality",{modality:o.f.t(y[i][t]),charge:o.f.t(x.inline[e])}):o.f.t(x[i][e]),w=(e,t)=>e.cacheDuration?o.f.t("deploymentPricing.withCacheDuration",{charge:j(e,t),duration:e.cacheDuration}):j(e,t),k=e=>o.f.t(v[e]),H=e=>o.f.t("deploymentPricing.rowLabel",{charge:w(e,"start"),unit:k(e.unit)}),$=e=>[d.indexOf(e.charge),c.indexOf(e.unit),p.indexOf(e.modality),parseInt(e.cacheDuration||"0",10)],C=new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",minimumFractionDigits:2,maximumFractionDigits:10,useGrouping:!1}),M=e=>0===e?o.f.t("deploymentPricing.free"):C.format(e),N=(e,t)=>M("token"===t?1e6*e:e),P=/^(.*?)_?cost_per_(.+)$/,S=/^(.+?)_cost(?:_(.+))?$/,z=e=>{let t=e.replaceAll("_"," ").trim();return t.charAt(0).toUpperCase()+t.slice(1)},I=e=>{let t=P.exec(e);if(t)return o.f.t("deploymentPricing.rowLabel",{charge:t[1]?z(t[1]):o.f.t("deploymentPricing.fallbackCost"),unit:t[2].replaceAll("_"," ")});let i=S.exec(e);return i?z([i[1],i[2]].filter(Boolean).join(" ")):z(e)},A=e=>"price"===e.cost.kind,O=e=>Object.entries(e).map(([e,t])=>({key:e,value:t,cost:(e=>{let[t,i]=_(e,m),[a,r]=_(t,g),[l,s]=_(a,h),o=(e=>{let t=f.exec(e);if(t){let[,e,i="",a]=t;return c.includes(a)?{charge:e,modality:i,unit:a}:null}let i=b.exec(e);if(i){let[,e,t,a=""]=i;return"creation"===t?e?null:{charge:"cache_write",modality:a,unit:"token"}:{charge:e?"explicit_cache_read":"cache_read",modality:a,unit:"token"}}return null})(l);return o?{kind:"price",...o,cacheDuration:s??"",threshold:null===r?null:1e3*Number(r),tier:i??"standard"}:{kind:"unknown",key:e}})(e)})),L=(e,t)=>e.filter((i,a)=>e.findIndex(e=>t(e)===t(i))===a),U=(e,t)=>{let i,a;return i=$(e.cost),a=$(t.cost),i.reduce((e,t,i)=>e||t-a[i],0)},F=e=>e>=1e6?`${+(e/1e6).toFixed(1)}M`:e>=1e3?`${+(e/1e3).toFixed(1)}K`:String(e),E=({cost:e,value:t})=>{let i=w(e,"inline"),a=N(t,e.unit);return"token"===e.unit?o.f.t("deploymentPricing.tierPrice",{price:a,charge:i}):o.f.t("deploymentPricing.tierPricePerUnit",{price:a,charge:i,unit:k(e.unit)})};function R({group:e,tiers:a}){let{t:r}=(0,i.f)(),l=null===e.threshold?r("deploymentPricing.basePrices"):r("deploymentPricing.aboveThreshold",{threshold:F(e.threshold)});return(0,t.jsxs)(s.z,{"aria-label":l,children:[null!==e.threshold&&(0,t.jsx)(s.N,{className:"hover:bg-transparent",children:(0,t.jsx)(s.V,{colSpan:a.length+1,scope:"colgroup",className:"h-8 text-xs text-muted-foreground",children:l})}),e.rows.map(e=>(0,t.jsxs)(s.N,{children:[(0,t.jsx)(s.V,{scope:"row",className:"font-normal",children:e.label}),a.map(i=>(0,t.jsx)(s.d,{className:s.J,children:e.prices[i]},i))]},e.label))]})}function T({deployment:e}){let l,c,d,p,m,{t:g}=(0,i.f)(),h=(d=[...L(c=(l=O(e.costs)).filter(A),({cost:e})=>e.threshold)].map(({cost:e})=>e.threshold).sort((e,t)=>(e??0)-(t??0)),p=n.filter(e=>c.some(({cost:t})=>t.tier===e)),{tiers:p,groups:m=d.map(e=>{let t;return{threshold:e,rows:[...L(t=c.filter(({cost:t})=>t.threshold===e),({cost:e})=>H(e))].sort(U).map(({cost:e})=>({label:H(e),prices:Object.fromEntries(t.filter(t=>H(t.cost)===H(e)).map(e=>[e.cost.tier,N(e.value,e.cost.unit)]))}))}}),hasBlankCells:m.some(({rows:e})=>e.some(({prices:e})=>p.some(t=>!(t in e)))),unknown:l.filter(e=>!A(e)).map(({key:e,value:t})=>({key:e,label:I(e),price:M(t)}))}),f=e.tiered_pricing,b=(0,r.h)(e.provider).displayName;return(0,t.jsxs)("section",{"aria-label":g("deploymentPricing.providerPricing",{provider:b}),className:"flex flex-col gap-2 rounded-lg border border-border p-3",children:[(0,t.jsxs)("h4",{className:"flex items-center gap-2 text-sm font-medium",children:[(0,t.jsx)(a.f,{provider:e.provider}),b]}),h.groups.length>0&&(0,t.jsxs)(s.s,{children:[(0,t.jsx)(s.E,{children:(0,t.jsxs)(s.N,{className:"hover:bg-transparent",children:[(0,t.jsx)(s.V,{children:g("deploymentPricing.chargeColumn")}),h.tiers.map(e=>(0,t.jsx)(s.V,{className:s.J,children:g(u[e])},e))]})}),h.groups.map(e=>(0,t.jsx)(R,{group:e,tiers:h.tiers},e.threshold??"base"))]}),h.hasBlankCells&&(0,t.jsx)("p",{className:"text-xs text-muted-foreground",children:g("deploymentPricing.blankCells")}),f.length>0&&(0,t.jsxs)("div",{className:"flex flex-col gap-1 text-sm",children:[(0,t.jsx)("p",{className:"text-xs font-medium text-muted-foreground",children:g("deploymentPricing.tieredPricing")}),(0,t.jsx)("ul",{className:"flex flex-col gap-0.5 tabular-nums",children:f.map(e=>(0,t.jsx)("li",{children:(({range:[e,t],costs:i})=>{let a=O(i),r=[...[...a.filter(A)].sort(U).map(E),...a.filter(e=>!A(e)).map(({key:e,value:t})=>o.f.t("deploymentPricing.tierPrice",{price:M(t),charge:I(e).toLowerCase()}))];return o.f.t("deploymentPricing.tierRange",{low:F(e),high:F(t),prices:r.join(" / ")})})(e)},e.range.join("-")))})]}),h.unknown.length>0&&(0,t.jsx)("dl",{className:"grid grid-cols-[minmax(0,1fr)_auto] gap-x-4 gap-y-1 text-sm",children:h.unknown.map(({key:e,label:i,price:a})=>(0,t.jsxs)("div",{className:"contents",children:[(0,t.jsx)("dt",{className:"truncate",children:i}),(0,t.jsx)("dd",{className:"text-right tabular-nums",children:a})]},e))})]})}e.s(["f",0,function({deployments:e,heading:a,className:r}){let{t:s}=(0,i.f)();return e&&0!==e.length?(0,t.jsxs)("div",{className:(0,l.c)("flex flex-col gap-3",r),children:[a,e.length>1&&(0,t.jsx)("p",{className:"text-xs text-muted-foreground",children:s("deploymentPricing.deploymentCount",{count:e.length})}),e.map((e,i)=>(0,t.jsx)(T,{deployment:e},`${e.provider}-${i}`)),(0,t.jsx)("p",{className:"text-xs text-muted-foreground",children:s("deploymentPricing.requestAdjustments")})]}):null}],33355)},913761,e=>{"use strict";var t=e.i(602869),i=e.i(916925),a=e.i(201787);let r={chat:"publicModelHub.format.modes.chat",completion:"publicModelHub.format.modes.completion",embedding:"publicModelHub.format.modes.embedding",rerank:"publicModelHub.format.modes.rerank",image_generation:"publicModelHub.format.modes.imageGeneration",image_edit:"publicModelHub.format.modes.imageEdit",audio_speech:"publicModelHub.format.modes.audioSpeech",audio_transcription:"publicModelHub.format.modes.audioTranscription",video_generation:"publicModelHub.format.modes.videoGeneration",realtime:"publicModelHub.format.modes.realtime",responses:"publicModelHub.format.modes.responses",batch:"publicModelHub.format.modes.batch",ocr:"publicModelHub.format.modes.ocr",decisions:"publicModelHub.format.modes.decisions"},l=e=>e.replaceAll("_"," ").replace(/^./,e=>e.toUpperCase()),s=new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",minimumFractionDigits:2,maximumFractionDigits:4,useGrouping:!1}),o={supports_vision:"publicModelHub.format.capabilities.vision",supports_function_calling:"publicModelHub.format.capabilities.functionCalling",supports_reasoning:"publicModelHub.format.capabilities.reasoning",supports_web_search:"publicModelHub.format.capabilities.webSearch",supports_parallel_function_calling:"publicModelHub.format.capabilities.parallelFunctionCalling",supports_url_context:"publicModelHub.format.capabilities.urlContext",supports_fast_mode:"publicModelHub.format.capabilities.fastMode"},n=Object.keys(o),u=e=>{let t=n.indexOf(e);return -1===t?n.length:t},c=e=>Object.hasOwn(o,e)?a.f.t(o[e]):l(e.replace(/^supports_/,"")),d={healthy:{tone:"success",label:"publicModelHub.format.health.healthy"},unhealthy:{tone:"error",label:"publicModelHub.format.health.unhealthy"}},p={none:"publicModelHub.format.mcpAuth.none",bearer_token:"publicModelHub.format.mcpAuth.bearerToken",api_key:"publicModelHub.format.mcpAuth.apiKey"};e.s(["m",0,"text-[15px] leading-[22px] font-semibold","O",0,e=>Object.entries(e.capabilities??{}).filter(([,e])=>!0===e).map(([e])=>l(e.replace(/([a-z])([A-Z])/g,"$1_$2").toLowerCase())),"G",0,e=>c(`supports_${e}`),"a",0,e=>0===e?a.f.t("publicModelHub.format.free"):e?s.format(1e6*e):"-","k",0,e=>e?e>=1e6?`${+(e/1e6).toFixed(1)}M`:e>=1e3?`${Math.round(e/1e3)}K`:String(e):"-","M",0,()=>(0,t._h)(),"H",0,e=>{let t=e.health_status??"";return Object.hasOwn(d,t)?{tone:d[t].tone,label:a.f.t(d[t].label)}:{tone:"neutral",label:a.f.t("publicModelHub.format.notChecked")}},"g",0,e=>"oauth2"===e?"OAuth":e?Object.hasOwn(p,e)&&a.f.t(p[e])||e:"-","S",0,e=>e?Object.hasOwn(r,e)&&a.f.t(r[e])||l(e):"-","E",0,e=>Object.entries(e).filter(([e,t])=>e.startsWith("supports_")&&!0===t).map(([e])=>e).sort((e,t)=>u(e)-u(t)).map(c),"q",0,e=>(0,i.h)(e).logo,"P",0,e=>(0,i.h)(e).displayName.replace(/\s*\(.*\)$/,""),"W",0,(e,t=Date.now())=>{let i=e?new Date(e).getTime():0/0;if(Number.isNaN(i))return"-";let r=Math.max(0,Math.round((t-i)/6e4));if(r<1)return a.f.t("publicModelHub.format.relativeTime.justNow");if(r<60)return a.f.t("publicModelHub.format.relativeTime.minutes",{minutes:r});let l=Math.round(r/60);if(l<24)return a.f.t("publicModelHub.format.relativeTime.hours",{hours:l});let s=Math.round(l/24);return a.f.t("publicModelHub.format.relativeTime.days",{count:s})},"Q",0,e=>Object.entries(e??{}).map(([e,t])=>({title:e,url:"string"==typeof t?t:t.url,index:"string"==typeof t?0:t.index??0})).sort((e,t)=>e.index-t.index).map(({title:e,url:t})=>({title:e,url:t})),"X",0,e=>e.replaceAll("*","<model-name>")])},489432,e=>{"use strict";var t=e.i(66330),i=e.i(209261),a=e.i(909947),r=e.i(865361),l=e.i(602869),s=e.i(735450),o=e.i(201787),n=e.i(913761);let u="Hello, how are you?",c=e=>{let t;if(!e.pass_through_path)return null;let i=(t=e.pass_through_methods,!t?.length||t.includes("POST")?"POST":t[0]),a=i.replace(/[\\"$`]/g,"\\$&"),r=`${(0,n.M)()}${e.pass_through_path}`.replace(/[\\"$`]/g,"\\$&");return"POST"===i?`curl -X "${a}" "${r}" \\
  -H "Authorization: Bearer your_api_key" \\
  -H "Content-Type: application/json" \\
  -d '{"input": "Hello, how are you?"}'`:`curl -X "${a}" "${r}" \\
  -H "Authorization: Bearer your_api_key"`},d=e=>`${(0,n.M)()}/${e.name}/mcp`;e.s(["f",0,e=>[{title:o.f.t("publicModelHub.snippets.retrieveAgentCard"),code:`import httpx
from a2a.client import A2ACardResolver

httpx_client = httpx.AsyncClient(headers={"Authorization": "Bearer your_api_key"}, timeout=60.0)
resolver = A2ACardResolver(httpx_client=httpx_client, base_url=${JSON.stringify(e.url)})
card = await resolver.get_agent_card()`},{title:o.f.t("publicModelHub.snippets.callAgent"),code:`from uuid import uuid4

from a2a.client import ClientConfig, ClientFactory
from a2a.types import Message, Part, Role, SendMessageRequest

client = ClientFactory(ClientConfig(httpx_client=httpx_client)).create(card)
request = SendMessageRequest(
    message=Message(
        role=Role.ROLE_USER,
        parts=[Part(text="how much is 10 USD in INR?")],
        message_id=uuid4().hex,
    )
)
async for event in client.send_message(request):
    print(event)`}],"c",0,e=>e.pass_through_path?c(e):e.mode&&"chat"!==e.mode?null:`curl ${(0,n.M)()}/v1/chat/completions \\
  -H "Authorization: Bearer $LITELLM_API_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{
    "model": "${(0,n.X)(e.model_group)}",
    "messages": [{"role": "user", "content": "Hello"}]
  }'`,"j",0,()=>`/plugin marketplace add ${(0,n.M)()}/claude-code/marketplace.json`,"n",0,d,"i",0,e=>`from fastmcp import Client

client = Client({
    "mcpServers": {
        ${JSON.stringify(e.name)}: {
            "url": ${JSON.stringify(d(e))},
            "headers": {"x-litellm-api-key": "Bearer your_api_key"},
        }
    }
})

async with client:
    tools = await client.list_tools()`,"W",0,e=>{if("passthrough"===e.mode||e.pass_through_path)return c(e)??"";let i=(0,n.X)(e.model_group);if((0,s._)(e.mode))return(0,t.f)(e.mode,(0,n.M)(),i,(0,l.kR)());let o={apiKeySource:"custom",accessToken:null,apiKey:"your_api_key",inputMessage:u,chatHistory:[{role:"user",content:u,isImage:!1}],selectedTags:[],selectedVectorStores:[],selectedGuardrails:[],selectedPolicies:[],selectedMCPServers:[],endpointType:(0,r.t)(e.mode||"chat"),selectedModel:i,selectedSdk:"openai",proxySettings:{PROXY_BASE_URL:(0,n.M)()}};return(0,a.f)(o)},"g",0,c,"z",0,e=>(0,i.a)(e)])},466098,348594,831538,e=>{"use strict";var t=e.i(586448),i=e.i(602869),a=e.i(271645),r=e.i(198458);let l="mode",s="providers",o="features",n=e=>Array.isArray(e)?e.filter(e=>"string"==typeof e):[],u=(e,t)=>{let i,a;return i=`filter[${e}][in]`,""===(a=n(t).join(","))?[]:[[i,a]]},c=e=>{switch(e.id){case l:return u(e.id,n(e.value));case s:case o:return u(e.id,e.value);default:return[]}},d=e=>Object.fromEntries(e.flatMap(c)),p=(e,t)=>n(e.find(e=>e.id===t)?.value),m=(e,t,i)=>{let a=e.filter(e=>e.id!==t);return(Array.isArray(i)?0===i.length:""===i.trim())?a:[...a,{id:t,value:i}]};e.s(["g",0,o,"e",0,l,"T",0,s,"i",0,["model_group","mode","providers","max_input_tokens","max_output_tokens","input_cost_per_token","output_cost_per_token","rpm","tpm"],"U",0,e=>e.split("_").map(e=>e.charAt(0).toUpperCase()+e.slice(1)).join(" "),"o",0,p,"$",0,d,"R",0,m],348594);let g="/public/v1/model_hub",h=["publicModelHub","list"],f=[{id:"model_group",desc:!1}],b=async(e,t)=>{try{return await i.Mw.get(g,{query:e,signal:t})}catch(e){throw t.aborted||console.error("There was an error fetching the public model data",e),e}};e.s(["H",0,50,"Z",0,g,"t",0,e=>{let t=(0,r.f)({queryKey:h,fetchPage:b,serializeFilters:d,defaultSorting:f,defaultPageSize:50,enabled:e}),{onColumnFiltersChange:i}=t,n=(0,a.useCallback)((e,t)=>i(i=>m(i,e,t)),[i]),u=(0,a.useCallback)(e=>n(s,e),[n]),c=(0,a.useCallback)(e=>n(l,e),[n]),g=(0,a.useCallback)(e=>n(o,e),[n]);return{...t,providerValues:p(t.columnFilters,s),onProvidersChange:u,modeValues:p(t.columnFilters,l),onModesChange:c,featureValues:p(t.columnFilters,o),onFeaturesChange:g,hasActiveQuery:""!==t.searchValue.trim()||t.columnFilters.length>0}}],831538);let _=["providers","modes","features"];e.s(["f",0,e=>{let[a,r,l]=(0,t.f)({queries:_.map(t=>({queryKey:["publicModelHub","facet",t],queryFn:({signal:e})=>i.Mw.get(`${g}/${t}`,{query:{page_size:100},signal:e}),enabled:e,staleTime:1/0}))}).map(e=>e.data?.data??[]);return{providers:a,modes:r,features:l}}],466098)},799676,e=>{"use strict";var t=e.i(843476),i=e.i(271645),a=e.i(552245),r=e.i(733332);let l=i.createContext(void 0);function s(){let e=i.useContext(l);if(void 0===e)throw Error((0,r.f)(13));return e}let o={imageLoadingStatus:()=>null},n=i.forwardRef(function(e,r){let{className:s,render:n,style:u,...c}=e,[d,p]=i.useState("idle"),m=i.useMemo(()=>({imageLoadingStatus:d,setImageLoadingStatus:p}),[d,p]),g=(0,a.f)("span",e,{state:{imageLoadingStatus:d},ref:r,props:c,stateAttributesMapping:o});return(0,t.jsx)(l.Provider,{value:m,children:g})});var u=e.i(667865),c=e.i(146376),d=e.i(137584),p=e.i(209407),m=e.i(223910),g=e.i(956789);let h={...o,...p.T},f=i.forwardRef(function(e,t){let{className:r,render:l,onLoadingStatusChange:o,style:n,...p}=e,{setImageLoadingStatus:f}=s(),b=function(e,{referrerPolicy:t,crossOrigin:a,sizes:r,srcSet:l}){let[s,o]=i.useState("idle");return(0,c.f)(()=>{if(!e&&!l)return o("error"),g.x;let i=!0,s=new window.Image,n=e=>()=>{i&&o(e)};return o("loading"),s.onload=n("loaded"),s.onerror=n("error"),t&&(s.referrerPolicy=t),s.crossOrigin=a??null,r&&(s.sizes=r),l&&(s.srcset=l),e&&(s.src=e),s.complete&&o(s.naturalWidth>0?"loaded":"error"),()=>{i=!1}},[e,l,r,a,t]),s}(p.src,p),_="loaded"===b,{mounted:x,transitionStatus:y,setMounted:v}=(0,m.f)(_),j=i.useRef(null),w=(0,u.f)(e=>{o?.(e),f(e)});(0,c.f)(()=>{"idle"!==b&&w(b)},[b,w]),(0,c.f)(()=>()=>f("idle"),[f]),(0,d.f)({open:_,ref:j,onComplete(){_||v(!1)}});let k=(0,a.f)("img",e,{state:{imageLoadingStatus:b,transitionStatus:y},ref:[t,j],props:p,stateAttributesMapping:h,enabled:x});return x?k:null});var b=e.i(439957);let _=i.forwardRef(function(e,t){let{className:r,render:l,delay:n,style:u,...c}=e,{imageLoadingStatus:d}=s(),[p,m]=i.useState(void 0===n),g=(0,b.e)();return i.useEffect(()=>(void 0!==n?g.start(n,()=>m(!0)):m(!0),g.clear),[g,n]),(0,a.f)("span",e,{state:{imageLoadingStatus:d},ref:t,props:c,stateAttributesMapping:o,enabled:"loaded"!==d&&(void 0===n||p)})});e.s(["Fallback",0,_,"Image",0,f,"Root",0,n],514751);var x=e.i(514751),x=x,y=x,v=x,j=e.i(196631);let w=i.forwardRef(({className:e,...i},a)=>(0,t.jsx)(x.Root,{ref:a,"data-slot":"avatar",className:(0,j.c)("relative flex size-8 shrink-0 items-center justify-center overflow-hidden rounded-full",e),...i}));w.displayName="Avatar";let k=i.forwardRef(({className:e,...i},a)=>(0,t.jsx)(y.Image,{ref:a,"data-slot":"avatar-image",className:(0,j.c)("size-full object-cover",e),...i}));k.displayName="AvatarImage";let H=i.forwardRef(({className:e,...i},a)=>(0,t.jsx)(v.Fallback,{ref:a,"data-slot":"avatar-fallback",className:(0,j.c)("flex size-full items-center justify-center rounded-full text-xs font-medium",e),...i}));H.displayName="AvatarFallback",e.s(["E",0,w,"b",0,H,"Z",0,k],799676)},747862,e=>{"use strict";var t=e.i(843476);e.i(176782),e.i(911825);var i=e.i(225913),a=e.i(196631);e.i(772436);let r=(0,i.f)("flex w-fit items-stretch *:focus-visible:relative *:focus-visible:z-raised has-[>[data-slot=button-group]]:gap-2 has-[select[aria-hidden=true]:last-child]:[&>[data-slot=select-trigger]:last-of-type]:rounded-r-md [&>[data-slot=select-trigger]:not([class*='w-'])]:w-fit [&>input]:flex-1",{variants:{orientation:{horizontal:"*:data-slot:rounded-r-none [&>[data-slot]:not(:has(~[data-slot]))]:rounded-r-md! [&>[data-slot]~[data-slot]]:rounded-l-none [&>[data-slot]~[data-slot]]:border-l-0",vertical:"flex-col *:data-slot:rounded-b-none [&>[data-slot]:not(:has(~[data-slot]))]:rounded-b-md! [&>[data-slot]~[data-slot]]:rounded-t-none [&>[data-slot]~[data-slot]]:border-t-0"}},defaultVariants:{orientation:"horizontal"}});e.s(["f",0,function({className:e,orientation:i,...l}){return(0,t.jsx)("div",{role:"group","data-slot":"button-group","data-orientation":i,className:(0,a.c)(r({orientation:i}),e),...l})}])},275144,e=>{"use strict";var t=e.i(843476),i=e.i(271645),a=e.i(602869),r=e.i(411382),l=e.i(54105),s=e.i(213056);let o={values:r.z.object({logo_url:l.z.string().nullish(),logo_url_dark:l.z.string().nullish(),favicon_url:l.z.string().nullish()}),logo_url_via_proxy:s.z.boolean().optional(),logo_url_dark_via_proxy:s.z.boolean().optional(),favicon_url_via_proxy:s.z.boolean().optional()},n=r.z.object(o),u=/^litellm-ui-asset:\/\/([0-9a-f]{64})$/,c=(e,t)=>{let i=u.exec(t??"")?.[1];return i?`${e}${e.includes("?")?"&":"?"}v=${i}`:e};function d(e,t){let i=n.parse(e),a=`${t??""}/get_image`,{logo_url:r,logo_url_dark:l,favicon_url:s}=i.values;return{logoUrl:i.logo_url_via_proxy?c(a,r):r||null,logoUrlDark:i.logo_url_dark_via_proxy?c(`${a}?theme=dark`,l):l||null,faviconUrl:i.favicon_url_via_proxy?c(`${t??""}/get_favicon`,s):s||null}}let p=(0,i.createContext)(void 0);e.s(["J",0,({children:e,accessToken:r})=>{let[l,s]=(0,i.useState)(null),[o,n]=(0,i.useState)(null),[u,c]=(0,i.useState)(null);return(0,i.useEffect)(()=>{(async()=>{try{let e=(0,a._h)(),t=e?`${e}/get/ui_theme_settings`:"/get/ui_theme_settings",i=await fetch(t,{method:"GET",headers:{"Content-Type":"application/json"}});if(i.ok){let t=d(await i.json(),e);s(t.logoUrl),n(t.logoUrlDark),c(t.faviconUrl)}}catch(e){console.warn("Failed to load theme settings from backend:",e)}})()},[]),(0,i.useEffect)(()=>{if(u){let e=document.querySelectorAll("link[rel*='icon']");if(e.length>0)e.forEach(e=>{e.href=u});else{let e=document.createElement("link");e.rel="icon",e.href=u,document.head.appendChild(e)}}},[u]),(0,t.jsx)(p.Provider,{value:{logoUrl:l,setLogoUrl:s,logoUrlDark:o,setLogoUrlDark:n,faviconUrl:u,setFaviconUrl:c},children:e})},"O",0,e=>u.test(e??""),"r",0,d,"i",0,()=>{let e=(0,i.useContext)(p);if(!e)throw Error("useTheme must be used within a ThemeProvider");return e}])},735450,e=>{"use strict";var t=e.i(411382),i=e.i(772325),a=e.i(54105),r=e.i(240192),l=e.i(138620);let s="https://docs.litellm.ai/docs/decisions",o=`${s}#supported-providers`,n=`${s}#self-hosted-laya-and-nimble`,u=new Set(["/v1/decisions","/v1/systemone"]),c=t.z.object({litellm_provider:a.z.string(),mode:a.z.string().nullish(),supported_endpoints:i.z.array(a.z.string()).nullish()}),d="decisions",p=e=>e===d,m=e=>p(e.mode)||(e.supported_endpoints??[]).some(e=>u.has(e)),g=e=>{let t=r.z.record(a.z.string(),l.z.unknown()).safeParse(e);return t.success?Object.entries(t.data).flatMap(([e,t])=>{let i=c.safeParse(t);return i.success?[[e,i.data]]:[]}):[]},h={decisions:0,"self-hosted":1,"needs-upgrade":2},f=t.z.object({decision_model_providers:i.z.array(a.z.string())}),b=(e,t)=>e.model.length-t.model.length||e.model.localeCompare(t.model),_=(e,t,i)=>({row:e,routeOrder:h[e.route],rankInProvider:i.slice(0,t).filter(t=>t.provider===e.provider).length});e.s(["O",0,s,"d",0,d,"Z",0,o,"L",0,n,"B",0,"playground?tab=system-one","F",0,function(e){let t=g(e),i=t.filter(([,e])=>m(e)),a=new Map([...new Set(i.map(([,e])=>e.litellm_provider))].map(e=>{let i=t.filter(([,t])=>t.litellm_provider===e);return[e,{decisionOnly:i.every(([,e])=>m(e))}]}));return{models:new Set(i.map(([e])=>e)),providers:a}},"W",0,(e,t)=>g(e).filter(([,e])=>m(e)).map(([e,i])=>({model:e,provider:i.litellm_provider,route:t?.has(i.litellm_provider)?"decisions":(i.supported_endpoints??["/v1/decisions"]).includes("/v1/decisions")?null===t?"decisions":"needs-upgrade":"self-hosted"})).toSorted(b).map(_).toSorted((e,t)=>e.routeOrder-t.routeOrder||e.rankInProvider-t.rankInProvider||e.row.provider.localeCompare(t.row.provider)).map(({row:e})=>e),"m",0,m,"_",0,p,"q",0,(e,t,i)=>void 0!==t&&e.providers.get(t)?.decisionOnly===!0||i.some(t=>e.models.has(t)),"P",0,e=>{let t=f.safeParse(e);return t.success?new Set(t.data.decision_model_providers):null}])},899426,e=>{"use strict";let t=e=>e.trim().toLowerCase();function i(e,i){let a=t(e);if(""===a)return!0;let r=i.filter(e=>"string"==typeof e).map(e=>e.toLowerCase());return!!r.some(e=>e.includes(a))||a.split(/\s+/).every(e=>r.some(t=>t.includes(e)))}e.s(["$",0,function(e,t,a){return e.filter(e=>i(t,a(e)))},"h",0,i,"e",0,function(e,i,a){let r=t(i);if(""===r)return[...e];let l=e=>{let t=a(e).toLowerCase();return 1e3*(t===r)+100*!!t.startsWith(r)+(1e3-t.length)};return[...e].sort((e,t)=>l(t)-l(e))}])}]);