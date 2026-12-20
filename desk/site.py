"""Build docs/index.html, the live page, with the data inlined so it opens from a file or from GitHub Pages."""
from __future__ import annotations

import json

from . import data

PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CARF implementation desk</title>
<meta name="description" content="Three fictional clients getting ready for their first CARF and DAC8 filing. The plan, the confirmed mapping, the go-live gates and the weekly client note.">
<meta property="og:type" content="website"><meta property="og:title" content="CARF implementation desk">
<meta property="og:description" content="Three fictional clients getting ready for their first CARF and DAC8 filing. The plan, the confirmed mapping, the go-live gates and the weekly client note.">
<meta property="og:image" content="https://ferdinandozcc.github.io/carf-implementation-desk/preview.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{--bg:#F3F5F4;--card:#FFFFFF;--ink:#13212B;--muted:#56646F;--line:#D9DFDD;--brand:#0E5E59;--brand2:#D8ECE9;
--pass:#2E7D4F;--warn:#8A5A06;--fail:#B3261E;--failbg:#FBE9E7;--warnbg:#FBF1DC;--passbg:#E3F2E8;--blk:#4B5563;--blkbg:#E8EBEE}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 "IBM Plex Sans",system-ui,sans-serif}
a{color:var(--brand)}a:focus-visible,button:focus-visible{outline:3px solid #1B8F86;outline-offset:2px}
.wrap{max-width:1140px;margin:0 auto;padding:28px 20px 60px}
header h1{font-size:28px;line-height:1.2;margin:0 0 6px;font-weight:600;letter-spacing:-.01em}
header p{margin:0 0 6px;color:var(--muted);max-width:800px}
.fict{display:inline-block;margin-top:6px;font-size:13px;background:var(--brand2);color:var(--brand);padding:3px 10px;border-radius:12px}
h2{font-size:19px;margin:40px 0 4px;font-weight:600}h3{font-size:15px;margin:0 0 8px;font-weight:600}
.sub{color:var(--muted);margin:0 0 14px;max-width:800px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px}
.mono{font-family:"IBM Plex Mono",ui-monospace,monospace;font-size:13px}
.lane{display:grid;grid-template-columns:240px 1fr 150px;gap:16px;align-items:center;padding:16px 0;border-top:1px solid var(--line)}
.lane:first-child{border-top:0}.who b{display:block}.who span{display:block;color:var(--muted);font-size:13px}
.axis{position:relative;height:54px}.axis .base{position:absolute;left:0;right:0;top:26px;height:2px;background:var(--line)}
.axis .band{position:absolute;top:20px;height:14px;border-radius:7px;background:var(--brand2);border:1px solid #9CCBC5;min-width:10px}
.axis .mk{position:absolute;top:12px;width:2px;height:30px;background:var(--ink)}
.axis .mk.cut{background:#C68A1A}.axis .mk.dl{background:var(--fail)}.axis .mk.reg{background:var(--blk);width:2px;top:16px;height:22px}
.axis .lab{position:absolute;font-size:11.5px;color:var(--muted);transform:translateX(-50%);white-space:nowrap}
.axis .top{top:-4px}.axis .bot{top:40px}
.axis .blockedmsg{position:absolute;top:14px;left:0;font-size:13.5px;color:var(--blk)}
.pill{display:inline-block;font-weight:600;border-radius:8px;padding:5px 10px;font-size:13.5px}
.p-On{background:var(--passbg);color:var(--pass)}.p-At{background:var(--warnbg);color:var(--warn)}.p-Late{background:var(--failbg);color:var(--fail)}
.p-Blocked{background:var(--blkbg);color:var(--blk)}
.right{text-align:right}.right small{display:block;color:var(--muted);font-size:12px;margin-top:4px}
.legend{display:flex;gap:18px;flex-wrap:wrap;font-size:12.5px;color:var(--muted);margin-top:8px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}
.tabs{display:flex;gap:6px;margin:14px 0 0;flex-wrap:wrap}
.tabs button{font:inherit;border:1px solid var(--line);background:var(--card);padding:7px 14px;border-radius:8px;cursor:pointer}
.tabs button[aria-selected=true]{background:var(--ink);color:#fff;border-color:var(--ink)}
.jump{display:flex;gap:14px;flex-wrap:wrap;font-size:13.5px;margin:14px 0 4px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px}.full{margin-top:16px}
table{width:100%;border-collapse:collapse;font-size:14px}th{text-align:left;font-weight:500;color:var(--muted);font-size:12.5px;
border-bottom:1px solid var(--line);padding:6px 8px}td{padding:7px 8px;border-bottom:1px solid #EEF1F0;vertical-align:top}
.st{font-size:12px;font-weight:600;padding:2px 8px;border-radius:10px;white-space:nowrap}
.pass{background:var(--passbg);color:var(--pass)}.fail{background:var(--failbg);color:var(--fail)}.warn{background:var(--warnbg);color:var(--warn)}
.blocked{background:var(--blkbg);color:var(--blk)}
.note{white-space:pre-wrap;background:#FAFBFA;border:1px solid var(--line);border-radius:8px;padding:14px;font-size:14px}
.kv{display:flex;gap:26px;flex-wrap:wrap;margin:4px 0}.kv div span{display:block;color:var(--muted);font-size:12.5px}
.kv div b{font-size:19px;font-weight:600}
ul.plain{margin:6px 0 0;padding-left:18px}ul.plain li{margin:3px 0}.small{font-size:13px;color:var(--muted)}
.err{color:var(--fail)}.wrn{color:var(--warn)}
.ms{display:grid;grid-template-columns:110px 1fr;gap:4px 12px;font-size:14px}.ms .d{color:var(--muted)}.ms .done{color:var(--pass)}
.case{border-left:3px solid var(--brand);padding-left:14px;margin:14px 0}
.case ol{margin:6px 0;padding-left:20px}.case p{margin:4px 0}
footer{margin-top:48px;color:var(--muted);font-size:13px;border-top:1px solid var(--line);padding-top:16px}
@media (max-width:860px){.lane{grid-template-columns:1fr}.right{text-align:left}.grid2{grid-template-columns:1fr}}
</style></head><body><div class="wrap">
<header>
<h1>CARF implementation desk</h1>
<p>An implementation manager's desk for three crypto-asset service providers on their way to their first CARF and DAC8
filing: the plan and who owns what, the data requirements, the mapping of each client's files, what isn't reportable yet
and why, UAT, go-live gates, the weekly note, and what keeps coming back to the product team.</p>
<p>Code checks the data and computes every number. AI proposes the column mapping and drafts the note. A named person
confirms the mapping and approves the note.</p>
<span class="fict">Fictional clients and data. A portfolio piece by Ferdinando Zanardi, not affiliated with any vendor.</span>
</header>

<h2>Where each client stands</h2>
<p class="sub">From today to the filing deadline. The band is when the client is likely to be ready (50% to 85%), from the
client team's own pace on fixes and its users' pace on documents, plus the UAT cycles still to run.</p>
<div class="card" id="lanes"></div>
<div class="legend"><span><i style="background:var(--brand2);border:1px solid #9CCBC5"></i>Likely ready</span>
<span><i style="background:var(--blk)"></i>Regulatory milestone</span><span><i style="background:#C68A1A"></i>Cutoff, six weeks before the deadline</span>
<span><i style="background:var(--fail)"></i>Filing deadline</span></div>

<h2>One client</h2>
<div class="tabs" role="tablist" id="tabs"></div>
<div id="client"></div>

<h2>Debugging, case by case</h2>
<p class="sub">Before escalating, follow the finding to its cause. Each case is computed from the client's files
(<span class="mono">python -m desk trace</span>).</p>
<div class="card" id="traces"></div>

<h2>What I'd raise with product</h2>
<p class="sub">Only what shows up at more than one client, after checking what the platform already does.</p>
<div class="card"><table id="fb"></table></div>

<h2>How it works</h2>
<div class="grid2">
<div class="card"><h3>Code decides, AI drafts, a person signs</h3>
<ul class="plain"><li>Every number on this page is computed from the client's rows, with row ids as evidence.</li>
<li>A mapping the validator refuses stops everything downstream until a person corrects it. Nationality is never tax residence.</li>
<li>A confirmed mapping lapses when the client sends a new file layout.</li>
<li>A note can't be approved if a number or a date in it isn't in the data.</li>
<li>The coding agent that builds this repo can't confirm, approve, or edit the gates and deadlines either.</li></ul></div>
<div class="card"><h3>Run it</h3>
<div class="mono" style="line-height:1.8">pip install -e ".[dev]"<br>python -m desk report<br>python -m desk trace kestrel tx_unknown_owner<br>
python -m desk map kestrel --set owners.tax_residences=tax_country<br>python -m desk confirm kestrel "Your name, role"<br>python -m evals.run</div>
<p class="small" id="claudeinfo"></p></div></div>

<footer id="foot"></footer>
</div>
<script>
const D = __DATA__;
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const day = s => new Date(String(s).slice(0,10) + "T00:00:00Z").getTime();
const fmt = s => s ? new Date(String(s).slice(0,10) + "T00:00:00Z").toLocaleDateString("en-GB", {day:"numeric", month:"short", year:"numeric", timeZone:"UTC"}) : "";
const pct = p => p >= 96 ? "over 95%" : p <= 4 ? "under 5%" : p + "%";
const pill = s => `<span class="pill p-${s.split(" ")[0]}">${esc(s)}</span>`;
const C = Object.values(D.clients).sort((a, b) => a.deadline.date.localeCompare(b.deadline.date));
const t0 = day(D.today), t1 = Math.max(...C.map(c => day(c.deadline.date))) + 21*864e5;
const x = s => (100 * (day(s) - t0) / (t1 - t0)).toFixed(2);

$("#lanes").innerHTML = C.map(c => {
  const f = c.forecast, nm = c.next_milestone;
  const reg = c.plan.milestones.filter(m => m.regulatory && !m.done && m.name !== "First filing")
     .map(m => `<div class="mk reg" style="left:${x(m.date)}%" title="${esc(m.name)}"></div><span class="lab top" style="left:${x(m.date)}%">${esc(m.name)}</span>`).join("");
  const body = f ? `<div class="band" style="left:${x(f.ready_p50)}%;width:calc(${x(f.ready_p85) - x(f.ready_p50)}% + 2px)"></div>
     <span class="lab bot" style="left:${x(f.ready_p85)}%">ready ${fmt(f.ready_p85)}</span><div class="mk cut" style="left:${x(f.cutoff)}%"></div>`
   : `<span class="blockedmsg">Mapping refused: waiting for a person to correct it</span>`;
  return `<div class="lane"><div class="who"><b>${esc(c.name)}</b><span>${esc(c.kind)}, ${esc(c.deadline.regime)}</span>
   <span>Now: ${esc(c.plan.stage)}</span></div>
   <div class="axis" role="img" aria-label="${esc(c.name)}: ${f ? "likely ready " + fmt(f.ready_p50) + " to " + fmt(f.ready_p85) + ", " : ""}deadline ${fmt(c.deadline.date)}">
    <div class="base"></div>${reg}${body}<div class="mk dl" style="left:${x(c.deadline.date)}%"></div>
    <span class="lab ${reg ? "bot" : "top"}" style="left:${x(c.deadline.date)}%">due ${fmt(c.deadline.date)}</span></div>
   <div class="right">${pill(c.status)}<small>${f ? pct(f.prob_on_time_pct) + " likely by the cutoff" : "nothing measured yet"}</small>
   <small>Next: ${esc(nm ? nm.name : "")}, ${fmt(nm && nm.date)}</small></div></div>`;
}).join("");

function showClient(id) {
  const c = D.clients[id];
  document.querySelectorAll("#tabs button").forEach(b => b.setAttribute("aria-selected", b.dataset.id === id));
  const r = c.readiness, m = r.metrics, f = c.forecast, map = c.mapping, rq = c.requirements;
  const ms = c.plan.milestones.map(x => `<div class="d">${fmt(x.date)}</div><div class="${x.done ? "done" : ""}">${x.done ? "Done: " : ""}${esc(x.name)}${x.regulatory ? ' <span class="st blocked">REGULATORY</span>' : ""}</div>`).join("");
  const sh = rq.stakeholders.map(s => `<tr><td>${esc(s.role)}</td><td>${esc(s.side)}</td><td>${esc(s.owns)}</td></tr>`).join("");
  const ev = (c.events || []).map(e => `<p class="small"><b>${fmt(e.date)}:</b> ${esc(e.event)}</p>`).join("");
  const integ = rq.integration;
  const fields = rq.fields.map(x => `<tr><td class="mono">${esc(x.table)}.${esc(x.field)}${x.required ? "" : ' <span class="small">optional</span>'}</td>
     <td class="mono">${x.client_column ? esc(x.client_column) : '<span class="small">not sent</span>'}</td>
     <td class="mono">${x.filled_pct == null ? "" : x.filled_pct + "%"}</td><td class="mono">${x.examples.map(esc).join(", ")}</td></tr>`).join("");
  const qs = rq.open_questions.length ? "<ul class='plain'>" + rq.open_questions.map(q => `<li>${esc(q)}</li>`).join("") + "</ul>" : "<p class='small'>None.</p>";
  const v = map.validation;
  const vals = Object.entries(map.values || {}).flatMap(([fld, mm]) => Object.entries(mm).map(([k, val]) => `<span class="mono">${esc(k)} → ${esc(val)}</span>`)).join(" · ");
  const cl = c.claude;
  const claudeMap = cl ? `<p><b>Claude's proposal</b>: ${cl.mapping.validation.ok ? '<span class="st pass">VALIDATOR PASSED</span>' : '<span class="st fail">VALIDATOR REFUSED</span>'}
     after ${cl.mapping.attempts} attempt${cl.mapping.attempts > 1 ? "s" : ""}.</p>${(cl.mapping.questions_for_client || []).length ? "<p class='small'>Questions it would ask the client:</p><ul class='plain'>" + cl.mapping.questions_for_client.map(q => `<li>${esc(q)}</li>`).join("") + "</ul>" : ""}` : "";
  const finds = r.findings.length ? r.findings.map(x => `<tr><td>${esc(x.what)}${x.blocking ? "" : ' <span class="st warn">REVIEW</span>'}</td>
     <td class="mono">${x.rows.toLocaleString("en")} of ${x.of.toLocaleString("en")}</td><td class="mono">${x.sample_ids.slice(0,3).map(esc).join(", ")}</td></tr>`).join("")
     : `<tr><td colspan="3" class="small">${r.blocked_by_mapping.length ? "Not measured: the mapping is refused." : "Nothing found."}</td></tr>`;
  const uat = c.uat.map(u => `<tr><td class="mono" style="white-space:nowrap">${u.id}</td><td>${esc(u.case)}<div class="small">${esc(u.expected)}</div></td>
     <td><span class="st ${u.result}">${u.result.toUpperCase()}</span>${u.rows ? ` <span class="mono small">${u.rows} rows</span>` : ""}</td></tr>`).join("");
  const gates = c.gates.map(g => `<tr><td class="mono">${g.id}</td><td>${esc(g.name)}</td><td class="mono">${g.value ?? "—"} ${esc(g.pass_if)}</td>
     <td><span class="st ${g.status}">${g.status.toUpperCase()}</span></td></tr>`).join("");
  const raid = c.raid;
  const list = (a, k) => a.length ? "<ul class='plain'>" + a.map(i => `<li>${esc(typeof i === "string" ? i : i[k])}${i.owner ? ` <span class="small">(${esc(i.owner)})</span>` : ""}${i.rows ? ` <span class="mono small">${i.rows} rows</span>` : ""}</li>`).join("") + "</ul>" : "<p class='small'>None.</p>";
  const decs = raid.decisions.map(d => `<li><b>${fmt(d.date)}</b> ${esc(d.decision)}. <span class="small">${esc(d.why)}</span></li>`).join("");
  const noteTxt = cl && cl.note ? cl.note.text : c.note.text;
  const grounded = cl && cl.note ? cl.note.grounding.passed : c.note.grounding.passed;
  $("#client").innerHTML = `
  <nav class="jump" aria-label="Sections"><a href="#s-plan">Plan</a><a href="#s-req">Data requirements</a><a href="#s-map">Mapping</a>
   <a href="#s-find">Findings</a><a href="#s-uat">UAT</a><a href="#s-gates">Go/no-go</a><a href="#s-raid">RAID</a><a href="#s-note">Client note</a></nav>
  <div class="card"><div class="kv"><div><span>Status</span><b>${esc(c.status)}</b></div><div><span>Go-live today</span><b>${c.decision}</b></div>
   <div><span>Users / transactions</span><b>${m ? m.owners.toLocaleString("en") + " / " + m.transactions.toLocaleString("en") : "—"}</b></div>
   <div><span>Likely ready (85%)</span><b>${f ? fmt(f.ready_p85) : "—"}</b></div><div><span>Deadline</span><b>${fmt(c.deadline.date)}</b></div></div>
   <p class="small">Deadline source: ${esc(c.deadline.source)}.</p>${ev}</div>
  <div class="grid2" id="s-plan"><div class="card"><h3>Plan</h3><div class="ms">${ms}</div></div>
   <div class="card"><h3>Who owns what</h3><table><tr><th>Role</th><th>Side</th><th>Owns</th></tr>${sh}</table></div></div>
  <div class="card full" id="s-req"><h3>Data requirements and integration</h3>
   <p><b>Source systems:</b> ${esc(integ.source_systems.join(", "))}. <b>History:</b> ${esc(integ.history)}. <b>Ongoing:</b> ${esc(integ.ongoing)}.
   ${rq.other_files.length ? "<b>Other files received:</b> " + rq.other_files.map(esc).join(", ") + "." : ""}</p>
   <table><tr><th>Model field</th><th>Client column</th><th>Filled</th><th>Examples</th></tr>${fields}</table>
   <h3 style="margin-top:14px">Open questions for the client</h3>${qs}
   <p class="small">The same sheet as a document: <a href="clients/${c.id}.md">clients/${c.id}.md</a>.</p></div>
  <div class="card full" id="s-map"><h3>Column mapping</h3>
   <p>Status: <b>${esc(map.status)}</b>${map.confirmed_by ? " by " + esc(map.confirmed_by) : ", waiting for a named person to confirm"}. Proposed by the ${esc(map.planner)} planner.</p>
   ${v.errors.length ? "<p class='err'><b>The validator refuses it:</b></p><ul class='plain err'>" + v.errors.map(e => `<li>${esc(e)}</li>`).join("") + "</ul>" : "<p><span class='st pass'>VALIDATOR PASSED</span></p>"}
   ${v.warnings.length ? "<ul class='plain wrn'>" + v.warnings.map(e => `<li>${esc(e)}</li>`).join("") + "</ul>" : ""}
   <p class="small">Client codes: ${vals}</p>${claudeMap}</div>
  <div class="card full" id="s-find"><h3>What can't be reported as it is</h3><table><tr><th>Finding</th><th>Rows</th><th>Look at</th></tr>${finds}</table></div>
  <div class="grid2"><div class="card" id="s-uat"><h3>UAT cases on the latest load</h3><p class="small">Cycles signed off: ${c.plan.uat_cycles_passed} of 2.</p>
   <table>${uat}</table></div>
   <div class="card" id="s-gates"><h3>Go-live gates</h3><table>${gates}</table></div></div>
  <div class="card full" id="s-raid"><h3>RAID</h3><div class="grid2" style="margin-top:0">
   <div><b>Risks</b>${list(raid.risks, "risk")}<b>Issues</b>${list(raid.issues, "issue")}</div>
   <div><b>Assumptions</b>${list(raid.assumptions)}<b>Decisions</b>${decs ? "<ul class='plain'>" + decs + "</ul>" : "<p class='small'>None.</p>"}</div></div></div>
  <div class="card full" id="s-note"><h3>This week's note to the client</h3>
   <p class="small">Drafted by ${cl && cl.note ? "Claude" : esc(c.note.drafted_by)}. ${grounded ? '<span class="st pass">EVERY NUMBER AND DATE IS IN THE DATA</span>' : '<span class="st fail">HAS A NUMBER OR DATE NOT IN THE DATA</span>'}
   ${c.note.approved_by ? "Approved by " + esc(c.note.approved_by) + "." : "Not sent: waiting for a named person to approve it."}</p>
   <div class="note">${esc(noteTxt)}</div></div>`;
}
$("#tabs").innerHTML = C.map(c => `<button role="tab" data-id="${c.id}" aria-selected="false">${esc(c.name)}</button>`).join("");
document.querySelectorAll("#tabs button").forEach(b => b.onclick = () => showClient(b.dataset.id));
showClient(C[0].id);

$("#traces").innerHTML = D.traces.length ? D.traces.map(t => `<div class="case"><b>${esc(D.clients[t.client].name)}: ${esc(t.symptom)}</b>
  <ol>${t.steps.map(s => `<li>${esc(s)}</li>`).join("")}</ol><p><b>Root cause.</b> ${esc(t.root_cause)}</p><p><b>Fix.</b> ${esc(t.fix)}</p>
  <p class="small"><b>Owner:</b> ${esc(t.owner)}. <b>Escalate:</b> ${esc(t.escalate)}</p></div>`).join("")
  : "<p class='small'>No traced cases yet: the clients with traceable findings are waiting for their mapping to be confirmed.</p>";
$("#fb").innerHTML = "<tr><th>Ask</th><th>Team</th><th>Clients</th><th>Rows</th><th>Soonest deadline</th></tr>" +
  (D.feedback.length ? D.feedback.map(r => `<tr><td>${esc(r.ask)}</td><td>${esc(r.team)}</td><td class="mono">${r.clients_affected}</td>
   <td class="mono">${r.rows_affected}</td><td>${fmt(r.soonest_deadline)}</td></tr>`).join("") : "<tr><td colspan='5' class='small'>Nothing seen at two clients yet.</td></tr>");
const cr = D.claude_run;
$("#claudeinfo").textContent = cr ? `Recorded Claude run on ${fmt(cr.ran_at)}: ${cr.usage.calls} model calls, ${cr.usage.retries} corrected after the validator refused, ${cr.usage.cost_usd} USD.`
  : "No API key needed: without one, everything runs on the offline planner.";
$("#foot").innerHTML = `Data as of ${fmt(D.today)}. Built by Ferdinando Zanardi, who ran more than twenty enterprise API integrations at Pearson,
 from kickoff through two UAT cycles to go-live and hypercare. Deadlines are from public sources and may change. The data model follows the public
 OECD CARF rules; field names are this repo's own. It doesn't decide which residences are reportable or aggregate the report; a reporting platform does that.
 <a href="https://github.com/ferdinandozcc/carf-implementation-desk">Source on GitHub</a>.`;
</script></body></html>
"""


def build(out: dict) -> None:
    html = PAGE.replace("__DATA__", json.dumps(out, default=str).replace("</", "<\\/"))
    (data.ROOT / "docs" / "index.html").write_text(html, encoding="utf-8")
