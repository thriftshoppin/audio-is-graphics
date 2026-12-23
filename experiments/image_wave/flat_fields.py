"""Flat-field pictures through the same wave: solid black, solid colour, two-colour checkerboard. Run: python3 flat_fields.py OUTDIR"""
import numpy as np, sys, os, json, shutil
import image_wave as W
ORANGE,TEAL,BLACK=236,22,0
def rgb332(b): b=b.astype(int); return np.stack([(b>>5)/7,((b>>2)&7)/7,(b&3)/3],-1)
def main(out):
    os.makedirs(out,exist_ok=True); y,x=np.mgrid[0:W.ROWS,0:W.COLS]
    PICS={'solid black':np.full((64,64),BLACK,np.uint8),'solid orange':np.full((64,64),ORANGE,np.uint8),
          'checkerboard':np.where(((x//8)+(y//8))%2==0,ORANGE,TEAL).astype(np.uint8)}
    B,L,K=W.bass(),W.lead(),W.kick(); g=0.45/np.abs(0.9*B+0.5*L+0.8*K).max(); gB,gL,gK=0.9*g,0.5*g,0.8*g; music=gB*B+gL*L+gK*K
    skip=int(round(7.0/(W.BEAT_S/2))); a7=skip*W.BEAT_S/2; WINS=[(3.0,4.0),(a7,a7+W.BEAT_S/2),(10.0,11.5),(14.0,15.0)]
    Bm=B*(1+(10**(1/20)-1)*W.win(3.0,4.0)); Bm=Bm*(1-W.win(10.0,11.5))+W.bass(filt=False)*W.win(10.0,11.5)
    Lm=W.lead(skip=skip); Lm=Lm*(1-W.win(14.0,15.0))+np.r_[0,Lm[:-1]]*W.win(14.0,15.0); model=gB*Bm+gL*Lm+gK*K
    row_t=np.arange(W.ROWS)*W.BLOCK_SAMPLES/W.SR; row_e=row_t+W.BLOCK_SAMPLES/W.SR; inwin=np.any([(row_e>a)&(row_t<b) for a,b in WINS],0)
    mp3=shutil.which('ffmpeg') is not None; mm=W.mp3_roundtrip(music,music)[0] if mp3 else None
    res={}; shown={}
    for name,img in PICS.items():
        car=W.encode(img)*W.rms(music)*10**(-30/20); mix=music+car; conds={}
        conds['exact project']=W.decode(mix-music); conds['four planted mistakes']=W.decode(mix-model); conds['no model']=W.decode(mix)
        if mp3:
            ymp=W.mp3_roundtrip(mix,music)[0]; conds['after MP3, exact model']=W.decode(ymp-music); conds['after MP3, model through same MP3']=W.decode(ymp-mm)
        conds['dead pipe (silence in)']=W.decode(np.zeros(W.N)); stuck=np.full((64,64),ORANGE,np.uint8); conds['stuck pipe (all orange out)']=(stuck,np.zeros(64,bool),None)
        res[name]={}
        for c,(im,ok,_) in conds.items():
            wrong=im!=img; r={'pixels_match':float(1-wrong.mean()),'rows_pass_check':int(ok.sum()),'wrong_pixels':int(wrong.sum())}
            if c=='four planted mistakes': r['wrong_pixels_outside_planted_windows']=int(wrong[~inwin].sum()); r['rows_with_a_wrong_pixel']=int(wrong.any(1).sum())
            res[name][c]=r
        shown[name]=(img,conds)
    json.dump(res,open(os.path.join(out,'results_flat_fields.json'),'w'),indent=1)
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    cn=list(next(iter(shown.values()))[1].keys()); fig,ax=plt.subplots(3,len(cn)+1,figsize=(2.2*(len(cn)+1),7.4),dpi=200)
    for i,(name,(img,conds)) in enumerate(shown.items()):
        ax[i,0].imshow(rgb332(img),interpolation='nearest'); ax[i,0].set_title('sent: '+name,fontsize=8)
        for j,c in enumerate(cn):
            im=conds[c][0]; ax[i,j+1].imshow(rgb332(im),interpolation='nearest'); ax[i,j+1].set_title(f"{c}\n{100*res[name][c]['pixels_match']:.1f}% of pixels match",fontsize=6.5)
    for a in ax.ravel(): a.set_xticks([]); a.set_yticks([0,32,63]); a.set_yticklabels(['0 s','9 s','17 s'],fontsize=5)
    fig.suptitle('Flat pictures through the wave. Time runs down. Any pixel off its colour is the pipe, not the picture.',fontsize=10); fig.tight_layout(); fig.savefig(os.path.join(out,'flat_fields_through_the_wave.png'))
    for n,v in res.items():
        print(n)
        for c,r in v.items(): print('   %-36s %6.1f%% match  rows %2d'%(c,100*r['pixels_match'],r['rows_pass_check']),{k:x for k,x in r.items() if 'outside' in k or 'rows_with' in k} or '')
if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else 'out')
