## 1. MOT temperature (`rz_Bare3DMOT_EnsembleTemperature_12_14_26\Bare3DMOT_EnsembleTemperature_12_14_26.ipynb`)

The same setup (two cells, unchanged) is followed by a markdown cell, a helper cell, and three simulations.

### Method
- **`RK4St`** (from `atomsmltr.simulation`) is RK4 for the deterministic force plus random momentum kicks on every step (`du_fluct`). For each beam it draws:
  - absorption kicks: Gaussian, std √(R·dt)·ħk/m, along the beam;
  - emission kicks: Gaussian, std √(R·dt/3)·ħk/m, on each of x, y, z.

  The ensemble therefore heats as well as cools and settles at a steady-state temperature.
- **Temperature:** T_i = m·Var(v_i)/k_B over the ensemble, averaged over the second half of the run.
- **Lost atoms:** only atoms still within 200 µm of equilibrium at the end are counted (`trapped_mask`). In one run, a single escaped atom from the fast tail of the 100 µK start inflated T to about 10 µK and the cloud size to 30 µm. With it excluded, T was about 8.5 µK and the cloud about 5 µm.
- **Linearised check, `linear_model_temperature(cfg, r0)`:** k_B·T_i = D_i/β_i, where
  - β_i = −dF_i/dv_i, by finite difference at r0;
  - D_i = (ħk)²/2 · Σ_beams R_b (u_bi² + 1/3), with the rates R_b from `get_force_vec(u, cfg, return_list=True)`.
- **`equilibrium_position(cfg)`:** scans z downward from 0 for the first point where F_z > 0, then runs `brentq`. A plain `brentq(-5 mm, 0)` fails, because F_z < 0 at both ends: gravity wins where the MOT force has died off.
- **Reference scales:**
  - Doppler limit ħΓ/2k_B = 4.37 µK
  - Recoil temperature (ħk)²/(m·k_B) = 0.36 µK

### Results (δ = −1Γ, s₀ = 5 per beam, 415 A; my runs outside Jupyter)

| # | What | Result |
|---|---|---|
| 1 | Linearised model at r_eq (z_eq = −0.5 µm) | T_x = T_z = 8.46 µK, T_y = 7.08 µK |
| 2 | `RK4St`: 500 atoms, start at 100 µK with σ_r = 10 µm, 4 ms at dt = 1 µs. Takes about 70 s. | T_x = 8.4, T_y = 9.1, T_z = 8.4 µK (±0.5 µK statistical). **Mean 8.6 µK ≈ 2.0× Doppler ≈ 24× recoil.** Cloud rms σ_x ≈ 4.6, σ_y ≈ 3.4, σ_z ≈ 4.8 µm. Cools from 100 µK to steady state within about 0.3 ms. Velocity distributions are Maxwell–Boltzmann. |
| 3 | Detuning sweep at s₀ = 5: 200 atoms, 3 ms per point, each run starting at its own z_eq. Takes about 5 min. | See the table below. |

Sweep results (mean T over x, y, z):

| δ/Γ | −0.5 | −0.75 | −1 | −1.5 | −2 | −3 | −5 | −8 |
|---|---|---|---|---|---|---|---|---|
| T (µK) | ≈ 11.9 | ≈ 9.0 | ≈ 8.6 | ≈ 9.4 | ≈ 10.7 | ≈ 14.4 | ≈ 21 | ≈ 21 |
| z_eq (µm) | −0.5 | −0.4 | −0.5 | −0.8 | −1.3 | −3.3 | −13 | −51 |

- **Data provenance:** −0.5Γ to −1Γ come from the final code. −1.5Γ to −8Γ come from an earlier run that did not yet exclude escaped atoms, so those values could be slightly high.
- **Minimum:** about 8.5 µK at δ ≈ −1Γ, which is the current setting.
- **Model agreement:** the simulation matches the linearised model to within about 20% for |δ| ≤ 5Γ.
- **−8Γ:** the simulation falls below the model there. I never confirmed that point's `drift` value (the equilibration check, 3rd vs 4th quarter of the run), because the rerun that added the check was stopped after −1Γ. The first three points all had drift ≤ 1%.
- **T_y:** the simulated T_y (about 9 µK) does not show the model's lower value (7.1 µK). The model evaluates the polarization projections at a single point on the z axis, while the cloud samples the field-zero region, where the B direction changes from atom to atom.

### Caveats
- No cross-saturation between the six beams, so the heating from power broadening is probably overestimated.
- Gaussian kick approximation with R·dt < 1 per step. The variance is still right, but the step-by-step statistics are not exactly Poissonian.
- The kicks are random on every run (`RK4St` makes its own unseeded rng), so expect ±0.5 µK run-to-run variation. Atoms occasionally escape from a hot start.
- At s₀ = 5, intensity is what keeps T at about 2× the Doppler limit. Getting closer to 4.4 µK needs lower intensity.

---

## 2. Possible next steps

- Sweep detuning (for example −1Γ to −50Γ) and intensity in the capture simulation to find settings that capture the push-beam velocities from the 2D MOT.
- Look into frequency-broadened ("modulated") 556 nm beams. Each frequency component would need its own coupling or laser in atomsmltr.
- Run an intensity sweep of the MOT temperature. `build_config(detuning, intensity)` in the temperature notebook already takes intensity.
- Fix the beam-label comments in the setup cell.