"""Known answer: a made-up track where every part is known. No recording is used.
Marks written before the first run: music at least 10 dB clear of the drums, kick at least 10 dB clear, parts add back below -100 dB,
and the control (hits knocked off the grid by up to 20 ms) must score at least 6 dB worse on the music."""
import json, sys, numpy as np
from exact_repeats import drums, SR, BEAT, F32
BEATS=64; L=(BEATS+2)*BEAT; db=lambda a,b:float(10*np.log10((a**2).sum()/((b**2).sum()+1e-20)))
def make(seed,jitter_ms=0):
    r=np.random.default_rng(seed); t=np.arange(SR//2)/SR; ph=2*np.pi*np.cumsum(48+140*np.exp(-t/.02))/SR
    kick=.9*np.sin(ph)*np.exp(-t/.09); kick[:240]+=.25*r.standard_normal(240)*np.linspace(1,0,240)
    clap=.22*np.diff(r.standard_normal(len(t)+1))*np.exp(-t/.05)+.08*np.sin(2*np.pi*190*t)*np.exp(-t/.07)
    hm,hs=[.07*np.diff(np.diff(r.standard_normal(len(t)+2)))*np.exp(-t/.02) for _ in (0,1)]; K,C,Hh=(np.zeros((2,L)) for _ in range(3))
    for k in range(BEATS):
        a=(k+1)*BEAT+int(r.integers(-1,2)*0+r.uniform(-1,1)*jitter_ms*SR/1000); q=lambda y,w,p:y.__setitem__(slice(p,p+len(w)),y[p:p+len(w)]+w)
        q(K[0],kick,a); q(Hh[0],hm,a+BEAT//2); q(Hh[1],hs,a+BEAT//2)
        if k%2==0: q(C[0],clap,a)
    mus=np.zeros((2,L)); scale=[45,47,49,52,54,57,59,61,64,66,69,71]; S16=BEAT//4               # detuned notes on the sixteenths, new random phase each time, ducked under each kick
    for i in range((BEATS+2)*4):
        for m,g,n in ((int(r.choice(scale[3:]))+12,.06,1),(int(r.choice(scale[:4])),.10,4)):
            if i%n: continue
            tt=np.arange(S16*n)/SR; e=np.minimum(1,tt/.004)*np.minimum(1,(tt[-1]-tt)/.006)
            for c,dt in ((0,1.003),(1,.997)):
                f=440*2**((m-69)/12)*dt; y=sum(np.sin(2*np.pi*f*h*tt+r.uniform(0,6.28))/h for h in range(1,int(min(24,12000/f))+1)); mus[c,i*S16:(i+1*n)*S16][:len(y)]+=(g*y*e)[:max(0,L-i*S16)]
    mus=np.stack([(mus[0]+mus[1])/2,(mus[0]-mus[1])/2]); b=np.arange(L)%BEAT/SR; mus*=1-.75*np.exp(-b/.12); return K.astype(F32),C.astype(F32),Hh.astype(F32),mus.astype(F32)
def run(seed,jitter=0):
    K,C,Hh,m=make(seed,jitter); mix=K+C+Hh+m; o,rest=drums(mix[0].copy(),mix[1].copy(),0,[(0,BEATS,1)],lambda *a:None); t=slice(BEAT,(BEATS+1)*BEAT); c=lambda q:q[...,t]
    return dict(seed=seed,jitter_ms=jitter,music_in=db(c(m),c(mix-m)),music_out=db(c(m),c(rest-m)),kick_in=db(c(K),c(mix-K)),kick_out=db(c(K),c(o[0]-K)),clap_in=db(c(C),c(mix-C)),clap_out=db(c(C),c(o[1]-C)),hats_in=db(c(Hh),c(mix-Hh)),hats_out=db(c(Hh),c(o[2]-Hh)),adds_back=db(o.sum(0)+rest-mix,mix))
if __name__=='__main__':
    out=[run(s) for s in (1,2,3,4)]+[run(s,20) for s in (1,2,3,4)]
    for r in out: print('seed %d, hits off the grid by up to %2d ms: music %5.1f -> %5.1f | kick %5.1f -> %5.1f | clap %5.1f -> %5.1f | hats %5.1f -> %5.1f | adds back %.0f dB'%(r['seed'],r['jitter_ms'],r['music_in'],r['music_out'],r['kick_in'],r['kick_out'],r['clap_in'],r['clap_out'],r['hats_in'],r['hats_out'],r['adds_back']))
    json.dump(out,open('results.json','w'),indent=1)
