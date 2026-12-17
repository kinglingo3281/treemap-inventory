// Exercise the actual inline script with a minimal DOM. Rendering needs review_browser.py.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const template = fs.readFileSync('frontend/review.html','utf8');
const views = [{file:'v0-0001.png',frame:0,t:0,x:22}];
const report = {items:[{id:'A',kind:'Sighting',views},{id:'B',kind:'Visibility',views}],
                warnings:[], source:'fixture'};
const nodes = new Map();
function node() {
  return {value:'', style:{}, setAttribute(){}, click(){this.onclick?.()},
          replaceChildren(...children){this.children=children}};
}
function get(id) {
  if (!nodes.has(id)) nodes.set(id,node());
  return nodes.get(id);
}
let blob;
const ctx = {document:{getElementById:get,createElement:node},window:{},Option:class {},
             URL:{createObjectURL(b){blob=b}},Blob,setTimeout(){}};
const code = template.split('<script>')[1].split('</script>')[0];
vm.runInNewContext(code.replace('/*REPORT*/null',JSON.stringify(report)),ctx);
function decide(code, action){
  get('actor').value=code;
  get('reasonText').value='Test';
  get('action').value=action;
  get('record').click();
}
async function restore(data){
  get('file').files=[{text:async()=>JSON.stringify(data)}];
  await get('file').onchange();
}
(async()=>{
  decide('a','Submit sighting');
  decide('A','Approve sighting');
  assert.match(get('msg').textContent,/different reviewer/);
  decide('b','Approve sighting');
  get('list').children[1].click();
  decide('a','Request revisit');
  assert.match(get('progress').textContent,/1 open/);
  get('save').click();
  const data=JSON.parse(await blob.text());
  assert.equal(data.events.length,3);
  await restore({...data,source:'other'});
  assert.match(get('msg').textContent,/different evidence/);
  await restore({...data,events:data.events.slice(1)});
  assert.match(get('msg').textContent,/Check reviewer/);
  await restore(data);
  assert.match(get('msg').textContent,/Restored 3/);
  decide('b','Report return visit');
  decide('B','Close revisit');
  assert.match(get('msg').textContent,/different reviewer/);
  decide('c','Close revisit');
  assert.match(get('log').textContent,/Close revisit/);
  console.log('Decision, QA, export, resume and revisit checks passed.');
})().catch(err=>{console.error(err);process.exitCode=1});
