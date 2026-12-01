// Pure render helpers; no network, filesystem or external dependencies. Use import or copy pure functions into connector JS.
function validateModule(m,a,mode="draft"){
 const errors=[];
 const s=x=>typeof x==="string"&&x.trim().length>0;
 if(!m||m.schema_version!==1||m.method_id!==a.method_id||m.title!==a.title||m.author!==a.author)errors.push("module identity");
 if(m?.official_answer_verified!==false)errors.push("official answer flag");
 if(!m||!Array.isArray(m.exercises)){errors.push("exercises array");return errors}
 if(!["draft","ready","reviewed"].includes(m.status))errors.push("status");
 if(mode==="release"&&(m.status!=="reviewed"||m.review_status!=="pass"||m.reviewer!==a.reviewer||!(/^[a-f0-9]{40}$/i.test(m.draft_blob_sha||""))||!Array.isArray(m.changes)||!s(m.review_note)))errors.push("review identity or status");
 if(["ready","reviewed"].includes(m.status)||mode==="release"){
  for(const k of ["when","how","caution"])if(!s(m.intro?.[k]))errors.push("intro "+k);
  if(!m.example||m.example.id!==a.method_id+"-E")errors.push("example id");
  if(m.exercises.length===0)errors.push("no exercises");
  if(m.exercises.length<a.target_exercises[0]&&!s(m.under_target_reason))errors.push("under target reason");
 }
 const ids=new Set(),sources=new Set();
 const all=[m.example,...m.exercises].filter(Boolean);
 for(const q of all){
  if(ids.has(q.id))errors.push("duplicate id "+q.id);ids.add(q.id);
  if(q!==m.example&&!new RegExp("^"+a.method_id+"-[0-9]{2}$").test(q.id||""))errors.push("exercise id "+q.id);
  for(const k of ["id","stem","answer","solution","model_key","source_label","source_note"])if(!s(q[k]))errors.push(q.id+" missing "+k);
  if(!Array.isArray(q.choices)||![0,4].includes(q.choices.length)||q.choices.some(x=>!s(x)))errors.push(q.id+" choices");
  if(!["source_rephrased","adapted","original"].includes(q.source_kind))errors.push(q.id+" source kind");
  if(q.source_kind==="original"){
   if(q.source_key!==null||q.source_checked!==false)errors.push(q.id+" original provenance");
  }else{
   if(!s(q.source_key)||!/#(?:[1-9]|1[0-6])$/.test(q.source_key)||q.source_checked!==true)errors.push(q.id+" source provenance");
   if(sources.has(q.source_key))errors.push(q.id+" duplicate source");sources.add(q.source_key);
  }
  if(q.verification!=="independent_derivation")errors.push(q.id+" verification");
 }
 if(mode==="release"){
  const checked=new Set(m.checked_ids||[]);
  if(checked.size!==ids.size||[...ids].some(id=>!checked.has(id)))errors.push("review coverage");
 }
 return errors;
}

function labelSource(q){return q.source_label+(q.source_kind==="adapted"?"（改编）":q.source_kind==="source_rephrased"?"（题意重述）":"");}

function moduleMarkdown(m,a,raw){
 const tags=a.raw_tags.map(t=>t+"="+raw[t]).join("；");
 const question=q=>`#### ${q.id}\n\n${q.stem}\n\n${q.choices.map((x,i)=>String.fromCharCode(65+i)+". "+x).join("\n\n")}${q.choices.length?"\n\n":""}*来源：${labelSource(q)}*\n\n`;
 const answer=q=>`#### ${q.id}　${q.answer}\n\n${q.solution}\n\n`;
 const qs=[m.example,...m.exercises];
 return `# ${m.method_id}　${m.title}\n\n${m.status==="reviewed"&&m.review_status==="pass"?"已独立复核（非官方答案核对）":"初稿，待独立复核"}。旧主标签：${tags}（不代表全部可用题数）。\n\n## 方法与例题\n\n${m.intro.when}\n\n${m.intro.how}\n\n${m.intro.caution}\n\n${question(m.example)}${answer(m.example)}## 分类练习\n\n${m.exercises.map(question).join("")}## 答案与简析\n\n${m.exercises.map(answer).join("")}## 来源\n\n${qs.map(q=>"- "+q.id+"："+labelSource(q)+(q.source_key?"；`"+q.source_key+"`":"")+"；"+q.source_note).join("\n")}\n`;
}

function plainTex(s){
 const map={"\\":"\\textbackslash{}","{":"\\{","}":"\\}","#":"\\#","$":"\\$","%":"\\%","&":"\\&","_":"\\_","^":"\\textasciicircum{}","~":"\\textasciitilde{}"};
 return String(s).replace(/[\\{}#$%&_^~]/g,c=>map[c]);
}

function bodyTex(s){
 return String(s).split(/(\$\$[\s\S]*?\$\$|\$(?:\\.|[^$\\])+\$)/g).map((x,i)=>i%2?(x.startsWith("$$")?"\\["+x.slice(2,-2)+"\\]":x):plainTex(x)).join("");
}

function assemble(modules,plan){
 const map=new Map(modules.map(m=>[m.method_id,m]));
 const selected=[];
 for(const a of plan.assignments){
  const m=map.get(a.method_id);if(!m)continue;
  const e=validateModule(m,a,"release");if(e.length)throw new Error(a.method_id+": "+e.join("; "));
  selected.push([m,a]);
 }
 if(!selected.length)throw new Error("No reviewed modules");
 const total=selected.reduce((n,[m])=>n+m.exercises.length,0);
 const note=`已独立复核 ${selected.length}/${plan.assignments.length} 个模块，${total} 道练习，另有 ${selected.length} 道示例。旧主标签数来自固定抽取快照，不代表全部可用题数；没有进行全库最终重分类或官方答案核对。`;
 const raw=a=>a.raw_tags.map(t=>t+"="+plan.raw_primary_counts[t]).join("；");
 const questions=q=>`#### ${q.id}\n\n${q.stem}\n\n${q.choices.map((x,i)=>String.fromCharCode(65+i)+". "+x).join("\n\n")}${q.choices.length?"\n\n":""}*来源：${labelSource(q)}*\n\n`;
 const answers=q=>`#### ${q.id}　${q.answer}\n\n${q.solution}\n\n`;
 const mt=selected.map(([m,a])=>`| ${m.method_id} | ${m.title} | ${raw(a)} | ${m.exercises.length} |`).join("\n");
 let md=`# 考研数学一快速解法与分类训练 · 初版\n\n${note}\n\n## 方法目录\n\n| 编号 | 方法 | 旧主标签计数 | 练习数 |\n|---|---|---|---:|\n${mt}\n\n## 方法与代表例题\n\n`;
 md+=selected.map(([m])=>`### ${m.method_id}　${m.title}\n\n${m.intro.when}\n\n${m.intro.how}\n\n${m.intro.caution}\n\n${questions(m.example)}${answers(m.example)}`).join("\n");
 md+="## 分类强化训练\n\n"+selected.map(([m])=>`### ${m.method_id}　${m.title}\n\n`+m.exercises.map(questions).join("")).join("\n");
 md+="## 答案与简析\n\n"+selected.map(([m])=>`### ${m.method_id}　${m.title}\n\n`+m.exercises.map(answers).join("")).join("\n");
 md+="## 来源索引\n\n"+selected.flatMap(([m])=>[m.example,...m.exercises]).map(q=>"- "+q.id+"："+labelSource(q)+(q.source_key?"；`"+q.source_key+"`":"")+"；"+q.source_note).join("\n")+"\n";
 const tq=q=>`\\begin{trainingproblem}{${q.id}}{}{${plainTex(labelSource(q))}}\n${bodyTex(q.stem)}\n${q.choices.map((x,i)=>"\\par\\noindent "+String.fromCharCode(65+i)+". "+bodyTex(x)).join("\n")}\n\\end{trainingproblem}\n`;
 const ta=q=>`\\begin{traininganswer}{${q.id}}{${bodyTex(q.answer)}}\n${bodyTex(q.solution)}\n\\end{traininganswer}\n`;
 const group=m=>`\\TrainingGroup{${m.method_id}}{${plainTex(m.title)}}\n`;
 let tex=`% Generated from independently reviewed module JSONs. Do not edit math here.\n\\TrainingPart{overview}{方法总览}\n${plainTex(note)}\n\\par\\smallskip\n\\begin{tabularx}{\\linewidth}{@{}lXlr@{}}\n\\toprule\n编号 & 方法 & 旧主标签计数 & 练习数 \\\\\n\\midrule\n${selected.map(([m,a])=>`${m.method_id} & ${plainTex(m.title)} & ${plainTex(raw(a))} & ${m.exercises.length} \\\\`).join("\n")}\n\\bottomrule\n\\end{tabularx}\n\\par\n`;
 for(const [m,a] of selected)tex+=`\\MethodHeader{${m.method_id}}{${plainTex(m.title)}}{${plainTex("旧主标签："+raw(a))}}\n\\begin{methodbox}{何时用、怎么用}\n${bodyTex(m.intro.when)}\\par\n${bodyTex(m.intro.how)}\\par\n${bodyTex(m.intro.caution)}\n\\end{methodbox}\n${tq(m.example)}\\begin{solution}\n答案：${bodyTex(m.example.answer)}\\par\n${bodyTex(m.example.solution)}\n\\end{solution}\n`;
 tex+="\\TrainingPart{practice}{分类强化训练}\n"+selected.map(([m])=>group(m)+m.exercises.map(tq).join("")).join("\n");
 tex+="\\TrainingPart{answers}{答案与简析}\n"+selected.map(([m])=>group(m)+m.exercises.map(ta).join("")).join("\n");
 tex+="\\TrainingPart{sources}{来源索引}\n"+selected.flatMap(([m])=>[m.example,...m.exercises]).map(q=>`\\noindent ${q.id}：${plainTex(labelSource(q))}；${q.source_key?q.source_key.split("/").map(plainTex).join("/\\allowbreak " )+"；":""}${plainTex(q.source_note)}\\par\\smallskip`).join("\n")+"\n";
 const keys=new Map();for(const [m] of selected)for(const q of [m.example,...m.exercises])if(q.source_key){if(!keys.has(q.source_key))keys.set(q.source_key,[]);keys.get(q.source_key).push(q.id);}
 return {markdown:md,tex,module_count:selected.length,exercise_count:total,duplicate_sources:[...keys].filter(([k,v])=>v.length>1).map(([k,v])=>({source_key:k,ids:v}))};
}
export {validateModule,moduleMarkdown,assemble};
