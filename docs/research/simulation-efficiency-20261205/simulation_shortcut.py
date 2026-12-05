# SPDX-License-Identifier: 0BSD
"""Original bounded experiment: exact final-state shortcut for a discrete model."""
import cmath, gc, hashlib, json, math, platform, random, signal, statistics, sys, time, tracemalloc
signal.alarm(25)
SEED=20261205
TOL=1e-10
def fft(values, inverse=False):
    n=len(values)
    if n < 1 or n & (n-1): raise ValueError("power-of-two size required")
    a=[complex(v) for v in values]
    j=0
    for i in range(1,n):
        bit=n>>1
        while j & bit:
            j^=bit
            bit>>=1
        j^=bit
        if i<j: a[i],a[j]=a[j],a[i]
    width=2
    while width<=n:
        root=cmath.exp((2j if inverse else -2j)*math.pi/width)
        half=width//2
        for start in range(0,n,width):
            phase=1+0j
            for offset in range(half):
                even=a[start+offset]
                odd=phase*a[start+offset+half]
                a[start+offset]=even+odd
                a[start+offset+half]=even-odd
                phase*=root
        width*=2
    return [x/n for x in a] if inverse else a
def direct(initial, alpha, steps):
    u=list(initial); n=len(u); center=1-2*alpha
    for _ in range(steps):
        u=[center*u[i]+alpha*(u[i-1]+u[(i+1)%n]) for i in range(n)]
    return u
def shortcut(initial, alpha, steps):
    n=len(initial)
    frequencies=fft(initial)
    powered=[z*((1-4*alpha*math.sin(math.pi*k/n)**2)**steps) for k,z in enumerate(frequencies)]
    return [z.real for z in fft(powered,True)]
def max_error(a,b): return max(abs(x-y) for x,y in zip(a,b))
rng=random.Random(SEED)
checks=0; worst=0.0
for n in (8,32,256):
    initial=[rng.random() for _ in range(n)]
    for alpha in (0.0,0.1,0.2,0.5):
        for steps in (0,1,2,17,128):
            expected=direct(initial,alpha,steps); actual=shortcut(initial,alpha,steps)
            error=max_error(expected,actual); worst=max(worst,error); assert error<TOL
            assert abs(sum(actual)-sum(initial))<TOL*n
            assert min(actual)>=min(initial)-TOL and max(actual)<=max(initial)+TOL
            checks+=1
# Independent closed-form constant and one Fourier mode controls.
n=64; mode=7; alpha=0.2; steps=33
constant=[0.37]*n
assert max_error(shortcut(constant,alpha,steps),constant)<TOL
wave=[math.cos(2*math.pi*mode*i/n) for i in range(n)]
gain=(1-4*alpha*math.sin(math.pi*mode/n)**2)**steps
assert max_error(shortcut(wave,alpha,steps),[gain*x for x in wave])<TOL
# A changing spatial coefficient breaks the uniform convolution assumption.
initial=[rng.random() for _ in range(32)]
edges=[0.1+0.05*math.sin(2*math.pi*i/32) for i in range(32)]
variable=list(initial)
for _ in range(17):
    variable=[variable[i]+edges[i]*(variable[(i+1)%32]-variable[i])-edges[i-1]*(variable[i]-variable[i-1]) for i in range(32)]
negative_error=max_error(variable,shortcut(initial,statistics.mean(edges),17))
assert negative_error>1e-4
n=256; alpha=0.2; initial=[rng.random() for _ in range(n)]
def measure(fn, steps):
    samples=[]
    for _ in range(7):
        start=time.perf_counter_ns(); result=fn(initial,alpha,steps); samples.append(time.perf_counter_ns()-start)
    return statistics.median(samples)/1e6, result
measurements=[]
for steps in (1,64,4096):
    direct_ms,a=measure(direct,steps); fft_ms,b=measure(shortcut,steps)
    error=max_error(a,b); assert error<TOL
    measurements.append({"cells":n,"steps":steps,"direct_median_ms":direct_ms,"shortcut_median_ms":fft_ms,"speed_ratio_direct_over_shortcut":direct_ms/fft_ms,"max_abs_error":error,"timed_samples":7})
def memory(fn):
    gc.collect(); tracemalloc.start()
    result=fn(initial,alpha,4096)
    _,peak=tracemalloc.get_traced_memory(); tracemalloc.stop()
    return peak
result={
 "status":"PASS","seed":SEED,"model":"dimensionless constant-coefficient periodic discrete diffusion",
 "observable":"final full state only","acceptance_max_abs_error":TOL,
 "equivalence_cases":checks,"worst_equivalence_error":worst,
 "independent_controls":["constant state","single Fourier mode"],"mass_and_range_checks":"PASS",
 "negative_control":{"model":"spatially varying conservative diffusion","incorrect_uniform_shortcut_max_abs_error":negative_error,"expected_rejection":"PASS"},
 "measurements":measurements,
 "python_traced_peak_bytes":{"direct":memory(direct),"shortcut":memory(shortcut)},
 "memory_scope":"Python allocations traced during one call; not process RSS or production memory",
 "python":sys.version.split()[0],"platform":platform.system()+" "+platform.machine(),
 "scope_limits":["Known Fourier diagonalization, no novelty claim","Matches discrete model, not proof of real-world physical validity","Only linear, time-invariant, uniform periodic operator","Final state only; all intermediate outputs change economics","Pure-Python reference implementations, not tuned production-solver comparisons","No training, GPU, Avrea, paid API, or production service change"]
}
print(json.dumps(result,indent=2))
