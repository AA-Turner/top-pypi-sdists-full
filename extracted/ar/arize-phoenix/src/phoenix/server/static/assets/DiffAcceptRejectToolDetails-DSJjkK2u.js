import{As as e,Os as t,U as n,js as r,ks as i,ui as a}from"./vendor-streamdown-yV4Ea5fe.js";import{i as o,n as s,r as c,t as l}from"./index-Uos3sVht.js";import{ToolPartDiffView as u}from"./ToolPartPierreViews-I4fYn5Bl.js";var d=r(),f=a`
  .diff-accept-reject__header {
    display: flex;
    align-items: center;
    min-width: 0;
    gap: var(--global-dimension-size-100);
    padding: var(--global-dimension-size-100) var(--global-dimension-size-250)
      var(--global-dimension-size-50);
  }

  .diff-accept-reject__header-icon {
    flex-shrink: 0;
  }

  .diff-accept-reject__header-label {
    min-width: 0;
    color: var(--tool-call-secondary-color);
    text-transform: uppercase;
    font-size: var(--global-font-size-xs);
    letter-spacing: 0.05em;
    user-select: none;
  }
`;function p(n){let r=(0,d.c)(22),{part:a,pending:s,snapshotToText:u,fileName:p,renderHeader:h,preparingLabel:g,preparingText:_,staleSessionMessage:v,showPreparing:y}=n,b;r[0]!==p||r[1]!==s||r[2]!==h||r[3]!==u||r[4]!==v?(b=s==null?null:i(m,{pending:s,snapshotToText:u,fileName:p,renderHeader:h,staleSessionMessage:v}),r[0]=p,r[1]=s,r[2]=h,r[3]=u,r[4]=v,r[5]=b):b=r[5];let x;r[6]!==a.output||r[7]!==a.state?(x=a.state===`output-available`?e(t,{children:[i(o,{children:`Result`}),i(c,{children:l(a.output)})]}):null,r[6]=a.output,r[7]=a.state,r[8]=x):x=r[8];let S;r[9]!==a.errorText||r[10]!==a.state?(S=a.state===`output-error`?e(t,{children:[i(o,{variant:`danger`,children:`Error`}),i(c,{children:a.errorText??``})]}):null,r[9]=a.errorText,r[10]=a.state,r[11]=S):S=r[11];let C;r[12]!==s||r[13]!==g||r[14]!==_||r[15]!==y?(C=s==null&&y?e(t,{children:[i(o,{children:g}),i(c,{children:_})]}):null,r[12]=s,r[13]=g,r[14]=_,r[15]=y,r[16]=C):C=r[16];let w;return r[17]!==b||r[18]!==x||r[19]!==S||r[20]!==C?(w=e(`div`,{className:`tool-part__body`,css:f,children:[b,x,S,C]}),r[17]=b,r[18]=x,r[19]=S,r[20]=C,r[21]=w):w=r[21],w}function m(t){let r=(0,d.c)(27),{pending:a,snapshotToText:o,fileName:c,renderHeader:l,staleSessionMessage:f}=t,p=!!(a.accept&&a.reject),m;r[0]!==a||r[1]!==l?(m=l(a),r[0]=a,r[1]=l,r[2]=m):m=r[2];let h;r[3]===m?h=r[4]:(h=i(`div`,{className:`diff-accept-reject__header`,children:m}),r[3]=m,r[4]=h);let g;r[5]!==a.before||r[6]!==o?(g=o(a.before),r[5]=a.before,r[6]=o,r[7]=g):g=r[7];let _;r[8]!==a.after||r[9]!==o?(_=o(a.after),r[8]=a.after,r[9]=o,r[10]=_):_=r[10];let v;r[11]!==c||r[12]!==g||r[13]!==_?(v=i(u,{fileName:c,before:g,after:_}),r[11]=c,r[12]=g,r[13]=_,r[14]=v):v=r[14];let y,b;r[15]===a?(y=r[16],b=r[17]):(y=()=>void a.accept?.(),b=()=>void a.reject?.(),r[15]=a,r[16]=y,r[17]=b);let x=!p,S;r[18]!==f||r[19]!==y||r[20]!==b||r[21]!==x?(S=i(s,{onAccept:y,onReject:b,isDisabled:x,staleMessage:f}),r[18]=f,r[19]=y,r[20]=b,r[21]=x,r[22]=S):S=r[22];let C;return r[23]!==h||r[24]!==v||r[25]!==S?(C=e(n,{direction:`column`,gap:`size-100`,children:[h,v,S]}),r[23]=h,r[24]=v,r[25]=S,r[26]=C):C=r[26],C}export{p as DiffAcceptRejectToolDetails};