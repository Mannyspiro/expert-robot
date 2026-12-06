// SPDX-License-Identifier: MIT
// Build offline HTML from the exact source and original assets. No remote scripts.
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const root=import.meta.dirname;
const args=Object.fromEntries(process.argv.slice(2).map(x=>{const i=x.indexOf('=');if(i<0)throw Error('Use --name=value');return[x.slice(2,i),x.slice(i+1)];}));
const {build}=args.esbuild?await import(pathToFileURL(resolve(args.esbuild)).href):await import('esbuild');
const output=resolve(args.out??resolve(root,'dist'));
const assets={};
for(const [id,name] of [['world','Merlin_World_Forge.glb'],['avatar','Merlin_Avatar.glb']])assets[id]='data:model/gltf-binary;base64,'+(await readFile(resolve(root,'web/assets',name))).toString('base64');
const records=[];
const policy=JSON.parse(await readFile(resolve(root,'model_policy/policy.json'),'utf8'));
const jsonData=value=>'data:application/json;base64,'+Buffer.from(typeof value==='string'?value:JSON.stringify(value,null,2)).toString('base64');
const policyLinks={policy:jsonData(policy),manifests:{}};
for(const model of policy.models)policyLinks.manifests[model.id]=jsonData(await readFile(resolve(root,'model_policy',model.archive_manifest),'utf8'));
const inline=value=>JSON.stringify(value).replaceAll('<','\\u003c');
for(const [folder,name] of [['web','Merlin_World_Forge.html'],['replays','Merlin_Originals.html'],['models','Merlin_Models_and_Cost.html'],['experiments','Merlin_Research_Log.html']]){
  let source=await readFile(resolve(root,folder,'app.mjs'),'utf8');
  if(folder==='replays'){
    const marker=/const assetURLs=Object\.freeze\(\{world:new URL\([^\n]+\}\);/;
    if(!marker.test(source))throw Error('Replay asset marker changed');
    source=source.replace(marker,'const assetURLs=Object.freeze('+JSON.stringify(assets)+');');
  }else if(folder==='web'){
    const marker="const paths=[assetRoot+'Merlin_World_Forge.glb',assetRoot+'Merlin_Avatar.glb'];";
    if(!source.includes(marker))throw Error('World asset marker changed');
    source=source.replace(marker,'const paths='+JSON.stringify([assets.world,assets.avatar])+';');
    source=source.replace('if(stored){try{','if(stored && location.protocol!=="file:"){try{');
  }
  const result=await build({stdin:{contents:source,resolveDir:resolve(root,folder),sourcefile:'app.mjs'},bundle:true,format:'iife',platform:'browser',target:'es2022',write:false,minify:true});
  const script=result.outputFiles[0].text.replaceAll('</script','<\\/script');
  let html=await readFile(resolve(root,folder,'index.html'),'utf8');
  const marker='<script type="module" src="./app.mjs"></script>';
  if(!html.includes(marker))throw Error('HTML script marker changed');
  html=html.replace(marker,'<script>'+script+'</script>');
  html=html.replaceAll('href="/workspace"','href="https://merlin-production.wilborn-asso-2808.chatgpt.site/workspace"')
    .replaceAll('href="/world-forge/replays"','href="Merlin_Originals.html"')
    .replaceAll('href="/world-forge/models"','href="Merlin_Models_and_Cost.html"')
    .replaceAll('href="/world-forge/experiments"','href="Merlin_Research_Log.html"')
    .replaceAll('href="/world-forge"','href="Merlin_World_Forge.html"');
  if(folder==='models')html=html.replace('<script type="application/json" id="model-policy-data"></script>','<script type="application/json" id="model-policy-data">'+inline(policy)+'</script>')
    .replace('<script type="application/json" id="model-policy-links"></script>','<script type="application/json" id="model-policy-links">'+inline(policyLinks)+'</script>');
  await mkdir(output,{recursive:true});await writeFile(resolve(output,name),html);
  records.push({file:name,size_bytes:Buffer.byteLength(html),embedded_original_assets:['models','experiments'].includes(folder)?0:2,external_scripts:0});
}
await writeFile(resolve(output,'standalone_build.json'),JSON.stringify({schema:'merlin-standalone-build/1',records},null,2)+'\n');
console.log(JSON.stringify(records));
