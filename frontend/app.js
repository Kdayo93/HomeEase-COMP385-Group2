// HomeEase integrated frontend.
const messages = document.querySelector('#messages');
const form = document.querySelector('#chat-form');
const input = document.querySelector('#message');
const fields = [
  {key:'service', label:'Service', question:'Which service do you need: painting, cleaning, minor repair, or maintenance?', valid:v=>/^(painting|cleaning|minor repairs?|maintenance|general maintenance)$/i.test(v), error:'Please choose painting, cleaning, minor repair, or maintenance.'},
  {key:'description', label:'Description', question:'Please describe the work you need (at least 10 characters).', valid:v=>v.length>=10 && v.length<=500, error:'Please provide a description between 10 and 500 characters.'},
  {key:'name', label:'Name', question:'What is your full name?', valid:v=>/^[\p{L}][\p{L} .'-]{1,79}$/u.test(v), error:'Please enter a name of 2–80 characters using letters.'},
  {key:'contact', label:'Email', question:'What email address should HomeEase use to contact you?', valid:v=>/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v) && v.length<=120, error:'Please enter a valid email address.'},
  {key:'location', label:'Service location', question:'What is the service address and city?', valid:v=>v.length>=8 && v.length<=160, error:'Please provide a service address and city (at least 8 characters).'}
];
let busy=false;
async function api(path, body){
 const res=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
 const data=await res.json();
 if(!res.ok) throw new Error(typeof data.detail==='string'?data.detail:JSON.stringify(data.detail||'Request failed'));
 return data;
}
let request = null;
let stage = 'idle'; // idle, collecting, reviewing, editing
let index = 0;
let editIndex = -1;
function add(text, kind='bot') {
  const node=document.createElement('div'); node.className=`bubble ${kind}`;
  node.textContent=text; messages.append(node); messages.scrollTop=messages.scrollHeight;
}
function ask(){add(fields[index].question+'\nType CANCEL at any time to discard this request.');}
function summary(){return fields.map(f=>`${f.label}: ${request[f.key]}`).join('\n');}
function review(){stage='reviewing';add(`Please review your request:\n\n${summary()}\n\nType CONFIRM to save the request, EDIT to change a detail, or CANCEL to discard it. Only CONFIRM submits your details.`);}
function start(){request={};index=0;stage='collecting';add('Let’s create a service request. Please use fictional information for this academic prototype.');ask();}
async function handle(text){
 if(busy)return;
 const value=text.trim();if(!value)return;
 add(value,'user'); const lower=value.toLowerCase();
 if(lower==='cancel' && stage!=='idle'){request=null;stage='idle';index=0;editIndex=-1;add('Your request was cancelled. Nothing was saved or sent.');return;}
 if(stage==='collecting' || stage==='editing'){
   const target=stage==='editing'?editIndex:index;
   const f=fields[target];
   if(!f.valid(value)){add(f.error+'\n'+f.question);return;}
   request[f.key]=value;
   if(stage==='editing'){editIndex=-1;review();return;}
   index++;
   if(index<fields.length){ask();}else{review();}
   return;
 }
 if(stage==='reviewing'){
   if(lower==='confirm'){
     busy=true; setBusy(true);
     try {const result=await api('/api/service-requests',request); add(`Request saved! Reference number: ${result.reference_number}. Status: ${result.status}. This is not an appointment booking.`); request=null;stage='idle';}
     catch(e){add('Submission could not be confirmed: '+e.message+'\nYour details are retained. If the connection failed, ask staff to check for an existing request before retrying. Type EDIT, CANCEL, or CONFIRM.');}
     finally{busy=false;setBusy(false);}return;
   }
   if(lower==='edit'){stage='choosing-edit';add('Which detail would you like to change? Type SERVICE, DESCRIPTION, NAME, EMAIL, or LOCATION.');return;}
   add('Please type CONFIRM, EDIT, or CANCEL.');return;
 }
 if(stage==='choosing-edit'){
   const aliases={service:0,description:1,name:2,email:3,contact:3,location:4,address:4};
   if(Object.prototype.hasOwnProperty.call(aliases,lower)){
     editIndex=aliases[lower];stage='editing';add(fields[editIndex].question);return;
   }
   add('Choose SERVICE, DESCRIPTION, NAME, EMAIL, or LOCATION, or type CANCEL.');return;
 }
 busy=true;setBusy(true);
 try {const result=await api('/api/chat',{message:value}); if(result.intent==='service_request'){start();}else{add(result.reply+(result.mode==='retrieval_only'||result.mode==='retrieval_fallback'?'\n[Knowledge-base fallback: AI model unavailable]':''));}}
 catch(e){add('Unable to reach the chatbot: '+e.message);}
 finally{busy=false;setBusy(false);}
}
function setBusy(value){document.querySelectorAll('#chat-form input,#chat-form button,[data-prompt]').forEach(el=>el.disabled=value); if(!value)input.focus();}
fetch('/api/health').then(r=>{if(!r.ok)throw Error();return r.json();}).then(d=>document.querySelector('.chat-head small').textContent=d.llm_connected?'AI backend available':'Backend connected · knowledge-base fallback').catch(()=>document.querySelector('.chat-head small').textContent='Backend unavailable');
form.addEventListener('submit',e=>{e.preventDefault();const value=input.value;input.value='';handle(value);input.focus();});
document.querySelectorAll('[data-prompt]').forEach(b=>b.addEventListener('click',()=>handle(b.dataset.prompt)));
