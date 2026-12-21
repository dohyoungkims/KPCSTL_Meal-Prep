'use strict';
async function startCalendar(){
const response=await fetch('./schedule.json',{cache:'no-store'});
if(!response.ok)throw Error();
const {year:yr,days}=await response.json();
if(yr!==2027||days.length!==52)throw Error();
const data={rows:days.map(d=>{
 const category=['브릿지','청년부','EM'].includes(d.team)?d.team:'순';
 const event=d.kind==='절기'?(d.team==='청년부'?'부활절':'추수감사주일'):d.note.startsWith('사경회')?'사경회(예정)':'';
 const memo=d.note==='EM 섬김 날짜는 조율 중입니다.'?'날짜 미정':d.note;
 return [d.date,category,d.team,d.leader||d.contact||d.youthTeam,event,memo];
})};
const $=s=>document.querySelector(s),$$=s=>Array.from(document.querySelectorAll(s));
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const names=['샬롬','코너스톤','엘리에셀','임마누엘','산돌','로고스','오직영광','새창조','코이노니아','디모데','브릿지','청년부','EM'];
const months='January February March April May June July August September October November December'.split(' ');
const shades=['304c5b eaf0f2','75484c f6ebea','305b48 eaf0e8','83563b f6ebe0','53613b f0f1e4','2e5c59 e5f0ec','894d3a f7e9df','765923 f8efd9','524a67 edebf3','785635 f5ebdc','683c45 f4e8e9','295345 e5efe9'];
const pal=i=>{const [tone,wash]=shades[i%12].split(' ');return '--tone:#'+tone+';--wash:#'+wash+';--rule:#'+tone+'55'};
const arrow='<svg width="19" height="14" viewBox="0 0 22 14" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true"><path d="M1 7H20M14 1L20 7L14 13"/></svg>';
const roster=data.rows.map(([iso,cat,name,who,event,note])=>{
 const [,m,d]=iso.split('-'),members=cat==='브릿지'?['브릿지']:name.split(' · ').filter(Boolean);
 return {iso,m:+m,d:+d,cat,name,who,event,note,members,label:+m+'월 '+(+d)+'일',short:+m+'/'+(+d),pending:note==='날짜 미정'};
});
const people=new Map();
for(const r of roster)for(const [i,g] of r.members.entries()){
 if(!people.has(g))people.set(g,{name:g,rows:[],votes:new Map()});
 const p=people.get(g);p.rows.push(r);
 let leader=r.cat==='브릿지'?'':r.members.length===1?r.who:r.who.split(' · ')[i];
 if(leader)p.votes.set(leader,(p.votes.get(leader)||0)+1);
}
const all=[...people.values()].sort((a,b)=>names.indexOf(a.name)-names.indexOf(b.name));
for(const p of all)p.leader=[...p.votes.entries()].sort((a,b)=>b[1]-a[1])[0]?.[0]||'';
$('#count').textContent=roster.length+'번의 주일';$('#teams').textContent=people.size+'개 순과 부서';
const petals=(n,d,x,y)=>Array.from({length:n},(_,i)=>'<path transform="translate('+x+' '+y+') rotate('+(i*360/n)+')" d="'+d+'"/>').join('');
function flower(m){
 let z='';
 if(m===0||m===11)z=petals(6,'M0 0V-21M-5 -16L0 -11L5 -16M-3 -9L0 -6L3 -9',25,25)+(m===11?'<circle cx="25" cy="25" r="7"/>':'');
 else if(m===6||m===7)z='<circle cx="25" cy="25" r="10"/>'+petals(m===6?16:12,'M0 -13V-21M2.8 -14L3.6 -17',25,25);
 else if(m===1||m===4||m===8)z=petals(m===1?5:m===4?8:12,'M0 -3C-13 -13 -4 -23 0 -18C4 -23 13 -13 0 -3Z',25,25)+'<circle cx="25" cy="25" r="3.5"/>'+petals(10,'M0 -4V-8',25,25);
 else {
  z='<path d="M11 46Q30 28 34 10"/>';
  for(let j=0;j<4;j++){const x=[16,22,27,31][j],y=[41,33,25,17][j];z+='<g transform="translate('+x+' '+y+') rotate('+(j%2?60:-24)+')"><path d="M0 0 Q-9 -7 0 -16Q8 -7 0 0M0 0V-12"/></g>'}
  if(m===2||m===5)z+='<path d="M31 15L25 12"/>'+petals(5,'M0 0Q-6 -9 0 -8Q6 -8 0 0',21,10);
  else z+='<path d="M34 11Q32 4 40 2Q40 10 34 11Z"/>';
 }
 return '<svg class="motif" viewBox="0 0 50 50" fill="none" stroke="currentColor" stroke-width="1.05" stroke-linecap="round" aria-hidden="true">'+z+'</svg>';
}
let q=0, active='year',selected='',anchor=null,timer=null,exitTimer=null,previousY=0,trigger=null;
const pop=$('#hovercard'),search=$('#search');
function hide(){clearTimeout(timer);clearTimeout(exitTimer);pop.hidden=true;if(anchor)anchor.classList.remove('hot');anchor=null}
function postpone(){clearTimeout(timer);clearTimeout(exitTimer);exitTimer=setTimeout(hide,180)}
function jump(iso){
 hide();q=0;search.value='';view('year',false);
 const row=document.getElementById('d'+iso);
 if(!row)return;row.classList.add('match');row.scrollIntoView({block:'center'});row.focus({preventScroll:true});
}
function preview(btn){
 if(!btn.isConnected||active!=='year')return;
 hide();anchor=btn;btn.classList.add('hot');
 const p=people.get(btn.dataset.team),g=p.name;
 pop.innerHTML='<div class="minihead"><b>'+esc(g)+'</b><span>'+esc(p.leader)+(p.leader?'　·　':'')+p.rows.length+'회</span></div>'+
 p.rows.map(r=>'<button class="cardline" data-date="'+r.iso+'">'+esc(r.label)+'<small>'+esc(detail(r,p))+'</small></button>').join('')+
 '<button class="popopen" data-team="'+esc(g)+'">순별 섬김 보기'+arrow+'</button>';
 pop.hidden=false;
 const b=btn.getBoundingClientRect(),w=pop.offsetWidth,h=pop.offsetHeight;
 const left=b.right+w+24<innerWidth?b.right+10:b.left>w+20?b.left-w-10:innerWidth/2-w/2;
 pop.style.left=Math.max(10,left)+'px';pop.style.top=Math.max(10,Math.min(innerHeight-h-12,b.top-12))+'px';
}
function feastTeam(r){
 return /부활|추수감사/.test(r.event)?(r.who==='브릿지 전체'?r.who:r.name):'';
}
function detail(r,p){
 if(feastTeam(r))return r.event+' · 메뉴 준비 없음';
 let partner=r.members.filter(n=>n!==p.name).join(' · ');
 let text=r.event||partner&&partner+((partner.charCodeAt(partner.length-1)-44032)%28?'과':'와')+' 함께'||r.who&&r.who!==p.leader&&r.who||['첫째 주','둘째 주','셋째 주','넷째 주','다섯째 주'][Math.floor((r.d-1)/7)];
 return r.pending?'일정 조율 중':r.iso>='2027-05-16'&&r.iso<='2027-08-22'?(partner?text+' · ':'')+'여름방학 예정':text;
}
function year(){
 hide();const clean=s=>s.toLowerCase().normalize('NFC').replace(/[\s·]/g,'');
 const query=clean(search.value),matches=r=>!query||[r.name,r.who,r.event,r.note,r.label,r.short,...r.members.map(v=>v+(r.cat==='순'?'순':'')),...r.members.map(v=>people.get(v).leader)].some(s=>clean(s).includes(query));
 $('.switch').innerHTML=['전체','1분기','2분기','3분기','4분기'].map((k,i)=>'<button data-q="'+i+'" aria-pressed="'+(i===q)+'">'+k+'</button>').join('');
 let html='';
 months.forEach((month,i)=>{
  if(q&&Math.floor(i/3)+1!==q)return;
  const list=roster.filter(r=>r.m===i+1&&matches(r));if(!list.length)return;
  html+='<article class="month" style="'+pal(i)+'"><h2><span class="number">'+String(i+1).padStart(2,'0')+'</span><span class="ko">월</span><span class="overline">'+month+'</span>'+flower(i)+'</h2>';
  for(const r of list){
   const team=r.members.map(g=>'<button class="team" aria-label="'+r.label+' '+esc(g)+' 순별 섬김 보기" data-team="'+esc(g)+'">'+esc(g==='브릿지'&&r.who==='브릿지 전체'?r.who:g)+'</button>').join('<span class="dot">·</span>');
   html+='<div class="day'+(r.event?' feast':'')+'" tabindex="-1" id="d'+r.iso+'"><span class="num">'+String(r.d).padStart(2,'0')+'</span><div class="pair">'+(team||'미정')+(r.event?'<span class="event">'+esc(r.event)+'</span>':'')+(r.pending?'<span class="tent">조율 중</span>':'')+'</div><span class="lead">'+(r.who==='브릿지 전체'?'':esc(r.who))+'</span></div>';
  }
  html+='</article>';
 });
 $('#calendar').innerHTML=html||'<div class="empty">해당하는 일정이 없습니다.<button class="plain" data-clear>전체 일정 보기</button></div>';
 $$('.team').forEach(btn=>{
  btn.addEventListener('pointerenter',e=>{if(e.pointerType!=='mouse')return;hide();timer=setTimeout(()=>preview(btn),150)});
  btn.addEventListener('pointerleave',postpone);
  btn.addEventListener('focus',()=>{if(btn.matches(':focus-visible')&&matchMedia('(hover:hover)').matches)preview(btn)});
  btn.addEventListener('blur',postpone);
 });
}
function groups(name){
 let html='';
 if(!name){
 html='<div class="profilehead"><h2><span class="overline">By group</span>순별 섬김</h2><button class="plain" data-page="year">연간 일정 보기</button></div><div class="directory">'+all.map((p,i)=>'<button style="'+pal(i)+'" data-team="'+esc(p.name)+'"><span>'+p.rows.length+'회</span><strong>'+esc(p.name)+'</strong><p>'+esc(p.rows.map(r=>r.short+(r.pending?'*':'')).join('　'))+'</p></button>').join('')+'</div>'+(roster.some(r=>r.pending)?'<p class="hint">* 일정 조율 중</p>':'');
 }else{
 const p=people.get(name);
 const special=roster.filter(feastTeam).map(r=>r.short).join(' · ');
 const extra=name==='EM'?'테이블 세팅과 물, 컵, 쓰레기 정리를 맡습니다.':p.rows[0].cat==='순'?'각 순에서 메뉴 한 가지를 준비합니다.':'';
 html='<article class="profile"><button class="plain" data-return>← 연간 일정</button><div class="profilehead"><h2 id="ptitle" tabindex="-1"><span class="overline">2027　/　순별 섬김</span>'+esc(p.name)+'<small>'+esc(p.leader)+(p.leader?'　·　':'')+'총 '+p.rows.length+'회</small></h2><select id="select" aria-label="다른 순 보기">'+all.map(t=>'<option '+(name===t.name?'selected':'')+'>'+esc(t.name)+'</option>').join('')+'</select></div>';
 html+=p.rows.map(r=>{
   const team=feastTeam(r);
   const label=(team?team+' · ':'')+detail(r,p);
   const note=team?'상차림 · 배식 · 주방 정리':r.pending?'':r.note;
   const cue=team?' '+label+' · '+note+'.':'';
   return '<button class="cardline" data-date="'+r.iso+'" aria-label="'+r.label+esc(cue)+' 연간 일정으로 이동"><b>'+r.label+'</b><span>'+esc(label)+(note?'<small>'+esc(note)+'</small>':'')+'</span>'+arrow+'</button>';
 }).join('');
 if(extra&&special)html+='<p class="subnote">특별 애찬　'+special+'　'+extra+'</p>';
 html+='</article>';
 }
 $('#groups').innerHTML=html;
 if(name)$('#select').onchange=e=>view('groups',true,e.target.value);
}
function feasts(){
 $('#events').innerHTML='<div class="events">'+roster.filter(feastTeam).map(r=>{
 const east=r.event.includes('부활');
 const team=feastTeam(r);
 return '<article class="panel" style="'+pal(east?2:10)+'"><span class="overline">'+(east?'Easter':'Thanksgiving')+'</span><h2>'+esc(r.event)+'　'+r.short+'</h2><h3>'+esc(team)+' · 메뉴 준비 없음</h3><p>'+esc(r.note)+'</p></article>';
 }).join('')+'</div>';
}
function view(page,scroll=true,name=''){
 hide();active=page;selected=name;
 for(const id of ['year','groups','events'])$('#'+id).hidden=page!==id;
 $$('nav [data-page]').forEach(b=>{if(b.dataset.page===page)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current')});
 if(page==='year')year();else if(page==='groups')groups(name);else feasts();
 if(scroll)window.scrollTo(0,0);
 if(name)$('#ptitle').focus({preventScroll:true});
}
document.addEventListener('click',e=>{
 const b=e.target.closest('button');
 if(!b){hide();return}
 const d=b.dataset;
 if(d.page){if(d.page==='year'){search.value='';q=0}view(d.page)}
 if(d.q!==undefined){q=+d.q;year();$('.switch button[aria-pressed="true"]').focus({preventScroll:true})}
 if(d.clear!==undefined){q=0;search.value='';year()}
 if(d.team){if(active!=='year'){trigger=null;previousY=0}if(active==='year'){previousY=scrollY;trigger=(anchor||b).closest('.day')?.id}view('groups',true,d.team)}
 if(d.date)jump(d.date);
 if(d.return!==undefined){view('year',false);window.scrollTo(0,previousY);document.getElementById(trigger)?.focus({preventScroll:true})}
});
search.addEventListener('input',year);
pop.addEventListener('pointerenter',()=>clearTimeout(exitTimer));pop.addEventListener('pointerleave',postpone);
document.addEventListener('keydown',e=>{if(e.key==='Escape'){if(!pop.hidden){hide();e.preventDefault()}else if(selected)$('[data-return]').click()}});
window.addEventListener('scroll',hide,{passive:true});window.addEventListener('resize',hide);year();

let checking=false;
async function checkCalendar(){
 if(document.hidden||checking)return;
 checking=true;
 try{
  const r=await fetch('./schedule.json',{cache:'no-store'});
  if(r.ok){
   const next=await r.json();
   if(next.days?.length===52&&JSON.stringify(next.days)!==JSON.stringify(days))location.reload();
  }
 }catch{}finally{checking=false}
}
document.addEventListener('visibilitychange',checkCalendar);
window.setInterval(checkCalendar,300000);
}
startCalendar().catch(()=>{
 document.getElementById('calendar').innerHTML='<p class="empty">일정을 불러올 수 없습니다. <a href="./calendar.html">다시 열기</a></p>';
});
