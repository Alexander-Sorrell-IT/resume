# 01 · Domain-Agnostic Isomorphism

**Seeing the engine beneath the label.**

Most knowledge is stored in labelled folders — creative writing, software engineering, hardware, math — and switching tasks means switching folders, so ideas stay trapped in whichever rules belong to that folder. I skip the labels. Everything reduces to state, constraints, friction, and failure modes.

## The Pairing That Proves It

The clearest case is one problem that exists in two places at once, which I built from both ends.

**The data-destruction half** is `absence-ledger`: agents must separate genuine from forged historical records when half of every write is destroyed at write time, with zero stored values or hashes. The destruction is not a round number — 48 slots at angles `θ_j = 2πj / 48`, lossily masked at write, leaving a geometrically decaying 4-write orthonormal residue (`amp = 1.0`, `decay = 0.6`, swept `0..5.0` to confirm shortcut collapse above `amp >= 2.0`) alongside the 10-write continuous trajectory.

The insight is that **you do not mourn the missing bucket.** You measure the downstream coupled trajectory and the fading geometric residue left in what survives. The inverse of the data is the data.

**The memory half** is the same law running inside human cognition, and it is published. In the origin of Universe 01, the Bored God pulls realities like hair, the Lost Man's world shrinks when attention wanders, and the creation answers back and refuses to die. The horror is not simply that something was burned away — it is the surviving parallel thread that still registers the shape of what is gone.

Two domains, one physics, no gear-shift between them.

## Where This Actually Pays

- **Sandboxed execution ↔ character simulation.** A sandboxed process runs with strict resource bounds and terminates cleanly. A spoken performance runs an isolated psychological instance at full intensity and exits the process when the speech ends. Same discipline, different material.
- **Adversarial ML ↔ deterministic physics.** When an RL agent exploited a single-sine warp with a linear Fourier centroid over destroyed slot angles, I did not lower the difficulty. I hardened the physics — dual-harmonic warp `1.0 + 0.45·sin(s) + 0.30·sin(2s)` blinded the linear centroid completely while preserving nonlinear reference performance (Reference Val F1 `0.7250 → 0.7302`; Linear Baseline F1 `0.5186 → 0.4873`), then a 9-edge non-commuting circular trajectory with every partial window `w = 1..9` at or below the `0.6667` analytic floor.
- **Hardware diagnostics ↔ supply-chain audit.** `touchstone` reproduces a closed-source H100 sort flow to an identical md5 and matches factory disposition 10/10 on real boards, catching two boards shipped as BBX Pass while carrying 8 row-remaps — the same "prove the claim, don't trust the label" move that runs the software side.