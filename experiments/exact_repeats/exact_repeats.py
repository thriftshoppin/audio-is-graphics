"""Exact repeats: lift programmed drums out of a mix by subtraction instead of masking.

If a track was sequenced, every hit lands on the same sample of the beat and is close to an exact copy of the last one.
1. Average every hit on the beat grid. The drum stays, the music underneath washes out. Subtract that average (the "word").
2. What the word missed is taken with a soft mask. The music under a hit is read from just before and just after it, and,
   under a clap, from the beats that have no clap.
Kick, clap, hats and the rest always add back to the input.

This is not a general separator. It needs a fixed tempo, sample-steady hits, and drums that repeat.
"""
import numpy as np
from scipy.ndimage import uniform_filter1d, gaussian_filter1d
SR=48000; BEAT=22500          # 128 beats a minute at 48 kHz is exactly 22,500 samples
H=250; N=2000; FB=90          # 90 looks to a beat
F32=np.float32; C64=np.complex64
W1=np.sqrt(.5-.5*np.cos(2*np.pi*np.arange(N)/N)).astype(F32); hz1=np.arange(N//2+1)*SR/N
def stft(y,N,H,w): return np.fft.rfft(np.lib.stride_tricks.sliding_window_view(y,N)[::H]*w,axis=1).astype(C64)
def istft(X,N,H,w,n): 
    y=np.zeros(n+N,F32); f=np.fft.irfft(X,N,axis=1).astype(F32)*w
    for r in range(N//H): 
        q=f[r::N//H]; L=len(q); y[r*H:r*H+L*N]+=q.reshape(-1)
    return y[:n]*(2*H/N)
def drums(m,s,k0,ks_blocks,log=print):
    """m,s: middle and sides of a stretch that starts one beat before beat k0. ks_blocks: (first beat, last beat, 1 if there is a clap). returns kick, clap, hats (middle, sides), rest"""
    n=len(m); pad=N//2; out=np.zeros((3,2,n),F32); rest=np.stack([m,s]).astype(F32)
    for c,y in enumerate((m,s)):
        X=stft(np.pad(y,(pad,N)),N,H,W1); nf=len(X); D=np.zeros((3,nf,N//2+1),C64); other=np.zeros((nf,N//2+1),F32); hit=np.zeros(nf,F32); PW=np.zeros((nf,N//2+1),F32)
        for (a,b,has_clap) in ks_blocks:                                              # beats a..b (counted from k0) share one kit
            ks=np.arange(a,b); fr=lambda k:FB*(k+1)-4                        # frame of beat k, four frames (20 ms) early
            A=np.stack([X[fr(k):fr(k)+FB] for k in ks]); par=(ks+k0)%2; mu=np.zeros((2,FB,N//2+1),C64); keep=np.zeros((2,FB,N//2+1),F32)
            for p in (0,1):
                Z=A[par==p]; mu[p]=Z.mean(0); v=(np.abs(Z)**2).mean(0)-np.abs(mu[p])**2; e=np.abs(mu[p])**2; nz=v/max(len(Z)-1,1); e2=uniform_filter1d(uniform_filter1d(e,3,axis=0),5,axis=1); nz2=uniform_filter1d(uniform_filter1d(nz,3,axis=0),5,axis=1); keep[p]=np.clip(1-3.5*nz2/(e2+1e-20),0,1)
            w=mu*keep; hi=(1/(1+np.exp(-(hz1-2600)/200))).astype(F32)[None]; t=np.arange(FB)[:,None]
            kwin=np.clip((40-t)/6,0,1).astype(F32); late=1-kwin                # the kick is over by half a beat; what repeats after that up high is the hat
            odd,even=w[1],w[0]; kick=odd*kwin; hat=odd*late*hi; clap=(even-odd)*np.clip((46-t)/8,0,1)*(1/(1+np.exp(-(hz1-95)/12)))[None] if has_clap else 0*even; clap=np.where(np.abs(even)**2>1.15*np.abs(odd)**2,clap,0); kick_e=even-clap-hat*1; kick_e=kick_e*kwin; hat_e=hat
            parts=[np.stack([kick,0*kick,hat]),np.stack([kick_e,clap*1,hat_e])]; pw=np.zeros((2,FB,N//2+1),F32); cnt=[0,0]; O=np.zeros((len(ks),FB,N//2+1),F32)
            g=[]
            Pr=np.stack([(np.abs(X[max(fr(k)-8,0):fr(k)-1])**2).mean(0) for k in ks]); q1=par==1; duck=(np.abs(A[q1][:,:22]-mu[1][None,:22]*keep[1][None,:22])**2).mean(0)/(Pr[q1].mean(0)[None]+1e-20); duck=np.minimum(gaussian_filter1d(duck,6,axis=1),1.2)      # how far the music sinks under a hit, read on the beats with no clap
            for i,k in enumerate(ks):
                q=parts[0] if par[i]==1 else parts[1]; tot=q.sum(0); z=A[i]; r=float(np.real((z[:24]*np.conj(tot[:24])).sum())/((np.abs(tot[:24])**2).sum()+1e-12)); co=float(np.real((z[:24]*np.conj(tot[:24])).sum())/np.sqrt((np.abs(z[:24])**2).sum()*(np.abs(tot[:24])**2).sum()+1e-20)); al=1. if r>.75 and r<1.35 else (r if .25<r<=2 and co>.6 else 0.); al=np.clip(r,.75,1.35) if al==1. else al; g.append(al)
                f=fr(k); D[:,f:f+FB]+=al*q
                if al>0:                                                      # the reach: what the rest of the music is doing just before and just after, bridged across the hit
                    P=np.abs(X[max(f-8,0):f+FB])**2; pre=P[:7].mean(0); 
                    for t0,t1,s0,s1 in ((0,22,24,34),(43,60,62,72)):
                        post=P[8+s0:8+s1].mean(0); tt=np.linspace(0,1,t1-t0)[:,None]; before=pre if t0==0 else P[8+34:8+42].mean(0); br=np.exp((1-tt)*np.log(before+1e-12)+tt*np.log(post+1e-12)); O[i,t0:t1]=gaussian_filter1d(br if t0 else np.minimum(br,Pr[i][None]*duck),2,axis=1); other[f+t0:f+t1]=O[i,t0:t1]; hit[f+t0:f+t1]=1
            for p in (0,1):                                                  # how strong the hit really is, exact copy or not, above the bridged music
                e=np.maximum((np.abs(A[par==p])**2).mean(0)-O[par==p].mean(0),0); e[O[par==p].sum((0,2))==0]=0; e[24:42]=0; e[60:]=0; e[42:60]*=hi; pw[p]=uniform_filter1d(uniform_filter1d(e,3,axis=0),7,axis=1)
            for i,k in enumerate(ks):
                if g[i]>0: PW[fr(k):fr(k)+FB]=pw[par[i]]*g[i]**2
            if c==0: log('  beats %d-%d: %d hits kept, gain %.2f to %.2f'%(a+k0,b+k0,sum(v>0 for v in g),min(g),max(g)))
        R=X-D.sum(0); P=uniform_filter1d(np.abs(R)**2,3,axis=0); P=uniform_filter1d(P,3,axis=1); dp=np.abs(D)**2; dp=np.stack([uniform_filter1d(uniform_filter1d(d,5,axis=0),9,axis=1) for d in dp]); ds=dp.sum(0)
        extra=np.clip(1-1.25*other/(P+1e-20),0,1)*hit[:,None]; near=np.maximum(ds,PW)/(np.maximum(ds,PW)+.6*other+1e-20); m2=extra*np.clip(near*1.3,0,1)                      # leftover of a hit goes to the hit only where the word itself is strong
        share=dp/(ds+1e-20); m2=m2*(ds>1e-7*ds.max())
        for j in range(3): out[j,c]=istft(D[j]+R*m2*share[j],N,H,W1,n+pad)[pad:pad+n]
        rest[c]=np.stack([m,s])[c]-out[:,c].sum(0)
    return out,rest
