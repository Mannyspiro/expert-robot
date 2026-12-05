// Original deterministic educational models. No laboratory/clinical validation.
function finite(x,min,max,name){if(!Number.isFinite(x)||x<min||x>max)throw new RangeError(name);return x;}
function grid(duration,steps){finite(duration,0,100,'duration');if(!Number.isInteger(steps)||steps<1||steps>1000)throw new RangeError('steps');return Array.from({length:steps+1},(_,i)=>duration*i/steps);}
export function population({initial=10,capacity=100,rate=.2,duration=30,steps=120}={}){
 finite(capacity,.001,1e6,'capacity');finite(initial,0,capacity,'initial');finite(rate,0,10,'rate');
 return {model:'logistic population',scope:'well-mixed population with constant carrying capacity; not individual biology',units:'dimensionless population; declared time unit',series:grid(duration,steps).map(t=>({t,value:initial===0?0:capacity/(1+(capacity/initial-1)*Math.exp(-rate*t))}))};
}
export function reaction({initial=1,rate=.2,duration=30,steps=120}={}){
 finite(initial,0,1e6,'initial');finite(rate,0,10,'rate');
 return {model:'first-order A to B',scope:'irreversible ideal first-order kinetics in a closed constant-volume system',units:'concentration units; rate per declared time unit',series:grid(duration,steps).map(t=>{const a=initial*Math.exp(-rate*t);return {t,a,b:initial-a,value:a};})};
}
export function rcCircuit({voltage=5,resistance=1000,capacitance=.001,duration=5,steps=120}={}){
 finite(voltage,-100,100,'voltage');finite(resistance,.001,1e9,'resistance');finite(capacitance,1e-12,1,'capacitance');
 const tau=resistance*capacitance;
 return {model:'ideal RC step response',scope:'ideal linear resistor/capacitor, zero initial voltage, constant source; no hardware qualification',units:'seconds and volts',tau,series:grid(duration,steps).map(t=>({t,value:voltage*(-Math.expm1(-t/tau))}))};
}
