"use strict";
const report=JSON.parse(document.getElementById("data").textContent);
const by=id=>document.getElementById(id);
const el=(tag,txt="",cls="")=>{const n=document.createElement(tag);n.textContent=txt;n.className=cls;return n;};
const put=(id,t)=>{by(id).textContent=t;};
const options={random:"Random rows",temporal:"Chronological",group:"Group holdout"};
const metrics={roc_auc:"ROC-AUC",average_precision:"Avg precision",brier:"Brier",log_loss:"Log loss"};
const ns="http://www.w3.org/2000/svg", colors=["#3949a4","#ae451f"];
const svg=(name,attrs,t="")=>{let n=document.createElementNS(ns,name);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);n.textContent=t;return n;};
const fmt=v=>v==null?"—":v.toFixed(3);
const bounds=v=>v?fmt(v[0])+"–"+fmt(v[1]):"Unavailable";
function readCost(id){
 const input=by(id),valid=input.validity.valid;
 input.setAttribute("aria-invalid",String(!valid));
 return valid?input.valueAsNumber:null;
}
function row(tbody,values){const tr=el("tr");for(const v of values)tr.append(el("td",String(v)));tbody.append(tr);}
function buildArm(i){
 const side=i?"B":"A",p=el("article","","arm "+side.toLowerCase()),head=el("div","","armHead"),label=el("label");
 label.htmlFor="arm"+side;label.append(el("span",side,"tag"),el("span","Protocol"));
 const select=el("select");select.id="arm"+side;for(const [key,name] of Object.entries(options)){const o=el("option",name);o.value=key;select.append(o);}select.value=i?"temporal":"random";select.onchange=draw;
 head.append(label,select);p.append(head);
 for(const [tag,id,cls] of [["p","bounds","armNote"],["dl","scores","metrics"]]){const e=el(tag,"",cls);e.id=id+side;p.append(e);}
 const h=el("div","","chartHead");h.append(el("h3","Reliability diagram"),el("span","Dashed = ideal","legend"));p.append(h);
 const chart=el("div","","reliability");chart.id="chart"+side;p.append(chart);
 const hint=el("div","","binInfo");hint.id="bin"+side;hint.setAttribute("aria-live","polite");p.append(hint);
 const more=el("details");more.append(el("summary","Intervals, sample sizes and fit windows"));const table=el("table");table.createCaption().textContent="95% device-bootstrap intervals";const body=table.createTBody();body.id="intervals"+side;more.append(table);const explain=el("p","","armNote");explain.id="fit"+side;more.append(explain);
 const bins=el("table");bins.createCaption().textContent="Reliability bins";const bh=bins.createTHead().insertRow();for(const k of ["Range","n","Observed","95% interval"])bh.append(el("th",k));bins.createTBody().id="binTable"+side;more.append(bins);p.append(more);by("arms").append(p);
}
function series(side){const key=by("arm"+side).value,a=report.arms[key],cohort=by("cohort").value,model=by("variant").value;return {key,a,e:a.cohorts[cohort][model],role:a.split.roles[cohort],cohort};}
function reliability(side,i,e){
 const chart=svg("svg",{viewBox:"0 0 410 190",role:"group","aria-label":"Reliability diagram for protocol "+side});
 const X=v=>45+335*v,Y=v=>148-127*v;
 for(const v of [0,.25,.5,.75,1]){
  chart.append(svg("line",{x1:X(0),x2:X(1),y1:Y(v),y2:Y(v),stroke:"#dce1ea"}),svg("text",{x:36,y:Y(v)+4,"text-anchor":"end","font-size":11,fill:"#576782"},String(v)),svg("text",{x:X(v),y:163,"text-anchor":"middle","font-size":11,fill:"#576782"},String(v)));
 }
 chart.append(svg("line",{x1:X(0),y1:Y(0),x2:X(1),y2:Y(1),stroke:"#8c96a6","stroke-dasharray":"5 4"}),svg("text",{x:45,y:13,"font-size":11,fill:"#48566b"},"Observed event rate"),svg("text",{x:210,y:183,"text-anchor":"middle","font-size":11,fill:"#48566b"},"Mean predicted probability"));
 const bins=e.bins.filter(b=>b.n);
 if(bins.length>1)chart.append(svg("polyline",{points:bins.map(b=>X(b.predicted)+","+Y(b.observed)).join(" "),stroke:colors[i],fill:"none","stroke-width":1.5,opacity:.8}));
 const desc=b=>"Bin "+b.lower.toFixed(3)+"–"+b.upper.toFixed(3)+" · n="+b.n+" · observed "+fmt(b.observed)+" · 95% "+bounds(b.ci);
 for(const b of bins){
  const x=X(b.predicted),y=Y(b.observed);
  if(b.ci)chart.append(svg("line",{x1:x,x2:x,y1:Y(b.ci[0]),y2:Y(b.ci[1]),stroke:colors[i],"stroke-width":2}));
  const n=svg("circle",{cx:x,cy:y,r:3+5*Math.sqrt(b.n/e.n),fill:colors[i],stroke:"white","stroke-width":1.4,tabindex:0,role:"button","aria-label":desc(b)});n.append(svg("title",{},desc(b)));
  for(const ev of ["focus","mouseenter","click"])n.addEventListener(ev,()=>put("bin"+side,desc(b)));
  n.addEventListener("keydown",ev=>{if(ev.key==="Enter"||ev.key===" "){ev.preventDefault();put("bin"+side,desc(b));}});
  chart.append(n);
 }
 by("chart"+side).replaceChildren(chart);put("bin"+side,desc(bins.reduce((x,y)=>x.n>y.n?x:y)));
}
function drawArm(side,i){
 const {key,a,e,role,cohort}=series(side),s=a.split;
 let msg=cohort==="audit"?"Identical future rows for both panels. "+s.seen_units_audit+" of "+role.units+" units appeared in training.":key==="random"?"Mixed weeks. "+s.seen_units_test+" test units also appear in training.":key==="group"?"Disjoint development units. Training and test still cover overlapping dates.":"Forward label boundary. The last training outcome is available before calibration begins or at its first prediction.";
 put("bounds"+side,msg);const dl=by("scores"+side);dl.replaceChildren();
 for(const [k,l] of Object.entries(metrics)){const n=el("div");n.append(el("dt",l),el("dd",fmt(e.metrics[k].value)));n.dataset.metric=k;dl.append(n);}
 const table=by("intervals"+side);table.replaceChildren();for(const [k,l] of Object.entries(metrics))row(table,[l,bounds(e.metrics[k].ci),e.metrics[k].valid_draws+" draws"]);
 const bt=by("binTable"+side);bt.replaceChildren();for(const b of e.bins)row(bt,[b.lower.toFixed(3)+"–"+b.upper.toFixed(3),b.n,fmt(b.observed),bounds(b.ci)]);
 const windows=Object.entries(s.roles).map(([k,v])=>k+" days "+v.first_day+"–"+v.last_day+" (n="+v.n+")").join(" · ");
 put("fit"+side,e.positives+" events in "+e.n+" rows. "+windows+". Calibrator: "+a.fit.sigmoid.status+". "+e.warnings.join(" "));reliability(side,i,e);
}
function costPanel(){
 const t=Number(by("threshold").value);put("thresholdValue",(t/100).toFixed(2));
 const fc=readCost("fpCost"),mc=readCost("fnCost");
 const invalid=fc===null||mc===null;
 by("costError").hidden=!invalid;
 by("decTable").hidden=invalid;
 if(invalid){
  put("costError","Enter both costs between 0.1 and 100 to compare decisions.");
  put("costRatio","Costs unavailable");
  by("counts").replaceChildren();
  by("costPlot").replaceChildren();
  return;
 }
 put("costError","");
 put("costRatio","False alarm ×"+fc+" · Missed event ×"+mc);
 const sides=["A","B"].map(series),totals=sides.map(({e})=>e.curve.map(v=>fc*v.fp+mc*v.fn));
 put("nameA","A · "+options[sides[0].key]);put("nameB","B · "+options[sides[1].key]);by("counts").replaceChildren();
 for(const [k,label] of [["tp","True positives"],["fp","False positives"],["fn","False negatives"],["tn","True negatives"],["cost","Total cost"],["per","Cost / 100 rows"]])row(by("counts"),[label,...sides.map(({e},i)=>k==="per"?(100*totals[i][t]/e.n).toFixed(2):k==="cost"?Number(totals[i][t].toPrecision(14)):e.curve[t][k])]);
 const chart=svg("svg",{viewBox:"0 0 415 105",class:"costSvg",role:"img","aria-label":"Cost per 100 observations across all thresholds; selected threshold "+t/100});
 const vals=totals.map((v,i)=>v.map(c=>100*c/sides[i].e.n)),top=Math.max(1,...vals.flat());
 const X=k=>36+365*k/100,Y=v=>80-59*v/top;
 for(const value of [0,top])chart.append(svg("line",{x1:36,x2:401,y1:Y(value),y2:Y(value),stroke:"#cdd4df"}),svg("text",{x:32,y:Y(value)+4,"text-anchor":"end","font-size":10,fill:"#546077"},value.toFixed(0)));
 chart.append(svg("text",{x:36,y:12,"font-size":11,fill:"#546077"},"Cost per 100"),svg("text",{x:36,y:100,"font-size":11,fill:"#546077"},"0.00"),svg("text",{x:401,y:100,"text-anchor":"end","font-size":11,fill:"#546077"},"1.00"));
 vals.forEach((v,i)=>chart.append(svg("polyline",{points:v.map((n,k)=>X(k)+","+Y(n)).join(" "),stroke:colors[i],fill:"none","stroke-width":2,"stroke-dasharray":i?"5 2":"none"})));
 chart.append(svg("line",{x1:X(t),x2:X(t),y1:18,y2:82,stroke:"#23334d","stroke-dasharray":"2 3"}));
 vals.forEach((v,i)=>chart.append(svg("circle",{cx:X(t),cy:Y(v[t]),r:3.5,fill:colors[i]})));by("costPlot").replaceChildren(chart);
}
function draw(){
 const common=by("cohort").value==="audit";
 put("cohortNote",common?"Both panels use the same final "+report.scenario.audit_weeks+" weeks. Their fitted models and calibration samples still differ.":"Each protocol has its own test rows. Switch to Common forward audit to hold the evaluation rows fixed.");
 drawArm("A",0);drawArm("B",1);costPanel();
}
buildArm(0);buildArm(1);const c=report.scenario,d=report.dataset;
put("datasetSize",d.rows.toLocaleString("en-US")+" rows · "+d.units+" units · "+c.weeks+" weeks");put("footerSeed",c.name+" · seed "+c.seed);
put("costRatio","");by("fpCost").value=report.design.fp_cost;by("fnCost").value=report.design.fn_cost;put("protocolText","Seed "+c.seed+". "+d.positives+" positive service events and "+d.missing_temperature+" missing temperature values. Sensor association changes in week "+c.shift_week+" (counting from zero). The final "+c.audit_weeks+" weeks are reserved for the common forward audit.");
put("intervalNote","Intervals use "+c.bootstrap+" device-cluster bootstrap draws with fixed fitted predictions. They describe resampling variability within this synthetic calendar window. A bin without observations has no estimated event rate.");
put("hash","Dataset SHA-256 · "+d.sha256);by("cohort").onchange=draw;by("variant").onchange=draw;by("threshold").oninput=costPanel;by("fpCost").oninput=costPanel;by("fnCost").oninput=costPanel;by("policy").onclick=()=>{by("threshold").value="20";costPanel();};
by("download").onclick=()=>{const u=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:"application/json"})),a=document.createElement("a");a.href=u;a.download=c.name+"-report.json";a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);};draw();
