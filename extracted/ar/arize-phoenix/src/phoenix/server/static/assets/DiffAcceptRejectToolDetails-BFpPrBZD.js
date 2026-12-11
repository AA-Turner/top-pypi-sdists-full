import{Fs as e,Is as t,Ns as n,Ps as r,U as i,pi as a}from"./vendor-streamdown-Bj-EgIEj.js";import{i as o,n as s,r as c,t as l}from"./index-CuSmeHB_.js";import{ToolPartDiffView as u}from"./ToolPartPierreViews-D-o5C8hA.js";var d=t(),f=a`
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
`;function p(t){let i=(0,d.c)(22),{part:a,pending:s,snapshotToText:u,fileName:p,renderHeader:h,preparingLabel:g,preparingText:_,staleSessionMessage:v,showPreparing:y}=t,b;i[0]!==p||i[1]!==s||i[2]!==h||i[3]!==u||i[4]!==v?(b=s==null?null:r(m,{pending:s,snapshotToText:u,fileName:p,renderHeader:h,staleSessionMessage:v}),i[0]=p,i[1]=s,i[2]=h,i[3]=u,i[4]=v,i[5]=b):b=i[5];let x;i[6]!==a.output||i[7]!==a.state?(x=a.state===`output-available`?e(n,{children:[r(o,{children:`Result`}),r(c,{children:l(a.output)})]}):null,i[6]=a.output,i[7]=a.state,i[8]=x):x=i[8];let S;i[9]!==a.errorText||i[10]!==a.state?(S=a.state===`output-error`?e(n,{children:[r(o,{variant:`danger`,children:`Error`}),r(c,{children:a.errorText??``})]}):null,i[9]=a.errorText,i[10]=a.state,i[11]=S):S=i[11];let C;i[12]!==s||i[13]!==g||i[14]!==_||i[15]!==y?(C=s==null&&y?e(n,{children:[r(o,{children:g}),r(c,{children:_})]}):null,i[12]=s,i[13]=g,i[14]=_,i[15]=y,i[16]=C):C=i[16];let w;return i[17]!==b||i[18]!==x||i[19]!==S||i[20]!==C?(w=e(`div`,{className:`tool-part__body`,css:f,children:[b,x,S,C]}),i[17]=b,i[18]=x,i[19]=S,i[20]=C,i[21]=w):w=i[21],w}function m(t){let n=(0,d.c)(27),{pending:a,snapshotToText:o,fileName:c,renderHeader:l,staleSessionMessage:f}=t,p=!!(a.accept&&a.reject),m;n[0]!==a||n[1]!==l?(m=l(a),n[0]=a,n[1]=l,n[2]=m):m=n[2];let h;n[3]===m?h=n[4]:(h=r(`div`,{className:`diff-accept-reject__header`,children:m}),n[3]=m,n[4]=h);let g;n[5]!==a.before||n[6]!==o?(g=o(a.before),n[5]=a.before,n[6]=o,n[7]=g):g=n[7];let _;n[8]!==a.after||n[9]!==o?(_=o(a.after),n[8]=a.after,n[9]=o,n[10]=_):_=n[10];let v;n[11]!==c||n[12]!==g||n[13]!==_?(v=r(u,{fileName:c,before:g,after:_}),n[11]=c,n[12]=g,n[13]=_,n[14]=v):v=n[14];let y,b;n[15]===a?(y=n[16],b=n[17]):(y=()=>void a.accept?.(),b=()=>void a.reject?.(),n[15]=a,n[16]=y,n[17]=b);let x=!p,S;n[18]!==f||n[19]!==y||n[20]!==b||n[21]!==x?(S=r(s,{onAccept:y,onReject:b,isDisabled:x,staleMessage:f}),n[18]=f,n[19]=y,n[20]=b,n[21]=x,n[22]=S):S=n[22];let C;return n[23]!==h||n[24]!==v||n[25]!==S?(C=e(i,{direction:`column`,gap:`size-100`,children:[h,v,S]}),n[23]=h,n[24]=v,n[25]=S,n[26]=C):C=n[26],C}export{p as DiffAcceptRejectToolDetails};