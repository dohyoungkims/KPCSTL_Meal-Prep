(() => {
  'use strict';
  const responder='https://docs.google.com/forms/d/e/1FAIpQLSeKFcIcYjKxErA5G_zbwNBOIL66rena1wbUeF0C1Qba2Oe0Ww/viewform';
  const dateField='entry.2016620215', teamField='entry.1122581592';
  const params=new URLSearchParams(location.search);
  function validDate(value) {
    if (!/^2027-\d{2}-\d{2}$/.test(value||'')) return '';
    const d=new Date(value+'T12:00:00Z');
    return Number.isFinite(d.getTime())&&d.toISOString().slice(0,10)===value&&d.getUTCDay()===0 ? value : '';
  }
  function shortText(value) {return String(value||'').trim().slice(0,80);}
  function koreanDate(iso) {
    const [y,m,d]=iso.split('-').map(Number);
    return y+'년 '+m+'월 '+d+'일';
  }
  function scheduleURL({date,month,annual,group}={}) {
    const back=new URL('./',location.href);
    const validMonth=Number(month)||Number(date?.slice(5,7));
    if(validMonth>=1&&validMonth<=12)back.searchParams.set('month',String(validMonth));
    if(annual)back.searchParams.set('view','year');
    if(group)back.searchParams.set('group',group);
    back.hash=date?'sunday-'+date:'schedule';
    return back;
  }
  window.mealRequest={
    open(input={}) {
      const date=validDate(input.date),team=shortText(input.team);
      const month=document.getElementById('month')?.value||'';
      const group=document.getElementById('team')?.value||'';
      const annual=document.getElementById('annual')?.getAttribute('aria-pressed')==='true';
      const target=new URL('./request.html',location.href);
      if(date)target.searchParams.set('date',date);
      if(team)target.searchParams.set('team',team);
      if(month)target.searchParams.set('month',month);
      if(group)target.searchParams.set('group',group);
      if(annual)target.searchParams.set('view','year');
      history.replaceState(history.state,'',scheduleURL({date,month,group,annual}));
      location.assign(target.href);
    }
  };
  const frame=document.getElementById('request-form');
  if(!frame)return;
  const date=validDate(params.get('date')),team=shortText(params.get('team'));
  const form=new URL(responder);
  form.searchParams.set('hl','ko');
  if(date||team)form.searchParams.set('usp','pp_url');
  if(team)form.searchParams.set(teamField,team);
  if(date)form.searchParams.set(dateField,koreanDate(date));
  document.getElementById('separate-form').href=form.href;
  form.searchParams.set('embedded','true');
  frame.src=form.href;
  const back=scheduleURL({date,month:params.get('month'),annual:params.get('view')==='year',group:shortText(params.get('group'))});
  document.getElementById('back-to-schedule').href=back.href;
  if(date||team) {
    const selection=document.getElementById('request-selection');
    const label=[date?koreanDate(date):'',team].filter(Boolean).join('  /  ');
    selection.textContent=label;selection.hidden=false;
  }
})();
