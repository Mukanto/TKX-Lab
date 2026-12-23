// Offline logic checks using in-memory stubs, no browser or network.
const fs = require("node:fs"), vm = require("node:vm"), assert = require("node:assert/strict");
const folder=process.argv[2]||__dirname+"/raporlar";
const html=fs.readFileSync(folder+"/Denetim.html","utf8");
const src=html.split('<script>')[1].split('</script>')[0];
const content=html.split('id="data">')[1].split('</script>')[0];
const ds=JSON.parse(content);
assert.deepEqual(ds,JSON.parse(fs.readFileSync(folder+"/Denetim.json","utf8")));
class Element {
  value="";selectedIndex=0;innerHTML="";textContent="";
  append(){}setAttribute(){}
  replaceChildren(...c){this.children=c;if(c.length)this.value=String(c[0].value)}
}
const nodes={}, get=id=>nodes[id]??=new Element();
get("data").textContent=content;
vm.runInNewContext(src,{document:{getElementById:get,createElement:()=>new Element()},Option:class{constructor(t,i){this.value=i}}},{timeout:4000});
assert.match(get("verdict").innerHTML,/Tercih|Eşitlik/);
if(ds[0].file==="ECL.csv" && ds[0].dates.length===90 && ds.length>1){
assert.match(get("halves").innerHTML,/döneme duyarlı/);
assert.match(get("status").textContent,/1 \/ 321.*Günlük/);
get('clear').onclick();assert.match(get('status').textContent,/0 \/ 321.*Haftalık/);
get('best').onclick();assert.match(get('status').textContent,/1 \/ 321/);
get("search").value="mt_313";get("search").oninput();
assert.match(get('meters').innerHTML,/MT_313/);
assert.doesNotMatch(get('meters').innerHTML,/MT_300/);
get("delays").children[5].onclick();assert.match(get('status').textContent,/6 \/ 321/);
get("set").value="1";get("set").onchange();assert.match(get('events').innerHTML,/2018-05-31/);
}else{
  get('clear').onclick();assert.match(get('status').textContent,/^0 \//);
  get('delays').children[5].onclick();
  assert.match(get('verdict').innerHTML,/24 saat/);
  get('search').value=ds[0].names[0];get('search').oninput();
  assert.ok(get('meters').innerHTML.includes(ds[0].names[0]));
}
for (let mode of [0,1,2]){get("chart").selectedIndex=mode;get("chart").onchange();assert.doesNotMatch(get('plot').innerHTML,/NaN|undefined/)}
get("a").value="2";get("a").onchange();assert.notEqual(get("b").value,get("a").value);
console.log("Rapor mantığı ve gömülü veriler doğrulandı.");
