let requests=[];
let selected=null;
const $=id=>document.getElementById(id);
function counts(){$('total').textContent=requests.length;
$('new-count').textContent=requests.filter(r=>r.status==='New').length;
$('progress-count').textContent=requests.filter(r=>r.status==='In Progress').length;
$('complete-count').textContent=requests.filter(r=>r.status==='Completed').length;
}
function el(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
function showDetail(id){const r=requests.find(r=>r.id===id);if(!r)return;selected=id;const dl=$('detail-fields');dl.replaceChildren();[['Request ID',r.id],['Customer',r.name],['Email',r.email],['Service',r.service],['Address',r.address],['Submitted',r.date],['Status',r.status],['Description',r.description]].forEach(([k,v])=>{const div=el('div');div.append(el('dt',k),el('dd',v));dl.append(div);});$('detail').hidden=false;$('detail').scrollIntoView({behavior:'smooth',block:'nearest'});}
function render(){const term=$('search').value.trim().toLowerCase(),status=$('status-filter').value,service=$('service-filter').value;
 const filtered=requests.filter(r=>(status==='all'||r.status===status)&&(service==='all'||r.service===service)&&[r.id,r.name,r.email,r.service,r.city,r.description].some(x=>x.toLowerCase().includes(term)));
 if(selected&&!filtered.some(r=>r.id===selected)){ $('detail').hidden=true; $('detail-fields').replaceChildren(); selected=null;}
 const body=$('request-rows');body.replaceChildren();filtered.forEach(r=>{const tr=el('tr');[r.id,r.name,r.service,r.city,r.date].forEach(v=>tr.append(el('td',v)));const state=el('td');state.append(el('span',r.status,'pill '+(r.status==='New'?'new':r.status==='Completed'?'completed':'progress')));tr.append(state);const action=el('td'),button=el('button','View','secondary-btn');button.type='button';button.addEventListener('click',()=>showDetail(r.id));action.append(button);tr.append(action);body.append(tr);});$('shown-count').textContent=`${filtered.length} of ${requests.length} shown`;$('empty').hidden=filtered.length!==0;}
['search','status-filter','service-filter'].forEach(id=>$(id).addEventListener('input',render));$('close-detail').addEventListener('click',()=>{$('detail').hidden=true;selected=null;});render();
let generation=0;
function clearRecords(){requests=[];selected=null;$('detail').hidden=true;$('detail-fields').replaceChildren();counts();render();}
$('staff-login').addEventListener('submit',async e=>{
 e.preventDefault();const run=++generation;const token=$('token').value;$('token').value='';clearRecords();$('staff-status').textContent='Loading requests…';
 try{const res=await fetch('/api/staff/requests',{headers:{Authorization:'Bearer '+token},cache:'no-store'});const data=await res.json();if(!res.ok)throw Error(data.detail||'Access failed');if(run!==generation)return;
 requests=data.requests.map(r=>({id:r.reference_number,name:r.name,email:r.email,service:r.service,city:r.location,address:r.location,description:r.description,date:r.created_at,status:r.status}));counts();render();$('staff-status').textContent='Authenticated · '+requests.length+' saved requests. Enter token again to refresh.';
 }catch(e){if(run===generation){clearRecords();$('staff-status').textContent=e.message;}}
});
$('logout').addEventListener('click',()=>{generation++;$('token').value='';clearRecords();$('staff-status').textContent='Signed out.';});
