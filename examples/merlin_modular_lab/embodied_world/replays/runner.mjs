/* SPDX-License-Identifier: MIT — Deterministic, bounded replay over the shared core. */
import {createWorld, stepWorld, requestProject, energyBalance, BUILD_STAGES, validateWorld} from '../core/world.mjs';
import {EPISODE_SCHEMA, TICK_S} from './episodes.mjs';

export const MAX_EPISODE_TICKS = 6000;
export const MAX_COMMANDS = 64;
const copy = value => JSON.parse(JSON.stringify(value));
const textBytes = value => new TextEncoder().encode(JSON.stringify(value)).length;
const targetNames = {
  three_candidates: 'Compare all three candidate sites', verified_module: 'Build and verify one solar module',
  one_output: 'Produce exactly one artifact and receipt', baseline_charge: 'Reach the pad under the baseline charge rule',
  battery_above_80: 'Recover to at least 80% battery', recovery_released: 'Release the recovery goal at its threshold',
  power_wait: 'Observe the worker waiting for power', no_work_without_power: 'Stop worker motion and work when delivered load power is zero',
  energy_conserved: 'Conserve the declared operational energy ledger'
};
function plain(value, name) {if(!value || typeof value !== 'object' || Array.isArray(value) || Object.getPrototypeOf(value)!==Object.prototype) throw new TypeError(`${name} must be a plain object`);}
function only(value, allowed, name) {plain(value,name);if(Object.keys(value).some(k=>!allowed.includes(k))) throw new TypeError(`${name} contains an unsupported field`);}
function integer(value, low, high, name) {if(!Number.isSafeInteger(value)||value<low||value>high) throw new RangeError(`${name} must be an integer in [${low}, ${high}]`);}
function boundedText(value, maximum, name) {if(typeof value!=='string'||!value.length||value.length>maximum) throw new TypeError(`${name} must be bounded text`);}
function id(value, name) {if(typeof value!=='string'||!/^[a-z0-9][a-z0-9-]{0,39}$/.test(value))throw new TypeError(`${name} must be a bounded identifier`);}
export function validateRecipe(recipe) {
  only(recipe,['schema','id','number','title','kicker','accent','deck','durationTicks','initial','commands','targets','assumptions'],'recipe');
  if(recipe.schema!==EPISODE_SCHEMA) throw new TypeError('Unsupported replay schema');
  id(recipe.id,'recipe id'); boundedText(recipe.number,4,'number'); boundedText(recipe.title,80,'title');
  boundedText(recipe.kicker,100,'kicker'); boundedText(recipe.deck,400,'deck');
  if(!['mint','amber','violet'].includes(recipe.accent))throw new TypeError('Unsupported presentation accent');
  integer(recipe.durationTicks,1,MAX_EPISODE_TICKS,'durationTicks');
  only(recipe.initial,['sun','ambientC','avatarEnergyFraction','stationEnergyFraction','homeostasis'],'initial');
  createWorld({...recipe.initial,sessionId:`replay-${recipe.id}`});
  if(!Array.isArray(recipe.commands)||recipe.commands.length>MAX_COMMANDS)throw new RangeError('Command count exceeds the replay bound');
  let previous=-1;
  for(const command of recipe.commands) {
    only(command,command.op==='project'?['tick','op','requestId','label']:['tick','op','values','label'],'command');
    integer(command.tick,0,recipe.durationTicks-1,'command tick');
    if(command.tick<previous)throw new RangeError('Commands must be in nondecreasing tick order');previous=command.tick;
    boundedText(command.label,140,'command label');
    if(command.op==='project') id(command.requestId,'requestId');
    else if(command.op==='input') {
      only(command.values,['sun','ambientC','homeostasis'],'input values');
      if(!Object.keys(command.values).length)throw new TypeError('An input command cannot be empty');
      const probe=createWorld({...recipe.initial,sessionId:`replay-${recipe.id}`});stepWorld(probe,command.values,TICK_S);
    } else throw new TypeError('Replay permits only bounded project and environment inputs');
  }
  if(!Array.isArray(recipe.targets)||!recipe.targets.length||recipe.targets.length>12||new Set(recipe.targets).size!==recipe.targets.length||recipe.targets.some(k=>!Object.hasOwn(targetNames,k)))throw new TypeError('Unknown or duplicate acceptance target');
  if(!Array.isArray(recipe.assumptions)||recipe.assumptions.length>12)throw new TypeError('Bounded assumptions are required');
  recipe.assumptions.forEach(a=>boundedText(a,500,'assumption'));
  if(textBytes(recipe)>16384)throw new RangeError('Recipe exceeds 16 KiB');
  return true;
}
function workAmount(world) {const p=world.project;if(!p)return 0;return p.survey.index*12+p.survey.workJ+BUILD_STAGES.slice(0,p.build.stageIndex).reduce((s,a)=>s+a.requiredJ,0)+p.build.workJ+p.verify.workJ;}
function workersPosition(world) {return world.bots.map(b=>[b.position.x,b.position.z]);}
function eventLabel(event) {
  const d=event.data;
  return ({world_created:'World initialized',project_requested:'Team begins its solar study',
    candidate_surveyed:`Surveyed ${String(d.candidateId??'site').replaceAll('_',' ')}`,
    site_selected:`Selected ${String(d.candidateId??'site').replaceAll('_',' ')}`,
    component_built:`Built ${d.component??'component'}`,project_verified:'Module verified; one artifact recorded',
    project_failed:`Project failed: ${d.reason??'unknown'}`})[event.type] ?? event.type;
}

/** No video/keyframe cache. Backward seek reconstructs the recipe; forward seek
 * steps the same fixed ticks. Commands at n are applied before n→n+1, in order.
 * Playback pause, wall time, speed and camera are deliberately outside the world.
 * Observed state/timeline are public read-only by convention; mutate via methods.
 */
export class ReplayRunner {
  constructor(recipe) {validateRecipe(recipe);this.recipe=copy(recipe);this.reset();}
  reset() {
    this.world=createWorld({...this.recipe.initial,sessionId:`replay-${this.recipe.id}`});
    this.cursor=0;this.input={};this.timeline=[];this.samples=[];this.lastEvent=0;
    this.visual={player:{yaw:0,walkTime:0},bots:Object.fromEntries(this.world.bots.map(b=>[b.id,{yaw:0,walkTime:0}]))};
    this.stats={initialEnergyJ:this.world.player.energyJ,minEnergyJ:this.world.player.energyJ,maxEnergyJ:this.world.player.energyJ,
      chargeTick:null,recoveredTick:null,releasedTick:null,powerWaitTick:null,powerResumedTick:null,
      waitingTicks:0,unpoweredTicks:0,unpoweredWorkViolations:0,unpoweredMotionViolations:0,
      maxAbsResidualJ:0,allBalancesConserved:true};
    this._captureEvents();this._sample();return this;
  }
  get tick(){return this.world.tick;}
  get ended(){return this.tick===this.recipe.durationTicks;}
  get seconds(){return this.tick*TICK_S;}
  _mark(type,label,data={}) {if(this.timeline.length>=256)throw new RangeError('Replay timeline bound exceeded');this.timeline.push({tick:this.tick,timeS:this.seconds,type,label,source:'derived_simulation_observation',data});}
  _captureEvents(){for(const event of this.world.events){const number=Number(event.id.split(':').at(-1));if(number<=this.lastEvent)continue;this.lastEvent=number;this.timeline.push({tick:event.tick,timeS:event.tick*TICK_S,type:event.type,label:eventLabel(event),source:event.source,data:copy(event.data)});}}
  _sample(){const w=this.world;this.samples.push({tick:this.tick,avatarEnergyJ:w.player.energyJ,stationEnergyJ:w.station.energyJ,sun:w.environment.sun,goal:w.player.goal,phase:w.project?.phase??null});}
  _step() {
    if(this.ended)return;
    while(this.cursor<this.recipe.commands.length&&this.recipe.commands[this.cursor].tick===this.tick){
      const command=this.recipe.commands[this.cursor++];
      if(command.op==='project')requestProject(this.world,{requestId:command.requestId,kind:'power_module'});
      else Object.assign(this.input,command.values);
      this.timeline.push({tick:this.tick,timeS:this.seconds,type:'recipe_input',label:command.label,source:'authored_scenario_input',data:copy(command)});
    }
    const w=this.world, beforeWork=workAmount(w),beforePositions=workersPosition(w),previousGoal=w.player.goal;
    stepWorld(w,this.input,TICK_S);
    const s=this.stats,balance=energyBalance(w);s.minEnergyJ=Math.min(s.minEnergyJ,w.player.energyJ);s.maxEnergyJ=Math.max(s.maxEnergyJ,w.player.energyJ);
    s.maxAbsResidualJ=Math.max(s.maxAbsResidualJ,Math.abs(balance.residualJ));s.allBalancesConserved&&=balance.conserved;
    for(const actor of [w.player,...w.bots]){const visual=actor===w.player?this.visual.player:this.visual.bots[actor.id],speed=Math.hypot(actor.velocity.x,actor.velocity.z);if(speed>.03){visual.yaw=Math.atan2(actor.velocity.x,actor.velocity.z);visual.walkTime+=speed/2*TICK_S;}}
    this._captureEvents();
    if(w.player.goal!==previousGoal)this._mark('goal_changed',`${w.player.goalSource==='baseline'?'Baseline rule':'Intent'}: ${w.player.goal}`,{goal:w.player.goal,goalSource:w.player.goalSource});
    if(s.chargeTick===null&&w.lastFlow.wirelessDeliveredW>0){s.chargeTick=this.tick;this._mark('charging_started','Charging pad delivers energy',{wirelessDeliveredW:w.lastFlow.wirelessDeliveredW});}
    if(s.initialEnergyJ<.8*w.player.capacityJ&&s.recoveredTick===null&&w.player.energyJ>=.8*w.player.capacityJ){s.recoveredTick=this.tick;this._mark('battery_recovered','Battery reaches 80%',{energyJ:w.player.energyJ});}
    if(previousGoal==='charge'&&w.player.goal==='idle'&&s.recoveredTick!==null&&s.releasedTick===null){s.releasedTick=this.tick;this._mark('recovery_released','Baseline rule releases the charge goal');}
    if(w.bots.some(b=>b.mode==='waiting_power')){s.waitingTicks++;if(s.powerWaitTick===null){s.powerWaitTick=this.tick;this._mark('power_wait','Stored power is exhausted; worker waits');}}
    if(s.powerWaitTick!==null&&s.powerResumedTick===null&&w.lastFlow.loadDeliveredW>0&&!w.bots.some(b=>b.mode==='waiting_power')){s.powerResumedTick=this.tick;this._mark('power_resumed','Available power resumes the same project');}
    if(w.project?.status==='running'&&w.lastFlow.loadDeliveredW<=1e-12){s.unpoweredTicks++;if(Math.abs(workAmount(w)-beforeWork)>1e-10)s.unpoweredWorkViolations++;if(w.bots.some((b,i)=>Math.hypot(b.position.x-beforePositions[i][0],b.position.z-beforePositions[i][1])>1e-10))s.unpoweredMotionViolations++;}
    if(this.tick%100===0||this.ended)this._sample();
  }
  advanceTicks(count=1){integer(count,0,MAX_EPISODE_TICKS,'tick advance');const until=Math.min(this.recipe.durationTicks,this.tick+count);while(this.tick<until)this._step();return this;}
  seekTicks(tick){integer(tick,0,this.recipe.durationTicks,'seek tick');if(tick<this.tick)this.reset();return this.advanceTicks(tick-this.tick);}
  seekSeconds(seconds){if(typeof seconds!=='number'||!Number.isFinite(seconds)||seconds<0||seconds>this.recipe.durationTicks*TICK_S)throw new RangeError('Seek seconds are out of range');return this.seekTicks(Math.min(this.recipe.durationTicks,Math.round(seconds/TICK_S)));}
  checks(){
    const w=this.world,s=this.stats,artifact=w.artifacts[0],verified=w.project?.status==='completed'&&artifact?.content.checks.every(c=>c.passed)===true;
    const values={
      three_candidates:[(w.project?.survey.results.length??0)===3,`${w.project?.survey.results.length??0} / 3 sites`],
      verified_module:[verified,verified?`${artifact.content.checks.length} / ${artifact.content.checks.length} core checks passed`:`${w.project?.phase??'not requested'}`],
      one_output:[w.artifacts.length===1&&w.projectReceipts.length===1,`${w.artifacts.length} artifact · ${w.projectReceipts.length} receipt`],
      baseline_charge:[s.chargeTick!==null&&w.player.homeostasis, s.chargeTick===null?'Waiting for pad contact':`First delivered charge at ${(s.chargeTick*TICK_S).toFixed(1)} s`],
      battery_above_80:[w.player.energyJ>=.8*w.player.capacityJ,`${(w.player.energyJ/w.player.capacityJ*100).toFixed(1)}% battery now`],
      recovery_released:[s.releasedTick!==null,s.releasedTick===null?'Charge goal has not released':`Goal released at ${(s.releasedTick*TICK_S).toFixed(1)} s`],
      power_wait:[s.waitingTicks>0,`${(s.waitingTicks*TICK_S).toFixed(1)} s in waiting_power`],
      no_work_without_power:[s.unpoweredTicks>0&&s.unpoweredWorkViolations===0&&s.unpoweredMotionViolations===0,`${s.unpoweredTicks} zero-load-power ticks · ${s.unpoweredWorkViolations+s.unpoweredMotionViolations} motion/work violations`],
      energy_conserved:[s.allBalancesConserved,`Max absolute ledger residual ${s.maxAbsResidualJ.toExponential(2)} J`]
    };
    return this.recipe.targets.map(id=>({id,label:targetNames[id],passed:values[id][0],status:values[id][0]?'met':this.ended?'failed':'pending',detail:values[id][1]}));
  }
  report(){validateWorld(this.world);return {schema:'merlin-world-replay-report/1',recipeId:this.recipe.id,source:'deterministic_synthetic_replay',complete:this.ended,
    tick:this.tick,timeS:this.seconds,fixedTickS:TICK_S,durationTicks:this.recipe.durationTicks,recipeBytes:textBytes(this.recipe),
    stats:copy(this.stats),checks:this.checks(),energy:energyBalance(this.world),
    outputs:{artifacts:this.world.artifacts.length,receipts:this.world.projectReceipts.length,selectedCandidate:this.world.project?.selected?.id??null,completedTick:this.world.project?.completedTick??null},
    compactSamples:copy(this.samples),timeline:copy(this.timeline),videoFramesStored:0,modelCalls:0,
    scope:'Shared core simulation only; deterministic state reconstruction, no physical qualification or process-crash recovery.'};}
}
export function analyzeEpisode(recipe){const runner=new ReplayRunner(recipe);runner.seekTicks(recipe.durationTicks);return runner.report();}
