'use strict';
(() => {
 const routes = window.DISPATCH_ROUTES;
 const $ = (selector) => document.querySelector(selector);
 const paths = {
  board:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  alert:'M12 3 2 21h20L12 3zM12 9v5M12 17h.01',
  check:'m5 12 4 4L19 6',
  arrow:'M5 12h14m-5-5 5 5-5 5',
  calendar:'M4 5h16v16H4zM8 3v4M16 3v4M4 10h16',
  search:'M21 21l-5-5M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0',
  depot:'M3 21V9l9-6 9 6v12M7 21V11h10v10M7 16h10',
  reset:'M3 10a9 9 0 1 1 1 8M3 3v7h7',
  help:'M12 17h.01M9.1 9a3 3 0 0 1 5.8 1c0 2-3 2-3 4M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0',
  close:'m6 6 12 12M6 18 18 6',
  pin:'M12 22s8-8 8-14a8 8 0 0 0-16 0c0 6 8 14 8 14zM15 8a3 3 0 1 1-6 0 3 3 0 0 1 6 0'
 };
 const icon = (name, cls='') => `<svg class="icon ${cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[name]||paths.arrow}"/></svg>`;
 const escapeHTML = value => String(value).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const state = { search:'', depot:'all', status:'all', sort:'attention', selected:'RT-1024', detail:null, reviewed:new Set(), storage:true };
 let lastTrigger, lastTriggerKind;
 try { const saved=JSON.parse(localStorage.getItem('relay-reviewed-v1')||'[]'); if(Array.isArray(saved)) state.reviewed=new Set(saved.filter(id=>routes.some(r=>r.id===id))); } catch { state.storage=false; }
 function saveReviews(){try{localStorage.setItem('relay-reviewed-v1',JSON.stringify([...state.reviewed]));}catch{state.storage=false;}}
 function badge(route){return `<span class="badge ${route.status.replace(' ','-')}">${route.status}</span>`;}
 function formatTime(value){const [h,m]=value.split(':').map(Number);return `${h%12||12}:${String(m).padStart(2,'0')}`;}
 function addMinutes(value,mins){const [h,m]=value.split(':').map(Number); const t=h*60+m+mins;return `${String(Math.floor(t/60)).padStart(2,'0')}:${String(t%60).padStart(2,'0')}`;}
 function filteredBase(){const q=state.search.trim().toLowerCase();return routes.filter(r=>(state.depot==='all'||r.depot===state.depot)&&(!q||[r.id,r.area,r.driver,r.vehicle,...r.stops].some(x=>x.toLowerCase().includes(q))));}
 function filteredRoutes(){const result=filteredBase().filter(r=>state.status==='all'||r.status===state.status);return result.sort((a,b)=>{
  if(state.sort==='eta')return a.eta.localeCompare(b.eta);
  if(state.sort==='name')return a.id.localeCompare(b.id);
  const rank={'Delayed':0,'In transit':1,'Scheduled':2,'Completed':3};return rank[a.status]-rank[b.status]||a.id.localeCompare(b.id);
 });}
 function schematic(route,large=false){
  const n=route.total;const pts=Array.from({length:n},(_,i)=>{const t=i/(n-1);return [48+t*200,138-t*93+Math.sin(t*Math.PI*3)*18]});
  const d=pts.map((p,i)=>`${i?'L':'M'}${p[0]},${p[1]}`).join(' ');
  const completed=pts.slice(0,Math.max(1,route.done)).map((p,i)=>`${i?'L':'M'}${p[0]},${p[1]}`).join(' ');
  return `<div class="schematic" role="img" aria-label="Schematic stop sequence for ${route.id}. ${route.done} of ${n} stops completed. Not a geographic map."><svg viewBox="0 0 306 184" preserveAspectRatio="xMidYMid slice"><rect width="306" height="184" fill="#eff3ee"/><path d="M0 32 96 0h69L92 184H0z" fill="#e6ede4"/><path d="M260 0c-40 60 20 100-35 184h81V0z" fill="#dce9ea"/><g class="road-minor"><path d="M0 64 306 102M0 112 306 150M26 0 95 184M101 0l70 184M174 0l65 184M0 18l306 38"/></g><g class="road"><path d="M0 88 306 121M53 0l82 184M184 0l-45 184"/></g><text class="schematic-label" x="16" y="26">${route.depot==='Oakland'?'EAST BAY':'SAN FRANCISCO'}</text><path d="${d}" fill="none" stroke="#9caf9e" stroke-width="3" stroke-dasharray="4 4"/><path d="${completed}" fill="none" stroke="#326d50" stroke-width="3.5"/>${pts.map((p,i)=>`<circle cx="${p[0]}" cy="${p[1]}" r="${i===Math.min(route.done,n-1)?7:5}" fill="${i<route.done?'#326d50':'white'}" stroke="#326d50" stroke-width="2"/>${i===Math.min(route.done,n-1)?`<circle cx="${p[0]}" cy="${p[1]}" r="2.5" fill="#326d50"/>`:''}`).join('')}<text class="map-label" x="31" y="161">Start</text><text class="map-label" x="255" y="46">End</text></svg><span class="map-legend"><i></i>Stop sequence</span><span class="map-disclaimer">SCHEMATIC · NOT TO SCALE</span></div>`;
 }
 function driver(route){return `<div class="preview-driver"><span class="avatar">${route.initials}</span><div><strong>${route.driver}</strong><small>${route.vehicle} · ${route.depot} depot</small></div>${badge(route)}</div>`;}
 function alertNote(route){if(!route.fresh)return `<div class="alert-note">${icon('alert')}<span>Driver update unavailable. Progress is from the sample dispatch snapshot.</span></div>`;return route.reason?`<div class="alert-note">${icon('alert')}<span>${route.reason}</span></div>`:'';}
 function preview(route){
  if(!route){$('#route-preview').innerHTML=`<div class="preview-empty"><h3>No route selected</h3><p>Clear a filter to see routes and inspect a stop sequence.</p></div>`;return;}
  const completed=route.status==='Completed';
  $('#route-preview').innerHTML=`<div class="preview-heading"><div><div class="eyebrow">ROUTE PREVIEW</div><h3>${route.id}</h3><p>${route.area}</p></div><span class="icon-button" aria-hidden="true">${icon('pin')}</span></div>${schematic(route)}<div class="preview-content">${driver(route)}<dl class="preview-statgrid"><div><dt>Stops completed</dt><dd>${route.done} <span style="font-size:11px;color:#5f6c7a">/ ${route.total}</span></dd></div><div><dt>${completed?'Finished at':'Est. finish'} · PT</dt><dd>${formatTime(route.eta)} <span style="font-size:10px;color:#5f6c7a">${Number(route.eta.slice(0,2))<12?'AM':'PM'}</span></dd></div></dl><p class="preview-stop-label">${completed?'FINAL STOP':route.status==='Scheduled'?'FIRST STOP':'UP NEXT · STOP '+(route.done+1)}</p><div class="next-stop">${icon('pin')}<div><strong>${route.stops[completed?route.total-1:route.done]}</strong><small>${completed?'All stops completed.':route.status==='Scheduled'?'Awaiting departure from depot.':route.delay?`${route.delay} minutes behind plan`:'On track for the next stop.'}</small></div></div>${alertNote(route)}${state.reviewed.has(route.id)?`<p class="reviewed-tag">✓ Reviewed in this browser</p>`:''}<button class="button primary" data-open="${route.id}">Check route ${icon('arrow')}</button></div>`;
 }
 function render(){
  const list=filteredRoutes();const base=filteredBase();
  if(!list.some(r=>r.id===state.selected))state.selected=list[0]?.id||null;
  $('#route-count').textContent=list.length;
  $('.table-scroller').hidden=!list.length;$('#empty-state').hidden=Boolean(list.length);
  $('#route-rows').innerHTML=list.map(r=>`<tr class="${state.selected===r.id?'selected':''}"><td><button class="route-select" data-select="${r.id}" aria-pressed="${state.selected===r.id}" aria-label="Inspect ${r.id}, ${r.area}">${r.id}${state.reviewed.has(r.id)?icon('check','check-icon'):''}</button><span class="route-area" title="${r.area}">${r.area}</span></td><td><div class="driver-cell"><span class="driver-avatar">${r.initials}</span><div><span class="driver-name">${r.driver}</span><span class="driver-vehicle">${r.vehicle}</span></div></div></td><td><div class="progress-label">${r.done} <span>/ ${r.total}</span></div><div class="progress-track" aria-hidden="true"><i style="width:${r.done/r.total*100}%"></i></div></td><td><span class="eta">${formatTime(r.eta)} <span style="font-size:8px;color:#5f6c7a">${Number(r.eta.slice(0,2))<12?'AM':'PM'}</span></span>${r.delay?`<span class="eta-note">+${r.delay} min</span>`:''}${!r.fresh?'<span class="eta-note">No update</span>':''}</td><td>${badge(r)}</td><td><button class="icon-button" data-open="${r.id}" aria-label="Check route ${r.id}">${icon('arrow')}</button></td></tr>`).join('');
  document.querySelectorAll('[data-status]').forEach(button=>{const status=button.dataset.status;button.classList.toggle('active',status===state.status);button.setAttribute('aria-pressed',String(status===state.status));button.querySelector('span').textContent=base.filter(r=>status==='all'||r.status===status).length;});
  $('#results-label').textContent=`Showing ${list.length} of ${routes.length} routes${state.depot!=='all'?' · '+state.depot:''}`;
  preview(list.find(r=>r.id===state.selected));
  $('#nav-all').classList.toggle('active',state.status!=='Delayed'&&state.status!=='Completed');
  $('#nav-attention').classList.toggle('active',state.status==='Delayed');$('#nav-completed').classList.toggle('active',state.status==='Completed');
  for(const id of ['nav-all','nav-attention','nav-completed']){const b=$('#'+id);b.classList.contains('active')?b.setAttribute('aria-current','page'):b.removeAttribute('aria-current');}
 }
 function renderDetail(id){
  const r=routes.find(route=>route.id===id); if(!r)return;
  const reviewed=state.reviewed.has(id); const start=r.status==='Scheduled'?'10:30':'07:30';
  $('#detail-content').innerHTML=`<div class="detail-header"><div><div class="eyebrow">ROUTE DETAILS / OCT 19, 2026</div><h2 id="detail-title">${r.id} · ${r.area}</h2><p>${r.depot} depot · ${r.total} stops · ${r.miles} planned miles</p></div><button class="icon-button" id="close-detail" aria-label="Close route details" autofocus>${icon('close')}</button></div><div class="detail-body"><section aria-label="Stop-by-stop itinerary"><div class="timeline-heading"><h3>Stop-by-stop itinerary</h3><span>All times Pacific</span></div><ol class="stop-list">${r.stops.map((stop,i)=>{const done=i<r.done;const next=i===r.done;const time=done?(r.status==='Completed'&&i===r.total-1?r.eta:addMinutes(start,i*23)):i===r.total-1?r.eta:addMinutes('10:05',(i-r.done)*25+r.delay);return `<li class="stop ${done?'done':next?'next':''}"><span class="stop-marker">${done?'✓':i+1}</span><div class="stop-info"><strong>${escapeHTML(stop)}</strong><p>${i===0?'Route origin · '+r.depot+' depot':r.area+' · Delivery stop '+i}</p><span class="stop-status">${done?'Completed':next&&r.status!=='Scheduled'?'Next stop':r.status==='Scheduled'?'Scheduled':'Pending'}</span></div><time datetime="2026-10-19T${time}:00-07:00">${formatTime(time)}<small>${done?'Actual · demo':'Planned · demo'}</small></time></li>`;}).join('')}</ol></section><aside class="detail-sidebar">${schematic(r,true)}${driver(r)}<dl class="preview-statgrid"><div><dt>Progress</dt><dd>${r.done} / ${r.total} stops</dd></div><div><dt>${r.status==='Completed'?'Finished':'Est. finish'}</dt><dd>${formatTime(r.eta)} ${Number(r.eta.slice(0,2))<12?'AM':'PM'}</dd></div><div><dt>Driver update</dt><dd style="font-size:12px">${r.fresh?r.fresh+' PT':'Unavailable'}</dd></div></dl>${alertNote(r)}<p class="note">Sample dispatch snapshot at 09:42 PT. Stop locations and timing are fictional. The diagram shows sequence only.</p></aside></div><div class="detail-footer"><span class="review-info">${reviewed?'✓ Reviewed · '+(state.storage?'saved in this browser':'saved for this session'):'Review the stops and timing before marking checked.'}</span><div><button class="button" id="return-board">Back to board</button><button class="button primary" id="review-route">${reviewed?'Undo review':'Mark reviewed'}${icon('check')}</button></div></div>`;
 }
 function openDetail(id,trigger){state.detail=id;lastTrigger=trigger;lastTriggerKind=trigger?.hasAttribute('data-select')?'data-select':'data-open';renderDetail(id);$('#route-dialog').showModal();$('#close-detail').focus();}
 function closeDetail(){const saved=lastTrigger;const routeId=state.detail;$('#route-dialog').close();state.detail=null; if(saved?.isConnected)saved.focus();else{$(`[${lastTriggerKind}="${routeId}"]`)?.focus();}}
 function reset(){state.search='';state.depot='all';state.status='all';state.sort='attention';$('#search').value='';$('#depot').value='all';$('#sort').value='attention';render();}
 function setStatus(status){state.status=status;render();}
 function navTo(status){reset();setStatus(status);$('#routes').scrollIntoView({block:'start'});}
 $('#search').addEventListener('input',e=>{state.search=e.target.value;render();});
 $('#depot').addEventListener('change',e=>{state.depot=e.target.value;render();});
 $('#sort').addEventListener('change',e=>{state.sort=e.target.value;render();});
 $('.tabs').addEventListener('click',e=>{const b=e.target.closest('[data-status]');if(b)setStatus(b.dataset.status);});
 document.addEventListener('click',e=>{const select=e.target.closest('[data-select]');if(select){state.selected=select.dataset.select;render();$(`[data-select="${state.selected}"]`)?.focus();if(window.matchMedia('(max-width:960px)').matches)openDetail(state.selected,$(`[data-select="${state.selected}"]`));}const open=e.target.closest('[data-open]');if(open)openDetail(open.dataset.open,open);});
 $('#reset-all').onclick=reset;$('#empty-reset').onclick=()=>{reset();$('#search').focus();};$('#attention-metric').onclick=()=>navTo('Delayed');$('#nav-all').onclick=()=>navTo('all');$('#nav-attention').onclick=()=>navTo('Delayed');$('#nav-completed').onclick=()=>navTo('Completed');
 $('#route-dialog').addEventListener('click',e=>{
  if(e.target.closest('#close-detail,#return-board'))closeDetail();
  if(e.target.closest('#review-route')){
   const id=state.detail;const wasReviewed=state.reviewed.has(id);wasReviewed?state.reviewed.delete(id):state.reviewed.add(id);saveReviews();render();renderDetail(id);$('#review-route').focus();
  }
 });
 $('#route-dialog').addEventListener('cancel',e=>{e.preventDefault();closeDetail();});
 for(const dialog of document.querySelectorAll('dialog')) dialog.addEventListener('keydown',event=>{
  if(event.key!=='Tab')return;
  const controls=[...dialog.querySelectorAll('button:not([disabled]),a[href],input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex="0"]')].filter(e=>e.getClientRects().length);
  const first=controls[0],last=controls[controls.length-1];
  if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}
  else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}
 });
 $('#guide-button').onclick=()=>$('#guide-dialog').showModal();document.querySelectorAll('.close-guide').forEach(b=>b.onclick=()=>$('#guide-dialog').close());
 for(const d of document.querySelectorAll('dialog')) d.addEventListener('click',e=>{if(e.target===d){const rect=d.getBoundingClientRect();if(e.clientX<rect.left||e.clientX>rect.right||e.clientY<rect.top||e.clientY>rect.bottom){d===$('#route-dialog')?closeDetail():d.close();}}});
 document.querySelectorAll('[data-icon]').forEach(el=>el.outerHTML=icon(el.dataset.icon));
 const totalStops=routes.reduce((sum,r)=>sum+r.total,0);const doneStops=routes.reduce((sum,r)=>sum+r.done,0);
 $('#metric-total').textContent=routes.length;$('#metric-active').textContent=routes.filter(r=>['In transit','Delayed'].includes(r.status)).length;$('#metric-stops').textContent=doneStops;$('#stops-subtitle').textContent=`Of ${totalStops} planned stops this shift`;$('#metric-attention').textContent=routes.filter(r=>r.status==='Delayed').length;
 render();
})();
