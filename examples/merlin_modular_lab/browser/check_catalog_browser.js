// Run actual embedded filtering code without a browser or external packages.
// This does not establish visual layout, accessibility or end-to-end UI behavior.
'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const html=fs.readFileSync(process.argv[2],'utf8');
const catalog=JSON.parse(html.match(/<script id="catalog-data" type="application\/json">([\s\S]*?)<\/script>/)[1]);
const source=html.match(/<script id="catalog-filter">([\s\S]*?)<\/script>/)[1];
const select=new Function(source+'\nreturn selectCapabilities;')();
const base={query:'',domain:'',stage:'',starter:false};
const all=select(catalog,base);assert.equal(all.length,1000);assert.equal(new Set(all.map(r=>r.id)).size,1000);
const starter=select(catalog,{...base,starter:true});assert.equal(starter.length,12);
const starterIds=new Set(starter.map(r=>r.id));assert(starter.every(r=>r.depends_on.every(d=>starterIds.has(d))));
for(const d of catalog.domains){const rows=select(catalog,{...base,domain:d.id});assert.equal(rows.length,50);assert(rows.every(r=>r.id.startsWith(d.id+'.')));}
assert.equal(select(catalog,{...base,stage:'available_now'}).length,10);
assert.equal(select(catalog,{...base,query:'nothing_matches_this_fixture'}).length,0);
assert.equal(select(catalog,{...base,query:all[0].id.toUpperCase()})[0].id,all[0].id);
const terrain=select(catalog,{...base,query:'terrain'});assert(terrain.length>0);assert(terrain.every(r=>(r.title+' '+r.outcome+' '+r.id).toLowerCase().includes('terrain')));
const hardware=select(catalog,{...base,query:'six drive storage'});assert.equal(hardware.length,3);assert(hardware.some(r=>r.id==='storage.capacity_accounting.replicated_capacity'));
assert(all.every((r,i)=>r.priority.dependency_order_rank===i+1));
for(const match of html.matchAll(/<script(?: [^>]*)?>([\s\S]*?)<\/script>/g)){
 if(match[0].includes('type="application/json"'))continue;
 new vm.Script(match[1]);
}
assert(!/<script[^>]+\bsrc=/i.test(html));assert(!/\bfetch\s*\(|XMLHttpRequest|WebSocket/.test(html));
console.log(JSON.stringify({catalog_count:all.length,starter_count:starter.length,domains_checked:catalog.domains.length,terrain_matches:terrain.length,filter_checks_passed:true,all_scripts_parse:true,external_script_dependencies:0,network_request_code_found:false,visual_browser_test:false,browser_limit:'Installed chromium wrapper lacks its binary; no new browser download.'},null,2));
