/* Keeps a copy of the app on the phone so it opens with no connection.
   - The page itself: the network is tried first, so a new version is picked up as before; with no answer in three seconds, or none at all, the saved copy is shown.
   - Fonts, icons and the receipt reader: the saved copy first, fetched once and kept.
   - Prices: the network first, and the last ones fetched when there is none.
   - The version check is never saved: offline it simply fails and the app carries on.
   Only this site's own files and the price file are touched; nothing of the user's data passes through here. */
const C='mt-shell-7',SHELL=['./','manifest.json','icon-180.png','icon-512.png','fonts/fonts-b.css','fonts/Phosphor-b.woff2','fonts/Phosphor-Fill-b.woff2','fonts/bricolage-grotesque-latin-opsz-normal.woff2','fonts/onest-latin-400-normal.woff2','fonts/onest-latin-500-normal.woff2','fonts/onest-latin-600-normal.woff2'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>Promise.all(SHELL.map(u=>c.add(new Request(u,{cache:'reload'})).catch(()=>{})))).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('mt-shell-')&&k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
const put=(key,res)=>{if(res&&res.ok&&(res.type==='basic'||res.type==='cors')){const copy=res.clone();caches.open(C).then(c=>c.put(key,copy)).catch(()=>{})}return res};
const netFirst=(req,key,ms)=>new Promise(done=>{let settled=false;const fall=()=>caches.match(key).then(r=>{if(!settled&&r){settled=true;done(r)}return r});
  const t=ms?setTimeout(fall,ms):0;
  fetch(req).then(res=>{clearTimeout(t);put(key,res);if(!settled){settled=true;done(res)}},()=>{clearTimeout(t);fall().then(r=>{if(!settled){settled=true;done(r||Response.error())}})})});
const cacheFirst=(req,key)=>caches.match(key).then(r=>r||fetch(req).then(res=>put(key,res)));
self.addEventListener('fetch',e=>{const req=e.request;if(req.method!=='GET')return;let u;try{u=new URL(req.url)}catch(x){return}
  const own=u.origin===self.location.origin,scope=new URL('./',self.location.href).pathname;
  if(own&&!u.pathname.startsWith(scope))return;
  if(own&&u.pathname.endsWith('/version.json'))return;
  if(own&&u.pathname.endsWith('/sw.js'))return;
  if(req.mode==='navigate'||(own&&(u.pathname===scope||u.pathname.endsWith('/index.html')))){e.respondWith(netFirst(req,new URL('./',self.location.href).href,3000));return}
  if(u.pathname.endsWith('/prices.json')&&(own||u.hostname==='raw.githubusercontent.com')){e.respondWith(netFirst(req,u.origin+u.pathname,0));return}
  if(own){e.respondWith(cacheFirst(req,u.origin+u.pathname));return}
  /* the logos of accounts and holdings come through one picture service; each is kept once fetched, so they still show offline */
  if(u.hostname==='wsrv.nl'){e.respondWith(caches.match(req.url).then(r=>r||fetch(req).then(res=>{if(res&&(res.ok||res.type==='opaque')){const copy=res.clone();caches.open(C).then(c=>c.put(req.url,copy)).catch(()=>{})}return res})));return}
});
