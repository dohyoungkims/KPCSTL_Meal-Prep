(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const dateFormat = new Intl.DateTimeFormat('en-CA', {timeZone:'America/Chicago',year:'numeric',month:'2-digit',day:'2-digit'});
  const state = {year:2027, days:[], team:'', month:1, annual:false, loaded:false};
  let loading = false, fingerprint = '', lastChecked = 0, upcoming = null;
  const monthOf = date => Number(date.slice(5,7));
  const dayOf = date => Number(date.slice(8));
  const shortDate = date => monthOf(date)+'월 '+dayOf(date)+'일';
  const SUMMER = ['2027-05-16','2027-08-22'];
  const isSummer = date => date>=SUMMER[0]&&date<=SUMMER[1];
  function today() {
    const parts = Object.fromEntries(dateFormat.formatToParts(new Date()).map(v=>[v.type,v.value]));
    return parts.year+'-'+parts.month+'-'+parts.day;
  }
  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text != null) node.textContent = text;
    return node;
  }
  function option(value,label) {const node=el('option',null,label);node.value=value;return node;}
  const teamsOf = day => day.team.split(' · ');
  const matchesGroup = (day,group) => day.team===group || teamsOf(day).includes(group);
  function populateControls() {
    $('month').replaceChildren(...Array.from({length:12},(_,i)=>option(i+1,state.year+'년 '+(i+1)+'월')));
    const teams=[...new Set(state.days.flatMap(teamsOf).filter(Boolean))].sort((a,b)=>a.localeCompare(b,'ko'));
    if (!teams.includes(state.team)) state.team='';
    $('team').replaceChildren(option('','전체 순 / 부서'),...teams.map(t=>option(t,t)));
    $('team').value=state.team;
  }
  function feastOf(d) {if(d.kind!=='절기')return '';const m=/^(\S+) 특별 애찬/.exec(d.note||'');return m?m[1]+' 특별 애찬':'절기 만찬';}
  function drawUpcoming() {
    upcoming=state.days.find(d=>d.date>=today());
    const container=$('next-value');
    if (!upcoming) {
      container.textContent=state.year+'년 애찬 일정이 모두 지났습니다.';
      $('next-open').hidden=true;
      return;
    }
    container.replaceChildren(el('span','next-date',shortDate(upcoming.date)),el('strong','next-team',upcoming.team));
    if(feastOf(upcoming))container.append(el('span','next-feast',feastOf(upcoming)));
    $('next-open').hidden=false;
  }
  function restoreSchedule() {
    const query=new URLSearchParams(location.search);
    const target=state.days.find(day=>location.hash==='#sunday-'+day.date);
    const month=Number(query.get('month')),requestedGroup=query.get('group');
    if(month>=1&&month<=12)state.month=month;
    state.annual=query.get('view')==='year';
    if(requestedGroup&&state.days.some(day=>matchesGroup(day,requestedGroup)))state.team=requestedGroup.split(' · ')[0];
    if(target) {
      if(state.team&&!matchesGroup(target,state.team))state.team='';
      if(!state.annual)state.month=monthOf(target.date);
    }
    return target;
  }
  function attachInfo(list,label,value) {
    if (value == null || value === '') return;
    list.append(el('dt',null,label),el('dd',null,value));
  }
  function dayRow(day) {
    const detail=el('details','day'),summary=el('summary');
    detail.id='sunday-'+day.date;
    const time=el('time',null,String(dayOf(day.date)).padStart(2,'0'));
    time.dateTime=day.date;time.setAttribute('aria-label',shortDate(day.date)+' 주일');time.append(el('small',null,'일'));
    const name=el('div','day-name'),kindLabel=el('small',null,day.kind==='절기'?feastOf(day):day.kind==='청년부'?'청년부 애찬':'순 애찬');
    if (isSummer(day.date)) {detail.classList.add('summer');kindLabel.append(el('span','season','여름방학 예정'));}
    name.append(el('strong',null,day.team),kindLabel);
    if (day.kind==='절기' && ['청년부','브릿지'].includes(day.team)) {
      name.append(el('small',null,day.team+' 메뉴 준비 없음'));
    }
    const lead=el('span','leader');
    if (day.leader) {if (day.team!=='브릿지') lead.append(el('small',null,'순장'));lead.append(document.createTextNode(day.leader));}
    else if (day.contact) {lead.append(el('small',null,'담당'),document.createTextNode(day.contact));}
    else if (day.youthTeam) lead.append(document.createTextNode(day.youthTeam));
    const caret=el('span','caret');caret.setAttribute('aria-hidden','true');
    summary.append(time,name,lead,caret);
    const body=el('div','day-body'),info=el('dl');
    if (day.volunteers !== null && day.volunteers !== undefined && day.volunteers!=='') attachInfo(info,'봉사 인원',day.volunteers+'명');
    attachInfo(info,'안내',day.note);
    if (isSummer(day.date)) attachInfo(info,'여름방학','5/16–8/22 예정 · 추후 확정');
    for (const group of teamsOf(day)) {
      const dates=state.days.filter(d=>teamsOf(d).includes(group));
      const links=el('dd','group-dates');
      for (const d of dates) {
        const label=monthOf(d.date)+'/'+dayOf(d.date);
        const link=el('a',null,label);
        link.href='?month='+monthOf(d.date)+'#sunday-'+d.date;
        link.setAttribute('aria-label',group+' '+shortDate(d.date)+' 일정 보기');
        if(d.date===day.date)link.setAttribute('aria-current','date');
        links.append(link);
      }
      info.append(el('dt','group-label',group+' '+dates.length+'회'),links);
    }
    body.append(info);
    detail.append(summary,body);return detail;
  }
  function render({keepOpen=false}={}) {
    const open=keepOpen?[...document.querySelectorAll('#days .day[open]')].map(d=>d.id):[];
    const list=$('days'),frag=document.createDocumentFragment();
    list.classList.toggle('annual-months', state.annual);
    if (state.annual) delete list.dataset.month;
    else list.dataset.month = String(state.month);
    $('monthly').setAttribute('aria-pressed',String(!state.annual));
    $('annual').setAttribute('aria-pressed',String(state.annual));
    $('annual-label').hidden=!state.annual;$('date-nav').hidden=state.annual;
    $('previous').disabled=state.month===1;$('following').disabled=state.month===12;
    $('month').value=String(state.month);$('team').value=state.team;
    const selected=state.days.filter(d=>(state.annual||monthOf(d.date)===state.month)&&(!state.team||matchesGroup(d,state.team)));
    const count=selected.length;
    if (count && state.annual) {
      for(let month=1;month<=12;month++){
        const subset=selected.filter(d=>monthOf(d.date)===month);
        if (!subset.length) continue;
        const section=el('section','month-block'),head=el('h3',null,month+'월');
        section.dataset.month = String(month);
        head.append(el('small',null,subset.length+'회'));section.append(head,...subset.map(dayRow));frag.append(section);
      }
    } else if (count) frag.append(...selected.map(dayRow));
    else frag.append(el('p','empty','선택한 기간에 배정된 일정이 없습니다.'));
    list.replaceChildren(frag);
    open.forEach(id=>{const d=$(id);if(d)d.open=true;});
    $('schedule-status').textContent=(state.team?state.team+' ':'')+(state.annual?'연간':state.month+'월')+' 일정 '+count+'회';
  }
  function renderPrint() {
    const print=$('print-roster'),title=el('h1',null,state.year+' 주일 애찬 순서표'),org=el('p',null,'세인트루이스 한인장로교회  /  교내봉사부');
    const grid=el('div','print-months');
    for(let m=1;m<13;m++){
      const sec=el('section'),heading=el('h2',null,m+'월');
      sec.dataset.month = String(m);
      sec.append(heading);
      state.days.filter(d=>monthOf(d.date)===m).forEach(d=>{
        const line=el('div','print-day'),assignment=el('div','print-assignment');
        assignment.append(el('b',null,d.team));
        if(d.leader) assignment.append(el('span',null,(d.team==='브릿지'?'':'순장 ')+d.leader));
        else if(d.contact) assignment.append(el('span',null,'일정 연락 '+d.contact));
        if(d.youthTeam) assignment.append(el('span',null,d.youthTeam));
        line.append(el('span',null,dayOf(d.date)+'일'),assignment,el('small',null,isSummer(d.date)?'여름방학 예정':feastOf(d)));
        sec.append(line);
      });grid.append(sec);
    }
    print.replaceChildren(org,title,grid);$('print').hidden=false;
  }
  function setView(annual) {state.annual=annual;if(state.loaded)render();}
  $('monthly').addEventListener('click',()=>setView(false));$('annual').addEventListener('click',()=>setView(true));
  $('month').addEventListener('change',e=>{state.month=Number(e.target.value);setView(false);});
  $('team').addEventListener('change',e=>{state.team=e.target.value;if(state.team)state.annual=true;render();});
  $('previous').addEventListener('click',()=>{if(state.month>1){state.month--;render();}});
  $('following').addEventListener('click',()=>{if(state.month<12){state.month++;render();}});
  $('next-open').addEventListener('click',()=>{
    if(!upcoming)return;
    state.team='';state.month=monthOf(upcoming.date);state.annual=false;render();
    const target=$('sunday-'+upcoming.date);target.open=true;target.querySelector('summary').focus({preventScroll:true});target.scrollIntoView({block:'center'});
  });
  const pageTitle=document.title;
  $('print').addEventListener('click',()=>{
    document.title=state.year+' 주일 애찬 순서표';
    window.print();
  });
  window.addEventListener('afterprint',()=>{document.title=pageTitle;});
  async function refresh() {
    if(loading)return;loading=true;lastChecked=Date.now();
    try {
      const result=await fetch('./schedule.json',{cache:'no-store'});
      if (!result.ok) throw Error('schedule');
      const {year,days}=await result.json();
      const data={year,days};
      if (data.year!==2027||!Array.isArray(data.days)||data.days.length!==52||!data.days.every(d=>typeof d.date==='string'&&/^2027-\d\d-\d\d$/.test(d.date)&&d.team)) throw Error('data');
      const nextFingerprint=JSON.stringify(data);
      if (nextFingerprint===fingerprint){drawUpcoming();return;}
      fingerprint=nextFingerprint;
      state.days=data.days.slice().sort((a,b)=>a.date.localeCompare(b.date));state.year=data.year;
      let returnDay=null;
      if (!state.loaded){
        const first=state.days.find(d=>d.date>=today())||state.days[state.days.length-1];state.month=monthOf(first.date);
        returnDay=restoreSchedule();
      }
      state.loaded=true;window.mealPlannerData=data;
      window.dispatchEvent(new CustomEvent('mealplanner:loaded',{detail:data}));
      populateControls();drawUpcoming();render({keepOpen:true});renderPrint();
      $('schedule').setAttribute('data-ready','true');
      if(returnDay){
        const expanded=$('sunday-'+returnDay.date);
        expanded.open=true;
        requestAnimationFrame(()=>{expanded.querySelector('summary').focus({preventScroll:true});expanded.scrollIntoView({block:'center',behavior:'instant'});});
      }
    } catch {
      if (!state.loaded) {
        const message=el('p','empty','순서표를 불러오지 못했습니다. 연결을 확인한 뒤 다시 시도해 주세요.');
        const retry=el('button','retry','다시 불러오기');retry.type='button';retry.addEventListener('click',refresh);
        $('days').replaceChildren(message,retry);$('next-value').textContent='순서표를 다시 불러와 주세요.';
      }
    } finally {loading=false;$('days').setAttribute('aria-busy','false');}
  }
  document.addEventListener('visibilitychange',()=>{if(!document.hidden&&Date.now()-lastChecked>60_000)refresh();});
  window.setInterval(()=>{if(!document.hidden)refresh();},300_000);
  refresh();
})();
