"""An image carried through the wave. NumPy/SciPy (+ matplotlib for the picture, ffmpeg for the MP3 rung).
Run: python3 image_wave.py OUTDIR      Synthetic music only. Fixed seeds. Marks: PASS_MARKS.md."""
import numpy as np, zlib, sys, os, json, subprocess, shutil, tempfile
from scipy.io import wavfile
SR=48000; SF=24; ROWS=COLS=64; BLOCK_BITS=COLS*8+32; BLOCK_SAMPLES=BLOCK_BITS*SF; BEAT_S=60/110
N=ROWS*BLOCK_SAMPLES; t=np.arange(N)/SR; rng=np.random.default_rng(20261222)
db=lambda x:20*np.log10(x+1e-30); rms=lambda x:np.sqrt(np.mean(x**2))

def picture():
    """A sunset: sky gradient, a sun, a horizon, dark ground with a reflection."""
    y,x=np.mgrid[0:ROWS,0:COLS]; hz=40
    sky=40+170*(y/hz)**1.5; img=np.where(y<hz,sky,60-40*(y-hz)/(ROWS-hz))
    sun=(x-32)**2+(y-30)**2<81; img=np.where(sun&(y<hz),250,img)
    img=np.where((y>=hz)&(abs(x-32)<6-(y-hz)//5)&((y%2)==0),170,img)
    return np.clip(img,0,255).astype(np.uint8)

# ---------- the music (a small known project) ----------
BASS=[30,30,30,26,26,26,26,26,26,26,28,30,30,30,30,30]          # MIDI per beat, repeating
LEAD=[66,69,73,69,66,69,74,69,64,68,71,68,66,69,73,76]          # MIDI per half beat, repeating
hz=lambda m:440*2**((m-69)/12)
def bass(filt=True):
    out=np.zeros(N); ph=np.random.default_rng(1).uniform(0,2*np.pi,40)
    for b in range(int(N/SR/BEAT_S)+1):
        a=int(b*BEAT_S*SR); e=min(N,int((b+1)*BEAT_S*SR)); 
        if a>=N: break
        f0=hz(BASS[b%16]); age=(np.arange(e-a))/SR; env=np.minimum(age/0.004,1)*np.exp(-age*1.2)
        for k in range(1,31):
            if k*f0>6000: break
            close=np.exp(-age*k*1.6) *0.75+0.25 if filt else 0.55   # the filter closing after each note
            out[a:e]+=env*close*np.sin(2*np.pi*k*f0*t[a:e]+ph[k])/k
    return out
def lead(skip=None):
    out=np.zeros(N); ph=np.random.default_rng(2).uniform(0,2*np.pi,20); h=BEAT_S/2
    for i in range(int(N/SR/h)+1):
        if i==skip: continue
        a=int(i*h*SR); e=min(N,int((i+1)*h*SR))
        if a>=N: break
        f0=hz(LEAD[i%16]); age=np.arange(e-a)/SR; env=np.minimum(age/0.003,1)*np.exp(-age*5)
        for k in range(1,13): out[a:e]+=env*np.sin(2*np.pi*k*f0*t[a:e]+ph[k])/k**1.3
    return out
def kick():
    out=np.zeros(N)
    for b in range(int(N/SR/BEAT_S)+1):
        a=int(b*BEAT_S*SR); e=min(N,a+int(0.25*SR))
        if a>=N: break
        age=np.arange(e-a)/SR; out[a:e]+=np.exp(-age*18)*np.sin(2*np.pi*(45*age+ (110/30)*(1-np.exp(-age*30))))
    return out
def win(a_s,b_s): return ((t>=a_s)&(t<b_s)).astype(float)

# ---------- the carrier ----------
CHIPS=np.random.default_rng(99).choice([-1.0,1.0],N)
def encode(img):
    bits=[]
    for r in range(ROWS):
        row=img[r].tobytes(); crc=zlib.crc32(row).to_bytes(4,'big')
        bits.append(np.unpackbits(np.frombuffer(row+crc,np.uint8)))
    b=np.concatenate(bits).astype(float)*2-1
    return np.repeat(b,SF)*CHIPS
def decode(resid):
    soft=(resid[:N]*CHIPS).reshape(-1,SF).sum(1); bits=(soft>0).astype(np.uint8).reshape(ROWS,BLOCK_BITS)
    img=np.zeros((ROWS,COLS),np.uint8); ok=np.zeros(ROWS,bool); errs=np.zeros(ROWS,int)
    for r in range(ROWS):
        by=np.packbits(bits[r]).tobytes(); img[r]=np.frombuffer(by[:COLS],np.uint8); ok[r]=zlib.crc32(by[:COLS])==int.from_bytes(by[COLS:],'big')
    return img,ok,bits

def mp3_roundtrip(x,ref,kbps=152):
    tmp=tempfile.mkdtemp(); a=os.path.join(tmp,'a.wav'); m=os.path.join(tmp,'a.mp3'); b=os.path.join(tmp,'b.wav')
    wavfile.write(a,SR,x.astype(np.float32)); subprocess.run(['ffmpeg','-v','error','-y','-i',a,'-c:a','libmp3lame','-b:a',f'{kbps}k',m],check=True)
    subprocess.run(['ffmpeg','-v','error','-y','-i',m,'-c:a','pcm_f32le',b],check=True); y=wavfile.read(b)[1].astype(float); shutil.rmtree(tmp)
    seg=ref[SR:SR*3]; best=max(range(0,4000),key=lambda L:float(np.dot(seg[::5],y[SR+L:SR*3+L:5])))
    y=y[best:best+N]; return np.pad(y,(0,N-len(y))),best

def main(out):
    os.makedirs(out,exist_ok=True); img=picture()
    B,L,K=bass(),lead(),kick(); music=0.9*B+0.5*L+0.8*K; music*=0.45/np.abs(music).max()
    g=0.45/np.abs(0.9*B+0.5*L+0.8*K).max(); gB,gL,gK=0.9*g,0.5*g,0.8*g
    code=encode(img); res={'bits_per_second':SR/SF,'seconds':N/SR,'music_rms_db':float(db(rms(music)))}
    def carrier(level_db): return code*rms(music)*10**(level_db/20)
    row_t=np.arange(ROWS)*BLOCK_SAMPLES/SR; row_e=row_t+BLOCK_SAMPLES/SR
    pics={}
    # R0 carrier alone
    im,ok,_=decode(carrier(-30)); res['R0']={'rows_ok':int(ok.sum())}; 
    mix=music+carrier(-30)
    # R1 exact project
    im,ok,_=decode(mix-music); res['R1']={'rows_ok':int(ok.sum())}; pics['R1 exact project']=(im,ok)
    # R2 four planted mistakes
    skip=int(round(7.0/(BEAT_S/2))); a7=skip*BEAT_S/2; b7=a7+BEAT_S/2
    WINS={'bass 1 dB loud':(3.0,4.0),'lead note missing':(a7,b7),'bass filter left out':(10.0,11.5),'lead one sample late':(14.0,15.0)}
    Bm=B*(1+(10**(1/20)-1)*win(3.0,4.0)); Bm=Bm*(1-win(10.0,11.5))+bass(filt=False)*win(10.0,11.5)
    Lm=lead(skip=skip); Lm=Lm*(1-win(14.0,15.0))+np.r_[0,Lm[:-1]]*win(14.0,15.0)
    model=gB*Bm+gL*Lm+gK*K; im,ok,_=decode(mix-model)
    touch={k:(row_e>a)&(row_t<b) for k,(a,b) in WINS.items()}; anyw=np.any(list(touch.values()),0); broken=~ok
    res['R2']={'rows_broken':int(broken.sum()),'each_mistake_rows_broken':{k:int((broken&v).sum()) for k,v in touch.items()},
               'share_of_broken_rows_in_a_window':float((broken&anyw).sum()/max(1,broken.sum())),'rows_outside_windows':int((~anyw).sum()),
               'rows_outside_windows_ok':int((ok&~anyw).sum()),'model_error_db_below_music':{k:float(db(rms((music-model)[int(a*SR):int(b*SR)]))-db(rms(music))) for k,(a,b) in WINS.items()},
               'windows_s':{k:[float(a),float(b)] for k,(a,b) in WINS.items()}}
    pics['R2 four planted mistakes']=(im,ok)
    # R3 no model
    im,ok,_=decode(mix); res['R3']={'rows_ok':int(ok.sum())}; pics['R3 no model of the music']=(im,ok)
    # R4 through MP3
    res['R4']={}
    if shutil.which('ffmpeg'):
        mm,_=mp3_roundtrip(music,music)
        for lv in (-30,-20,-10):
            y,lag=mp3_roundtrip(music+carrier(lv),music)
            im1,ok1,_=decode(y-music); im2,ok2,_=decode(y-mm)
            res['R4'][f'carrier {lv} dB']={'rows_ok_exact_model':int(ok1.sum()),'rows_ok_model_through_same_mp3':int(ok2.sum()),'lag_samples':int(lag),
                'leftover_db_below_music':float(db(rms(y-music-carrier(lv)))-db(rms(music)))}
            if lv in(-30,-10): pics[f'R4 after MP3 152k, carrier {-lv} dB under\n(model through the same MP3)']=(im2,ok2)
    json.dump(res,open(os.path.join(out,'results.json'),'w'),indent=1)
    wavfile.write(os.path.join(out,'music_carrying_the_picture.wav'),SR,np.round(mix*32767).astype(np.int16))
    try:
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
        n=len(pics)+1; fig,ax=plt.subplots(1,n,figsize=(3.1*n,4.3),dpi=200)
        ax[0].imshow(img,cmap='gray',vmin=0,vmax=255,interpolation='nearest'); ax[0].set_title('picture sent',fontsize=9)
        for a,(name,(im,ok)) in zip(ax[1:],pics.items()):
            rgb=np.stack([im]*3,-1).astype(float)/255; bad=~ok; rgb[bad,:,0]=np.clip(rgb[bad,:,0]*0.5+0.5,0,1); rgb[bad,:,1:]*=0.45
            a.imshow(rgb,interpolation='nearest'); a.set_title(f'{name}\n{int(ok.sum())} of {ROWS} rows pass',fontsize=8)
            if 'planted' in name:
                for k,(s,e) in WINS.items():
                    a.annotate(k,xy=(COLS-.5,(s+e)/2*SR/BLOCK_SAMPLES-.5),xytext=(COLS+3,(s+e)/2*SR/BLOCK_SAMPLES-.5),fontsize=5.5,va='center',annotation_clip=False,arrowprops=dict(arrowstyle='-',lw=.5))
        for a in ax: a.set_xticks([]); a.set_yticks([0,16,32,48,63]); a.set_yticklabels([f'{v*BLOCK_SAMPLES/SR:.0f} s' for v in (0,16,32,48,63)],fontsize=6)
        fig.suptitle('A picture carried under music. Time runs down. Red rows failed their check.',fontsize=10); fig.tight_layout(); fig.savefig(os.path.join(out,'picture_through_the_wave.png')); 
    except Exception as e: print('no picture:',e)
    print(json.dumps(res,indent=1))
if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else 'out')
