// Offline scenario controls. All DOM methods used here are simple stubs.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
for (const path of process.argv.slice(2)) {
  const html = fs.readFileSync(path,'utf8');
  const nodes = {};
  for (const [, id] of html.matchAll(/ id="([^"]+)"/g)) {
    nodes[id] = {value: '', textContent: '', get valueAsNumber() {return Number(this.value)}};
  }
  nodes.data.textContent = html.split('id="data">')[1].split('</script>')[0];
  const d = JSON.parse(nodes.data.textContent);
  nodes.price.value = d.penalty;
  vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],
     {document:{getElementById:id=>nodes[id]}}, {timeout:3000});
  assert.equal(nodes.pick.textContent,d.selected);
  assert.equal(nodes.best.textContent,d.test_best);
  assert.equal(nodes.regret.textContent,d.regret.toFixed(3));
  for (const row of d.train_frontier) {
    nodes.price.value = row.maximum == null ? row.minimum + 1 : (row.minimum + row.maximum)/2;
    nodes.price.oninput();
    assert.equal(nodes.pick.textContent,row.plan);
  }
  nodes.reset.onclick();
  assert.equal(nodes.pick.textContent,d.selected);
  console.log('Verified access controls for',d.mode);
}
