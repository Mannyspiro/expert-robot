/* SPDX-License-Identifier: MIT — Local resource and complete-replay evidence. */
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {gzipSync} from 'node:zlib';
import {EPISODES} from './episodes.mjs';
import {analyzeEpisode} from './runner.mjs';

const files=['index.html','app.mjs','episodes.mjs','runner.mjs','../core/world.mjs','../web/render.mjs','../web/assets/Merlin_World_Forge.glb','../web/assets/Merlin_Avatar.glb'];
const inventory=[];
for(const path of files){const bytes=await readFile(new URL(path,import.meta.url));inventory.push({path,bytes:bytes.length,gzipBytes:gzipSync(bytes).length,sha256:createHash('sha256').update(bytes).digest('hex')});}
const reports=[],measurements=[];
for(const recipe of EPISODES){
  const times=[];let report;
  for(let i=0;i<5;i++){const start=performance.now();report=analyzeEpisode(recipe);times.push(performance.now()-start);}
  reports.push(report);measurements.push({id:recipe.id,simulatedSeconds:recipe.durationTicks*.1,recipeBytes:report.recipeBytes,
    completeRunMs:times,medianMs:[...times].sort((a,b)=>a-b)[2],timelineRows:report.timeline.length,compactSamples:report.compactSamples.length,
    acceptancePassed:report.checks.filter(c=>c.passed).length,acceptanceTotal:report.checks.length,finalComplete:report.complete,
    reportJSONBytes:new TextEncoder().encode(JSON.stringify(report)).length});
}
const assets=inventory.filter(i=>i.path.endsWith('.glb')),runtime=inventory.filter(i=>!i.path.endsWith('.glb'));
const total=a=>a.reduce((sum,item)=>sum+item.bytes,0);
const result={schema:'merlin-replay-resources/1',source:'local_synthetic_measurement',runtime:{node:process.version,platform:process.platform,arch:process.arch},
  fixedTickSeconds:.1,maximumRecipeTicks:6000,maximumCommandCount:64,inventory,episodes:measurements,
  rawBytes:{galleryRuntime:total(inventory.filter(i=>!i.path.startsWith('../'))),sharedCoreRenderer:total(runtime.filter(i=>i.path.startsWith('../'))),sharedAssets:total(assets),allRuntimeAndAssets:total(inventory)},
  localGzipSumBytes:inventory.reduce((n,i)=>n+i.gzipBytes,0),
  standaloneBase64AssetBytesEstimate:assets.reduce((n,i)=>n+Math.ceil(i.bytes/3)*4,0),
  estimateNotes:'Base64 asset estimate excludes HTML/module wrapper changes. Local gzip sizes are measured byte counts, not observed network transfer sizes. Timing excludes asset parsing, browser rendering, download and model calls.',
  videoFramesStored:0,modelCalls:0,browserQualification:'Not performed by this subtask; parent owns exact browser acceptance.',
  unknownActuals:{browserPeakMemoryBytes:null,networkTransferBytes:null,hardwarePerformance:null},
  outputFiles:['episode_results.json','RESOURCE_REPORT.json']};
await writeFile(new URL('episode_results.json',import.meta.url),JSON.stringify(reports,null,2)+'\n');
await writeFile(new URL('RESOURCE_REPORT.json',import.meta.url),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify({episodes:measurements,rawBytes:result.rawBytes,standaloneBase64AssetBytesEstimate:result.standaloneBase64AssetBytesEstimate},null,2));
