# Formula Sheet
2026-12-21 | Consolidated from working model, master/inner spec, diagnostic refinements, and stereo/skyline expansion

## Forward model

\[
Y = \operatorname{Master}_D\Bigl(
  \operatorname{InstrumentBus}_D\bigl(\sum_i \operatorname{Channel}_D(S_i)\bigr),\;
  \operatorname{VocalBus}_D\bigl(\sum_j \operatorname{Channel}_D(V_j)\bigr)
\Bigr)
\]

## Source Enigma

\[
S_i(t) = \sum_n \operatorname{Enigma}(\theta_i, q_i, t - t_n)
\]

\[
\operatorname{Enigma}(\theta, q, \tau) = \sum_k A_k(\theta, q, \tau)\cos\bigl(\phi_k(\theta, q, \tau)\bigr) + \eta(\tau)
\]

\[
A_k = g(v)\, H_k(p, v)\, E_k(\tau, p, v)
\]

\[
\phi_k(\tau) = \phi_k(0) + 2\pi\int_0^\tau f_k(u)\,du
\]

## Velocity-dependent skyline

\[
\log H_k(p,v) = \log H_{k,0}(p) + \sum_r \beta_{k,r} B_r(v) - \log Z(p,v)
\]

where \(B_r(v_{\mathrm{ref}})=0\), \(Z\) restores \(\sum_k H_k^2=1\), and \(\beta_{k,r}\) is smooth over \(\log k\).

## Automation (absolute integer tick \(u\))

\[
a_{i,p}(u) = a_{i,p}^0 + \sum_l c_{i,p,l}\, b_l(u)
\]

Linear interpolation between knots:

\[
a(u) = a_l + (a_{l+1}-a_l)\frac{u-u_l}{u_{l+1}-u_l}
\]

Gain (amplitude):

\[
G(u) = 10^{a_{\mathrm{gain\,dB}}(u)/20}
\]

Pitch modulation:

\[
f(u) = f_0\, 2^{a_{\mathrm{pitch\,cents}}(u)/1200}
\]

(Phase obtained by integrating frequency; do not reset at knots.)

## Stereo channel operator

For mono source \(i\):

\[
\begin{bmatrix} Y_{i,L}(f,u) \\ Y_{i,R}(f,u) \end{bmatrix}
= \begin{bmatrix} h_{i,L}(f,u) \\ h_{i,R}(f,u) \end{bmatrix} S_i(f,u)
\]

\[
h_{i,L} = H_i^+(f,u)\, e^{-(l_i(f,u)+j\delta_i(f,u))/2}
\]

\[
h_{i,R} = H_i^+(f,u)\, e^{+(l_i(f,u)+j\delta_i(f,u))/2}
\]

\(H_i^+\) carries common gain, EQ, phase, and delay. \(l_i(f,u)\) is log amplitude ratio (right/left). \(\delta_i(f,u)\) is right-minus-left phase. Static pan is the special case of constant \(l_i\) and \(\delta_i=0\) or pure delay slope.

Phase decomposition:

\[
\delta(f,u) = -2\pi f\Delta\tau(u) + \delta_{\mathrm{res}}(f,u)
\]

Bus-level stereo (unitary mid-side):

\[
\begin{bmatrix} Y_M \\ Y_S \end{bmatrix}
= \frac{1}{\sqrt{2}}\begin{bmatrix} 1 & 1 \\ 1 & -1 \end{bmatrix}
\begin{bmatrix} Y_L \\ Y_R \end{bmatrix}
\]

General bus operator is a \(2\times2\) complex matrix \(M(f,u)\). \(D\) declares the active family: source placement \((l_i,\delta_i)\), bus mid-side processing, or constrained general matrix.

## Master / inner solves

\[
z^*(d) = \arg\min_z L(z, d)
\]

\[
d^* = \arg\min_d L(z^*(d), d)
\]

## Residuals (diagnostic vector)

Wiring (aggregate + per-cell):

\[
L_W^{(i)} = \frac{\sum_{\Omega_i}|R|^2}{\sum_{\Omega_i}|X|^2+\epsilon}
\]

\[
e_c = \frac{\|R_c\|^2}{\|X_c\|^2+\epsilon}
\]

Report median, IQR, max, and cell count of \(e_c\).

Performance (normalized signed projection):

\[
r_i(u) = \frac{\operatorname{Re}\langle \widehat{S}_i, R\rangle_u}{\|\widehat{S}_i\|_u^2+\epsilon}
\]

\[
\rho_{i,s} = \operatorname{corr}_s(v_i, r_i)
\]

Skyline (velocity reshape):

Decompose log-amplitude error per event/partial/frame:

\[
l_{n,k,m} = a_n + s_{n,k} + q_{n,k,m}
\]

with constraints \(\sum_k \omega_{n,k} s_{n,k}=0\) and \(\sum_m w_{n,k,m} q_{n,k,m}=0\). \(a_n\) is common level, \(s_{n,k}\) is skyline shape, \(q\) is envelope. Weights \(\omega_{n,k}\propto H_k^2\).

\[
L_{\mathrm{skyline}}\ \text{reports}\ \beta_{k,r},\ \mathrm{RMS}\ s_{n,k},\ \text{held-out pull}.
\]

Stereo:

Project residual onto left/right templates to obtain \(\alpha_L(b),\alpha_R(b)\). Decompose:

\[
\alpha_+(b) = \frac{\alpha_R(b)+\alpha_L(b)}{2},\qquad
\alpha_-(b) = \frac{\alpha_R(b)-\alpha_L(b)}{2}
\]

\[
\operatorname{Re}\alpha_-(b)\approx\frac{\Delta l(b)}{2},\qquad
\operatorname{Im}\alpha_-(b)\approx\frac{\Delta\delta(b)}{2}
\]

\(L_{\mathrm{stereo}}\) reports \(\alpha_-(b)\), standard error, mid/side residuals, and held-out pull. Low predicted energy in a channel yields INSUFFICIENT_EVIDENCE.

Desk (must travel):

\[
\delta c^* = \arg\min_{\delta c} L_{\mathrm{fit}}(\delta c)
\]

\[
\Delta_{D,s} = L_s(0) - L_s(\delta c^*)
\]

Require \(\Delta_{D,s} \ge 0\) (within pre-declared tolerance on real audio) on every observation governed by the same function.

Cross-term:

\[
|X|^2 = |aB|^2 + |bS|^2 + 2\operatorname{Re}(aB\overline{bS})
\]

\[
L_C = \bigl\||X|^2 - |aB|^2 - |bS|^2 - C_{BS}\bigr\|^2
\]

(\(C_{BS}\) predicted from frozen phase, not fitted on the same cells.)

## Tangent-block accounting

Jointly project residual onto derivative subspaces for:
- Common gain (\(g(v)\) and desk gain)
- Skyline velocity (\(\beta_{k,r}\))
- Envelope (\(E_k\) parameters)
- Channel EQ (common frequency response)
- Stereo level (\(l(f,u)\) or bus width)
- Stereo phase (\(\delta(f,u)\) or bus relative phase)
- Master (nonlinear bus interaction)

Allocate pull symmetrically. High canonical correlation between blocks forces AMBIGUOUS.

## Diagnostic contract

Each entry reports:
- Rule, Source, AbsoluteTick, Segment
- FrozenParameters, ReleasedParameters
- ResidualBefore, ResidualAfter
- PerCellDistribution, SignedProjection, HeldOutImprovement
- Status: PASS | CONTRADICTION | AMBIGUOUS | INSUFFICIENT_EVIDENCE

## Compiler output

\[
\mathbf{L} = \begin{bmatrix}
L_W \\ L_P \\ L_{\mathrm{skyline}} \\ L_{\mathrm{stereo}} \\ \Delta_D \\ L_C \\ L_{\mathrm{Master}}
\end{bmatrix}
\]

The compiler returns the candidate render, the residual, and \(\mathbf{L}\). Que queries which component is nonzero, at which tick, under which freeze, and whether the correction traveled.
