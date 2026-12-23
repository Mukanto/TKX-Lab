// Compare the report's independent simulator against every Python policy summary.
const fs = require("node:fs"), vm = require("node:vm"), assert = require("node:assert/strict");
const page = fs.readFileSync(process.argv[2] || "reports/Guard.html","utf8");
const nodes = {};
for (const [,id] of page.matchAll(/ id="([^"]+)"/g)) nodes[id] = {};
nodes.data.textContent = page.split('id="data">')[1].split('</script>')[0];
const context = vm.createContext({document:{getElementById:id=>nodes[id]}});
vm.runInContext(page.split("<script>")[1].split("</script>")[0], context, {timeout:4000});
const [d] = JSON.parse(nodes.data.textContent);
const plans = [d.guard, d.expiry, ...d.fixed];
for(const [index,p] of plans.entries()){
  nodes.rule.value=String(index);
  nodes.rule.onchange();
  nodes.worst.onclick();
  assert.equal(+nodes.drop.value,p.lost_reply||0);
  assert.doesNotMatch(nodes.plot.innerHTML+nodes.steps.innerHTML,/NaN|undefined|Infinity/);
  const paths=vm.runInContext(`Array.from({length:r.slots+1},(_,i)=>simulate(plans[${index}],i))`,context);
  assert.equal(Math.max(...paths.map(x=>x.count)),p.max_calls);
  const atRisk = new Set();
  let peak=0;
  for(const path of paths){
    path.steps.forEach((s,i)=>{
      if(s.fail) atRisk.add(i+1);
      if(!s.excluded && peak!==null) peak=s.age===null?null:Math.max(peak,s.age);
    });
  }
  assert.deepEqual(Array.from(atRisk).sort((a,b)=>a-b),p.failing_deadlines);
  assert.equal(peak,p.worst_age);
  if(p.calls) assert.deepEqual(Array.from(paths[0].steps,s=>s.age),p.intact_age);
}
console.log("Verified",plans.length,"policies across",d.slots+1,"paths each.");
