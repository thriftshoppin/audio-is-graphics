# Enigma factorization: master solve, inner solves and automation
Companion to [working model](ENIGMA_FACTORIZATION_WORKING_MODEL.md). Proposed architecture, not validated.

## Separation of responsibilities
Outer/master solve estimates desk graph D, shared automation A, routing, bus/master processing and cross-source relationships. Inner solves estimate source wiring theta_i and performance q_i conditional on the current desk hypothesis. Neither may silently absorb the other's error. The master evaluates the recomposed full mix, not a sum of independently mastered stems.

Let z=(theta,q), d=(D,A). F(z,d)=Master_d(InstrumentBus_d(sum_i Channel_i(S_i)), VocalBus_d(sum_j Channel_j(V_j))), with routing dependencies explicit.
Define L(z,d)=||Y-F(z,d)||^2 + lambda_s P_source(z) + lambda_d P_desk(d).
For fixed d, z*(d)=argmin_z L(z,d).
Outer solve: d*=argmin_d L(z*(d),d).
This is a profile optimization; approximate with alternating blocks, not an assertion of global convergence. Inner blocks can be coupled by collisions and sidechains. Use the full rendered residual for each block. Do not invert a nonlinear master by subtracting isolated mastered stems.

For a linear fixed desk and other sources fixed, R_i=Y-sum_{j!=i} T_j S_j; solve min ||R_i-T_i E(theta_i,q_i)||^2 + source penalties. For nonlinear desk, use R=Y-F and candidate full-render differences Delta_i=F(z+delta_i,d)-F(z,d); minimize ||R-Delta_i||^2 plus penalties. Same for desk updates. A shared change must predict all affected channels and held-out observations.

## Automation is a function, not a per-bin correction
Use absolute integer tick u (existing ruler: 11 ticks/sample, 288000 ticks/beat at 48kHz/110 BPM). For parameter p on node i:
a_ip(u)=a0_ip + sum_l c_ipl b_l(u)
where b_l are declared piecewise constant/linear or spline basis functions with shared knot addresses. For linear interpolation between knots u_l and u_(l+1):
a(u)=a_l+(a_(l+1)-a_l)*(u-u_l)/(u_(l+1)-u_l).
Gain in amplitude: G(u)=10^(a_gain_dB(u)/20).
Pan example (equal power, p in [-1,1]): L=cos(pi*(p+1)/4), R=sin(pi*(p+1)/4).
Pitch modulation: f(u)=f0*2^(a_pitch_cents(u)/1200); integrate frequency over time to obtain phase, do not reset phase at knots.
Filter automation: H(f,u)=H(f; a_cutoff(u),a_Q(u),...). For rapid/stateful changes use the time-domain filter with continuous state rather than independent STFT multiplication.
Source automation (oscillator/filter/patch) changes E(theta,q,a_source); channel automation changes Channel_d; bus/master automation changes shared processing. Keep these ownership levels distinct.
Sidechain is signal-dependent control, not necessarily authored automation:
e[n]=alpha*e[n-1]+(1-alpha)*abs(kick[n]); alpha=exp(-1/(fs*tau)), select attack/release tau according to detector direction.
g[n]=10^(-max(0,20log10(max(e[n],eps))-T)*(1-1/ratio)/20).
bass_out[n]=g[n]*bass_in[n].
This is an illustrative compressor, not a claim about the song's actual plugin.
Penalize excess knots and variation: P_A=lambda_K*N_knots+lambda_TV*sum_l |a_(l+1)-a_l|; choose penalty on training fixtures, not hidden truth. Allow explicit discontinuities where supported. Separate repeated automation patterns from absolute song automation.

## Execution
seed = RoughSeparate(Y)
initialize source wirings, performances, desk and automation
repeat:
    freeze desk/automation; solve inner source blocks against full render
    freeze wiring; solve performance blocks
    freeze sources; solve channel/bus/master parameters and automation
    re-render all affected nodes; evaluate full residual
    accept only objective-improving updates under declared constraints
    test held-out prediction and wrong-wiring controls
return factors, uncertainty, unresolved residual
Do not use held-out ground truth for iterative tuning; reserve final test fixtures.

## Tests
1. Known fixed desk, varying source velocity; reject a spurious gain automation explanation when independent anchors permit.
2. Fixed source wiring, known gain/pan/filter curves; recover curves and knot timing on held-out loops.
3. Known sidechain detector; compare source envelope-only model vs desk-coupled model on unseen kick patterns.
4. Shared master gain/compression; test whether one shared function predicts multiple simultaneous source changes better than independent source edits.
5. Factor ambiguity control: source amplitude vs desk gain, source envelope vs channel automation, source filter vs channel EQ. Report equivalence classes when observations cannot distinguish them. A gauge convention is not recovery of historical settings.
Score inner sources, automation curves (parameter and rendered effect), desk relationships, and master residual separately. Require per-source improvement over seed/even split, held-out generalization and negative controls. No claim of unique recovery from residual alone.
