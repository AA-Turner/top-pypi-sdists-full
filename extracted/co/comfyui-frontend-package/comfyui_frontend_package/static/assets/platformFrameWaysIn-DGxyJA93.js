import"./rolldown-runtime-CWfV2p-C.js";import{f as e}from"./i18n-BUWDOUR4.js";import{i as t}from"./platformLink-BBI1ftP7.js";import{n,o as r}from"./platformFrameStore-MB3LKPWw.js";var i=`# Create a custom deployment on Comfy Cloud

Help the user create a **custom deployment** on the Comfy developer platform. A
custom deployment runs ComfyUI on Comfy Cloud with the custom node packs and
models the user chooses, including ones Comfy Cloud does not have. Once it is
deployed, it appears under **Run on** in the ComfyUI editor for everyone in the
user's workspace.

## Before you start

Read the build recipe, and follow it:

\`\`\`bash
comfy skills show comfy-build
\`\`\`

If \`comfy\` or that skill is missing, install the current CLI first with
\`pip install -U comfy-cli\`. The recipe owns every command, the pins, the
models, the targets, the cut, watching the release and reading a failure.

## Where the user decides

Ask the user which custom node packs and models the deployment needs, and which
GPU it should run on. Do not guess them. Then go through the recipe's "Before
you cut" with the user, and wait for a yes. After that, fix and re-cut on your
own within the recipe's limits, and tell the user what each retry changed.

Cut the target the recipe says a deployment needs.

## When you are done

Report the Build name, its id and the release id, and whether the release is
deployable. Ask the user before you deploy it.`;function customDeploymentCreateUrl(e){return t(`/profile/builds`,e)}function customDeploymentPitch(){return{title:e(`deploymentSwitcher.customDeployment.title`),body:e(`deploymentSwitcher.customDeployment.body`),points:[e(`deploymentSwitcher.customDeployment.pointNodes`),e(`deploymentSwitcher.customDeployment.pointGpu`),e(`deploymentSwitcher.customDeployment.pointApi`)],platformLabel:e(`deploymentSwitcher.customDeployment.createOnPlatform`),brief:i}}var a={step:`new`,startAtNodes:!0,handsOverWorkflow:!0},o={step:`new`,handsOverWorkflow:!0};function openPlatformFrameOnClick(e,t,i){return r(e)||!n().open(t,i)?!1:(e.preventDefault(),!0)}export{customDeploymentPitch as a,customDeploymentCreateUrl as i,a as n,i as o,openPlatformFrameOnClick as r,o as t};