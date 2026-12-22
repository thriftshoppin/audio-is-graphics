# Enigma factorization — working model
2026-12-21 | Mac and Willow | Proposed, not validated

## Thesis
Music is a composed system of source wirings, performances and desk relationships. The separator supplies a seed, not the answer. Recover the factors against the immutable original; use subtraction to challenge the explanation. Superposition holds at linear summing nodes, not necessarily through nonlinear processing.

## Forward model
Let Y be the stereo recording, theta source wiring, q performance, D desk graph.
```
S_i = Enigma(theta_i, q_i)
V_j = Enigma(theta_j, q_j)
Z_i = Channel_D(S_i; routing, sidechains, sends)
U_j = Channel_D(V_j; routing, sidechains, sends)
I = InstrumentBus_D(sum_i Z_i)
V = VocalBus_D(sum_j U_j)
Y_hat = Master_D(I, V)
Y_hat = F(theta, q, D)
```
The desk is a graph, not a fixed plugin order; sidechain inputs and shared sends must be represented explicitly. A linear channel may be G(t) H(f,t) exp(-j 2 pi f d) S(f,t), as a local approximation. A sidechain example is Z_bass(t)=S_bass(t)*GainEnvelope[S_kick](t). Nonlinear master processing can generate new components and cannot generally be distributed over the sources.

## Source wiring
For note n with onset t_n and local time tau=t-t_n:
```
S_i(t) = sum_n Enigma(theta_i,q_in,t-t_n)
Enigma(theta,q,tau) = sum_k A_k(theta,q,tau)*cos(phi_k(theta,q,tau)) + eta(tau)
A_k = g(v)*H_k(p,v)*E_k(tau,p,v)
phi_k(tau) = phi_k(0) + 2*pi*integral_0^tau f_k(u) du
```
H is the skyline, E the harmonic-specific attack/envelope, g level, eta nonharmonic content. Velocity can reshape H and E. Normalize H and E at declared reference conditions to reduce scale ambiguity. This additive model is a starting approximation; interacting voices, inharmonic sources and stateful instruments may require extensions. Wiring is shared across a segment; performance changes within its permitted family. A time shift changes harmonic phases proportionally to frequency, not necessarily by one common complex scalar.

## Factorization
At a linear summing node in complex STFT coordinates, with fixed aligned templates:
```
X[k,t] = sum_i W[k,i]*C[i,t]
X = W C
```
For pitch, velocity, timing and modulation dependent templates use X_t = W_theta(q_t) C_t, or render in time domain before STFT. A candidate local ownership swap must remain consistent with other observations of the same wiring. If it requires changing the wiring arbitrarily, reject it. For two sources, power includes the cross term:
```
|aB+bS|^2 = |aB|^2 + |bS|^2 + 2 Re(aB conj(bS))
```
Do not subtract powers as though independent. Use complex amplitudes or waveform residuals.

### Worked toy case
B=(1,.5,.25), S=(.25,.5,1), X=(2.75,2.5,3.5), aligned phases.
a+.25b=2.75; .5a+.5b=2.5; .25a+b=3.5.
a+b=5; 5-.75b=2.75; b=3; a=2.
Third harmonic predicts .25*2+3=3.5. Residual zero. This is a known-template illustration, not blind recovery. With full column rank W, solve C=W^+X; report singular values and conditioning. Rank deficiency leaves ambiguity.

## Reverse pipeline
```
Y = immutable_original
seed = RoughSeparate(Y)
theta = LearnWiring(ClearestFragments(seed))
q = ReadPerformance(Y, theta)
D = InitializeDesk(Y, theta, q)
repeat:
    candidate = Render(theta, q, D)
    residual = Y - candidate
    contradictions = Query(residual)
    correction = Factor(contradictions)
    theta, q, D = Refine(correction)
    VerifyAgainstHeldOutObservations()
return theta, q, D
```
Optimize ||Y-F(theta,q,D)||^2 + lambda P(theta,q,D), with explicit shared-wiring, performance and desk constraints. Use alternating updates initially; freeze wiring while estimating performance, then freeze performance while refining wiring, then desk. Compare joint refinement. Residual correlation with attacks, velocity or desk controls suggests a missing factor but does not uniquely identify it. Do not simply add residual back and claim recovery. Preserve integer tick addressing and phase-coherent rendering.

## Working test model
Build a deterministic synthetic fixture at 48 kHz stereo, 110 BPM, four-bar loops, with bass, chord synth, kick and a synthetic voiced source. Keep dry sources, processed channels, buses, master, MIDI/performance and desk settings as hidden ground truth. Use the existing synthetic benchmark harness where practical; no copyrighted audio in tracked files.

Stage A: two fixed distinct complex templates, varying levels and known phase; verify analytic least squares and exact reconstruction in noise-free full-rank case.
Stage B: render repeated notes with different pitch, velocity, attack and phase; force overlapping harmonics; learn templates from imperfect seeds, not oracle stems. Test held-out notes and loop passes.
Stage C: add vocals, stereo routing, EQ, gain automation and kick sidechain. Compare recovery with desk frozen versus inferred.
Stage D: add shared reverb, compression and saturation, then clipping as an explicit non-identifiable stress case.

Seed controls: even split, deliberately contaminated stems (e.g. swap 10%, 25%, 50% of another source), scrambled wiring, wrong-note/wrong-bar and absent-source controls. Compare separator alone, independent bin fit, fixed-template fit, and full factorized refinement. Include oracle-template and oracle-desk runs only as labeled upper bounds. Use multiple independent random seeds; split by entire loop/notes before tuning. Never use hidden truth for inference or stopping.

## Evaluation and falsification
Report per-source complex error, waveform normalized error and SI-SDR improvement, absolute level error, phase error, held-out prediction error, desk parameter error where identifiable, mixture residual and residual structure. Compare each source against its seed and even split, not merely aggregate mixture error. Report coverage, conditioning and uncertainty across independent fixtures. For nonlinear master, score sources at their pre-master reference nodes rather than pretending independently mastered stems sum exactly.

Proposed pass gate: both colliding sources improve over seed and even split on held-out data with paired uncertainty excluding zero; absent-source control must not invent meaningful energy; scrambled/wrong wiring must perform worse on held-out observations. Predeclare thresholds and sample count before running. If correct wiring cannot outperform scrambled wiring or seed under full-rank known-model conditions, reject or debug the solver. If oracle succeeds but blind seed fails, isolate initialization/identifiability. If distinct source/desk solutions fit equally well, report equivalence class rather than unique recovery.

## Limits
Y=gS=(g/2)(2S): source level and desk gain can be indistinguishable. Blind X=WC also admits W'=WA, C'=A^-1 C for invertible A absent constraints. Normalize, anchor and test identifiability; clipping destroys information. A small or unstructured residual is necessary evidence, not proof of original wiring. The goal is a defensible executable explanation, and exact original recovery only where identifiable.

## Status
This is a specification for a working test model, not a claim that the solver has been implemented or passed. The next action is to implement Stage A/B in the existing harness and publish per-source results and controls before expanding the model.
