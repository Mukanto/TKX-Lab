// Test offline controls without loading a browser or network.
const fs=require("node:fs"), vm=require("node:vm"), assert=require("node:assert/strict");
const html=fs.readFileSync(process.argv[2]||"reports/Shared.html","utf8");
const nodes={};
for(const [,id] of html.matchAll(/ id="([^"]+)"/g))
  nodes[id]={setAttribute(key,value){this[key]=value;}};
nodes.data.textContent=html.split('id="data">')[1].split('</script>')[0];
const d=JSON.parse(nodes.data.textContent);
vm.runInNewContext(html.split("<script>")[1].split("</script>")[0],
  {document:{getElementById:id=>nodes[id]}},{timeout:3000});
for(const [button,p] of [["worst",d.worst],["normal",d.intact]]){
  nodes[button].onclick();
  nodes.affected.checked=true;
  nodes.affected.onchange();
  if(p.affected_items) assert.equal((nodes.items.innerHTML.match(/<tr>/g)||[]).length,p.affected_items);
  else assert.match(nodes.items.innerHTML,/No additional/);
  nodes.affected.checked=false;
  nodes.affected.onchange();
  assert.equal((nodes.items.innerHTML.match(/<tr>/g)||[]).length,d.items);
  assert.equal(nodes[button]["aria-pressed"],"true");
  assert.ok(nodes.path.textContent.includes(p.added+" additional stale cells"));
  assert.equal((nodes.timeline.innerHTML.match(/<tr>/g)||[]).length,d.slots);
  assert.doesNotMatch(nodes.timeline.innerHTML,/NaN|undefined|Infinity/);
}
if(d.frontier){
  d.frontier.forEach((plan,i)=>{
    nodes.budget.value=String(i);
    nodes.budget.oninput();
    assert.ok(nodes.score.textContent.includes("adds "+plan.worst+" stale cells"));
    assert.ok(nodes.slots.textContent.includes(plan.calls.join(", ")||"none"));
    assert.doesNotMatch(nodes.plot.innerHTML,/NaN|undefined|Infinity/);
  });
  nodes.startup.checked=true;
  d.startup_frontier.forEach((plan,i)=>{
    nodes.budget.value=String(i);
    nodes.startup.onchange();
    if(i<2) assert.match(nodes.score.textContent,/exceed/);
    else assert.ok(nodes.score.textContent.includes("adds "+plan.worst+" stale cells"));
  });
}else assert.ok(nodes.search.hidden);
console.log("Checked both response paths for",d.items,"items and",d.slots,"slots.");
