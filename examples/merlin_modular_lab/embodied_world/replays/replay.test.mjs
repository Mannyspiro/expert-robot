/* SPDX-License-Identifier: MIT — Focused replay and evidence acceptance tests. */
import test from 'node:test';
import assert from 'node:assert/strict';
import {EPISODES,TICK_S} from './episodes.mjs';
import {ReplayRunner,analyzeEpisode,validateRecipe,MAX_EPISODE_TICKS} from './runner.mjs';
import {createWorld,stepWorld,requestProject,validateWorld,exportWorld,importWorld} from '../core/world.mjs';

const clone=x=>JSON.parse(JSON.stringify(x));
const [solar,battery,outage]=EPISODES;

/** Independent reference: invokes only the world core, not the replay runner. */
function directCore(recipe,ticks){
  const world=createWorld({...recipe.initial,sessionId:`replay-${recipe.id}`}),input={};
  for(let tick=0;tick<ticks;tick++){
    for(const command of recipe.commands.filter(c=>c.tick===tick)){
      if(command.op==='project')requestProject(world,{requestId:command.requestId,kind:'power_module'});
      if(command.op==='input')Object.assign(input,command.values);
    }
    stepWorld(world,input,TICK_S);
  }
  return world;
}
function projectProgress(world){const p=world.project;return {survey:p.survey,build:p.build,verify:p.verify,positions:world.bots.map(b=>b.position)};}

for(const recipe of EPISODES){
  test(`${recipe.id}: complete replay meets real core targets and produces valid state`,()=>{
    const r=new ReplayRunner(recipe).seekTicks(recipe.durationTicks),report=r.report();
    assert.equal(report.complete,true);assert.ok(report.checks.every(c=>c.passed),JSON.stringify(report.checks));
    assert.deepEqual(r.world,directCore(recipe,recipe.durationTicks));assert.equal(validateWorld(r.world),true);
    assert.equal(report.videoFramesStored,0);assert.equal(report.modelCalls,0);
    assert.ok(r.world.events.every(e=>e.source!=='model_proposal'));
    assert.ok(report.compactSamples.length<=Math.ceil(recipe.durationTicks/100)+1);
  });
  test(`${recipe.id}: repeated reconstruction and nonmonotonic seek preserve state, events and pose`,()=>{
    const a=new ReplayRunner(recipe),b=new ReplayRunner(recipe);
    const targets=[0,1,50,20,21,300,301,Math.floor(recipe.durationTicks*.8),5,recipe.durationTicks,0,recipe.durationTicks];
    for(const tick of targets){
      a.seekTicks(tick);b.reset().advanceTicks(tick);
      assert.deepEqual(a.world,directCore(recipe,tick));assert.deepEqual(a.report(),b.report());assert.deepEqual(a.visual,b.visual);
      const before=JSON.stringify({world:a.world,report:a.report(),visual:a.visual});
      a.advanceTicks(0).seekTicks(tick);assert.equal(JSON.stringify({world:a.world,report:a.report(),visual:a.visual}),before);
    }
  });
}

test('solar study compares fixed sites, builds all stages, verifies once and increases panel area',()=>{
  const r=new ReplayRunner(solar).seekTicks(solar.durationTicks),w=r.world;
  assert.equal(w.project.completedTick,934);assert.equal(w.project.selected.id,'east_open');
  assert.equal(w.project.survey.results.length,3);assert.deepEqual(w.constructions[0].stages,{foundation:true,frame:true,panel:true});
  assert.equal(w.solar.totalAreaM2,.8);assert.equal(w.artifacts.length,1);assert.equal(w.projectReceipts.length,1);
  assert.deepEqual(w.artifacts[0].content.checks.map(c=>c.passed),[true,true,true,true]);
});

test('outage is not an instant battery deletion: work consumes the remaining station energy',()=>{
  const r=new ReplayRunner(outage);r.seekTicks(20);const before=r.world.station.energyJ;
  assert.ok(before>0);assert.equal(r.world.environment.sun,.85);
  r.seekTicks(21);assert.equal(r.world.environment.sun,0);assert.ok(r.world.station.energyJ>0&&r.world.station.energyJ<before);
  assert.notEqual(r.world.bots[0].mode,'waiting_power');
  r.seekTicks(110);assert.equal(r.world.station.energyJ,0);assert.equal(r.world.bots[0].mode,'waiting_power');
  const pausedProgress=clone(projectProgress(r.world));r.seekTicks(300);
  assert.deepEqual(projectProgress(r.world),pausedProgress);assert.equal(r.world.lastFlow.loadDeliveredW,0);assert.equal(r.world.environment.sun,0);
  r.seekTicks(301);assert.equal(r.world.environment.sun,.85);assert.ok(r.world.lastFlow.loadDeliveredW>0);assert.notDeepEqual(projectProgress(r.world),pausedProgress);
  r.seekTicks(outage.durationTicks);assert.equal(r.world.project.completedTick,1126);assert.equal(r.stats.waitingTicks,191);
  assert.equal(r.stats.unpoweredWorkViolations,0);assert.equal(r.stats.unpoweredMotionViolations,0);assert.equal(r.world.artifacts.length,1);
});

test('battery recovery is baseline navigation plus delivered energy, with loss and release recorded',()=>{
  const r=new ReplayRunner(battery);r.seekTicks(49);assert.equal(r.stats.chargeTick,null);assert.ok(r.world.player.energyJ<r.stats.initialEnergyJ);
  r.seekTicks(50);assert.equal(r.stats.chargeTick,50);assert.ok(r.world.lastFlow.wirelessDeliveredW>0);
  assert.equal(r.world.player.goalSource,'baseline');assert.equal(r.world.player.goal,'charge');
  r.seekTicks(1716);assert.equal(r.stats.recoveredTick,1716);assert.equal(r.world.player.goal,'charge');
  r.seekTicks(1717);assert.equal(r.stats.releasedTick,1717);assert.equal(r.world.player.goal,'idle');
  r.seekTicks(battery.durationTicks);assert.ok(r.world.energyLedger.wirelessLossJ>0);assert.ok(r.world.player.energyJ>=.8*r.world.player.capacityJ);
  assert.equal(r.world.artifacts.length,0);assert.equal(r.world.project,null);
});

test('playback chunk sizes have no effect on final world, pose or evidence',()=>{
  for(const recipe of EPISODES){const a=new ReplayRunner(recipe),b=new ReplayRunner(recipe);let index=0;
    while(!a.ended)a.advanceTicks([1,16,3,80,7][index++%5]);b.seekTicks(recipe.durationTicks);
    assert.deepEqual(a.world,b.world);assert.deepEqual(a.report(),b.report());assert.deepEqual(a.visual,b.visual);
  }
});

test('same-tick command order is explicit, stable and preserved through a backward seek',()=>{
  const recipe=clone(solar);recipe.commands.push({tick:20,op:'input',values:{sun:0},label:'First input'}, {tick:20,op:'input',values:{sun:.4},label:'Second input'});
  const r=new ReplayRunner(recipe);r.seekTicks(20);assert.equal(r.world.environment.sun,.85);r.seekTicks(21);assert.equal(r.world.environment.sun,.4);
  const expected=structuredClone(r.world);r.seekTicks(0).seekTicks(21);assert.deepEqual(r.world,expected);
  assert.deepEqual(r.timeline.filter(e=>e.type==='recipe_input'&&e.tick===20).map(e=>e.label),['First input','Second input']);
});

test('current-state evidence does not borrow successes from a future complete run',()=>{
  const r=new ReplayRunner(solar),future=analyzeEpisode(solar);assert.ok(future.checks.every(c=>c.passed));
  assert.equal(r.report().complete,false);assert.equal(r.world.artifacts.length,0);
  for(const id of ['three_candidates','verified_module','one_output'])assert.equal(r.checks().find(c=>c.id===id).status,'pending');
  r.seekTicks(724);assert.equal(r.world.project.phase,'verify');assert.equal(r.checks().find(c=>c.id==='verified_module').passed,false);
});

test('replay outputs round-trip through the existing exact checkpoint codec',async()=>{
  for(const recipe of EPISODES){const r=new ReplayRunner(recipe).seekTicks(recipe.durationTicks),envelope=await exportWorld(r.world),restored=await importWorld(envelope);
    // Canonical JSON represents signed zero as 0. Compare that public format,
    // and require a second encode to reproduce the original payload and digest.
    assert.deepEqual(restored,clone(r.world));assert.deepEqual(await exportWorld(restored),envelope);
  }
});

test('invalid recipes and unbounded seeks fail before mutating replay state',()=>{
  const bad=[
    {...clone(solar),durationTicks:MAX_EPISODE_TICKS+1}, {...clone(solar),durationTicks:Infinity},
    {...clone(solar),durationTicks:2.2}, {...clone(solar),id:'../escape'},
    {...clone(solar),commands:[{tick:0,op:'evaluate',label:'No arbitrary execution'}]},
    {...clone(solar),commands:[{tick:0,op:'input',values:{paused:true},label:'No hidden pause'}]},
    {...clone(solar),commands:[{tick:0,op:'input',values:{sun:NaN},label:'Not finite'}]},
    {...clone(solar),commands:[{tick:0,op:'input',values:{},label:'Empty input'}]},
    {...clone(solar),commands:[{tick:5,op:'input',values:{sun:0},label:'Later'},{tick:4,op:'input',values:{sun:1},label:'Earlier'}]},
    {...clone(solar),targets:['invented_success']}, {...clone(solar),initial:{...solar.initial,obstacles:[]}}
  ];
  for(const recipe of bad)assert.throws(()=>validateRecipe(recipe));
  const r=new ReplayRunner(solar).seekTicks(20),before=JSON.stringify(r.world);
  for(const value of [-1,1081,NaN,Infinity,1.5,'20'])assert.throws(()=>r.seekTicks(value));
  for(const value of [-1,Infinity,NaN,108.1,'20'])assert.throws(()=>r.seekSeconds(value));
  assert.throws(()=>r.advanceTicks(MAX_EPISODE_TICKS+1));assert.equal(JSON.stringify(r.world),before);
});
