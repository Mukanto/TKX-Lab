// Exercise both objectives and exact cost tiers without a browser or network.
const fs = require("node:fs"), vm = require("node:vm"), assert = require("node:assert/strict");
const html = fs.readFileSync(process.argv[2] || "reports/Weekly.html", "utf8");
const nodes = {};
for (const [,id] of html.matchAll(/ id="([^"]+)"/g)) nodes[id] = {};
nodes.data.textContent = html.split('id="data">')[1].split('</script>')[0];
nodes.target.value = "rank";
nodes.price.value = "25";
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],
  {document:{getElementById:id=>nodes[id]}},{timeout:4000});
for (const [index,panel] of JSON.parse(nodes.data.textContent).entries()) {
  nodes.panel.value=String(index);
  nodes.panel.onchange();
  for (const target of ["rank", "benefit"]) {
    nodes.target.value=target;
    nodes.price.value="25";
    nodes.target.onchange();
    const ex=panel.policies[target].example;
    if(ex.count) {
      assert.ok(nodes.replay.innerHTML.includes(ex.loss.toFixed(3)));
      assert.ok(nodes.replay.innerHTML.includes(ex.totals.issued+" / "+ex.count));
    } else assert.match(nodes.replay.innerHTML,/Insufficient/);
    for (const value of [0, 1, 50, 99, 100]) {
      nodes.price.value=String(value);
      nodes.price.oninput();
      assert.doesNotMatch(nodes.replay.innerHTML + nodes.policies.innerHTML,/NaN|undefined|Infinity/);
    }
  }
  nodes.reset.onclick();
  assert.equal(nodes.price.value,"25");
  assert.equal(nodes.target.value,"rank");
  console.log("Verified weekly controls for",panel.title);
}
