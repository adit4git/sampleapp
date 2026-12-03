import os
D='/tmp/claude-0/-home-claude/7a0e9aab-7ef3-55fb-8463-cf167b341084/scratchpad/v2/src/'
CSS='''<style>
:root{--ink:#1d1b26;--muted:#6f6c7d;--line:#d9d6e3;--box:#f8f7fb;--band:#efedf4;
--amber-bg:#fbf0dc;--amber-ln:#c08a2e;--moss-bg:#e6f1e6;--moss-ln:#4f8a5b;--plum-bg:#f8e9ef;--plum-ln:#8a2c5a;--sky-bg:#e8eef8;--sky-ln:#4a6fa5;
--mono:"DejaVu Sans Mono","Menlo","Consolas",monospace;--sans:"Inter","Helvetica Neue","Arial",sans-serif}
*{box-sizing:border-box;margin:0;padding:0}
body{background:#fff;color:var(--ink);font-family:var(--sans);width:WIDTHpx;padding:22px 30px 26px}
.lbl{font-family:var(--mono);font-size:13px;letter-spacing:.14em;color:var(--muted);text-transform:uppercase;margin:4px 0 10px}
.row{display:grid;gap:12px;margin-bottom:12px}
.c2{grid-template-columns:repeat(2,1fr)}.c3{grid-template-columns:repeat(3,1fr)}.c4{grid-template-columns:repeat(4,1fr)}.c5{grid-template-columns:repeat(5,1fr)}.c6{grid-template-columns:repeat(6,1fr)}.c7{grid-template-columns:repeat(7,1fr)}
.box{background:var(--box);border:1.5px solid var(--line);border-radius:8px;padding:12px 14px 11px}
.box b{display:block;font-size:16px;font-weight:600;margin-bottom:5px}
.box b i{font-style:normal;font-family:var(--mono);font-size:10.5px;color:var(--muted);border:1px solid var(--line);border-radius:4px;padding:0 5px;margin-left:6px;vertical-align:2px;font-weight:400}
.box span{display:block;font-family:var(--mono);font-size:12px;color:var(--muted);line-height:1.5}
.box span u{text-decoration:none;color:var(--ink);font-weight:600}
.sm b{font-size:14.5px}.sm span{font-size:11.5px}
.amber{background:var(--amber-bg);border-color:var(--amber-ln)}.moss{background:var(--moss-bg);border-color:var(--moss-ln)}
.plum{background:var(--plum-bg);border-color:var(--plum-ln)}.sky{background:var(--sky-bg);border-color:var(--sky-ln)}
.ext{border-style:dashed;background:#fff}.pend{border-style:dashed}
.band{background:var(--band);border:1.5px solid var(--line);border-radius:8px;padding:14px 22px;display:flex;align-items:center;gap:18px;margin-bottom:12px}
.band.plum{background:var(--plum-bg);border-color:var(--plum-ln)}.band.moss{background:var(--moss-bg);border-color:var(--moss-ln)}
.band .t{font-size:16.5px;font-weight:600;white-space:nowrap}.band .s{font-family:var(--mono);font-size:12.5px;color:var(--muted)}.band .grow{flex:1}
.arrow{height:28px;display:flex;justify-content:center;margin:-2px 0 8px}
.store{border:1.5px solid var(--line);border-radius:10px;padding:13px 15px 4px;margin-bottom:10px;background:#fcfbfd}
.store h2{font-size:17px;font-weight:650;margin-bottom:2px}.store .sub{font-family:var(--mono);font-size:12px;color:var(--muted);margin-bottom:9px}
.flow{display:grid;gap:0;align-items:stretch}
.stage{display:flex;flex-direction:column;gap:8px}
.harrow{display:flex;align-items:center;justify-content:center;font-family:var(--mono);color:var(--muted);font-size:22px}
.note{font-family:var(--mono);font-size:12.5px;color:var(--muted);margin-top:12px;line-height:1.6}
.cap{font-family:var(--mono);font-size:15.5px;color:var(--muted);margin-top:14px}
.num{font-style:normal;display:inline-block;min-width:24px;height:24px;border-radius:12px;background:#1d1b26;color:#fff;font-family:var(--mono);font-size:12px;text-align:center;line-height:24px;margin-right:8px}
</style>'''
A='<div class="arrow"><svg width="14" height="28"><line x1="7" y1="0" x2="7" y2="20" stroke="#c9c5d6" stroke-width="2"/><path d="M1 18 L7 27 L13 18 Z" fill="#c9c5d6"/></svg></div>'
def page(name,title,width,body):
    open(D+name+'.html','w').write(f'<!doctype html><html><head><meta charset="utf-8"><title>{title}</title>{CSS.replace("WIDTH",str(width))}</head><body>{body}</body></html>')

# 1 layers v2
page('v2-1-layers','Atlas layers v2',1600,f'''
<div class="lbl">1 · Advisor experience — React SPA</div>
<div class="row c6">
 <div class="box sm"><b>Book view</b><span>heat map · ranked work</span></div>
 <div class="box sm pend"><b>Action center</b><span>grouped actions · pending Q8</span></div>
 <div class="box sm"><b>Client page</b><span>figures · opportunities · evidence · draft</span></div>
 <div class="box sm"><b>Advisory workflow</b><span>state-driven steps · proposal</span></div>
 <div class="box sm"><b>Ask Atlas</b><span>chat on every screen</span></div>
 <div class="box sm"><b>Under the hood</b><span>transparency view</span></div>
</div>
{A}
<div class="band"><div class="t">2 · Identity and edge</div><div class="s grow">identity provider · OIDC + PKCE · backend-for-frontend or sender-constrained tokens (PL2) · gateways validate token, client ID, rate limits</div></div>
{A}
<div class="lbl">3 · Execution paths — separate capacity, one agent definition (PL1)</div>
<div class="row c3">
 <div class="box sky"><b>Deterministic action path</b><span>screens and workflow steps · no model · independent capacity · works when the runtime is down</span></div>
 <div class="box plum"><b>Ask Atlas agent — chat</b><span>one loop · skills on demand · tools · typed facts · claim validation · model: chat tier</span></div>
 <div class="box plum"><b>Ask Atlas agent — batch</b><span>after activation · citation prefetch · meeting-prep drafts · model: drafting tier</span></div>
</div>
{A}
<div class="band plum"><div class="t">4 · Shared enforcement</div><div class="s grow">current entitlements · calculation context binding · PII guard on every model call · audit and supervisory record · same checks for REST and MCP</div></div>
{A}
<div class="lbl">5 · Domain services — one library each, REST and MCP front doors</div>
<div class="row c5">
 <div class="box sky"><b>Client data</b><span>serving snapshot + live work-item state merged at read time</span></div>
 <div class="box moss"><b>Advice engine</b><span>qualification · eligibility · strategies · transition · fees</span></div>
 <div class="box plum"><b>Workflow</b><span>state machine · confirmation service · approvals · proposals</span></div>
 <div class="box amber"><b>Program documents</b><span>immutable versions · current by default</span></div>
 <div class="box ext"><b>CIO research service</b><span>other team · A2A or MCP · content classes</span></div>
</div>
{A}
<div class="lbl">6 · Data</div>
<div class="row c6">
 <div class="box moss sm"><b>Serving store<i>MongoDB</i></b><span>activated collection sets · manifest · per-collection keys</span></div>
 <div class="box sm"><b>Detail store</b><span>full lots · restrictions · exceptions for calculations</span></div>
 <div class="box plum sm"><b>Operational store<i>MongoDB</i></b><span>work items · workflow state · confirmations · approvals · supervisory records</span></div>
 <div class="box sm"><b>Lakehouse</b><span>raw · account and household facts · features · rules · gold</span></div>
 <div class="box amber sm"><b>Program rules and documents</b><span>effective-dated · released versions</span></div>
 <div class="box sm"><b>Systems of record</b><span>nightly extracts · current entitlements</span></div>
</div>
<div class="note">Screens never wait on the agent runtime or the model. Chat and batch use the same domain services through the same enforcement. Every figure carries its calculation context.</div>
<div class="cap">Fig. 1 — Layers (v2). Blue: deterministic reads · green: calculations and published data · plum: agent, enforcement and writes · amber: program rules · dashed: pending a decision or owned by another team.</div>''')

# 2 decision model
page('v2-2-decision-model','Decision model',1600,f'''
<div class="flow" style="grid-template-columns:1fr 40px 1fr 40px 1fr 40px 1fr">
 <div class="stage"><div class="box sky"><b>1 · Discover</b><span>nightly · deterministic · every household</span></div>
   <div class="box sm"><b>Atomic signals</b><span>concentration · cash · drift · maturing · downgrades · harvest · basis · gains · benchmark · house view · programs · meetings</span></div>
   <div class="box sm"><b>Outputs</b><span>flag · amount at stake · assets evaluated · evidence · completeness · lifecycle state</span></div></div>
 <div class="harrow">→</div>
 <div class="stage"><div class="box moss"><b>2 · Qualify</b><span>advice engine · deterministic · business-owned criteria (Q1)</span></div>
   <div class="box sm"><b>Checks</b><span>relevant to convertible assets · eligibility (4-valued) · restrictions · conversion economics as facts · objectives</span></div>
   <div class="box sm"><b>Outcomes</b><span>candidate · qualified · conditional · not appropriate · unknown — each with reasons</span></div></div>
 <div class="harrow">→</div>
 <div class="stage"><div class="box plum"><b>3 · Decide</b><span>advisor · guided workflow + Ask Atlas</span></div>
   <div class="box sm"><b>Support</b><span>compare alternatives · strategy · transition plan · fees · cited explanations</span></div>
   <div class="box sm"><b>State machine</b><span>upstream change invalidates downstream calculations and confirmations</span></div></div>
 <div class="harrow">→</div>
 <div class="stage"><div class="box amber"><b>4 · Approve and submit</b><span>server-controlled</span></div>
   <div class="box sm"><b>Events</b><span>advisor confirmation · specialist · supervisor (Q16) · client signature · downstream submission</span></div>
   <div class="box sm"><b>Record</b><span>supervisory record with full calculation context</span></div></div>
</div>
<div class="note">Discovery finds where to look; qualification decides whether it is worth the client's while; the advisor decides; approvals are recorded by the server. Prioritization (materiality, urgency, actionability, confidence, relevance — Q7) ranks qualified work; the model never decides priority.</div>
<div class="cap">Fig. 2 — Decision model: discovery is not a recommendation.</div>''')

# 3 data model v2
T=lambda name,tag,keys,rest,cls='': f'<div class="box sm {cls}"><b>{name}{"<i>"+tag+"</i>" if tag else ""}</b><span><u>{keys}</u>{" · "+rest if rest else ""}</span></div>'
page('v2-3-data-model','Data model v2',1720,f'''
<div class="store"><h2>Lakehouse — nightly snapshot, partitioned by snapshot and bucketed by household</h2><div class="sub">raw kept unedited · analytics, backtests and replay read here</div>
<div class="lbl">Raw and conformed</div>
<div class="row c6">
 {T('raw_*','append-only','_load_id','source rows · _row_hash')}
 {T('quarantine','','record_key','reason · value')}
 {T('dim_household','','snapshot, household_id','advisor · risk profile · taxable · qualified · mandate_id')}
 {T('dim_account','','snapshot, account_id','household · type · registration · taxable · programs · restrictions')}
 {T('dim_security','','snapshot, security_id','kind · classes · maturity · rating scale position')}
 {T('dim_mandate','new','mandate_id','effective targets per account or household (Q4)','pend')}
</div>
<div class="lbl">Program rules — released versions (draft → approved → scheduled → effective → retired)</div>
<div class="row c7">
 {T('dim_program','','program_id','min · taxable · qualified · disclosures','amber')}
 {T('dim_program_guideline','','guideline_id','check · expected · blocks · owner · source doc + section','amber')}
 {T('dim_fee_schedule','','schedule_id, tier','tier_from · tier_to · rate','amber')}
 {T('dim_fee_exception','','exception_id','scope · precedence · rate · approver · expiry','amber')}
 {T('dim_strategy','','strategy_id','min · fee · taxable · qualified','amber')}
 {T('dim_product_eligibility','','security, program','status · reason','amber')}
 {T('program_document_version','new','doc_id, version','immutable · section index','amber')}
</div>
<div class="lbl">Facts and features — account level added</div>
<div class="row c6">
 {T('fact_account_position','new','snapshot, account, security','authoritative qty and value · restrictions','sky')}
 {T('fact_lot','','snapshot, lot_id','account · qty · value · cost · term · no_basis','')}
 {T('fact_household_position','MV','snapshot, household, security','exposure (direct + look-through, one definition)','')}
 {T('fact_activity','','snapshot, household, account type','trades · commissions · average balance','')}
 {T('account_features','new','snapshot, account_id','convertible value · eligibility inputs · cost today','sky')}
 {T('household_features','MV','snapshot, household_id','exposure share · drift vs mandate · unrealized_loss_amount · cio_misalignment · completeness','plum')}
</div>
<div class="lbl">Rules, checks and gold</div>
<div class="row c6">
 {T('rule_registry','','rule_id, version','level · restricted expression · evidence template · category · owner')}
 {T('policy_release','new','release_id','status · approvals · effective · rollback of whole release')}
 {T('program_check','','snapshot, household/account, guideline','eligible · ineligible · conditional · unknown · measured · expected · blocks','amber')}
 {T('opportunity','','snapshot, household, rule','amount at stake · assets evaluated · lifecycle · completeness · rank dimensions','moss')}
 {T('qualification','new','snapshot, household, program','candidate · qualified · conditional · not appropriate · unknown · economics facts','moss')}
 {T('opportunity_evidence','','snapshot, household, rule, ref','typed facts with fact_id','moss')}
</div></div>
{A}
<div class="row" style="grid-template-columns:1.25fr 1fr .5fr">
 <div class="store"><h2>Serving store — MongoDB cluster 1</h2><div class="sub">staged → validated → manifest → atomic activation of the whole set · previous set kept</div>
  <div class="row c4">
   {T('household','','household_id','features · program status · opportunities · top evidence','moss')}
   {T('book','','advisor or team','summary · ranked work','moss')}
   {T('evidence / detail','','household, rule','typed facts · display cap only','moss')}
   {T('serving_manifest','new','snapshot_id','collections · counts · checksums · status','')}
  </div><div class="row c3">
   {T('household_draft','','household, snapshot, type','context · validity · supersession','sky')}
   {T('cio_citation_cache','','topic, citation, version','class · audience · validity · withdrawn','sky')}
   {T('detail store','','account, lot','full inventory for calculations (option to measure)','pend')}
  </div></div>
 <div class="store"><h2>Operational store — MongoDB cluster 2</h2><div class="sub">live state · majority writes · tokens, not names</div>
  <div class="row c3">
   {T('work_items','','advisor, household, rule','dismissed · snoozed · in progress · notes','plum')}
   {T('workflow_state','new','workflow_id','state · revision · context','plum')}
   {T('confirmations','new','confirmation_id','single-use · bound to content hash','plum')}
  </div><div class="row c3">
   {T('approvals','new','approval_id','type · actor · time','plum')}
   {T('supervisory_records','new','record_id','immutable · full context','plum')}
   {T('sessions · traces','','id','tokens · tools · checks','plum')}
  </div></div>
 <div class="store ext"><h2>Other team</h2><div class="sub">A2A or MCP</div>{T('CIO research service','','','citations · summaries · content classes · withdrawal notices','ext')}</div>
</div>
<div class="note">Every calculation result carries calculation_context: snapshot · policy release · program rules version · rule registry version · engine version · workflow revision · scenario · source manifest.</div>
<div class="cap">Fig. 3 — Data model (v2). Blue: new account-level and drafting data · amber: program rules · green: published · plum: live state · dashed: pending decision or other team. Bold fields are keys.</div>''')

# 4 nightly flow
S=lambda n,t,s,cls='': f'<div class="box sm {cls}"><b><em class="num">{n}</em>{t}</b><span>{s}</span></div>'
page('v2-4-nightly','Nightly flow v2',1600,f'''
<div class="lbl">Build — lakehouse, no model</div>
<div class="row c4">
 {S(1,'Load and reconcile','account positions are the valuation source · lots reconciled per asset type · quarantine')}
 {S(2,'Facts and features','account and household facts · one exposure definition · completeness per input feed')}
 {S(3,'Discover','registry rules in one pass · applicability filters · evidence templates · lifecycle: resolved · no longer eligible · data unavailable · not evaluable')}
 {S(4,'Qualify candidates','advice engine library · eligibility four-valued · economics as facts · outcome with reasons','moss')}
</div>
{A}
<div class="band"><div class="t"><em class="num">5</em>Quality gates</div><div class="s grow">totals per advisor and bucket · coverage · fee tiers contiguous · eligibility coverage · rule counts vs backtest · sample households · completeness thresholds</div></div>
{A}
<div class="lbl">Publish — serving store</div>
<div class="row c4">
 {S(6,'Stage','write a new collection set · build indexes after load')}
 {S(7,'Validate serving','counts · values · index presence · sample reads vs lakehouse')}
 {S(8,'Manifest ready','collections · counts · checksums · versions')}
 {S(9,'Activate atomically','alias flips for the whole set · previous set kept for rollback and in-flight requests','moss')}
</div>
{A}
<div class="lbl">After activation — never delays go-live</div>
<div class="row c3">
 {S(10,'CIO prefetch','once per topic · cache with content class, validity, withdrawal','sky')}
 {S(11,'Drafts','templates for explanations · model only for meeting prep (Q12) · typed facts · claim and citation validation','sky')}
 {S(12,'Live state at read time','work items merged by the client data service · dismissals show immediately','plum')}
</div>
<div class="note">If any gate or the serving validation fails, nothing activates: yesterday's complete set stays live and the team is alerted. A missing feed makes affected flags "data unavailable", never "resolved".</div>
<div class="cap">Fig. 4 — Nightly flow (v2).</div>''')
print('ok')

ST=lambda n,t,s,cls='': f'<div class="box sm {cls}"><b><em class="num">{n}</em>{t}</b><span>{s}</span></div>'
H='<div class="harrow">→</div>'
page('v2-5-workflow','Advisory workflow states',1600,f'''
<div class="lbl">Brokerage → Advisory workflow — states owned by the workflow service</div>
<div class="flow" style="grid-template-columns:1fr 34px 1fr 34px 1fr 34px 1fr 34px 1fr">
 {ST(1,'Qualified','qualification outcome = qualified · reasons recorded','moss')}{H}
 {ST(2,'Eligibility reviewed','guidelines: eligible / ineligible / conditional / unknown')}{H}
 {ST(3,'Strategy selected','minimums · restrictions · overlay combinations checked')}{H}
 {ST(4,'Plan calculated','transition schedule · fees · alternatives · calculation context')}{H}
 {ST(5,'Proposal prepared','content hash · revision · disclosures from templates')}
</div>
<div class="arrow" style="margin-top:8px">↓</div>
<div class="flow" style="grid-template-columns:1fr 34px 1fr 34px 1fr 34px 1fr 34px 1fr">
 {ST(6,'Advisor confirmed','server-issued, single-use, bound to the content hash','amber')}{H}
 {ST(7,'Approvals complete','specialist or supervisor where required (Q16)','amber')}{H}
 {ST(8,'Revalidated','entitlements now · versions in force · content unchanged','amber')}{H}
 {ST(9,'Submitted','downstream proposal system','amber')}{H}
 {ST(10,'Client signed','supervisory record closed','moss')}
</div>
<div class="lbl" style="margin-top:16px">Side states</div>
<div class="row c3">
 <div class="box sm"><b>Conditional</b><span>from 2 when a condition is open (owner named: Operations, Compliance, Advisor) · back to 2 when resolved</span></div>
 <div class="box sm"><b>Unknown</b><span>from 2 when an input is missing · back to 2 when data arrives · never treated as a pass</span></div>
 <div class="box sm"><b>Not appropriate</b><span>from 1 or 2 · ineligible, or the business criteria are not met (Q1) · closed with reasons</span></div>
</div>
<div class="lbl">Invalidation — a change sends the workflow back and voids everything after it</div>
<div class="row c4">
 <div class="box sm plum"><b>Strategy changed</b><span>back to 3 · plan, proposal, confirmation, approvals void</span></div>
 <div class="box sm plum"><b>Budget or option changed</b><span>back to 4 · proposal, confirmation, approvals void</span></div>
 <div class="box sm plum"><b>Policy or program rules release takes effect</b><span>back to 2 for revalidation (default; Q10 may refine)</span></div>
 <div class="box sm plum"><b>Entitlement lost or data changed materially</b><span>blocked until revalidated · nothing submits on stale state</span></div>
</div>
<div class="note">The agent can move the workflow forward only through allowed transitions and can prepare a proposal; it can never confirm, approve or submit. Each state change records the calculation context and the workflow revision.</div>
<div class="cap">Fig. 5 — Advisory workflow state machine.</div>''')
print('ok2')

B=lambda t,s,cls='': f'<div class="box sm {cls}"><b>{t}</b><span>{s}</span></div>'
def AR(label=''):
    return f'<div class="arrow" style="height:auto;align-items:center;gap:10px;font-family:var(--mono);font-size:12px;color:var(--muted)"><svg width="14" height="26"><line x1="7" y1="0" x2="7" y2="18" stroke="#c9c5d6" stroke-width="2"/><path d="M1 16 L7 25 L13 16 Z" fill="#c9c5d6"/></svg>{label}</div>'
page('v2-0-data-flow','Data stores and flow',1600,f'''
<div class="lbl">Sources</div>
<div class="row" style="grid-template-columns:2.2fr 1.4fr 1fr">
 {B('Systems of record','CRM · accounts · positions · tax lots · transactions · security master · ratings · compliance lists · targets and mandates · performance · entitlements')}
 {B('Program management feeds','programs · guidelines · fee schedules · exceptions · strategies · product eligibility · program documents','amber')}
 {B('CIO research service','other team · A2A or MCP · citations, summaries','ext')}
</div>
{AR('nightly extracts (≈02:00) · program releases when approved')}
<div class="store"><h2>Lakehouse — built nightly, kept per snapshot</h2><div class="sub">every table partitioned by snapshot and bucketed by household · replay, backtests and analytics read here</div>
 <div class="row c5">
  {B('1 · Raw','raw_* as delivered + load metadata · quarantine for unmapped records')}
  {B('2 · Conformed','household · account · security · advisor · mandate · program rules release (versioned)','')}
  {B('3 · Facts','account positions (value of record) · lots reconciled · household positions (exposure) · activity','sky')}
  {B('4 · Features and checks','account features · household features · program checks (4 outcomes)','plum')}
  {B('5 · Discover → qualify → gold','rule registry + policy release · opportunity · typed-fact evidence · qualification · book summary','moss')}
 </div>
</div>
{AR('quality gates → stage new collection set → validate → manifest → activate the whole set (previous kept)')}
<div class="lbl">Daytime stores</div>
<div class="row c3">
 {B('Serving store — MongoDB cluster 1','household · book · evidence · drafts · citation cache · serving manifest · read-mostly, replaced nightly','moss')}
 {B('Detail store','complete lots, restrictions, fee exceptions per account · read by calculations, never capped (V13)','')}
 {B('Operational store — MongoDB cluster 2','work items · workflows and events · proposals · confirmations · approvals · supervisory records · sessions · traces','plum')}
</div>
{AR('reads by key · live merge of work items · writes only through the workflow service')}
<div class="lbl">Readers and writers</div>
<div class="row c4">
 {B('Deterministic action path','screens and workflow steps · reads serving + detail + live state · writes via workflow','sky')}
 {B('Ask Atlas agent — chat','same services · typed facts · model gets tokens only · writes traces','plum')}
 {B('Batch — after activation','CIO prefetch → citation cache · meeting-prep drafts → household_draft','plum')}
 {B('Supervision and analytics','replay from lakehouse snapshot + document versions + supervisory record · backtests','')}
</div>
<div class="note">Return flows: work items in the operational store feed the next night's lifecycle and are merged live at read time · supervisory records reference the snapshot, release versions and document versions they used · old supervisory records and traces are archived to the lakehouse · the model stores nothing (requirement to confirm with the model platform).</div>
<div class="cap">Fig. 6 — Data stores and flow. Blue: facts and deterministic reads · plum: features, agent and live state · green: published data · amber: program rules · dashed: other team.</div>''')
print('ok3')
