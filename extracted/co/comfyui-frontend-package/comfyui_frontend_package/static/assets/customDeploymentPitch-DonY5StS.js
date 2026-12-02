import"./rolldown-runtime-CM1DJQSe.js";import{F as e,G as t,Gt as n,O as r,R as i,V as a,_t as o,dt as s,lt as c}from"./vendor-vue-core-k_I8bHBE.js";import{d as l}from"./i18n-BC5MLJmP.js";import{i as u}from"./comfyApi-D1zP1kiC.js";import{n as d,r as f,t as p}from"./agentMarkPaths-BaDdoQ3H.js";var m={width:`45`,height:`28`,viewBox:`0 -4 45 28`,class:`shrink-0`,"aria-hidden":`true`},h=[`id`],g=[`id`],_=[`offset`,`stop-color`],v=[`mask`],y={transform:`rotate(-10 10 10)`},b=[`fill`,`d`],x=[`d`],S=t({__name:`AgentMarks`,setup(t){let l=o(),u=o();return(t,o)=>(c(),i(`svg`,m,[e(`defs`,null,[e(`mask`,{id:n(l),maskUnits:`userSpaceOnUse`,x:`0`,y:`-4`,width:`45`,height:`28`},[...o[0]||=[e(`rect`,{x:`0`,y:`-4`,width:`45`,height:`28`,fill:`#fff`},null,-1),e(`circle`,{cx:`22.5`,cy:`6.25`,r:`12`,fill:`#000`},null,-1)]],8,h),e(`linearGradient`,{id:n(u),gradientUnits:`userSpaceOnUse`,x1:`12`,x2:`12`,y1:`3`,y2:`21`},[(c(!0),i(r,null,s(n(d),e=>(c(),i(`stop`,{key:e.offset,offset:e.offset,"stop-color":e.color},null,8,_))),128))],8,g)]),e(`g`,{mask:`url(#${n(l)})`},[e(`g`,y,[o[1]||=e(`circle`,{cx:`10`,cy:`10`,r:`10`,fill:`#fff`},null,-1),e(`path`,{transform:`translate(2 2) scale(0.8421) translate(-2.5 -2.5)`,fill:`url(#${n(u)})`,d:n(f)},null,8,b)]),o[2]||=a(`<g transform="rotate(10 35 10)"><circle cx="35" cy="10" r="10" fill="#f1ecec"></circle><g transform="translate(28.6 2) scale(0.05) translate(-128 -96)"><path fill="#cfcecd" d="M320 224V352H192V224H320Z"></path><path fill="#211e1e" fill-rule="evenodd" clip-rule="evenodd" d="M384 416H128V96H384V416ZM320 160H192V352H320V160Z"></path></g></g>`,1)],8,v),o[3]||=e(`circle`,{cx:`22.5`,cy:`6.25`,r:`10`,fill:`#d97757`},null,-1),e(`path`,{transform:`translate(14.5 -1.75) scale(0.6667)`,fill:`#fff`,"fill-rule":`evenodd`,"clip-rule":`evenodd`,d:n(p)},null,8,x)]))}}),C=`## Before you start

Read the build recipe, and follow it:

\`\`\`bash
comfy skills show comfy-build
\`\`\`

If \`comfy\` or that skill is missing, install the current CLI first with
\`pip install -U comfy-cli\`. The recipe owns every command, the pins, the
models, the targets, the cut, watching the release and reading a failure.`,w=`Then go through the recipe's "Before
you cut" with the user, and wait for a yes. After that, fix and re-cut on your
own within the recipe's limits, and tell the user what each retry changed.

Cut the target the recipe says a deployment needs.

## When you are done

Report the Build name, its id and the release id, and whether the release is
deployable. Ask the user before you deploy it.`,T=`# Create a custom deployment on Comfy Cloud

Help the user create a **custom deployment** on the Comfy developer platform. A
custom deployment runs ComfyUI on Comfy Cloud with the custom node packs and
models the user chooses, including ones Comfy Cloud does not have. Once it is
deployed, it appears under **Run on** in the ComfyUI editor for everyone in the
user's workspace.

${C}

## Where the user decides

Ask the user which custom node packs and models the deployment needs, and which
GPU it should run on. Do not guess them. ${w}`;function customDeploymentCreateUrl(){return`${u()}/profile/builds`}function customDeploymentPitch(){return{title:l(`deploymentSwitcher.customDeployment.title`),body:l(`deploymentSwitcher.customDeployment.body`),points:[l(`deploymentSwitcher.customDeployment.pointNodes`),l(`deploymentSwitcher.customDeployment.pointGpu`),l(`deploymentSwitcher.customDeployment.pointApi`)],platformLabel:l(`deploymentSwitcher.customDeployment.createOnPlatform`),brief:T}}export{w as a,T as i,customDeploymentPitch as n,S as o,C as r,customDeploymentCreateUrl as t};