# Yb174 3D MOT simulation in atomsmltr

Notes from a Claude Code session on 2026-12-14. The work was to check that the 3D MOT setup in
`rz_3DMOT_Debugging_12_14_26\3DMOT_Debugging_12_14_26.ipynb` is configured correctly, then add simulations
that test it and plot the results.

---

## 1. Environment

- **Package:** atomsmltr 0.1.5 (https://atomsmltr.readthedocs.io/en/latest/), plus magpylib 5.2.3, numpy 2.5.1 and scipy.

---

## 2. The setup (user's cells, unchanged)

- **Atom:** `Ytterbium()`, transition `"intercombination"` (556 nm ¹S₀→³P₁).
  - Γ = 2π × 182 kHz
  - Landé g = 1.493
  - Isat = 1.385 W/m² (0.139 mW/cm²)
  - λ = 555.802 nm
- **Coils:** `include.mot3d_coil(I=415, config="AH")`
  - One loop per coil, diameter 2 × 2.15 in ≈ 10.9 cm.
  - Coils at z = ±d/4, so the separation equals the coil radius (Helmholtz spacing, but with anti-Helmholtz currents).
  - Rotated 90° about x with `R.from_euler('x', 90, degrees=True)`, which moves the coil axis from z to y.
  - Wrapped with `MagpylibWrapper`.
- **Beams:** six `GaussianLaserBeam`s at 556 nm, waist 7 mm, all with `waist_position=(0,0,0)`.

  | Beam | Direction | Polarization |
  |---|---|---|
  | 1 | (1,0,1) | L |
  | 2 | (−1,0,−1) | L |
  | 3 | (1,0,−1) | L |
  | 4 | (−1,0,1) | L |
  | 5 | (0,1,0) | R |
  | 6 | (0,−1,0) | R |

  - Intensity: `set_power_from_I(5*Isat)`.
- **Gravity:** `ConstantForce((0,0,-m*g))`.
- **Coupling:** every laser is coupled to `"intercombination"` with detuning `-1*intercombination.Gamma`.

---

## 3. atomsmltr conventions (checked in the installed source)

- **Detuning** (`Configuration.add_atomlight_coupling`): in rad/s, defined as δ = ω_L − ω_0. Negative means red-detuned.
- **Beam direction:** normalised internally, so (1,0,1) needs no 1/√2.
- **`GaussianLaserBeam.set_power_from_I(I)`:** sets the **peak** intensity, P = I·π·w²/2.
- **Polarization:** defined in the laser frame, with propagation along z.
  - Circular polarizations use the observer convention.
  - Internally a Poincaré vector: (0,0,1) is circular right, (0,0,−1) is circular left.
  - The σ+/σ−/π fractions are found by projecting onto the local B direction (`LaserBeam.get_polarization_quant(B)`).
- **Force model** (`simulation/simulator/simbase.py::_get_force_vec`):
  - For each coupled laser, it computes the scattering rate from intensity, |B|, the polarization projection, and δ plus the Doppler shift (−k·v).
  - The force is ħk × rate along the beam's unit vector. Constant forces such as gravity are then added.
  - **Beams are added independently, with no cross-saturation.** The peak force along x and z, where four diagonal beams contribute, can therefore exceed what a single pair gives.
- **`Configuration` stores shallow copies of the objects you add.** To change a laser after adding it, use `config.update_objects(...)`, or build a new config.
- **Force at arbitrary points:** `from atomsmltr.simulation.simulator.simbase import get_force_vec`.
  - Input `u` has shape (..., 6) = (x, y, z, vx, vy, vz).
  - Returns a force of shape (..., 3), and is vectorised.
- **`RK4(config).integrate(u0, t)`:** `u0` can have shape (N, 6), so many atoms are integrated at once.
  - `res.y` has shape (N, 6, Nt).
  - `res.y_last` holds the final state.
  - The time step is set by the spacing of `t`.
- **`config.getB(pos)`:** returns the field in tesla.

---

## 4. Configuration review: verdict is a valid 3D MOT

| Item | Finding |
|---|---|
| Field | Coil axis along **y**. dB_y/dy = +15.0 G/cm; dB_x/dx = dB_z/dz = −7.5 G/cm (ratio −2.00, ∇·B ≈ 0). |
| Beam geometry | Two orthogonal diagonal pairs in the x–z plane plus one pair along y. All three pairs are mutually orthogonal. |
| Polarizations | Correct. The four diagonal beams lie in the radial plane and share one handedness (L); the pair along the coil axis has the opposite handedness (R). The force is restoring on all axes; flipping all six makes it anti-restoring. |
| Detuning | Units and sign are correct (−2π × 182 kHz, red). |
| Intensity | s₀ = 5 per beam (peak), about 0.53 mW per beam. |
| Gravity | Along −z, perpendicular to the coil axis and in the plane of the diagonal beams. |

**Minor issue:** the comments in the setup cell call beams 1–2 the "Vertical pair (+z,−z)" and beams 3–4 "Horizontal pair 1 (+x,−x)". Both are actually diagonal pairs in the x–z plane.

**Physics caveat (not a bug):** with δ = −1Γ and 7.5–15 G/cm, an atom at rest is resonant only within about 58 µm (along y) or 116 µm (along x and z) of the centre. The MOT works but is tiny, and its capture velocity is low. For loading from the 2D MOT and push beam, consider:
- a much larger red detuning,
- more intensity, or
- frequency broadening.

---

## 5. Simulations added to the notebook

New cells come after the user's two setup cells: a markdown review cell, a helper cell, then a markdown header, simulation cell and plot cell for each simulation.

**Helper cell:**
- Defines `build_config(pols, detuning, include_gravity=True)`, which rebuilds the config from copies of `laser_3DMOT`.
- Defines `flip()` and `config_flipped`, the negative control with every polarization flipped.
- Plot colours: x `#2a78d6`, y `#eb6834`, z `#1baf7a`. x is drawn dashed because its curves sit exactly on top of z's.
- Variables used from the setup cell: `config`, `laser_3DMOT`, `polarizations`, `detuning_3D_mot`, `gravity`, `grav_force`, `mag_field_3D_MOT`, `atom`, `intercombination`, `m`, `g`, `coilCurr`, `laser_waist_3DMOT`, `laser_intensity_3DMOT`.

| # | What it does | Result (δ = −1Γ, s₀ = 5, 415 A) |
|---|---|---|
| 1 | Field component along each axis over ±10 mm; gradients; resonance radius for an atom at rest | Values as in section 4; resonance radius 58 µm (y), 116 µm (x, z) |
| 2 | Force vs. displacement over ±1.5 mm at v = 0, gravity subtracted, for the configured and flipped setups | Configured setup is restoring on all axes: k = −5.9e−18 N/m (x, z), −9.4e−18 N/m (y), giving f ≈ 721 Hz and 907 Hz. Peak force about 150–180 mg near ±0.1 mm. Flipped setup is anti-restoring. |
| 3 | Force vs. velocity at the centre over ±1 m/s | Damping on all axes: β ≈ 5.4e−21 kg/s, m/β ≈ 54 µs. Overdamped, since β/m > 2ω. Peak about 210 mg (x, z) and 150 mg (y) near 15 cm/s. |
| 4 | x–z force map with gravity (streamplot over ±0.4 mm); `brentq` for the equilibrium z | Gravity shifts the centre by z_eq ≈ −0.5 µm (negligible) |
| 5 | RK4, 5 ms, dt = 1 µs. Atoms start ±0.3 mm off-centre or with ±20 cm/s kicks along each axis, for both setups | All atoms come back within 30 µm of equilibrium. The ±0.3 mm x and z starts are still about 13 µm away after 5 ms, because they begin in the weak-force wings of an overdamped trap. The flipped setup expels the atoms. Takes about 85 s. |
| 6 | Capture: atoms start 7 mm (one waist) out and move straight in along a beam axis at v = 0.5–5 m/s in 0.1 m/s steps. RK4 for 15 ms. Captured means within 0.5 mm of equilibrium at the end. | Captured at 0.5–2.0 m/s for diagonal (+x,+z), 0.5–1.9 m/s for diagonal (+x,−z), and 0.5–1.0 m/s along y (coil axis). Takes about 150 s. |

Notes on simulation 6:
- Speeds below 0.5 m/s were left out because those atoms don't reach the centre within 15 ms.
- In the phase-space plot, lost atoms get a small velocity kick near y ≈ −1 mm and then fly straight through.

---

## 6. Atom-array simulations (session of 2026-12-16)

Two more simulations were added at the end of `rz_3DMOTCoil_test/3DMOT_Debugging_12_14_26.ipynb`, each as a markdown cell, a simulation cell and plot cells. The whole notebook was executed with `jupyter nbconvert --execute --inplace`, so the outputs are saved in the file (about 6-8 minutes in total).

| # | Setup | Result (δ = −1Γ, s₀ = 5, 415 A) |
|---|---|---|
| 7 | 11×11 array of atoms, 1 mm × 1 mm in x and y, starting at z₀ = −7 mm and moving in +z at v₀ = 1.0 m/s. RK4, 15 ms, dt = 2 µs, gravity on, no push beam. Captured means within 0.5 mm of the centre at the end. Plots: capture map in the starting (x, y) plane, and 3D trajectories with captured and not captured in separate panels. | 27 / 121 captured, in a roughly round blob about ±0.3 mm across the middle of the array. About 65 s. |
| 8 | Same array, z₀ and v₀ as simulation 7, plus a random transverse velocity in x and y (Gaussian, σ = 50 mm/s, `default_rng(1)`). The capture map shows the initial (v_x, v_y) as arrows. The 3D plots use equal axis scaling (`set_box_aspect(hi - lo)`) and the same limits in both panels. | 24 / 121 captured. About 65 s. |

Notes:
- **Starting height:** atoms start at −7 mm, not −20 cm. The beams are only about 7 mm wide, so below that the atoms feel no force and fly freely. Set z₀ and v₀ to what the atoms have when they reach the beams. Atoms starting with a diagonal beam's waist at 14 mm from its axis (z = −20 mm) would see an intensity down by about e⁻⁸.
- **Speed dependence:** at v₀ = 0.5 m/s no atoms are captured. They stall about 6 mm below the centre at about 1 mm/s. At 1.0 m/s the 5×5 prototype captured 3 / 25 and the 11×11 array captured 27 / 121. This is the low-capture-velocity limit from section 4. Atoms from a 2D MOT and push beam at several m/s would mostly pass straight through this MOT unless the detuning or intensity is increased.
- **Why uncaptured atoms hardly move in y** (checked with the final v_y and max |y| of the uncaptured atoms):
  - The four diagonal beams lie in the x–z plane and carry no y momentum.
  - The atoms' z velocity Doppler-shifts the diagonal beams unequally, which kicks them in x and z. This gives the ±3 mm fan in x.
  - The ±y beams are balanced at v_y = 0, so there is no net y force.
  - With a transverse velocity (simulation 8) the uncaptured atoms still end with v_y ≈ 0 and |y| ≤ 0.52 mm. The ±y pair acts as optical molasses and damps v_y within about m/β ≈ 54 µs (simulation 3), so a 50 mm/s kick moves an atom only a few µm. A visible y deflection would need a v_y of a few m/s, which the trap would probably not capture.
- **Plot scaling:** matplotlib autoscales 3D axes separately. In simulation 7 the y range is about ±0.5 mm against ±3 mm for x, which exaggerates the apparent absence of y motion. With equal scaling the box is tall and thin (about 7 mm × 1 mm × 18 mm). Fixing the y ticks at −0.5, 0 and 0.5 mm avoids overlapping labels. `zoom` and `subplots_adjust(wspace<0)` clipped the figure and were dropped.
- **Notebook run:** Jupyter's `ExecutePreprocessor` timeout was set to 1800 s. The setup variables used are `config`, `u0_arr`, `t_arr`, `z0`, `v0`, `r_capture` and `time`, all from earlier cells.

---

## 7. 2D MOT magnets, and why the ±y beams give no restoring force in simulation 7 (session of 2026-12-16)

### 7.1 Simulation 9: simulation 7 with the 2D MOT permanent magnets

- **Setup:**
  - A new cell in the notebook defines the 2D MOT magnets: four cuboids, Br = 1.42 T, centred at z = −0.2 m and wrapped as `mag_field_2D_MOT`.
  - They are added with `config_mag = build_config(polarizations, detuning_3D_mot); config_mag += mag_field_2D_MOT`. The original `config` is unchanged.
  - Same 11×11 array, z₀, v₀ and run time as simulation 7.
- **Result:** 27 / 121 captured, the same as without the magnets, and no atom changed status. The capture maps and 3D trajectories are the same.
- **Why:**
  - At the 3D MOT the magnets add exactly zero field on the z axis and only a cross term of about 0.063 G/mm (about 0.6 G/cm) in x–y. The 3D coils give 7.5–15 G/cm.
  - Near the 2D MOT (z = −0.2 m) the field is zero along the z axis and has a gradient of about 85 G/cm in the x–y plane, so the zero line is along z and the extraction axis is +z, as the comment in the cell says.
- **Time:** about 120 s.

### 7.2 Effective detuning of the ±y beams along an uncaptured atom (add-on cells after simulation 7)

Two cells (markdown + code) were inserted right after the simulation 7 plots. They are unexecuted, and need the simulation 7 cell run first (uses `res_arr`, `cap_arr`, `u0_arr`, `t_arr`).

- **Model** (atomsmltr, `LaserBeam.get_polarization_quant(B)` and `Transition.get_scattering_rate`): relative to the local **B**, each beam is split into π, σ+ and σ− parts with weights w, and
  - δ_π = δ − k·v,
  - δ_σ± = δ − k·v ∓ μ|B|/ħ, with μ = g·μ_B/ħ.
  - The scattering rate is the sum over the three parts, and the force is ħk × rate along ±y.
- **Atoms plotted:** the two uncaptured atoms starting at x = 0 and y = +0.5 mm and +0.3 mm. Plots: position, detuning of the π/σ+/σ− parts for each beam (symmetric-log axis), and F_y for each beam and the net.
- **Findings** (for the y = 0.5 mm atom, +y beam):
  - The weights are π 0.41, σ+ 0.46 and σ− 0.13, not the 0.5 / 0.25 / 0.25 of B ⟂ k, because the field is tilted.
  - The π part sits at about −1Γ for the whole flight, for both beams. Both beams scatter it equally (about ±60 mg each), so it cancels.
  - The σ parts are shifted by about ±60Γ at the start and are still about 4–8Γ off resonance at closest approach, so they never reach resonance.
  - The net F_y is under about 10 mg at its peak, against about 60 mg per beam.
- **Why the Zeeman shift is large:** it is set mostly by the atom's z position (|B| ≈ 7.5 G/cm × z, about 5 G at z = −7 mm). It is not mainly set by y.
- **Correction:**
  - An earlier explanation of simulation 7, in the chat that produced this section, said the Zeeman shift is "tiny over the 1 mm array". That was wrong. The Zeeman shift is tens of Γ.
  - What is correct from section 6: the atoms have no v_y, so there is no Doppler imbalance on the ±y beams.
  - The Zeeman restoring force only acts within about ±60 µm of the centre in y.

### 7.3 Why y is stiffer than x and z at the centre but has a smaller restoring range

Anti-Helmholtz coils give dB_y/dy = 2 × dB_x/dx (∇·B = 0), so the trap is anisotropic from the coils alone, independent of the beams.

| | x, z | y |
|---|---|---|
| Gradient | 7.5 G/cm | 15 G/cm |
| Resonance radius, atom at rest | 116 µm | 58 µm |
| Spring constant (simulation 2) | 5.9e−18 N/m (f ≈ 721 Hz) | 9.4e−18 N/m (f ≈ 907 Hz) |
| Peak damping force (simulation 3) | about 210 mg | about 150 mg |
| Capture speed (simulation 6) | about 2 m/s | about 1 m/s |

- **Range:** the Zeeman shift grows twice as fast in y, so a beam's σ part reaches resonance at half the distance. The restoring zone is half as wide.
- **Slope:** inside the zone the force rises about twice as steeply, which makes the spring stiffer.
- **Beam counting** (rough estimate, not simulated):
  - In y, two beams lie along B and are fully σ.
  - In x and z, four diagonal beams sit 45° from B, so each projects only 0.71 of its force onto the axis and about 0.73 of its light is σ.
  - Net, this gives about 2 beam-equivalents in both cases. The y spring is then about 2× stiffer from the gradient, against 1.6× measured.
- **Simulation 7 capture map:** the captured region is about ±0.3 mm wide in x but about ±0.2 mm in y, consistent with the half-width y resonance region.
- **Simulation 7 itself:** the array reaches |y| = 0.5 mm, about 9× the y resonance radius, so most atoms are outside the region where the y beams restore. Note that "weaker in y" is about range, not strength at the centre.

### 7.4 Why x and z still feel strong forces: diagonal beams and total force (add-on cells after simulation 7)

Two uncaptured atoms are used in all the add-ons (the ±y cell, the diagonal-beam cell and the simulation 8 add-on): (x, y) = (0.4, 0.4) mm and (0.5, 0.5) mm.
- **Detuning panels:** the π / σ+ / σ− detuning of the four diagonal beams, marker size ∝ weight, plus the total force (all beams and gravity) along x, y, z in units of mg.
- **Observation:** the polarization panels of the diagonal beams look much like those of the y beams. The π part sits near −1Γ and the σ parts are far from resonance for most of the flight.
- **The difference is the Doppler shift** (−k·v). The atom moves along +z at about 1 m/s, so the diagonal beams (k_z = k/√2) are Doppler-shifted by about ±7Γ. The y beams are perpendicular to v, and v_y ≈ 0, so they get no Doppler shift.
- **Resonance crossing:** for the σ− part of the two beams travelling with the atom, (+x, +z) and (−x, +z), the Doppler shift cancels the Zeeman shift at |B| ≈ 0.8 G, i.e. |z| ≈ 1 mm (t ≈ 6–7 ms). The force spikes to about ±100 mg in F_z and F_x. This is a Zeeman-slower-like crossing caused by the atom's motion, not a position-based restoring force.
- **y beams:** with nothing to cancel the Zeeman shift of several Γ, the σ parts never reach resonance (they would only if the atom came within about |z| ≈ 0.15 mm), and the π parts of the two beams cancel. Net F_y is about 0.
- **Array size:** it is not the main factor. B comes mostly from the z offset (|B| ≈ 7.5 G/cm × z), and a 0.5 mm transverse offset only adds about 0.4 G. A different v₀ or z₀ would move the crossing; a different array size would not.
- **Untested prediction:** giving the atoms a v_y of about 0.3 m/s should make the y σ parts cross resonance and produce F_y spikes like those in x and z.

### 7.5 Simulation 8 add-on: the same analysis with transverse velocity

New cells after simulation 8 (markdown + code), for the atoms nearest (0.4, 0.4) mm and (0.5, 0.5) mm in `u0_t`. They show: π / σ+ / σ− detuning of all six beams (marker size ∝ weight), x, y, z against time, and the total force in x, y, z.
- **Atoms:** (v_x, v_y) = (+88, −37) and (+76, −9) mm/s. Both are uncaptured. Checked in a scratch script; the notebook cells were left unexecuted.
- **y beams:** same as simulation 7. The π part is at about −1Γ, the σ parts are tens of Γ away, and y barely changes even with v_y = −37 mm/s. F_y is about 0 after the first ~1 ms.
- **First atom (0.4, 0.4):** no ±100 mg spikes. F_z is only about −1 to −10 mg and the atom passes through to z ≈ +6 mm. The σ− parts of the diagonal beams only reach about 4–5Γ at closest approach. My interpretation, not tested: the transverse velocity carries the atom to x ≈ 1 mm by the time it crosses z = 0, where |B| ≈ 0.75 G gives a Zeeman shift of about 8Γ, larger than the Doppler shift, so the two no longer cancel.
- **Second atom (0.5, 0.5):** one sharp kick of about +80 mg in F_x and −80 mg in F_z at t ≈ 13 ms (z ≈ 4 mm). It matches the π part of the (+x, −z) beam crossing −1Γ, since that beam pushes along (+x, −z). It slows the atom but does not capture it.
- **Takeaway:** the strong x/z forces in simulation 7 depend on the atom passing close to the axis, so the Doppler and Zeeman shifts can cancel. Transverse velocity moves the atom off axis and removes the crossing.

### 7.6 Ideas not yet simulated

- **Larger red detuning** should widen the restoring region, since the resonance radius scales roughly as |δ| / gradient. At δ_y ≈ −8Γ the y resonance should reach about 0.5 mm. The cost is a softer centre and a higher equilibrium temperature.
- **Equalising the ranges:** since the y gradient is 2×, setting |δ_y| ≈ 2|δ_xz| should roughly equalise the resonance radii. Per-beam detuning is possible, because each laser is coupled separately in `add_atomlight_coupling`. This is an untested estimate.
- **Larger detuning for all beams** is probably the bigger lever: at 1 m/s, k·v is about 10Γ (capture speed per Γ is Γ/k ≈ 0.1 m/s), so with δ = −1Γ the beams opposing the motion are Doppler-shifted well past resonance and scatter weakly.
- **Suggested scan:** simulation 7 at δ = −1, −3, −5 and −10Γ, with the y pair only and with all beams, to compare.

### 7.7 Practical notes on running the notebook

- Run only new cells; do not re-execute the whole notebook. Simulations 5–8 take several minutes in total, and a full `nbconvert` run overwrites saved outputs.
- Going forward, new cells are left unexecuted, so the user can run them.

---

## 8. Uniform transverse velocity, and the push beam from the 2D MOT (session of 2026-12-17)

Simulation 8 was rewritten, its add-on was made selectable, and a new simulation 10 was added for the real
push-beam geometry. All notebook cells were left unexecuted; every number quoted below comes from scratch
scripts run outside the notebook, not from saved notebook outputs.

### 8.1 Simulation 8 rewritten — uniform velocity in y and z (cells 30–33)

The random Gaussian transverse velocity was replaced by one **uniform** `vy0` on every atom, to test the
prediction in section 7.4 that a v_y of a few hundred mm/s would make the ±y beams' σ parts cross resonance.

- `vy0 = 0.1` m/s by default (about 1Γ of Doppler shift); `v0` and `z0` unchanged from simulation 7.
- The whole array is shifted in y by `y_shift = -vy0 * (-z0/v0)`, about −0.7 mm, so it arrives centred at z = 0.
  The arrival time is written as `-z0/v0` because `z0` is negative.
- Capture map: the velocity arrows were dropped, since the velocity is now the same for every atom.
- 3D plot: `x_lim`, `y_lim`, `z_lim` (mm) are variables at the top of the cell. The forced equal-scale box
  (`set_box_aspect`) and the fixed y ticks from the old version were removed.

### 8.2 Simulation 8 add-on — choose which two atoms to plot (cell 35)

```python
atoms_to_plot = ((0.4, 0.4), (0.5, 0.5))   # (x, y) in mm
```

- Coordinates are in the **simulation 7 array frame**, i.e. before the y shift. The nearest atom of the grid
  is selected by matching against `u0_arr`, which has the same row ordering as `u0_t`.
- The cell prints the requested position, the matched array atom and its index, its starting y *after* the
  shift, its velocity and its capture status. Plot titles show the matched array position.

### 8.3 Simulation 10 — array launched from the 2D MOT by the push beam (cells 43–47)

The user added a push-beam setup cell (cell 42) under simulation 9. Simulation 10 uses it.

**Push beam as configured by the user:** `f = 80 mm`, `wl = 1 mm` at the lens, focus at `f0 = -0.24` m,
`delta = +10*Gamma` (**blue**), power scaled so the intensity at the 2D MOT centre is `I_2dmot = 25*Isat`,
polarization circular right, direction (0, 0, 1).

**Structure of the simulation cell:**

| Variable | Default | Meaning |
|---|---|---|
| `n_side_p`, `array_size_p` | 11, 1.0 mm | square array in x and y |
| `vz_start` | 0 | atoms start **at rest** at `mot_2d_height` = −0.2 m |
| `T1`, `dt1` | 70 ms, 50 µs | stage 1, launch from the 2D MOT |
| `T2`, `dt2` | 100 ms, 10 µs | stage 2, flight through the 3D MOT |
| `v_active_min` | 0.2 m/s | atoms slower than this after stage 1 are "not pushed" and dropped |
| `v_capture_max` | 0.2 m/s | captured = within `r_capture` **and** slower than this |

- Two stages, because a single 2 µs run over 0.2 m would take about 20 minutes. Stage 1 includes
  `mag_field_2D_MOT`; stage 2 leaves it out, since section 7.1 showed it is negligible at the 3D MOT.
- The capture test gained a **velocity** condition. Without it, atoms flying through at 2–3 m/s that happen
  to be near the centre at the final time step count as captured.
- Plots: capture map with three groups (captured / pushed but not captured / not pushed), 3D trajectories of
  the whole flight with `x_lim`, `y_lim`, `z_lim` as variables, and a separate cell for the **central 3×3
  atoms** showing the 3D path plus z and v_z against time.
- Runtime: about 2.5 minutes for 81 atoms (22 s stage 1 + 111 s stage 2); longer for the 121-atom default.

### 8.4 Push beam geometry (computed, not assumed)

`w0 = lambda*f/(pi*wl)` gives a very tight focus and therefore a fast-diverging beam:

| | value |
|---|---|
| Waist w₀ | 14.15 µm |
| Rayleigh range z_R | 1.132 mm |
| Focus position | z = −0.240 m, i.e. 40 mm below the 2D MOT |

| z (mm) | −240 | −220 | −200 | −150 | −100 | −50 | 0 |
|---|---|---|---|---|---|---|---|
| w (mm) | 0.014 | 0.250 | **0.500** | 1.125 | 1.750 | 2.375 | 3.000 |
| I on axis (I_sat) | 31225 | 99.8 | **25.0** | 4.94 | 2.04 | 1.11 | **0.695** |

- At the 2D MOT the beam is only **0.50 mm** wide, narrower than the 1 mm array. This sets the outer edge of
  the capture map.
- At the 3D MOT the push beam still delivers 0.70 I_sat, so it is not negligible there.

### 8.5 Why the capture map is a ring

Result for the y = 0 row of the 11×11 / 1 mm array (each atom integrated through the full two-stage flight):

| x₀ (mm) | push force at v = 0 | v_z arriving at z = −5 mm | outcome |
|---|---|---|---|
| 0.0 | 48 mg | 0.94 m/s | **captured** |
| ±0.1 | **177 mg** | **2.89 m/s** | too fast, flies through to z = +232 mm |
| ±0.2 | 9 mg | 1.38 m/s | **captured** |
| ±0.3 | 4 mg | 1.28 m/s | **captured** |
| ±0.4 | 2 mg | 1.16 m/s | deflected to x = ∓13.5 mm, lost |
| ±0.5 | 1.05 mg | 0.12 m/s | never launched (gravity = 1 mg) |

So the map is a captured dot at the centre, a **gap ring at r ≈ 0.1 mm**, a captured annulus at
r ≈ 0.2–0.3 mm, then loss. A 9×9 / 0.6 mm scratch run gave the same shape, 31 / 81 captured.

> **Read section 10 before relying on the causal claim below.** The correlation stated here is real *at
> δ_push = +10Γ* — the σ+ shell sits at 0.089 mm and the fastest-launching atoms are at 0.10 mm. But
> simulation 12 scanned the detuning and found the fast-launch radius does **not** follow the shell. The
> mechanism below is therefore unproven as a general explanation; treat it as a coincidence at this one
> detuning until something explains section 10.3.

**Cause of the gap ring: the push beam's σ+ component is Zeeman-resonant at r ≈ 0.1 mm.** The 2D MOT magnets
make a quadrupole of about 85 G/cm in the x–y plane, so the radial field grows at **8.5 G/mm**, and the
³P₁ shift is **11.48 Γ/G**. With δ_push = +10Γ, the σ+ part sits at δ = +10Γ − 11.48 Γ/G × |B|, which is
zero at |B| = 0.871 G.

The radial quadrupole field adds **in quadrature** to the 0.436 G axial offset of the 3D coils, since the
two are perpendicular: |B|(r) = √(0.436² + (8.5·r_mm)²) G. That reproduces the measured column below to
three digits, and it is the relation the ring radius follows:

| r (mm) | 0.00 | 0.05 | **0.10** | 0.15 | 0.20 | 0.30 | 0.50 |
|---|---|---|---|---|---|---|---|
| I (I_sat) | 25.0 | 24.5 | 23.1 | 20.9 | 18.2 | 12.2 | 3.4 |
| \|B\| (G) | 0.436 | 0.609 | 0.957 | 1.350 | 1.759 | 2.593 | 4.282 |
| δ(σ+) / Γ | +5.0 | +3.0 | **−1.0** | −5.5 | −10.2 | −19.8 | −39.2 |
| F_z / mg at v = 0 | 47.7 | 82.3 | **177.4** | 22.5 | 9.2 | 4.2 | 1.05 |

- |B| is **0.436 G on axis**, not zero: the 3D MOT coils contribute that much at z = −0.2 m. This is what puts
  the resonance at r ≈ 0.10 mm rather than further out, and it means **no ring exists below
  δ_push = 11.48 × 0.436 ≈ 5.0 Γ** — the axial offset already over-shifts the σ+ component, so it is never
  resonant at any radius.
- The intensity only falls 8 % between r = 0 and r = 0.1 mm, so intensity is *not* what makes the ring. The
  Zeeman shift is.

**Two other push-beam effects shape the rest of the map:**

- **π resonance at v_z = 1.01 m/s.** The π component has no Zeeman shift, so δ_π = +10Γ − k·v_z crosses zero
  at k·v_z = 10Γ, i.e. 1.012 m/s (k·v = 1Γ at **0.1012 m/s**). The force spikes to 148–226 mg there at every
  radius. This is the runaway that takes all launched atoms from a crawl to about 1.8 m/s, and it explains
  why the arrival speeds off the resonance ring are so similar to each other.
- **Outer cutoff.** At r = 0.5 mm the intensity is down to 3.4 I_sat and the Zeeman shift is 49Γ, leaving
  1.05 mg against 1 mg of gravity. Those atoms never launch.

**Field along the flight path** (on axis, 3D coils plus magnets):

| z (mm) | −200 | −100 | −60 | −40 | −20 | −10 | −5 | 0 |
|---|---|---|---|---|---|---|---|---|
| \|B\| (G) | 0.44 | 8.49 | **46.4** | 40.8 | 16.6 | 7.71 | 3.78 | 0 |

The 3D MOT coils produce tens of gauss midway between the two MOTs (the coil radius is about 5.5 cm and the
field at the centre of a single 415 A loop is about 48 G). The σ components of the push beam are therefore
hundreds of Γ off resonance over much of the flight; only the π component drives the atom there. Note that on
the z axis near the 3D MOT **B is along z, parallel to the push beam's k**, so the π weight goes to zero and
the push beam decouples. Near the 2D MOT, B is transverse and the π weight is 0.5.

### 8.6 The radial force reverses sign for fast atoms

The atoms at x = ±0.1 mm visibly drift away from the axis in the 3D plot. This is real, but small.

F_x on an atom at x = +0.1 mm (positive = outward), MOT beams only:

| v_z (m/s) | F_x at z = 0 | F_x at z = +1.5 mm |
|---|---|---|
| 0.0 | **−167 mg** (restoring) | −0.03 mg |
| 1.0 | +1.3 mg | +0.1 mg |
| 2.0 | +0.08 mg | **+8.4 mg** (outward) |

At rest the trap is normal. At 2.9 m/s the diagonal beams are Doppler-shifted by ±20Γ (6.99 Γ per m/s), the
restoring force collapses by three orders of magnitude, and the residue points outward. Per-beam breakdown at
x = +0.1 mm, z = +1.5 mm, v_z = 2 m/s:

| beam | δ(σ+) / Γ | weight σ+ | F_x / mg |
|---|---|---|---|
| (+x, −z) | **+0.01** | 0.03 | **+21.2** |
| (−x, −z) | **+0.01** | 0.02 | **−12.1** |
| (+x, +z) | −28.0 | 0.77 | +1.1 |
| (−x, +z) | −28.0 | 0.69 | −1.8 |

- The Doppler shift brings the σ+ part of the two **downward** beams exactly onto resonance, and σ+ is the
  wrong sublevel for restoring at this sign of B.
- The two then fail to cancel only because the tilt of B (from the atom's own x offset) makes their σ+
  weights unequal, 0.03 against 0.02. That imbalance points outward.
- This is the same Doppler–Zeeman crossing as section 7.4, acting on the radial axis instead of the axial one.

**Magnitude:** the kick is only **v_x = +5.6 mm/s**, picked up in the ~1 ms crossing. The apparent repulsion
in the plot is the 100 ms of straight-line coasting afterwards, which turns 5.6 mm/s into 0.56 mm of drift
(x goes 0.10 → 0.66 mm by z = +232 mm). **These atoms are lost because they are too fast, not because they
are expelled.**

**Contrast, the x₀ = ±0.4 mm atoms:** they arrive at a good speed (1.16 m/s) but get a kick about 100× larger
(−575 mm/s) pointing *inward*, cross the axis and end at ∓13.5 mm. Deflected and over-focused, not repelled.

### 8.7 Checks, caveats and conventions learned

- **Step-size convergence (done, both stages).** Stage 1 at dt = 50 µs and 10 µs gives arrival velocities
  agreeing to better than 0.01 m/s and final z to 0.1 mm. Stage 2 at dt = 10, 5 and 2 µs gives the same final
  state to four significant figures for the three representative atoms (x₀ = +0.1, +0.2, +0.4 mm) — including
  the +5.62 mm/s outward kick of section 8.6 and the −536 mm/s inward kick at x₀ = +0.4 mm. Neither the ring
  nor the kicks are stepping artifacts, and dt₂ = 10 µs is justified despite the fast atoms crossing the
  resonance region in only about four steps.
- **Stage-1 step size is still a trap for other parameters.** The fast r ≈ 0.1 mm atoms reach z = −2.4 mm by
  the end of stage 1, and in the 9×9 / 0.6 mm run some atoms had already passed the centre (z = +1 mm) while
  still on the 50 µs step. `T1` must be short enough that no atom reaches the MOT during stage 1; the MOT's
  own damping time is m/β ≈ 54 µs (section 5, simulation 3).
- **The model has no spontaneous-emission recoil or momentum diffusion**, the atoms start exactly at rest,
  and the 2D MOT cooling beams are absent. A real 2D MOT's velocity spread would smear a 0.1 mm-wide
  resonance shell considerably, so expect a softened dip rather than a sharp hole.
- **atomsmltr convention confirmed:** `GaussianLaserBeam` applies its force **along the fixed `unit_vector`**,
  not along the local wavefront normal. F_x is exactly 0.0 at every off-axis point for a +z beam, so a
  diverging beam exerts **no radial force** in this model. Only its intensity profile varies with r.
- **Handy constants for this transition:** Zeeman shift **11.48 Γ/G**; k·v = 1Γ at **0.1012 m/s**.
- **API used for the per-beam decomposition:** `config.get_atomlight_couples()` yields
  `(transition, laser, detuning)`; `laser.unit_vector`; `laser.get_polarization_quant(B)` returns the
  (π, σ+, σ−) weights; `transition.get_scattering_rate(I, |B|, weights, detuning)`; `laser.get_value(point)`
  returns the intensity.

### 8.8 Suggested next steps

- **Scan δ_push** over about +2 to +20Γ and plot the gap radius. The prediction is
  r_ring = √((δ_push/11.48 Γ/G)² − 0.436²) / 8.5 mm, existing only above δ_push ≈ 5.0 Γ.
  This is the cheap falsifiable test of the whole section-8.5 story. **Written — see section 9.**
- **Widen the push beam at the 2D MOT.** A 0.50 mm waist there is narrower than a realistic 2D MOT cloud;
  a longer focal length or a larger `wl` would launch the whole array.
- **Refactor (offered, not done):** the capture-map plot is duplicated in simulations 7, 8, 9 and 10, and the
  3D trajectory plot five times with slightly different limits. Two helpers in `rz_atmsmltr_include.py` —
  one taking the point groups, one taking the trajectories plus `x_lim`/`y_lim`/`z_lim` — would remove the
  duplication. Held off because it touches a shared file and would rewrite existing cells.

---

## 9. Simulation 11 — push detuning scan, static force only (session of 2026-12-17)

> Everything in this section is a **static** force calculation at v = 0. It is confirmed on its own terms,
> but section 10 shows the shell it locates does **not** control the capture map. Read both.

Three cells at the end of the notebook (markdown, scan, plots), left unexecuted. The numbers below are from a
scratch run of the same code.

### 9.1 The model, measured from the configuration rather than hard-coded

| Quantity | Value | Source |
|---|---|---|
| κ, Zeeman shift | 11.48 Γ/G | `lande_factor · µ_B / ħ` |
| B₀, on-axis field at the 2D MOT | 0.436 G | the **3D MOT coils**, measured at (0, 0, −0.2 m) |
| B′, radial gradient | 8.52 G/mm | 2D magnets, from √(\|B\|(0.5 mm)² − B₀²) / 0.5 |

The radial quadrupole field and the axial coil field are perpendicular, so they add in quadrature:
|B|(r) = √(B₀² + (B′·r)²). Setting the σ+ detuning δ_push − κ|B| to zero gives

**r_ring = √((δ_push/κ)² − B₀²) / B′**, which exists only for **δ_push > κB₀ ≈ 5.0 Γ**.

### 9.2 Result: the prediction holds

| δ_push / Γ | ring radius, measured (mm) | predicted (mm) | peak force (mg) | on-axis force (mg) |
|---|---|---|---|---|
| +2 | 0.030 | none | 103 | 97 |
| +4 | 0.000 | none | 200 | 200 |
| +6 | 0.035 | 0.034 | 236 | 201 |
| +8 | 0.065 | 0.064 | 233 | 97 |
| **+10** | **0.087** | **0.089** | 229 | 48 |
| +12 | 0.113 | 0.112 | 225 | 27 |
| +14 | 0.133 | 0.134 | 221 | 17 |
| +16 | 0.155 | 0.155 | 219 | 12 |
| +18 | 0.177 | 0.177 | 215 | 8.6 |
| +20 | 0.197 | 0.198 | 212 | 6.5 |

- The measured peak of the force profile matches the closed form to about 0.001 mm for every δ_push ≥ 6Γ.
- Below 5Γ there is no shell: the peak sits at r = 0 and the profile falls monotonically, exactly as predicted.
  At δ_push = 4Γ the resonance lands **on the axis** (on-axis shift is 5.0Γ), which is why the on-axis force
  peaks at 200 mg there.
- The **peak** force barely changes with detuning (212–236 mg) — on resonance the scattering saturates. What
  the detuning changes is *where* the resonance sits, and how steeply the force falls away from it.
- This confirms section 8.5. The ring in the simulation 10 capture map is a σ+ Zeeman resonance shell of the
  push beam, not an intensity effect.

### 9.3 Design implication: the push is inherently radially selective

Over r = 0 to 0.5 mm the σ+ shift spans 5Γ to 49Γ, because of the 8.5 G/mm gradient. **No single δ_push
pushes a 1 mm-wide array uniformly.** Options, none yet simulated:

- Detune far past the whole span (δ_push ≫ 49Γ) so the relative variation is small — but then the force is
  weak everywhere, falling as 1/δ².
- Reduce the field at the push region, or launch from a smaller cloud.
- Note the **π component is not Zeeman-shifted at all**, so it is radially uniform apart from the beam's own
  intensity profile. It resonates at k·v_z = δ_push (v_z = 1.01 m/s for δ_push = 10Γ) and is what carries
  every launched atom to roughly the same speed.

  ~~The division of labour is: the σ+ shell decides which radii launch first and hardest; the π resonance
  sets the speed they converge to.~~ **Retracted — see section 10.3.** Simulation 12 measured the
  fastest-launching radius at 0.12, 0.12, 0.10, 0.10, 0.08, 0.07 mm for δ_push = +6 … +20Γ, i.e. drifting
  slightly *inward*, while the σ+ shell moves *outward* from 0.034 to 0.198 mm. The shell does not decide
  which radii launch hardest, except coincidentally at δ_push ≈ +10Γ. The π half of the statement survives:
  the plateau speed does rise monotonically with δ_push.

### 9.4 Cell notes

- `build_push_config(delta, with_2d_magnets=True, include_gravity=True)` rebuilds the whole configuration at a
  given push detuning, copying `las_push` so the user's original object is untouched.
- The force profile is computed with `include_gravity=False`, so it is pure radiation pressure. That keeps it
  positive and safe on the log axis; a dotted line marks 1 mg for comparison.
- `run_launch_scan = False` by default. Setting it True integrates stage 1 at each detuning, about 30 s per
  detuning, and adds a panel of launch speed vs radius with the simulation 6 capture window shaded.
- The scan cell needs only the test-helper cell, the 2D MOT B-field cell and the push beam setup cell. It does
  not depend on simulations 7 or 10.

---

## 10. Simulation 12 — the detuning scan done numerically, and the ring story fails (session of 2026-12-17)

Simulation 11 is a *static* force calculation. Simulation 12 is the honest test: re-run the whole simulation 10
flight at six push detunings and compile the capture maps. **The result contradicts the explanation in
sections 8.5 and 9.3.** Three cells at the end of the notebook (markdown, sim, plots), left unexecuted; the
figure and raw arrays from the scratch run are saved as
`rz_3DMOTCoil_test/sim12_detuning_capture_maps.png` and `.npz`.

### 10.1 Setup

- 25 × 25 array over 0.8 mm (0.033 mm spacing), finer than simulation 10 so the shell can be resolved. Atom
  count is nearly free: 441 atoms cost only 1.5× of 121, because the per-step Python overhead dominates.
  The 2D magnets cost 1.7× per step, which is why they are kept only for stage 1.
- δ_push = +6, +8, +10, +12, +16, +20 Γ. Total runtime **1296 s**.
- **Adaptive stage-1 handoff:** stage 1 now stops as soon as the fastest atom reaches z = −20 mm, rather than
  at a fixed time, because the launch is far faster at small detuning (on-axis force 201 mg at +6Γ against
  48 mg at +10Γ). It is a chunked loop in plain Python — the step size is fixed at 50 µs; only the *handoff
  time* adapts, quantised to 10 ms. It is **not** an adaptive-step integrator and not atomsmltr zoning.

### 10.2 Result: no moving ring

| δ_push | +6Γ | +8Γ | +10Γ | +12Γ | +16Γ | +20Γ |
|---|---|---|---|---|---|---|
| captured / 625 | 90 | 168 | **169** | **169** | 137 | 5 |
| launched / 625 | 625 | 621 | 593 | 533 | 421 | 373 |
| predicted σ+ shell (mm) | 0.034 | 0.064 | 0.089 | 0.112 | 0.155 | 0.198 |
| measured capture gap (mm) | ~0.02 | 0.083 | 0.083 | 0.083 | 0.050 | — |

- Nothing in the capture maps tracks the predicted shell. There **is** a persistent uncaptured dip at
  r ≈ 0.08–0.12 mm, but it stays put instead of sliding outward.
- The +10Γ and +12Γ capture masks are **bitwise identical** (0 differing elements of 625). This is legitimate,
  not a bug: the 60 atoms whose *launch* status differs all sit at r = 0.45–0.50 mm, well outside the captured
  region, whose outer edge is r = 0.333 mm at both detunings. In the mid-detuning range the capture boundary
  is **geometric** — the transverse extent of the MOT capture region — and has nothing to do with the push.

### 10.3 What actually drives the maps: arrival speed

Measuring v_z against radius at the handoff gives a clean, monotonic story:

| δ_push | +6 | +8 | +10 | +12 | +16 | +20 |
|---|---|---|---|---|---|---|
| plateau v_z of the bulk (m/s) | 1.45 | 1.61 | 1.80 | 1.95 | 2.23 | 2.50 |
| π resonance δ/k (m/s) | 0.61 | 0.81 | 1.01 | 1.21 | 1.62 | 2.02 |
| fastest-launching radius (mm) | 0.12 | 0.12 | 0.10 | 0.10 | 0.08 | 0.07 |

- The capture count is simply this speed landing inside or outside the MOT window. At +6Γ the bulk reaches
  1.45 m/s against the **1.37 m/s** needed to climb the remaining 95 mm against gravity — marginal, so most
  stall and fall back. At +20Γ they arrive at about 2.4 m/s, above the ~2 m/s capture velocity, and almost
  nothing sticks. +8 to +12Γ is the sweet spot.
- The plateau speed always exceeds δ/k, as expected: the force stays positive past the π resonance, just
  weaker, so atoms overshoot it. The ratio falls from 2.4 to 1.24 as δ_push rises.
- **The open discrepancy — largely resolved in section 11.1, read that next.** The fastest-launching radius
  drifts *inward* (0.12 → 0.07 mm) while the static
  force peak moves *outward* (0.034 → 0.198 mm). No explanation yet. My untested guess is that once an atom
  moves, the Doppler term swamps the static Zeeman picture and the π resonance takes over, so the shell only
  matters for the first fraction of a millisecond — but simulation 12 does not show this, and it should not
  be written up as if it did.

### 10.4 The push beam is dynamically inert inside the 3D MOT

Checked directly: the total force at z = −20 mm, v_z = 1.5 m/s is **exactly gravity** (−0.999 mg) at both
+10Γ and +12Γ. Two reasons, both already visible in section 8.5:

- On the z axis near the 3D MOT, **B is parallel to the push beam's k**, so the π weight goes to zero.
- The σ components are Zeeman-shifted by about 190 Γ there (|B| ≈ 16.6 G at z = −20 mm).

So capture depends only on the atom's **arrival position and velocity**, never on the push detuning directly.
This is what makes the capture boundary geometric and the masks so insensitive.

### 10.5 Status of the earlier claims

| Claim | Status |
|---|---|
| σ+ shell radius formula (section 9.1) | **Confirmed** — matches the static force peak to 0.001 mm, and the ring vanishes below 5.0Γ as predicted |
| The gap in the δ = +10Γ capture map is at the shell radius | **Correlation holds at +10Γ only**; does not generalise |
| "The σ+ shell decides which radii launch first and hardest" (section 9.3) | **Retracted** — contradicted by the table in 10.3 |
| "The π resonance sets the speed they converge to" (section 9.3) | **Supported** — plateau speed rises monotonically with δ_push |
| Push detuning controls capture efficiency | **Confirmed**, but through arrival speed, not through the shell |

### 10.6 Possible next steps

- **Explain 10.3.** Record v_z(t) and the per-beam force for single atoms at several radii during the first
  few ms of the launch, at two detunings. That is cheap — it is the launch phase only — and would show
  directly whether the shell dominates the first instant and is then overrun by the Doppler shift.
- **Use atomsmltr zones.** Found this session: `environment/zones/` (`Limits`, `UpperLimit`, `LowerLimit`,
  volumes, AND/OR/XOR collections) with `target="position"|"speed"` and `action="stop"`. In
  `deterministic._integrate`, atoms leaving the zone are set to NaN and the loop breaks once all are gone.
  It is a **mask-and-terminate** mechanism: it does not vary the step size and cannot swap configurations
  mid-flight, so it could not replace the two-stage split. It would help simulation 12 by ending stage 2 as
  soon as the last atom escapes, instead of always running the full 100 ms. Caveat to check first: NaN atoms
  are still fed through the force evaluation each step, so there is no per-step saving, and it is worth
  confirming a NaN cannot poison the vectorised force for the others.
- **Optimise δ_push for throughput.** The scan says +8 to +12Γ, but it was run on a 0.8 mm array of atoms
  starting exactly at rest. A realistic 2D MOT velocity spread should be added before trusting the optimum.

---

## 11. Three Doppler-swept resonances, and one shared run for simulations 12–14 (session of 2026-12-17)

### 11.1 The corrected mechanism: the resonance sweeps, so no radius is privileged

The error in sections 8.5 and 9 was treating the σ+ resonance as a **static** condition, δ_push = κ|B|, which
picks out a thin shell. The real condition includes the Doppler shift, δ_push − k·v_z − κ|B|(r) = 0, so each
radius becomes resonant at **its own velocity**. There are in fact **three** resonances, and section 9 used
only one of them, at v = 0:

| component | resonant when | exists where |
|---|---|---|
| σ+ | k·v_z = δ_push − κ\|B\| | only inside the static shell, κ\|B\| < δ_push |
| π | k·v_z = δ_push | every radius (π is not Zeeman-shifted at all) |
| σ− | k·v_z = δ_push + κ\|B\| | every radius; its velocity **rises** with radius |

**Verified by scanning the force over velocity at fixed radius** (cheap, no integration). The predicted
resonance velocities land on the measured peaks, and — the key point — the **peak force is essentially the
same at every radius**, because scattering saturates on resonance:

δ_push = +20Γ:

| r (mm) | 0.00 | 0.05 | 0.10 | 0.15 | 0.25 | 0.30 |
|---|---|---|---|---|---|---|
| predicted σ+ resonance v (m/s) | 1.52 | 1.32 | 0.91 | 0.46 | none | none |
| **measured** peak of F(v) at v = | 1.50 | 1.30 | 0.90 | 2.00 (π) | 2.00 (π) | 2.00 (π) |
| peak force (mg) | 230 | 234 | 226 | 216 | 207 | 200 |

δ_push = +6Γ (shell at 0.034 mm, so only the innermost points have a σ+ crossing at all):

| r (mm) | 0.00 | 0.03 | 0.05 | 0.10 | 0.20 | 0.30 |
|---|---|---|---|---|---|---|
| predicted σ+ resonance v (m/s) | 0.10 | 0.02 | none | none | none | none |
| **measured** peak of F(v) at v = | 0.10 | 0.00 | 0.60 (π) | 0.60 (π) | 0.60 (π) | 0.60 (π) |
| peak force (mg) | 231 | 233 | 227 | 223 | 216 | 206 |

**So the magnetic field is still the cause of all the radial structure** — by elimination, since the push
force is purely axial (F_x = 0 exactly, section 8.7) and the intensity varies only 8 % over r = 0–0.1 mm.
What it does *not* do is give one radius a stronger push. It sets **at what velocity** each radius gets its
push. The v = 0 shell was only ever "the radius that happens to be resonant while standing still".

### 11.2 σ− as the terminal-velocity setter — plausible, not confirmed

σ− is the natural candidate for what makes the *outer* atoms end up faster, since its velocity rises with r.

- **One bullseye:** δ_push = +10Γ, r = 0 — predicted σ− at 1.52 m/s, measured plateau 1.54 m/s.
- At larger r the measured speed runs **above** the prediction (r = 0.10 mm: predicted 2.12, measured 2.89),
  consistent with atoms overshooting a resonance whose force stays positive on the far side.
- Beyond r ≈ 0.12 mm the σ− velocity (2.2 m/s and up) becomes unreachable, the atom is left π-limited, and
  the speed collapses to ~1.5 m/s. That is exactly where the measured fast-launch cutoff sits, and it
  explains the inward drift that section 10.3 left open: at +20Γ the σ− resonance is already at 2.53 m/s on
  axis, so the reachable band is narrower and the cutoff moves inward.

Status: **the first table in 11.1 is verified; this subsection is not.** Simulation 13 is written to settle
it — its `dv_z` columns give the velocity gained inside each resonance window, which also addresses the
caveat that equal *peak force* need not mean equal *impulse* (a harder push sweeps through faster).

### 11.3 Simulations 12–14 restructured onto one shared run (notebook cells 51–61)

All three ask questions about the same flight, so they now run it once.

| cell | role | integrates? |
|---|---|---|
| 52 | shared detuning sweep + cache | **yes, once** |
| 54–55 | Sim 12, capture maps | no |
| 57–58 | Sim 13, launch resonances, forces, polarization | no |
| 60–61 | Sim 14, arrival speed and push-off control | control only |

**What is saved.** The full `res.y` for the sweep is about **1.7 GB** (6 × 625 × 6 × 10000 × 8 bytes), so it
is not kept whole:

| array | contents | why |
|---|---|---|
| `Y1_line` | stage-1 trajectories at full `dt1`, radial line y = 0, x ≥ 0 only | all the launch diagnostic reads; all 625 atoms would be 250 MB for nothing |
| `HAND` | stage-1 final state of every atom | handoff; needed for the control and the launched mask |
| `Y2` | stage-2 trajectories of every atom, every `stride2` steps | capture map and arrival speed |
| `LAST2` | stage-2 final state of every atom | the capture test, exact regardless of `stride2` |

Stored as `float32` (~20 nm on position). `stride2 = 1` keeps everything. Expected file size ~50 MB.
Forces and polarization are **not** stored — they are recomputed from the saved (position, velocity) and the
configuration, which is exact and far cheaper.

The only remaining integration downstream is the **push-beam-off control**, which is a genuinely different
configuration; it restarts from `HAND`, so stage 1 is never repeated.

### 11.4 Mistakes made this session, and the lessons

- **A 1296 s run was saved as two boolean masks.** Simulation 12 originally stored only `caps` and
  `launcheds`. Everything needed for the arrival-speed analysis had already been computed and was thrown
  away, forcing a full re-fly. **`RK4.integrate` always allocates the complete trajectory** —
  `y = np.empty((*u.shape, len(t)))` in `deterministic._integrate`, filled every step, about 290 MB for
  600 atoms × 10000 steps — and `res.y_last` is the tail of an array you have already paid for in both time
  and memory. Save it (strided, float32) rather than discarding it.
- **Unit error in the simulation 13 draft.** `kappa_T` was defined in Γ/tesla but then combined with `det`
  and `doppler`, which are rad/s, *and* divided by Γ a second time. The Zeeman shift printed as 0.0 and all
  three resonance velocities collapsed onto the π value. Caught only by running the cell at toy size —
  it compiled cleanly and the output looked plausible at a glance. Correct form: `kappa_T` in **rad/s per
  tesla**, so `(det + doppler - kappa_T*Bn)/Gamma` and `kappa_T*Bn0/Gamma` are both consistent.
- **A toy cache nearly corrupted a production run.** A smoke test wrote a 2-detuning, 5×5 `sim12_14_sweep.npz`
  into `rz_3DMOTCoil_test/`, and the cache check loaded blindly — it even overwrote `delta_sweep` and the
  grid from the file. The sweep cell now validates detunings, grid and both step sizes against the current
  settings and **raises** rather than loading a mismatched file.
- **Terminology.** "Adaptive" in simulation 12 means only that the stage-1 *handoff time* adapts, quantised
  to 10 ms chunks. The step size is fixed at 50 µs. It is not an adaptive-step integrator and not atomsmltr
  zoning (section 10.6).

