// File contents and argument keys stay inside this function. Only counts and event
// positions survive. Do not descend into arbitrary messages or tool outputs.
function inspectEvents(text) {
  const seen = new Set(), counts = {}, evidence = {};
  let calls = 0, results = 0, skipped = 0, events = 0;
  function mark(key) {
    counts[key] = (counts[key] || 0) + 1;
    (evidence[key] ||= []);
    if (evidence[key].length < 6) evidence[key].push(events);
  }
  function inspect(item) {
    if (!item || typeof item !== "object") return;
    const type = item.type;
    if (["tool_use","function_call","tool_call","custom_tool_call"].includes(type)) {
      calls++;
      const args = item.arguments ?? item.input;
      if (item.name && args != null) {
        const key = JSON.stringify([item.name, args]);
        if (seen.has(key)) mark("repeats");
        seen.add(key);
      }
    } else if (["tool_result","function_call_output","custom_tool_call_output"].includes(type)) {
      results++;
      const out = item.output ?? item.content ?? "";
      const str = typeof out === "string" ? out : JSON.stringify(out);
      if (str.length >= 10000) mark("large");
      if (item.is_error === true || item.status === "error" ||
          (Number.isInteger(item.exit_code) && item.exit_code !== 0) ||
          /^Process exited with code [1-9]\d*\b/m.test(str)) mark("errors");
    } else if (["context_compacted","compacted","compact_boundary"].includes(type) ||
               (type === "system" && item.subtype === "compact_boundary")) mark("compactions");
  }
  function event(row) {
    events++;
    if (!row || typeof row !== "object") { skipped++; return; }
    if (["response_item","event_msg"].includes(row.type)) inspect(row.payload);
    else if (Array.isArray(row.message?.content)) row.message.content.forEach(inspect);
    else if (Array.isArray(row.content)) row.content.forEach(inspect);
    else inspect(row);
  }
  if (text.trimStart().startsWith("[")) JSON.parse(text).forEach(event);
  else for (const line of text.split("\n")) {
    if (!line.trim()) continue;
    let row;
    try { row = JSON.parse(line); } catch { skipped++; continue; }
    event(row);
  }
  return {events,calls,results,skipped,counts,evidence};
}

function mountAnalyst() {
  let report, stats, generation = 0, request = 0;
  const status = msg => $("anStatus").textContent = msg;
  const price = x => x.usd == null ? "No prices" : "$" + x.usd.toFixed(2) + " known API value";
  const duration = x => x.seconds == null ? "Unmeasured" : x.seconds < 60 ?
    Math.round(x.seconds)+"s" : Math.round(x.seconds/60)+" min";
  const item = (heading, detail) => '<div class="anItem"><b>'+esc(heading)+'</b><p>'+esc(detail)+'</p></div>';
  function resetBrief() {
    $("anBrief").hidden = true;
    $("anText").value = "";
    $("anCopy").textContent = "Copy for agent";
  }
  function clear() {
    generation++;
    stats = null;
    $("anFile").value = "";
    $("anOff").textContent = "Off";
    $("anUpload").hidden = $("anShare").hidden = true;
    $("anCounts").checked = $("anOpt").hidden = false;
    $("anResults").textContent = "";
    resetBrief();
  }
  $("anClear").onclick = clear;
  window.addEventListener("pagehide",clear);
  $("anOpt").onclick = () => {
    $("anOff").textContent = "Local only";
    $("anOpt").hidden = true;
    $("anUpload").hidden = false;
    $("anFile").focus();
  };
  $("anFile").onchange = async () => {
    const file = $("anFile").files[0], output = $("anResults"), current = ++generation;
    stats = null;
    resetBrief();
    $("anShare").hidden = true;
    $("anCounts").checked = false;
    if (!file || file.size > 10485760) {
      output.textContent = "Choose one file up to 10 MiB.";
      return;
    }
    try {
      const text = await file.text();
      if (generation !== current) return;
      const result = inspectEvents(text);
      const {calls, results, skipped, counts, evidence} = result;
      if (!calls && !results && !counts.compactions) throw Error();
      stats = {calls, results, skipped, counts};
      output.innerHTML = '<b>'+'Calls · '+calls+' &nbsp; Results · '+results+'</b> &nbsp; Skipped · '+skipped;
      const tips = {
        repeats:"Exact repeats. Check for intentional polling or independent verification.",
        errors:"Error signals. Check whether a retry changed the outcome.",
        large:"Results ≥10k characters. Consider a narrower query.",
        compactions:"Compaction signals. Check handoff quality."
      };
      for (const [key,n] of Object.entries(counts))
        output.innerHTML += item(n+" · "+tips[key],"Event positions · "+evidence[key].join(", "));
      if (!Object.keys(counts).length) output.innerHTML += "<p>No flags in recognized events.</p>";
      $("anShare").hidden = false;
    } catch {
      output.textContent = "No supported events. Choose a JSONL log or JSON event array.";
    }
  };
  function render({current:r, history, route}) {
    report = r;
    resetBrief();
    const t = r.total;
    $("anScope").textContent = r.runs+(r.runs===1?" run · ":" runs · ")+t.tasks+(t.tasks===1?" task":" tasks")+" · Work only · Updated "+time(r.at);
    $("anFind").innerHTML = r.findings.map(pair=>item(...pair)).join("") ||
      (t.tasks ? "<p>No flags in available measurements.</p>" : "<p>No recorded work in this period. Mock trials and benchmarks stay separate.</p>");
    $("anProviders").innerHTML = ids.filter(k=>r.providers[k]).map(k=>{
      const x = r.providers[k];
      return '<div class="anItem"><div class="anLine"><b>'+icon(k)+names[k]+'</b><b>'+
        x.priced+' / '+x.returned+' returns priced</b></div><p>'+price(x)+' · '+duration(x)+' worker time</p>'+
        '<div class="anTrack"><span style="width:'+100*x.priced/(x.returned||1)+'%;background:'+colors[k]+'"></span></div></div>';
    }).join("") || "<p>No receipts yet.</p>";
    $("anStages").innerHTML = r.stages.map(s=>item(s.skill+" · "+s.stage,
      duration(s)+" · "+s.timed+" of "+s.tasks+" timed · "+price(s))).join("") || "No stages";
    $("anHistory").hidden = !history.length;
    $("anLog").innerHTML = history.map(x=>item(time(x.at)+" · "+(x.days?x.days+" days":"All time"),
      x.enabled.map(k=>names[k]).join(", ")+" · "+x.total.tasks+" tasks · "+price(x.total))).join("");
    const last = history.find(x=>x.days===r.days && x.enabled.join()===r.enabled.join());
    const delta = last && t.tasks-last.total.tasks;
    $("anDelta").textContent = last ? (delta>0?"+":"")+delta+" tasks compared with "+time(last.at)+" for this scope." :
      "Save a local summary to compare changes over time.";
    if (!$("anOptions").open) {
      $("anProvider").value = route.provider;
      $("anModel").value = route.model;
      $("anEffort").value = route.effort;
      $("anMinutes").value = route.minutes;
    }
  }
  async function refresh(action="read", extra={}) {
    if (!D.token || !D.connections) {
      status("Open the live local dashboard to use Analyst.");
      $("analyst").querySelector(".anGrid").hidden = true;
      return;
    }
    const n = ++request;
    status("");
    resetBrief();
    try {
      const res = await postSetting("analyst",{action,days:Number($("anDays").value),...extra});
      const data = await res.json();
      if (request !== n) return;
      render(data);
      if (action==="save") { $("anOptions").open = false; status("Review settings saved locally."); }
      if (action==="pin") status("Checkpoint saved locally.");
    } catch {
      if (request === n) status("Couldn’t update Analyst. Check settings and reload the dashboard.");
    }
  }
  for (const k of ids) $("anProvider").add(new Option(names[k],k));
  $("anRefresh").onclick = $("anDays").onchange = () => refresh();
  $("anPin").onclick = () => refresh("pin");
  $("anDelete").onclick = () => { if (confirm("Delete all Analyst checkpoints?")) refresh("clear"); };
  $("anCounts").onchange = $("anForm").oninput = resetBrief;
  function preferences() {
    return {provider:$("anProvider").value, model:$("anModel").value.trim(),
      effort:$("anEffort").value.trim(),minutes:Number($("anMinutes").value)};
  }
  for (const id of ["anModel","anEffort"]) $(id).pattern="[a-zA-Z0-9][a-zA-Z0-9._:\\/+\\-]{0,95}";
  $("anForm").onsubmit = e => {
    e.preventDefault();
    if ($("anProvider").value) refresh("save",{route:preferences()});
  };
  $("anPreview").onclick = () => {
    if (!report || !$("anForm").checkValidity() || !$("anProvider").value) {
      $("anOptions").open = true;
      status("Check provider, model, effort and time limit.");
      $("anForm").reportValidity();
      return;
    }
    const {days,runs,total,providers} = report;
    const packet = {route:preferences(),days:days||"all",runs,total,providers};
    packet.stages = report.stages.slice(0,10).map(({stage,skill,...metrics})=>({
      stage:["walk","review","check","decide","work"].includes(stage)?stage:"other",...metrics
    }));
    if (stats && $("anCounts").checked) packet.transcriptCounts = stats;
    $("anText").value = "Use $stackview-analyst on this aggregate only. Identify operational friction and one measurable experiment. Use economy defaults for unspecified controls. Ask before delegation.\n"+JSON.stringify(packet,null,2);
    $("anBrief").hidden = false;
  };
  $("anCopy").onclick = async () => {
    try {
      await navigator.clipboard.writeText($("anText").value);
      $("anCopy").textContent = "Copied";
    } catch { $("anText").select(); $("anCopy").textContent = "Selection ready to copy"; }
  };
  return {refresh,clear};
}
