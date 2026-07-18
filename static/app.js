const state={locale:'zh-CN',pack:{},panel:'dashboard',sessionId:null,regulator:false,cache:{}};
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const esc=v=>String(v??'').replace(/[&<>'"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));
const dig=(o,p)=>p.split('.').reduce((v,k)=>v?.[k],o);
const t=(key)=>dig(state.pack,key)??key;
const fmtNum=(v,opt={})=>new Intl.NumberFormat(state.locale,opt).format(v??0);
const fmtDate=v=>v?new Intl.DateTimeFormat(state.locale,{dateStyle:'medium',timeStyle:'short'}).format(new Date(v)):'—';
const fmtMoney=(v,c='USD')=>new Intl.NumberFormat(state.locale,{style:'currency',currency:c,maximumFractionDigits:2}).format(v??0);
const statusText=v=>t(`status.${v}`)===`status.${v}`?String(v).replaceAll('_',' '):t(`status.${v}`);
const codeText=v=>t(`codes.${v}`)===`codes.${v}`?String(v).replaceAll('_',' '):t(`codes.${v}`);

async function api(path,options={}){const r=await fetch(`/api${path}`,{headers:{'Content-Type':'application/json','Accept-Language':state.locale,...(options.headers||{})},...options});if(!r.ok){let e={};try{e=await r.json()}catch{}const code=e.detail?.code||e.error?.code||'internal_error';throw new Error(t(`errors.${code}`));}return r.headers.get('content-type')?.includes('json')?r.json():r.text()}
function toast(msg,error=false){const el=$('#toast');el.textContent=msg;el.className=`toast show${error?' error':''}`;setTimeout(()=>el.className='toast',2600)}
function applyTranslations(){document.documentElement.lang=state.locale;$$('[data-i18n]').forEach(el=>el.textContent=t(el.dataset.i18n));$$('[data-i18n-placeholder]').forEach(el=>el.placeholder=t(el.dataset.i18nPlaceholder));document.title=`${t('app.name')} — ${t('app.subtitle')}`;}
async function setLocale(locale){state.locale=locale;state.pack=await api(`/i18n/${locale}`);applyTranslations();await loadPanel(state.panel);}
function table(headers,rows){return `<table><thead><tr>${headers.map(h=>`<th>${esc(h)}</th>`).join('')}</tr></thead><tbody>${rows.length?rows.map(r=>`<tr>${r.join('')}</tr>`).join(''):`<tr><td colspan="${headers.length}">${esc(t('messages.noData'))}</td></tr>`}</tbody></table>`}
const td=v=>`<td>${v??'—'}</td>`;
function badge(value,color=''){return `<span class="badge ${color}">${esc(value)}</span>`}
function metric(label,value,small=''){return `<div class="kpi"><label>${esc(label)}</label><strong>${esc(value)}</strong>${small?`<small>${esc(small)}</small>`:''}</div>`}
function showModal(title,body){$('#modalTitle').textContent=title;$('#modalBody').innerHTML=body;$('#modal').showModal()}

async function loadDashboard(){const d=await api('/kpi/dashboard');state.cache.kpi=d;$('#kpiCards').innerHTML=[metric(t('dashboard.automation'),`${fmtNum(d.automation_rate)}%`,'≥ 90%'),metric(t('dashboard.falsePositive'),`${fmtNum(d.false_positive_after)}%`,`96% → ${d.false_positive_after}%`),metric(t('dashboard.caseTime'),`${fmtNum(d.case_time_after_minutes)} min`,`252 min → ${d.case_time_after_minutes} min`),metric(t('dashboard.acceptance'),`${fmtNum(d.ai_recommendation_acceptance)}%`),metric(t('dashboard.sla'),`${fmtNum(d.sla_attainment)}%`),metric(t('dashboard.backlog'),fmtNum(d.backlog)),metric(t('dashboard.auditCoverage'),`${d.audit_coverage}%`),metric(t('dashboard.explainCoverage'),`${d.explainability_coverage}%`)].join('');$('#beforeAfter').innerHTML=`<h2>${esc(t('dashboard.beforeAfter'))}</h2><div class="kpi-grid compact">${metric(t('dashboard.manualTime'),'4.2 h','→ 3.8 min')}${metric(t('dashboard.cost'),fmtMoney(d.cost_per_1000_after),`${fmtMoney(d.cost_per_1000_before)} → ${fmtMoney(d.cost_per_1000_after)}`)}${metric(t('dashboard.sarQa'),`${d.sar_qa_first_pass}%`)}${metric(t('dashboard.backlog'),d.backlog_trend.join(' → '))}</div>`}

async function loadAICases(){
  const picker=$('#aiCaseSelect');
  if(!picker)return;
  const data=state.cache.cases?{items:state.cache.cases}:await api('/pipeline/cases?size=50');
  state.cache.cases=data.items;
  const current=picker.value;
  picker.innerHTML=data.items.map(item=>`<option value="${esc(item.id)}">${esc(item.id)} · ${esc(codeText(item.scenario))} · ${item.risk_score}/100</option>`).join('');
  if(data.items.some(item=>item.id===current))picker.value=current;
}

const aiStageLabels={
  'zh-CN':['加载上下文','路由专职智能体','合成证据','验证政策'],
  'en-US':['Load context','Route specialists','Synthesise evidence','Validate policy']
};

function setAIStage(active){
  const stages=$$('#aiPipeline span');
  const labels=aiStageLabels[state.locale]||aiStageLabels['en-US'];
  stages.forEach((stage,index)=>{
    stage.classList.toggle('is-active',index===active);
    stage.classList.toggle('is-done',index<active);
    stage.classList.toggle('is-ready',active<0&&index===0);
    stage.innerHTML=`<i>${index<active?'✓':index+1}</i>${esc(labels[index])}`;
  });
}

function renderAIOutput(data){
  const output=$('#aiOutput');
  if(!output)return;
  const findingItems=data.findings.map(item=>`<li>${esc(item)}</li>`).join('');
  output.innerHTML=`<div class="generated-head"><span>● ${esc(data.status.toUpperCase())} · ${esc(data.run_id)}</span><small>${esc(fmtDate(data.generated_at))}</small></div><h3>${esc(data.headline)}</h3><p class="generated-summary">${esc(data.summary)}</p><ul class="generated-findings">${findingItems}</ul><div class="generated-meta"><span>RISK ${data.risk_score}/100</span><span>CONFIDENCE ${fmtNum(data.confidence*100)}%</span><span>${esc(data.model_version)}</span><span>${data.latency_ms} MS</span><span>${esc(data.agents.join(' · '))}</span><span>${data.evidence_refs.length} EVIDENCE REFS</span></div><div class="next-action"><b>${state.locale==='zh-CN'?'建议下一步':'RECOMMENDED NEXT ACTION'}</b><br>${esc(data.next_action)}</div>`;
}

async function runAIGeneration(action){
  const picker=$('#aiCaseSelect');
  if(!picker)return;
  const button=$(`[data-ai-generate="${action}"]`);
  $$('#aiGenerateButtons button').forEach(item=>{item.disabled=true;item.classList.toggle('is-running',item===button)});
  const output=$('#aiOutput');
  output.innerHTML=`<div class="empty-output"><span class="output-spark">✦</span><h3>${state.locale==='zh-CN'?'正在生成证据视图……':'Generating an evidence view…'}</h3><p>${state.locale==='zh-CN'?'Farben 正在路由专职智能体并核验政策边界。':'Farben is routing specialist agents and validating policy boundaries.'}</p></div>`;
  setAIStage(0);
  const request=api('/ai/generate',{method:'POST',body:JSON.stringify({case_id:picker.value,action,locale:state.locale})});
  try{
    for(let stage=1;stage<4;stage+=1){await new Promise(resolve=>setTimeout(resolve,180));setAIStage(stage)}
    const data=await request;
    setAIStage(4);
    renderAIOutput(data);
    const rect=output.getBoundingClientRect();
    window.dispatchEvent(new CustomEvent('farben-splash',{detail:{x:rect.left+rect.width*.72,y:Math.min(innerHeight-40,rect.top+80)}}));
    toast(state.locale==='zh-CN'?'AI 证据视图已生成':'AI evidence view generated');
  }catch(error){
    setAIStage(-1);
    output.innerHTML=`<div class="empty-output"><span class="output-spark">!</span><h3>${esc(error.message)}</h3><p>${state.locale==='zh-CN'?'请确认案件和服务状态后重试。':'Check the case and service state, then try again.'}</p></div>`;
    toast(error.message,true);
  }finally{
    $$('#aiGenerateButtons button').forEach(item=>{item.disabled=false;item.classList.remove('is-running')});
  }
}

async function loadScenarios(){const d=await api('/demo/scenarios');state.cache.scenarios=d.items;$('#scenarioSelect').innerHTML=d.items.map(s=>`<option value="${esc(s.id)}">${esc(s.name[state.locale])}</option>`).join('');$('#stageSelect').innerHTML=Array.from({length:12},(_,i)=>`<option value="${i}">${i}</option>`).join('')}
async function startDemo(){if(!state.cache.scenarios)await loadScenarios();$('#timeline').innerHTML='';$('#graphNodes').innerHTML='';const d=await api('/demo/start',{method:'POST',body:JSON.stringify({scenario:$('#scenarioSelect').value,speed:Number($('#speedSelect').value),loop:$('#loopToggle').checked})});state.sessionId=d.session_id;setDemoStatus('playing')}
async function demoControl(action){const body={session_id:state.sessionId};if(action==='jump')body.stage=Number($('#stageSelect').value);const d=await api(`/demo/${action}`,{method:'POST',body:JSON.stringify(body)});setDemoStatus(d.state)}
function setDemoStatus(s){const el=$('#demoStatus');el.textContent=t(`demo.${s}`);el.className=`status ${s}`}
function handleDemoEvent(msg){if(msg.type==='demo_event'){state.sessionId=msg.session_id;const e=msg.event;$('#riskScore').textContent=e.risk_score;$('#riskBar').style.width=`${e.risk_score}%`;$('#narration').textContent=e.narration[state.locale];$('#stageSelect').value=e.stage;const item=document.createElement('div');item.className='timeline-event';item.innerHTML=`<strong>${esc(e.agent_id)}</strong><span>${esc(e.action[state.locale])}</span><span>${e.offset_seconds}s · ${esc(statusText(e.case_status))}</span>`;$('#timeline').append(item);$('#timeline').scrollLeft=$('#timeline').scrollWidth;$('#graphNodes').innerHTML=e.graph_nodes.map(n=>`<span class="graph-node lit">${esc(n.id)}</span>`).join('');setDemoStatus('playing')}else if(msg.type==='demo_completed')setDemoStatus('completed');else if(msg.type==='demo_control')setDemoStatus(msg.session.state)}
function connectDemo(){const proto=location.protocol==='https:'?'wss':'ws';const ws=new WebSocket(`${proto}://${location.host}/api/ws/demo`);ws.onmessage=e=>handleDemoEvent(JSON.parse(e.data));ws.onclose=()=>setTimeout(connectDemo,1500)}

async function loadCases(){const search=encodeURIComponent($('#caseSearch')?.value||'');const d=await api(`/pipeline/cases?size=50&search=${search}`);state.cache.cases=d.items;$('#casesTable').innerHTML=table([t('cases.id'),t('cases.customer'),t('cases.scenario'),t('cases.status'),t('cases.risk'),t('cases.confidence'),''],d.items.map(c=>[td(`<b>${esc(c.id)}</b>`),td(esc(c.customer_id)),td(esc(codeText(c.scenario))),td(badge(statusText(c.status),c.risk_score>=80?'red':'')),td(c.risk_score),td(`${fmtNum(c.confidence*100)}%`),td(`<button onclick="caseDetails('${esc(c.id)}')">${esc(t('actions.details'))}</button> <button onclick="digitalTwin('${esc(c.id)}')">${esc(t('actions.replay'))}</button>`) ]))}
async function caseDetails(id){const c=await api(`/pipeline/cases/${id}`);state.cache.selectedCase=id;const traces=c.traces.map(tr=>{const shap=(tr.output.shap||[]).map(x=>`<div class="shap-row"><span>${esc(x.feature)}</span><div class="shap-bar"><i style="width:${x.contribution*100}%"></i></div><b>${fmtNum(x.contribution*100)}%</b></div>`).join('');return `<div class="trace"><div class="trace-head"><b>${esc(tr.agent_id)}</b><span>${tr.duration_ms}ms · ${fmtNum(tr.confidence*100)}%</span></div><p>${esc(state.locale==='zh-CN'?tr.reasoning_zh:tr.reasoning_en)}</p><small>${esc(t('cases.model'))}: ${esc(tr.model_version)} · ${esc(t('agents.escalation'))}: ${esc(codeText(tr.escalation))}</small>${shap}</div>`}).join('');showModal(`${t('cases.id')}: ${id}`,`<div class="kpi-grid compact">${metric(t('cases.risk'),c.risk_score)}${metric(t('cases.confidence'),`${fmtNum(c.confidence*100)}%`)}${metric(t('cases.status'),statusText(c.status))}${metric(t('cases.recommendation'),codeText(c.ai_recommendation))}</div><h3>${esc(t('cases.evidence'))}</h3><pre>${esc(JSON.stringify(c.evidence,null,2))}</pre><h3>${esc(t('cases.traces'))}</h3>${traces}<h3>${esc(t('common.sar'))}</h3><p>${esc(c.sar?.[state.locale==='zh-CN'?'narrative_zh':'narrative_en']||'—')}</p>`)}

async function loadReview(){const d=await api('/review-queue');state.cache.review=d;$('#reviewPerformance').innerHTML=[metric(t('review.corrections'),d.performance.human_corrections_month),metric(t('review.challengers'),d.performance.challenger_rules_pending),metric(t('dashboard.acceptance'),`${d.performance.ai_recommendation_acceptance}%`),metric(t('dashboard.caseTime'),`${d.performance.average_review_minutes} min`)].join('');$('#reviewTable').innerHTML=table([t('cases.id'),t('cases.customer'),t('cases.risk'),t('review.sla'),t('cases.recommendation'),t('review.decision')],d.items.map(c=>[td(`<b>${esc(c.id)}</b>`),td(esc(state.locale==='zh-CN'?c.name_zh:c.name_en)),td(badge(c.risk_score,c.risk_score>=80?'red':'')),td(badge(c.sla_breached?statusText('BREACHED'):`${Math.max(0,Math.floor(c.sla_seconds_remaining/60))} min`,c.sla_breached?'red':'green')),td(esc(codeText(c.ai_recommendation))),td(`<button data-mutate onclick="openReview('${esc(c.id)}')">${esc(t('review.decision'))}</button>`) ]))}
function openReview(id){showModal(`${t('review.decision')} · ${id}`,`<form id="reviewForm" class="form-grid"><label><span>${esc(t('review.decision'))}</span><select name="decision"><option value="file">${esc(t('actions.file'))}</option><option value="approve">${esc(t('actions.approve'))}</option><option value="reject">${esc(t('actions.reject'))}</option><option value="escalate">${esc(t('actions.escalate'))}</option><option value="request_data">${esc(t('actions.requestData'))}</option></select></label><label><span>${esc(t('review.maker'))}</span><input name="maker" value="maker.li" required></label><label><span>${esc(t('review.checker'))}</span><input name="checker" value="checker.wang" required></label><label style="flex:1"><span>${esc(t('review.reason'))}</span><textarea name="reason" required>Evidence reviewed and regulatory rationale confirmed.</textarea></label><button class="primary" type="submit">${esc(t('actions.send'))}</button></form><div class="notice">${esc(t('review.fourEyes'))}</div>`);$('#reviewForm').onsubmit=async e=>{e.preventDefault();const body=Object.fromEntries(new FormData(e.target));await api(`/review-queue/${id}/decide`,{method:'POST',body:JSON.stringify(body)});$('#modal').close();toast(t('messages.success'));await Promise.all([loadReview(),loadDashboard()])}}

async function loadAgents(){const d=await api('/agents');state.cache.agents=d.items;$('#agentsTable').innerHTML=table([t('agents.name'),t('agents.autonomy'),t('agents.health'),t('agents.queue'),t('agents.threshold'),t('agents.sla'),''],d.items.map(a=>[td(`<b>${esc(a.id)}</b> ${esc(a.name[state.locale])}<br><small>${esc(a.duty[state.locale])}</small>`),td(badge(a.autonomy)),td(badge(statusText(a.status),'green')),td(a.queue_depth),td(`${fmtNum(a.confidence_threshold*100)}%`),td(`${a.sla_ms}ms`),td(`<button onclick="agentManual('${a.id}')">${esc(t('actions.manual'))}</button> <button data-mutate onclick="restartAgent('${a.id}')">${esc(t('actions.restart'))}</button>`) ]))}
async function agentManual(id){const a=await api(`/agents/${id}/manual`);showModal(`${a.id} · ${a.name[state.locale]}`,`<h3>${esc(t('agents.boundary'))}</h3><p>${esc(a.boundary.does[state.locale])}</p><p><b>${esc(a.boundary.never[state.locale])}</b></p><h3>${esc(t('agents.contract'))}</h3><pre>${esc(JSON.stringify(a.contract,null,2))}</pre><h3>${esc(t('agents.escalation'))}</h3><p>${esc(a.escalation[state.locale])}</p><h3>${esc(t('agents.fallback'))}</h3><p>${esc(a.fallback[state.locale])}</p><pre>${esc(JSON.stringify(a.model,null,2))}</pre>`)}
async function restartAgent(id){const d=await api(`/agents/${id}/restart`,{method:'POST'});toast(`${d.agent_id}: ${t('messages.success')}`);await loadAgents()}

async function loadLLM(){const [r,u]=await Promise.all([api('/llm/registry'),api('/llm/usage')]);state.cache.models=r.models;$('#llmSummary').innerHTML=[metric(t('llm.calls'),fmtNum(u.totals.calls)),metric(t('llm.tokens'),fmtNum(u.totals.tokens)),metric(t('llm.success'),`${u.totals.success_rate}%`),metric(t('llm.cost'),fmtMoney(u.totals.estimated_cost))].join('');$('#modelsTable').innerHTML=table([t('llm.model'),t('llm.provider'),t('llm.role'),t('llm.availability'),t('llm.versionPinned')],r.models.map(m=>[td(`<b>${esc(m.display_name)}</b>`),td(esc(m.provider)),td(badge(codeText(m.role))),td(`${m.availability}%`),td(esc(m.version))]));$('#usageTable').innerHTML=table([t('agents.name'),t('llm.model'),t('llm.calls'),t('llm.tokens'),t('llm.latency'),t('llm.success'),t('llm.cost')],u.by_agent.map(x=>[td(esc(x.agent_id)),td(esc(x.display_name)),td(fmtNum(x.calls)),td(fmtNum(x.tokens)),td(`${x.p50_ms}/${x.p95_ms}ms`),td(`${x.success_rate}%`),td(fmtMoney(x.estimated_cost))]));$('#failoverLog').textContent=JSON.stringify({failovers:u.failovers,drift:u.drift,heartbeat:u.heartbeat},null,2)}
async function switchModel(){if(!state.cache.models)await loadLLM();const target=state.cache.models.find(m=>m.id!=='deepseek-v3')||state.cache.models[0];const d=await api('/llm/switch',{method:'POST',body:JSON.stringify({model_id:target.id,maker:'ops.maker',checker:'risk.checker'})});toast(t('messages.modelSwitched'));await loadLLM()}
async function chaosDrill(){const d=await api('/llm/chaos-drill',{method:'POST'});toast(t('messages.chaosComplete'));showModal(t('actions.chaos'),`<pre>${esc(JSON.stringify(d,null,2))}</pre>`);await loadLLM()}
function exportUsage(){location.href='/api/llm/usage/export'}

async function loadIntegrations(){const d=await api('/integrations');$('#integrationsTable').innerHTML=table([t('integrations.name'),t('integrations.direction'),t('integrations.protocol'),t('integrations.status'),t('integrations.lastSync'),t('integrations.throughput'),''],d.items.map(i=>[td(`<b>${esc(state.locale==='zh-CN'?i.name_zh:i.name_en)}</b>${i.authorized_write?`<br><small>${esc(t('integrations.authorized'))}</small>`:''}`),td(esc(statusText(i.direction))),td(esc(i.protocol)),td(badge(statusText(i.status),i.status)),td(fmtDate(i.last_sync)),td(fmtNum(i.throughput)),td(`<button onclick="testIntegration('${i.id}')">${esc(t('actions.test'))}</button> <button onclick="integrationDocs('${i.id}')">${esc(t('actions.docs'))}</button>`)]))}
async function testIntegration(id){const d=await api(`/integrations/${id}/test`,{method:'POST'});showModal(t('actions.test'),`<pre>${esc(JSON.stringify(d,null,2))}</pre>`);await loadIntegrations()}
async function integrationDocs(id){const d=await api(`/integrations/${id}/docs`);showModal(`${t('actions.docs')} · ${d.name[state.locale]}`,`<h3>${esc(t('integrations.fields'))}</h3>${table([t('common.field'),t('common.type'),t('common.required'),t('common.description')],d.fields.map(f=>[td(esc(f.name)),td(esc(f.type)),td(esc(f.required)),td(esc(state.locale==='zh-CN'?f.description_zh:f.description_en))]))}<pre>${esc(JSON.stringify(d.examples,null,2))}</pre>`)}

async function loadDeployment(){const d=await api('/deployment-targets');$('#deploymentModes').innerHTML=d.modes.map(m=>`<div class="card"><h2>${esc(state.locale==='zh-CN'?m.name_zh:m.name_en)}</h2><p>${esc(t('deployment.leadTime'))}: <b>${esc(m.lead_time)}</b></p><p>${esc(t('deployment.intrusive'))}: ${esc(m.intrusiveness)}</p><p>${esc(t('deployment.realtime'))}: ${esc(m.realtime)}</p><small>${esc(m.fit)}</small></div>`).join('');$('#deploymentTable').innerHTML=table([t('deployment.core'),t('deployment.overlay'),t('deployment.api'),t('deployment.batch')],d.cores.map(c=>[td(`<b>${esc(c.vendor)}</b><br>${esc(c.product)}`),td(c.overlay?'✓':'—'),td(c.api?'✓':'—'),td(c.batch?'✓':'—')]));$('#hardware').innerHTML=`<h2>${esc(t('deployment.hardware'))}</h2><pre>${esc(JSON.stringify(d.hardware,null,2))}</pre>`}

async function loadInnovation(){const [g,c]=await Promise.all([api('/governance'),api('/typology/candidates')]);state.cache.typology=c.items;$('#federated').innerHTML=`<pre>${esc(JSON.stringify(g.federated_learning,null,2))}</pre>`;$('#makerChecker').innerHTML=`<pre>${esc(JSON.stringify(g.maker_checker,null,2))}</pre>`;$('#explainability').innerHTML=`<pre>${esc(JSON.stringify(g.explainability,null,2))}</pre>`;$('#typologyTable').innerHTML=table([t('cases.id'),t('cases.scenario'),t('common.hitRate'),t('common.falsePositiveRate'),t('cases.status'),''],c.items.map(x=>[td(x.id),td(esc(state.locale==='zh-CN'?x.name_zh:x.name_en)),td(`${x.hit_rate*100}%`),td(`${x.false_positive_rate*100}%`),td(badge(statusText(x.status))),td(`<button data-mutate onclick="approveRule('${x.id}')">${esc(t('actions.approveRule'))}</button>`)]))}
async function privacyGuard(){const d=await api('/privacy/sample',{method:'POST',body:JSON.stringify({})});$('#privacyResult').innerHTML=`<p><b>${esc(t('innovation.before'))}:</b> ${esc(d.before)}</p><p><b>${esc(t('innovation.masked'))}:</b> ${esc(d.masked_for_llm)}</p><p><b>${esc(t('innovation.restored'))}:</b> ${esc(d.restored_after_llm)}</p>`}
async function digitalTwin(id){const caseId=id||state.cache.selectedCase||state.cache.cases?.[0]?.id||'CASE-0001';const d=await api(`/digital-twin/${caseId}`);$('#twinResult')&&($('#twinResult').innerHTML=`<pre>${esc(JSON.stringify(d,null,2))}</pre>`);if(!$('#panel-innovation').classList.contains('active'))showModal(t('innovation.digitalTwin'),`<pre>${esc(JSON.stringify(d,null,2))}</pre>`)}
async function redTeam(){const d=await api('/redteam/inject',{method:'POST'});$('#redteamResult').innerHTML=`<pre>${esc(JSON.stringify(d,null,2))}</pre>`;toast(t('messages.success'))}
async function approveRule(id){const d=await api(`/typology/${id}/approve`,{method:'POST',body:JSON.stringify({maker:'rule.maker',checker:'risk.committee'})});toast(t('messages.success'));await loadInnovation()}

async function loadAudit(verify=false){const d=await api(`/audit/log?verify=${verify}&limit=200`);if(d.verification){$('#auditVerification').innerHTML=d.verification.valid?`<b>✓ ${esc(t('audit.valid'))}</b> · ${esc(t('audit.checked'))}: ${d.verification.checked}`:`<b>✕ ${esc(t('audit.invalid'))}</b> · ${d.verification.broken_at}`;$('#auditVerification').style.borderColor=d.verification.valid?'#8cc9aa':'#e5a9ae'}$('#auditTable').innerHTML=table([t('audit.sequence'),t('audit.time'),t('audit.actor'),t('audit.action'),t('audit.entity'),t('audit.hash')],d.items.map(x=>[td(x.sequence),td(fmtDate(x.timestamp)),td(esc(x.actor)),td(esc(codeText(x.action))),td(`${esc(codeText(x.entity_type))} · ${esc(x.entity_id)}`),td(`<code>${esc(x.record_hash.slice(0,16))}…</code>`)]))}
async function verifyAudit(){await loadAudit(true);toast(t('messages.success'))}
async function reseedData(){if(!confirm(t('messages.confirmReseed')))return;const d=await api('/admin/reseed',{method:'POST'});toast(`${t('messages.success')}: ${fmtNum(d.counts.transactions)}`);await Promise.all([loadAudit(true),loadDashboard()])}

async function ingestSubmit(e){e.preventDefault();const raw=Object.fromEntries(new FormData(e.target));raw.amount=Number(raw.amount);const d=await api('/pipeline/ingest',{method:'POST',body:JSON.stringify(raw)});toast(`${t('messages.success')}: ${d.id}`);await loadCases();caseDetails(d.id)}
async function loadPanel(name){state.panel=name;$$('.panel').forEach(x=>x.classList.toggle('active',x.id===`panel-${name}`));$$('.nav-item').forEach(x=>x.classList.toggle('active',x.dataset.panel===name));const fn={dashboard:async()=>Promise.all([loadDashboard(),loadAICases()]),demo:loadScenarios,cases:loadCases,review:loadReview,agents:loadAgents,llm:loadLLM,integrations:loadIntegrations,deployment:loadDeployment,innovation:loadInnovation,audit:()=>loadAudit(true)}[name];if(fn)try{await fn()}catch(e){toast(e.message,true)}}
const actions={loadDashboard,loadCases,loadReview,loadAgents,loadIntegrations,startDemo,demoPause:()=>demoControl('pause'),demoResume:()=>demoControl('resume'),demoStep:()=>demoControl('step'),demoStop:()=>demoControl('stop'),demoJump:()=>demoControl('jump'),switchModel,chaosDrill,exportUsage,privacyGuard,digitalTwin,redTeam,verifyAudit,reseed:reseedData};
document.addEventListener('click',e=>{const nav=e.target.closest('[data-panel]');if(nav){if(state.regulator&&['dashboard','demo','cases','integrations','deployment'].includes(nav.dataset.panel))return;loadPanel(nav.dataset.panel)}const act=e.target.closest('[data-action]')?.dataset.action;if(act&&actions[act])actions[act]().catch(err=>toast(err.message,true))});
document.addEventListener('click',e=>{const trigger=e.target.closest('[data-ai-generate]');if(trigger)runAIGeneration(trigger.dataset.aiGenerate)});
$('#languageToggle').onclick=()=>setLocale(state.locale==='zh-CN'?'en-US':'zh-CN');
$('#regulatorToggle').onclick=()=>{state.regulator=!state.regulator;document.body.classList.toggle('regulator-mode',state.regulator);$('#regulatorToggle').textContent=t(state.regulator?'app.operator':'app.regulator');if(state.regulator)loadPanel('audit')};
$('#modalClose').onclick=()=>$('#modal').close();$('#ingestForm').onsubmit=e=>ingestSubmit(e).catch(err=>toast(err.message,true));$('#caseSearch').oninput=()=>{clearTimeout(state.searchTimer);state.searchTimer=setTimeout(loadCases,250)};
window.caseDetails=caseDetails;window.digitalTwin=digitalTwin;window.openReview=openReview;window.agentManual=agentManual;window.restartAgent=restartAgent;window.testIntegration=testIntegration;window.integrationDocs=integrationDocs;window.approveRule=approveRule;

(async()=>{try{await setLocale('zh-CN');connectDemo();await loadPanel('dashboard');const requested=new URLSearchParams(location.search).get('ai');if(requested&&$('#aiCaseSelect'))runAIGeneration(requested)}catch(e){toast(e.message,true)}})();
