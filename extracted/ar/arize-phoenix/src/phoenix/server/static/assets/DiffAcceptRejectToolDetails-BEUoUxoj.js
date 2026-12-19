import{Fs as e,Is as t,Ls as n,Rs as r,U as i,hi as a}from"./vendor-streamdown-CRA-Ls2_.js";import{i as o,n as s,r as c,t as l}from"./index-Ckt2FVvF.js";import{ToolPartDiffView as u}from"./ToolPartPierreViews-nZGDRXLP.js";var d=r(),f=a`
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
`;function p(r){let i=(0,d.c)(22),{part:a,pending:s,snapshotToText:u,fileName:p,renderHeader:h,preparingLabel:g,preparingText:_,staleSessionMessage:v,showPreparing:y}=r,b;i[0]!==p||i[1]!==s||i[2]!==h||i[3]!==u||i[4]!==v?(b=s==null?null:t(m,{pending:s,snapshotToText:u,fileName:p,renderHeader:h,staleSessionMessage:v}),i[0]=p,i[1]=s,i[2]=h,i[3]=u,i[4]=v,i[5]=b):b=i[5];let x;i[6]!==a.output||i[7]!==a.state?(x=a.state===`output-available`?n(e,{children:[t(o,{children:`Result`}),t(c,{children:l(a.output)})]}):null,i[6]=a.output,i[7]=a.state,i[8]=x):x=i[8];let S;i[9]!==a.errorText||i[10]!==a.state?(S=a.state===`output-error`?n(e,{children:[t(o,{variant:`danger`,children:`Error`}),t(c,{children:a.errorText??``})]}):null,i[9]=a.errorText,i[10]=a.state,i[11]=S):S=i[11];let C;i[12]!==s||i[13]!==g||i[14]!==_||i[15]!==y?(C=s==null&&y?n(e,{children:[t(o,{children:g}),t(c,{children:_})]}):null,i[12]=s,i[13]=g,i[14]=_,i[15]=y,i[16]=C):C=i[16];let w;return i[17]!==b||i[18]!==x||i[19]!==S||i[20]!==C?(w=n(`div`,{className:`tool-part__body`,css:f,children:[b,x,S,C]}),i[17]=b,i[18]=x,i[19]=S,i[20]=C,i[21]=w):w=i[21],w}function m(e){let r=(0,d.c)(27),{pending:a,snapshotToText:o,fileName:c,renderHeader:l,staleSessionMessage:f}=e,p=!!(a.accept&&a.reject),m;r[0]!==a||r[1]!==l?(m=l(a),r[0]=a,r[1]=l,r[2]=m):m=r[2];let h;r[3]===m?h=r[4]:(h=t(`div`,{className:`diff-accept-reject__header`,children:m}),r[3]=m,r[4]=h);let g;r[5]!==a.before||r[6]!==o?(g=o(a.before),r[5]=a.before,r[6]=o,r[7]=g):g=r[7];let _;r[8]!==a.after||r[9]!==o?(_=o(a.after),r[8]=a.after,r[9]=o,r[10]=_):_=r[10];let v;r[11]!==c||r[12]!==g||r[13]!==_?(v=t(u,{fileName:c,before:g,after:_}),r[11]=c,r[12]=g,r[13]=_,r[14]=v):v=r[14];let y,b;r[15]===a?(y=r[16],b=r[17]):(y=()=>void a.accept?.(),b=()=>void a.reject?.(),r[15]=a,r[16]=y,r[17]=b);let x=!p,S;r[18]!==f||r[19]!==y||r[20]!==b||r[21]!==x?(S=t(s,{onAccept:y,onReject:b,isDisabled:x,staleMessage:f}),r[18]=f,r[19]=y,r[20]=b,r[21]=x,r[22]=S):S=r[22];let C;return r[23]!==h||r[24]!==v||r[25]!==S?(C=n(i,{direction:`column`,gap:`size-100`,children:[h,v,S]}),r[23]=h,r[24]=v,r[25]=S,r[26]=C):C=r[26],C}export{p as DiffAcceptRejectToolDetails};