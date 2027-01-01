import{Ai as e,F as t,Ni as n,Tt as r,Ur as i,Yn as a}from"./lucide-AFeJndpB.js";function o(t,r){let i=r.trim().match(/^<svg\s+([^>]*)>([\s\S]*)<\/svg>$/);if(!i)throw Error(`Invalid SVG for shared icon "${t}"`);let a=Object.fromEntries([...i[1].matchAll(/([:\w-]+)="([^"]*)"/g)].map(e=>[e[1],e[2]]));delete a.xmlns,delete a.width,delete a.height;let o=i[2];for(let e=``;e!==o;)e=o,o=o.replace(/<!--[\s\S]*?-->/g,` `);return o=o.replace(/\s+/g,` `).trim(),e({name:t,inheritAttrs:!1,props:{size:{type:[Number,String],default:24}},setup(e,{attrs:t}){return()=>n(`svg`,{...a,width:e.size,height:e.size,...t,innerHTML:o})}})}var s={"homepod-mini":o(`homepod-mini`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="m17.5 3.7c2.71 1.79 4.5 4.812 4.5 8.3 0 5.519-4.481 10-10 10s-10-4.481-10-10c0-3.488 1.79-6.51 4.5-8.3"/>
  <ellipse cx="12" cy="4.5" rx="6" ry="2"/>
</svg>
`),sonos:o(`sonos`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round">
  <path d="m20 2h-16v18c0 1.104.896 2 2 2h12c1.104 0 2-.896 2-2z"/>
  <path d="m4 18h16"/>
  <path d="m4 6h16"/>
</svg>
`),mac:o(`mac`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round">
  <path d="m21 6c0-1.104-.896-2-2-2h-14c-1.104 0-2 .896-2 2v10h18z"/>
  <path d="m21 16h-18s-.551 1.47-.985 2.628c-.117.312-.074.661.116.935s.501.437.835.437h18.025c.343 0 .664-.168.859-.45.196-.282.241-.642.12-.963-.432-1.151-.97-2.587-.97-2.587z"/>
</svg>
`),"apple-tv":o(`apple-tv`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="m22 5c0-1.104-.896-2-2-2h-16c-1.104 0-2 .896-2 2v10c0 1.104.896 2 2 2h16c1.104 0 2-.896 2-2z"/>
  <path d="m7 21h10"/>
</svg>
`),"google-nest":o(`google-nest`,`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24"><path fill="currentColor" fill-rule="evenodd" d="M12 3.2a8.8 8.8 0 1 1 0 17.6 8.8 8.8 0 0 1 0-17.6Zm-4.6 7.75a1.05 1.05 0 1 0 0 2.1 1.05 1.05 0 0 0 0-2.1Zm2.9 0a1.05 1.05 0 1 0 0 2.1 1.05 1.05 0 0 0 0-2.1Zm3.4 0a1.05 1.05 0 1 0 0 2.1 1.05 1.05 0 0 0 0-2.1Zm2.9 0a1.05 1.05 0 1 0 0 2.1 1.05 1.05 0 0 0 0-2.1Z"></path></svg>`),"voice-pe":o(`voice-pe`,`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24"><path fill="currentColor" fill-rule="evenodd" d="M6.5 3h11a3.5 3.5 0 0 1 3.5 3.5v11a3.5 3.5 0 0 1-3.5 3.5h-11A3.5 3.5 0 0 1 3 17.5v-11A3.5 3.5 0 0 1 6.5 3Zm5.5 2a7 7 0 1 0 0 14 7 7 0 0 0 0-14Zm0 1.8a5.2 5.2 0 1 0 0 10.4 5.2 5.2 0 0 0 0-10.4Zm0 2.6a2.6 2.6 0 1 0 0 5.2 2.6 2.6 0 0 0 0-5.2Z"></path></svg>`),wiim:o(`wiim`,`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24"><path fill="currentColor" fill-rule="evenodd" d="M8.5 3h7a3.5 3.5 0 0 1 3.5 3.5v11a3.5 3.5 0 0 1-3.5 3.5h-7A3.5 3.5 0 0 1 5 17.5v-11A3.5 3.5 0 0 1 8.5 3Zm3.5 2.6a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z"></path></svg>`),speaker:o(`speaker`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <rect width="16" height="20" x="4" y="2" rx="2"/>
  <path d="M12 6h.01"/>
  <circle cx="12" cy="14" r="4"/>
  <path d="M12 14h.01"/>
</svg>
`),speakers:o(`speakers`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <rect x="10" y="2" width="10" height="14" rx="2"/>
  <path d="m6 8c-1.104 0-2 .896-2 2v10c0 1.104.896 2 2 2h6c1.104 0 2-.896 2-2"/>
  <circle cx="15" cy="11" r="1"/>
  <path d="m15 6h.01"/>
</svg>
`),soundbar:o(`soundbar`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <rect x="2" y="7" width="20" height="10" rx="2"/>
  <circle cx="7" cy="12" r="1"/>
  <circle cx="17" cy="12" r="1"/>
  <path d="m12 11v2"/>
</svg>
`),receiver:o(`receiver`,`<svg
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <path d="M5 16v2" />
  <path d="M19 16v2" />
  <rect width="20" height="8" x="2" y="8" rx="2" />
  <path d="M18 12h.01" />
</svg>`),radio:o(`radio`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M16.247 7.761a6 6 0 0 1 0 8.478"/>
  <path d="M19.075 4.933a10 10 0 0 1 0 14.134"/>
  <path d="M4.925 19.067a10 10 0 0 1 0-14.134"/>
  <path d="M7.753 16.239a6 6 0 0 1 0-8.478"/>
  <circle cx="12" cy="12" r="2"/>
</svg>
`),tv:o(`tv`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="m17 2-5 5-5-5"/>
  <rect width="20" height="15" x="2" y="7" rx="2"/>
</svg>
`),monitor:o(`monitor`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <rect width="20" height="14" x="2" y="3" rx="2"/>
  <line x1="8" x2="16" y1="21" y2="21"/>
  <line x1="12" x2="12" y1="17" y2="21"/>
</svg>
`),laptop:o(`laptop`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <rect width="18" height="12" x="3" y="4" rx="2" ry="2"/>
  <line x1="2" x2="22" y1="20" y2="20"/>
</svg>
`),smartphone:o(`smartphone`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <rect width="14" height="20" x="5" y="2" rx="2" ry="2"/>
  <path d="M12 18h.01"/>
</svg>
`),tablet:o(`tablet`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <rect width="16" height="20" x="4" y="2" rx="2" ry="2"/>
  <line x1="12" x2="12.01" y1="18" y2="18"/>
</svg>
`),headphones:o(`headphones`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M3 14h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-7a9 9 0 0 1 18 0v7a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3"/>
</svg>
`),bluetooth:o(`bluetooth`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="m7 7 10 10-5 5V2l5 5L7 17"/>
</svg>
`),airplay:o(`airplay`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M5 17H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-1"/>
  <path d="m12 15 5 6H7Z"/>
</svg>
`),cast:o(`cast`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M2 8V6a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-6"/>
  <path d="M2 12a9 9 0 0 1 8 8"/>
  <path d="M2 16a5 5 0 0 1 4 4"/>
  <line x1="2" x2="2.01" y1="20" y2="20"/>
</svg>
`),car:o(`car`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9C18.7 10.6 16 10 16 10s-1.3-1.4-2.2-2.3c-.5-.4-1.1-.7-1.8-.7H5c-.6 0-1.1.4-1.4.9l-1.4 2.9A3.7 3.7 0 0 0 2 12v4c0 .6.4 1 1 1h2"/>
  <circle cx="7" cy="17" r="2"/>
  <path d="M9 17h6"/>
  <circle cx="17" cy="17" r="2"/>
</svg>
`),music:o(`music`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M9 18V5l12-2v13"/>
  <circle cx="6" cy="18" r="3"/>
  <circle cx="18" cy="16" r="3"/>
</svg>
`),vinyl:o(`vinyl`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <circle cx="12" cy="12" r="10"/>
  <path d="M6 12c0-1.7.7-3.2 1.8-4.2"/>
  <circle cx="12" cy="12" r="2"/>
  <path d="M18 12c0 1.7-.7 3.2-1.8 4.2"/>
</svg>
`),mic:o(`mic`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M12 19v3"/>
  <path d="M19 10v2a7 7 0 0 1-14 0v-2"/>
  <rect x="9" y="2" width="6" height="13" rx="3"/>
</svg>
`),volume:o(`volume`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M11 4.702a.705.705 0 0 0-1.203-.498L6.413 7.587A1.4 1.4 0 0 1 5.416 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.416a1.4 1.4 0 0 1 .997.413l3.383 3.384A.705.705 0 0 0 11 19.298z"/>
  <path d="M16 9a5 5 0 0 1 0 6"/>
  <path d="M19.364 18.364a9 9 0 0 0 0-12.728"/>
</svg>
`),"living-room":o(`living-room`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M20 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v3"/>
  <path d="M2 16a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-5a2 2 0 0 0-4 0v1.5a.5.5 0 0 1-.5.5h-11a.5.5 0 0 1-.5-.5V11a2 2 0 0 0-4 0z"/>
  <path d="M4 18v2"/>
  <path d="M20 18v2"/>
  <path d="M12 4v9"/>
</svg>
`),bedroom:o(`bedroom`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M2 20v-8a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v8"/>
  <path d="M4 10V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v4"/>
  <path d="M12 4v6"/>
  <path d="M2 18h20"/>
</svg>
`),bathroom:o(`bathroom`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M10 4 8 6"/>
  <path d="M17 19v2"/>
  <path d="M2 12h20"/>
  <path d="M7 19v2"/>
  <path d="M9 5 7.621 3.621A2.121 2.121 0 0 0 4 5v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5"/>
</svg>
`),toilet:o(`toilet`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M7 12h13a1 1 0 0 1 1 1 5 5 0 0 1-5 5h-.598a.5.5 0 0 0-.424.765l1.544 2.47a.5.5 0 0 1-.424.765H5.402a.5.5 0 0 1-.424-.765L7 18"/>
  <path d="M8 18a5 5 0 0 1-5-5V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v8"/>
</svg>
`),kitchen:o(`kitchen`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M3 2v7c0 1.1.9 2 2 2h4a2 2 0 0 0 2-2V2"/>
  <path d="M7 2v20"/>
  <path d="M21 15V2a5 5 0 0 0-5 5v6c0 1.1.9 2 2 2h3Zm0 0v7"/>
</svg>
`),office:o(`office`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M16 20V4a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>
  <rect width="20" height="14" x="2" y="6" rx="2"/>
</svg>
`),hallway:o(`hallway`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M11 20H2"/>
  <path d="M11 4.562v16.157a1 1 0 0 0 1.242.97L19 20V5.562a2 2 0 0 0-1.515-1.94l-4-1A2 2 0 0 0 11 4.561z"/>
  <path d="M11 4H8a2 2 0 0 0-2 2v14"/>
  <path d="M14 12h.01"/>
  <path d="M22 20h-3"/>
</svg>
`),garden:o(`garden`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M12 5a3 3 0 1 1 3 3m-3-3a3 3 0 1 0-3 3m3-3v1M9 8a3 3 0 1 0 3 3M9 8h1m5 0a3 3 0 1 1-3 3m3-3h-1m-2 3v-1"/>
  <circle cx="12" cy="8" r="2"/>
  <path d="M12 10v12"/>
  <path d="M12 22c4.2 0 7-1.667 7-5-4.2 0-7 1.667-7 5Z"/>
  <path d="M12 22c-4.2 0-7-1.667-7-5 4.2 0 7 1.667 7 5Z"/>
</svg>
`),outdoor:o(`outdoor`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="m17 14 3 3.3a1 1 0 0 1-.7 1.7H4.7a1 1 0 0 1-.7-1.7L7 14h-.3a1 1 0 0 1-.7-1.7L9 9h-.2A1 1 0 0 1 8 7.3L12 3l4 4.3a1 1 0 0 1-.8 1.7H15l3 3.3a1 1 0 0 1-.7 1.7H17Z"/>
  <path d="M12 22v-3"/>
</svg>
`),sun:o(`sun`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <circle cx="12" cy="12" r="4"/>
  <path d="M12 2v2"/>
  <path d="M12 20v2"/>
  <path d="m4.93 4.93 1.41 1.41"/>
  <path d="m17.66 17.66 1.41 1.41"/>
  <path d="M2 12h2"/>
  <path d="M20 12h2"/>
  <path d="m6.34 17.66-1.41 1.41"/>
  <path d="m19.07 4.93-1.41 1.41"/>
</svg>
`),home:o(`home`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/>
  <path d="M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>
</svg>
`),building:o(`building`,`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M12 10h.01"/>
  <path d="M12 14h.01"/>
  <path d="M12 6h.01"/>
  <path d="M16 10h.01"/>
  <path d="M16 14h.01"/>
  <path d="M16 6h.01"/>
  <path d="M8 10h.01"/>
  <path d="M8 14h.01"/>
  <path d="M8 6h.01"/>
  <path d="M9 22v-3a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v3"/>
  <rect x="4" y="2" width="16" height="20" rx="2"/>
</svg>
`)},c=s.speakers,l={$schema:`./schema/manifest.schema.json`,version:`0.4.0`,fallback:`speaker`,icons:`homepod-mini.sonos.mac.apple-tv.google-nest.voice-pe.wiim.speaker.speakers.soundbar.receiver.radio.tv.monitor.laptop.smartphone.tablet.headphones.bluetooth.airplay.cast.car.music.vinyl.mic.volume.living-room.bedroom.bathroom.toilet.kitchen.office.hallway.garden.outdoor.sun.home.building`.split(`.`)},u={$comment:`Non-normative metadata for the icons in manifest.json — display names, gallery grouping, picker search terms, and artwork provenance (upstream set/name/version, required for attribution and re-vendoring). This file is NOT part of the icon-set contract: clients don't read it, and entries here can change freely without affecting consumers. Only manifest.json ids are the contract.`,icons:{"homepod-mini":{name:`HomePod mini`,category:`device`,source:{set:`custom`},keywords:[`apple`,`smart speaker`,`siri`,`homepod`]},sonos:{name:`Sonos`,category:`device`,source:{set:`custom`},keywords:[`speaker`,`smart speaker`]},mac:{name:`Mac`,category:`device`,source:{set:`custom`},keywords:[`apple`,`computer`,`macbook`]},"apple-tv":{name:`Apple TV`,category:`device`,source:{set:`custom`},keywords:[`apple`,`media box`,`set-top box`,`appletv`]},"google-nest":{name:`Google Nest`,category:`device`,source:{set:`custom`},keywords:[`google`,`nest`,`smart speaker`,`google home`,`assistant`]},"voice-pe":{name:`Voice PE`,category:`device`,source:{set:`custom`},keywords:[`home assistant`,`voice`,`assist`,`preview edition`]},wiim:{name:`WiiM`,category:`device`,source:{set:`custom`},keywords:[`streamer`,`smart speaker`,`amp`]},speaker:{name:`Speaker`,category:`player`,source:{set:`lucide`,name:`speaker`,version:`1.24.0`},keywords:[`audio`,`hifi`]},speakers:{name:`Speaker group`,category:`player`,source:{set:`custom`},keywords:[`group`,`pair`,`stereo`,`multiple`]},soundbar:{name:`Soundbar`,category:`player`,source:{set:`custom`},keywords:[`bar`,`tv audio`,`home theater`,`home cinema`]},receiver:{name:`AV receiver`,category:`player`,source:{set:`lucide`,name:`radio-receiver`,version:`1.24.0`},keywords:[`amplifier`,`stereo`,`audio`,`home theater`,`tuner`]},radio:{name:`Radio`,category:`player`,source:{set:`lucide`,name:`radio`,version:`1.24.0`},keywords:[`tuner`,`fm`]},tv:{name:`TV`,category:`player`,source:{set:`lucide`,name:`tv`,version:`1.24.0`},keywords:[`television`,`screen`]},monitor:{name:`Monitor`,category:`player`,source:{set:`lucide`,name:`monitor`,version:`1.24.0`},keywords:[`screen`,`desktop`,`display`,`computer`]},laptop:{name:`Laptop`,category:`player`,source:{set:`lucide`,name:`laptop-minimal`,version:`1.24.0`},keywords:[`computer`,`notebook`]},smartphone:{name:`Smartphone`,category:`player`,source:{set:`lucide`,name:`smartphone`,version:`1.24.0`},keywords:[`phone`,`mobile`,`cellphone`,`android`,`iphone`]},tablet:{name:`Tablet`,category:`player`,source:{set:`lucide`,name:`tablet`,version:`1.24.0`},keywords:[`ipad`,`mobile`]},headphones:{name:`Headphones`,category:`player`,source:{set:`lucide`,name:`headphones`,version:`1.24.0`},keywords:[`headset`,`audio`]},bluetooth:{name:`Bluetooth`,category:`player`,source:{set:`lucide`,name:`bluetooth`,version:`1.24.0`},keywords:[`wireless`,`speaker`]},airplay:{name:`AirPlay`,category:`player`,source:{set:`lucide`,name:`airplay`,version:`1.24.0`},keywords:[`apple`,`streaming`]},cast:{name:`Cast`,category:`player`,source:{set:`lucide`,name:`cast`,version:`1.24.0`},keywords:[`chromecast`,`google`,`streaming`]},car:{name:`Car`,category:`player`,source:{set:`lucide`,name:`car`,version:`1.24.0`},keywords:[`auto`,`vehicle`,`garage`]},music:{name:`Music`,category:`media`,source:{set:`lucide`,name:`music`,version:`1.24.0`},keywords:[`note`,`song`]},vinyl:{name:`Vinyl`,category:`media`,source:{set:`lucide`,name:`disc-3`,version:`1.24.0`},keywords:[`record`,`disc`,`turntable`,`lp`]},mic:{name:`Microphone`,category:`media`,source:{set:`lucide`,name:`mic`,version:`1.24.0`},keywords:[`karaoke`,`voice`,`vocal`,`microphone`]},volume:{name:`Volume`,category:`media`,source:{set:`lucide`,name:`volume-2`,version:`1.24.0`},keywords:[`loud`,`sound`]},"living-room":{name:`Living room`,category:`area`,source:{set:`lucide`,name:`sofa`,version:`1.24.0`},keywords:[`sofa`,`couch`,`lounge`]},bedroom:{name:`Bedroom`,category:`area`,source:{set:`lucide`,name:`bed-double`,version:`1.24.0`},keywords:[`bed`,`sleep`]},bathroom:{name:`Bathroom`,category:`area`,source:{set:`lucide`,name:`bath`,version:`1.24.0`},keywords:[`bath`,`tub`,`shower`]},toilet:{name:`Toilet`,category:`area`,source:{set:`lucide`,name:`toilet`,version:`1.24.0`},keywords:[`wc`,`restroom`,`washroom`]},kitchen:{name:`Kitchen`,category:`area`,source:{set:`lucide`,name:`utensils`,version:`1.24.0`},keywords:[`cooking`,`dining`,`utensils`,`fork`]},office:{name:`Office`,category:`area`,source:{set:`lucide`,name:`briefcase`,version:`1.24.0`},keywords:[`work`,`study`,`desk`,`briefcase`]},hallway:{name:`Hallway`,category:`area`,source:{set:`lucide`,name:`door-open`,version:`1.24.0`},keywords:[`door`,`entrance`,`entry`,`corridor`]},garden:{name:`Garden`,category:`area`,source:{set:`lucide`,name:`flower-2`,version:`1.24.0`},keywords:[`flower`,`plants`,`yard`]},outdoor:{name:`Outdoor`,category:`area`,source:{set:`lucide`,name:`tree-pine`,version:`1.24.0`},keywords:[`tree`,`terrace`,`patio`,`outside`]},sun:{name:`Sun`,category:`area`,source:{set:`lucide`,name:`sun`,version:`1.24.0`},keywords:[`patio`,`terrace`,`bright`,`weather`]},home:{name:`Home`,category:`area`,source:{set:`lucide`,name:`house`,version:`1.24.0`},keywords:[`house`,`whole home`]},building:{name:`Building`,category:`area`,source:{set:`lucide`,name:`building`,version:`1.24.0`},keywords:[`apartment`,`flat`,`office building`]}}};l.icons;var d=l.fallback,f=u.icons,p=l.icons.map(e=>({id:e,name:f[e]?.name??e,category:f[e]?.category??`player`,keywords:f[e]?.keywords??[]})),m={sunrise:t,"disc-3":a,"book-open":i,"party-popper":r};function h(e){if(e)return s[e]??m[e]}export{c as i,p as n,h as r,d as t};