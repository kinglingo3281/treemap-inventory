// Run against the generated survey report. Canvas calls are stubbed, not visual tests.
const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const html = fs.readFileSync(process.argv[2],"utf8");
const script = html.split("<script>")[1].split("</script>")[0];
const nodes = new Map();
const ctx = {};
for(const fn of ['fillRect','clearRect','drawImage','beginPath','arc','fill','stroke',
                 'fillText','lineTo']) ctx[fn]=()=>{};
function node(){
  return {children:[],getContext(){return ctx},setAttribute(){},
    replaceChildren(...items){this.children=items;this.length=items.length},
    append(...items){this.children.push(...items)},click(){this.onclick()}};
}
function get(id){if(!nodes.has(id)) nodes.set(id,node()); return nodes.get(id)}
class Picture { set src(v){assert.match(v,/^data:image\/jpeg/);this.onload()} }
vm.runInNewContext(script,{document:{getElementById:get,createElement:node},
  Option:class {}, Image:Picture},{timeout:4000});
assert.equal(get('choose').length,8);
get('next').click();
get('relief').click();
assert.equal(get('name').textContent,'Crown 2');
assert.match(get('scene').textContent,/Oblique/);
assert.ok(get('sources').children.length);
get('walk').click();
get('choose').onchange({target:{value:2}});
assert.match(get('notes').textContent,/Flagged interval/);
get('coverage').click();
assert.match(get('scene').textContent,/another view/);
get('path').click();
get('next').click();
assert.equal(get('name').textContent,'View 2');
get('air').click();
assert.equal(get('name').textContent,'Crown 1');
console.log('Survey selector, surface, frame warning and motion views passed.');
