"""Clean synthetic known-relationship control; not blind separation."""
import numpy as np
from scipy import signal

def main():
    fs = 48000
    t = np.arange(fs) / fs
    a = np.exp(2j*np.pi*443.7*t)
    b = .7*np.exp(2j*np.pi*451.9*t)
    q1, q2 = np.exp(-.8j), np.exp(1j)
    left, right = a+b, q1*a+q2*b
    aa = (q2*left-right)/(q2-q1)
    bb = (right-q1*left)/(q2-q1)
    print("condition", np.linalg.cond([[1,1],[q1,q2]]))
    print("known-ratio source RMSE", np.sqrt(np.mean(abs(aa-a)**2)), np.sqrt(np.mean(abs(bb-b)**2)))
    for f in (443.7,451.9):
        probe = np.exp(-2j*np.pi*f*t)
        l, r = np.mean(left*probe), np.mean(right*probe)
        d = np.linspace(-np.pi,np.pi,2048)
        p = abs(np.exp(1j*d/2)*l+np.exp(-1j*d/2)*r)**2
        print("steering",f,d[np.argmax(p)],"null dB",10*np.log10(max(p.min(),1e-30)/p.max()))
    pcm = np.stack([left.real,right.real])
    _, _, z = signal.stft(pcm,fs=fs,nperseg=1024,axis=-1)
    _, restored = signal.istft(z,fs=fs,nperseg=1024)
    print("Enigma roundtrip RMSE",np.sqrt(np.mean((pcm-restored[:,:pcm.shape[1]])**2)))
if __name__ == "__main__":
    main()
