"""Null test: does nothing in give nothing out? Run: python3 null_test.py   (needs ffmpeg for the FLAC and MP3 lines)"""
import numpy as np, subprocess, tempfile, os, json
from scipy.io import wavfile
from scipy.signal import stft, istft
import image_wave as W
def flac_md5(x):
    """MD5 of the audio inside a FLAC made from x (16-bit). Same audio gives the same hash."""
    t=tempfile.mkdtemp(); w=os.path.join(t,'a.wav'); f=os.path.join(t,'a.flac'); wavfile.write(w,W.SR,np.round(x*32767).astype(np.int16))
    subprocess.run(['ffmpeg','-v','error','-y','-i',w,'-c:a','flac',f],check=True)
    h=subprocess.run(['ffmpeg','-v','error','-i',f,'-f','md5','-'],capture_output=True,text=True).stdout.strip(); return h,os.path.getsize(f)
def carrier_present(resid):
    soft=(resid[:W.N]*W.CHIPS).reshape(-1,W.SF).sum(1); return float(np.mean(np.abs(soft)))
B,L,K=W.bass(),W.lead(),W.kick(); g=0.45/np.abs(0.9*B+0.5*L+0.8*K).max(); music=0.9*g*B+0.5*g*L+0.8*g*K
sil=np.zeros(W.N); out={}
h0,s0=flac_md5(sil); out['digital silence']={'flac_md5':h0,'flac_bytes':s0}
# 1 nothing carried, exact model taken off
r=music-music; h,s=flac_md5(r); out['music with nothing carried, exact model taken off']={'max_abs':float(np.abs(r).max()),'flac_md5_equals_silence':h==h0,'flac_bytes':s,'carrier_strength':carrier_present(r)}
# 2 the STFT round trip on silence and on music
_,_,Z=stft(sil,W.SR,nperseg=2048); _,y=istft(Z,W.SR,nperseg=2048); out['silence through the spectrum and back']={'max_abs':float(np.abs(y).max())}
_,_,Z=stft(music,W.SR,nperseg=2048); _,y=istft(Z,W.SR,nperseg=2048); e=y[:W.N]-music; h,s=flac_md5(e)
out['music through the spectrum and back, minus music']={'max_abs':float(np.abs(e).max()),'flac_md5_equals_silence':h==h0}
# 3 silence through MP3
y,_=W.mp3_roundtrip(sil+0,music) if False else (None,None)
t=tempfile.mkdtemp(); a=os.path.join(t,'a.wav'); m=os.path.join(t,'a.mp3'); b=os.path.join(t,'b.wav'); wavfile.write(a,W.SR,sil.astype(np.float32))
subprocess.run(['ffmpeg','-v','error','-y','-i',a,'-c:a','libmp3lame','-b:a','152k',m],check=True); subprocess.run(['ffmpeg','-v','error','-y','-i',m,'-c:a','pcm_f32le',b],check=True)
y=wavfile.read(b)[1].astype(float); h,s=flac_md5(y[:W.N]); out['silence through MP3 152k']={'max_abs':float(np.abs(y).max()),'flac_md5_equals_silence':h==h0,'samples_out_minus_in':int(len(y)-W.N)}
# 4 music with nothing carried, through MP3
ym,_=W.mp3_roundtrip(music,music); r=ym-music; h,s=flac_md5(r)
out['music, nothing carried, through MP3, exact model taken off']={'leftover_db_below_music':float(W.db(W.rms(r))-W.db(W.rms(music))),'flac_md5_equals_silence':h==h0,'flac_bytes':s,'carrier_strength':carrier_present(r)}
ym2,_=W.mp3_roundtrip(music,music); r=ym-ym2; h,s=flac_md5(r)
out['music, nothing carried, through MP3, model through the same MP3 taken off']={'max_abs':float(np.abs(r).max()),'flac_md5_equals_silence':h==h0,'flac_bytes':s,'carrier_strength':carrier_present(r)}
# 5 what the decoder says when there is nothing, and for reference when a picture is there
im,ok,_=W.decode(sil); out['decoder on nothing']={'picture_out':'all black' if not im.any() else 'not black','rows_pass_check':int(ok.sum()),'carrier_strength':carrier_present(sil)}
car=W.encode(W.picture())*W.rms(music)*10**(-30/20); out['reference: a real picture present']={'carrier_strength':carrier_present(car)}
json.dump(out,open('out/results_null.json','w'),indent=1)
for k,v in out.items(): print(k,'\n   ',v)
