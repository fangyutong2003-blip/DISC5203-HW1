<p align="center">
	<img src="assets/UST_logo.png" alt="UST logo" width="120">
</p>

**Computer (& AI) Methods for Structural Engineering (DISC 5203)**

**Fall 2026**

**Homework 4 - Due date: 26/11/2026 (1st) and 03/12/2026 (final)**

# Homework Assignment 4: A 3D OpenSees Model of the Building, and Three Ways to Read Its Earthquake Response

## Context

Homeworks 1–3 built the building up in two dimensions. **HW1** read the floor plan
*down into the columns* — the tributary areas and the axial load each vertical element
carries. **HW2** read the same slab *across and onto the beams* — the line load and a
two-dimensional subframe — and closed the loop by cross-checking the subframe's column
axials against HW1's column axials. **HW3** stood the floor up into a single storey, found
its **centre of mass (CM)** and **centre of rigidity (CR)**, built the **rigid-diaphragm**
3×3 stiffness, and asked *why CM = CR matters*.

Lecture 10 (**L10, "The three-dimensional building"**) now assembles all of those pieces —
frames, walls, slabs, floors — into **one 3D finite-element model**, and analyses that one
model **two ways for the same earthquake excitation**:

> "The analysis is the easy part. Knowing which few numbers to read, and reading them the
> same way every time, is the work."

**Scope of this assignment:** no time-history analysis is taken (static + response spectrum + modal analysis), and the seismic excitation is applied **in the $x$-direction only**. The torsion ratio
is still read from the corner drifts — it now arises purely from the CM–CR eccentricity of HW3
and the stiffness distribution, not from a two-direction combination.

This assignment is the 3D step. You take **your assigned building** — the same floor plan as
HW1, now repeated over **five storeys** with the **same material and the same assumptions you
stated in HW3** — build it as a **pertinent OpenSees model**, run **two of the four lateral
analyses of L10** (the **equivalent static** and the **response-spectrum**, with the **modal
analysis** as the setup step that supplies the periods, mode shapes and effective mass), read
**the eight critical quantities** L10 tells you to read, and **examine the building's
behaviour** — its modes, its drift, its torsion, and the way the core and the frames *share
the load*. You then **judge the output** by the order of checks L10 gives, and you **state
what the model cannot settle**.

It has the same two purposes as the earlier homeworks: to apply structural-engineering
fundamentals — here the dynamics of an unsymmetric-plan building, the response spectrum, and
the *difference between the four analyses* — and to gain hands-on experience with an AI agent
in a real project workflow, this time with the **briefing → 3D model** thread: you transcribe a
short, plain-language structural briefing into an OpenSees input file, the agent builds and runs
it, and you judge the result against bounds you set *before* the solve.

The course strongly encourages the use of an AI agent tool rather than a plain chatbot. The
agent should read files, write scripts, run code, check results, and iterate autonomously within
the project folder. You are responsible for predicting what the answer should be, checking the
agent's work, and signing a verdict.

## Input

You continue to use the **same building as HW1, HW2 and HW3**: the same floor plan, selected by
the last digit of your student ID, now **repeated on five storeys of 3 m** —

| Last digit | Floor plan | Plan (from HW1) |
| --- | --- | --- |
| 1, 2, 3 | `assets/FloorPlan1.png` | as in HW1 |
| 4, 5, 6 | `assets/FloorPlan2.png` | as in HW1 |
| 7, 8, 9, 0 | `assets/FloorPlan3.png` | as in HW1 |

**Do not re-derive the floor, the columns, the walls, the CM, the CR or the diaphragm stiffness —
you build on that Git state and reuse all of it.** This is the distinction the assignment turns
on, and it is worth stating plainly:

- **HW1–HW3 (one storey, in two dimensions).** The plan read *down* into the columns, *across*
  onto the beams, and stood up into a **single rigid diaphragm** with its CM, its CR and its 3×3
  stiffness. One floor, no dynamics.
- **HW4 (five storeys, in three dimensions).** The *same* diaphragm is repeated over five storeys
  and **stacked into a frame**, so the building now has **15 dynamic degrees of freedom**
  ($3 \times 5$: $u_x$, $u_y$, $\theta$ at the CM of each storey). It is analysed for an
  **earthquake**, and the analysis is the new work.

Everything you need except the stacking is already in your repository from HW3: the element list
with its sizes, the CM and CR of the floor, the diaphragm stiffness matrix, and the hand
calculation you checked the diaphragm model against.

**Material, mass and loads — the assumptions you carried from HW3, now over the height.**

- Concrete: $E = 30\ \text{GPa}$, $\nu = 0.2$ (uncracked), $G = E/(2(1+\nu))$, as in HW3.
  **For the lateral analysis, L10 takes cracked stiffness $E \times 0.5$ for every member.**
  State the factor you use; one number, applied, moves every period by $\sqrt{2}$.
- Wall thickness $t = 250\ \text{mm}$ unless the plan prints otherwise; storey height $H = 3\ \text{m}$.
- Floor mass **1 t/m²**, as in the L10 building and the guidance notes; if you keep the
  HW3/HW1 dead + live area load (about $8.75\ \text{kN/m}^2$) instead, say so and use *one* mass
  definition through the whole assignment.
- **Gravity** (the permanent + imposed load) is applied **at the floors**. **Lateral** load is
  applied at the **centre of mass of each storey** (a force through CR is pure translation;
  through CM, with the eccentricity $e$ from HW3, it adds a torque $T = eF$).
- A **design earthquake** to read the response from, **applied in the $x$-direction only**.
  Where the brief gives none, take a code spectrum for a Hong Kong building (the guidance
  notes' Appendix A): a design base shear near **7 % of the weight**, $q \approx 3$,
  $\nu \approx 0.5$, and a spectrum read at each **$x$-direction period**. State the
  ground-motion and the spectrum you use. (Hong Kong is low seismicity and has no statutory
  seismic code yet — the check is the exercise, not a legal one.)
- A **fixed base** unless the plan or the brief says otherwise. A fixed base makes the building
  look stiffer than it is; state it (guidance notes §2.3).

The 3D model has **no reinforcement, and it is elastic throughout.** This is a *linear*
earthquake study: you read the response of the elastic model, not its inelastic capacity. State
that. (The nonlinear capacity study is a different course — L10, "what this model cannot
settle".)

## The pipeline

This assignment is *the L10 model, end to end*: the 3D assembly of the elements you already have,
the **two analyses for one earthquake** (equivalent static and response spectrum, with the
modal analysis as the setup step), **one post-processing function**, a **single results file**
that every figure reads, and a **judgement** made in the fixed order.
The reader is not asked to invent a new analysis; the method is fixed by L10. The new work is the
**3D model** and the **reading of its output**, and the discipline of **predicting the answer
before the solve and checking the model against the prediction**:

```
building (HW1–3) ── same diaphragm ×5 ── 3D frame + core + rigid floors ──► OpenSees model
     15 DOF (3 per storey)      E × 0.5, mass = 1 t/m², fixed base          (the model is a
                                                                         list of decisions)
     ──► modal analysis ──► periods, modes, effective mass (setup step, x-direction)
     ──► equivalent static (1 code shape, +5% eccentricity, x only)  ─┼─► quantities()  ──► results.json
     ──► response spectrum, CQC (read at each x-period)              ─┘     (one function,
                                                                        loads·modes alike)
     ──► the eight critical quantities, read the same way     ──► figures + slides read the file
     ──► judge in order: mass · periods · modes · base shear  ──► verdict + "what it cannot settle"
     ──► the broken model, in the six-line "when a number is wrong" format
```

Everything from "3D frame" onward follows the conventions of HW3 and L10: the element list and
the diaphragm from HW3, the **rigid diaphragm** (`ops.rigidDiaphragm` + `Transformation`) at
every floor, a **master node at the CM of each storey** carrying that storey's mass and its
rotational inertia $m(B_x^2 + B_y^2)/12$ (L10, §1), and **one quantities() function** that turns
floor motions and floor forces into shears, drifts and corner displacements — for the static case
and for every mode alike — so a quantity is *always computed the same way* (L10, §5).

## Tasks

### 1 · Build the 3D OpenSees model: the same diaphragm, stacked five times

Assemble **one 3D OpenSees model of the building**, from the element list you already have in your
HW3 repository. This is L10's "what is in the model" — *every modelling decision of weeks 5 to 8,
at once* — and a full model is a **list of decisions; write them down before running anything,
because they are what a reviewer checks first** (L10, §1).

- **The frames.** Columns and beams on the grid, `elasticBeamColumn`, **fixed at the base**,
  with the **sections you read in HW1–HW2** (column and beam sizes and material). Rigid offsets
  left out, as a *stated* simplification (W5).
- **The core / the walls.** Each wall (and, if your plan has one, the core) a vertical element:
  an **`ElasticTimoshenkoBeam`** on its centroid, with the box's $I$, $J$ and shear areas, and
  **stiff elastic arms to its four corners** where the beams frame in (W6 / L10, §1).
  **Get the orientation vector right, or a wall is 576× too soft** (L10, §1). One wall, one
  element, fixed at the base.
- **The floors.** `ops.rigidDiaphragm` at **every** floor; a **master node at the centre of mass**
  of that storey carries the floor's mass and its rotational inertia
  $I = m(B_x^2 + B_y^2)/12$ for a uniform floor (L10, §1). The floor is *declared* rigid
  (`rigidDiaphragm` + `Transformation`), **not modelled as a very stiff slab**.
- **The two traps of L10, in the order you would meet them.**
  1. *Two multi-point constraints on one node.* Do **not** join the core's corners to its
     centroid with `ops.rigidLink` **and** let that centroid be a slave of the floor's
     `rigidDiaphragm`: the node would carry **two constraints**, the core would become far too
     stiff, and **T1 would read 0.28 s instead of 0.99 s — every period about 3.5× too short,
     with no warning.** The rule (L10, §1, §6): *a node constrained by one multi-point constraint
     must not be the retained node of another.* Fix it with **stiff elastic arms to the corners**,
     so the centroid has one constraint only.
  2. *`ops.mass` replaces, it does not add.* Assign each master's mass **once**, as
     `ops.mass(m, M, M, 0, 0, 0, J)` (translation on $u_x,u_y$, rotational inertia $J$ on
     $\theta_z$, zeros on $u_z,\theta_x,\theta_y$): **call it twice and the second call
     overwrites the first and the floor loses its translational mass** — T1 = 0.59 s and mode 1
     pure torsion. Sum every contribution to a node's mass first, then assign it once.
- **Stiffness and size.** State the **cracked stiffness** you use ($E \times 0.5$ for every
  member, or a stated member-by-member factor), and report the model's size: number of nodes,
  elements, and **dynamic degrees of freedom ($3 \times 5 = 15$ for your five storeys)**.

**Briefing → model (speech → model).** Give the agent a **plain-language briefing, not a
script** — a short paragraph (or a transcript of a spoken briefing) that names the geometry, the
supports, the loads, the sections and the material — and let the agent transcribe that into the
**OpenSees input file**, build it, and run it. **Keep the briefing and the generated file both in
the repository** (the W5 / HW2 thread: the briefing is in words, the file is in code; the agent
transcribes, you confirm the deck, freeze the loads, sign the mapping). Record the prompt(s) you
gave and the agent's iteration (each revision and the human checks that gated it).

### 2 · Read the eight critical quantities — in the order L10 gives

L10 tells you the building's behaviour in **eight numbers, and what each is for** (L10, §2). A
results file without these eight is not finished; one with eight hundred others is not finished
either. Compute all eight, **read each at the place L10 names**, and print them by the script,
every run:

| # | Quantity | Read where | For what |
| --- | --- | --- | --- |
| 1 | **Periods and modes** | the whole building | Is the model the building? Order of magnitude, direction, torsion. **Read first.** |
| 2 | **Effective modal mass** | the whole building | How many modes the answer needs: **90 % of the mass in the $x$-direction** (the direction the spectrum is read in). |
| 3 | **Base shear, overturning moment** | at the base | The total demand, $V$ and $M$; checked against the equivalent static value. |
| 4 | **Storey shear** | a cut through each storey | The demand per storey, and **how it splits between core and frame.** |
| 5 | **Interstorey drift** | **at the plan corners**, not at the CM | Damage to partitions and façade; second-order effects. |
| 6 | **Torsion ratio** | largest corner drift over the average of the two edges | Above **1.2**: torsionally irregular; above **1.4**: extreme. |
| 7 | **Floor acceleration** | each floor, **time histories only** | Contents, equipment, ceilings. |
| 8 | **Member forces** | core base; corner column | Core base moment and shear; column axial $N$ from overturning. |

**Two reminders that decide how you read them:**

- **Drift and the torsion ratio are read at the corners and at the edges, not at the centre of
  mass** (L10, §2, §6). The rigid floor translates *and* rotates about a point near the core, so
  the far edge drifts much more than the centre: $\eta = \delta_{\max}/\delta_{\text{avg}}$ with
  $\delta_{\text{avg}} = \tfrac{1}{2}(\delta_1 + \delta_2)$ the drifts at the two edges along the
  earthquake (L10, §2). A model that reads drift only at the CM **hides the torsion.**
- **Floor acceleration comes from the time history only.** No time-history analysis is taken in
  this assignment, so quantity 7 is **not read** for either analysis; say so and why (it is the
  one the linear static and spectrum analyses do not give you — a static or spectrum analysis
  has no time axis).

### 3 · The two analyses for one earthquake

All four analyses of L10 are **linear**; the differences between them are about **how the
dynamics are approximated, not about the building** (L10, §4). Build the model once and run the
following **two** (the **modal analysis** is the setup step that supplies the periods, mode
shapes and effective mass for the response-spectrum analysis — it is not a third response).
**No time-history analysis is taken, and the seismic excitation is applied in the $x$-direction
only.**

#### 3a. Equivalent static analysis (the code shape)

- **One mode, a code shape, $x$-direction only:** floor forces $F_b = S_e(T_1)\,m\,\lambda$
  applied along $x$, distributed in proportion to height, with **accidental eccentricity ±5 %**
  of the $y$-plan dimension applied as a torque (L10, §4). Allowed for regular buildings.
- Read quantities 1–6, 8 (not 7). Report base shear, roof displacement at the CM, the largest
  interstorey drift **at the corners**, and the torsion ratio.
- Run it **with and without the eccentricity** and show the drift and the torsion ratio each way
  (in L10, $e=0$ gave 0.75 % drift and $\eta = 1.81$; $e=+5\%$ gave 0.81 % and $\eta = 1.86$).

#### 3b. Modal analysis, then response-spectrum analysis (CQC and SRSS)

- **Modal analysis** is the setup step: it gives the **periods and mode shapes** and is **not a
  response by itself — it sets up the spectrum analysis.** Read the mode table (quantity 1) and
  the **effective modal mass** (quantity 2): how many $x$-direction modes reach **90 % of the
  mass in the $x$-direction** (the direction the spectrum is read in). The $y$- and torsion-mode
  contributions still appear in the mode table, but they are not loaded by the spectrum in this
  assignment. In L10, **10 modes reached 90 % in $x$** (7 in $y$), while **two modes would look
  complete in a period table and be 36 % short in $y$.**
- **Response-spectrum analysis, $x$-direction:** every mode's peak is read from the spectrum at
  its own period, and the peaks are **combined statistically (CQC):**
  $R = \sqrt{\sum_i \sum_j \rho_{ij}\, R_i R_j}$.
  Also run **SRSS** and report the difference (in L10 the modes were well separated, $\rho \le
  0.04$, so CQC and SRSS differ by under 1 %; **with close $x$-direction and torsion modes they
  do not**, and you must use CQC).
- **The rule of the method, and the trap.** **Never combine the ingredients and compute the
  quantity afterwards.** Each quantity (storey shear, overturning moment, corner drift) is computed
  **mode by mode**, then combined; *combining the floor forces over the modes by CQC first and
  then adding them up from the roof down* throws away the signs of the higher modes (whose floor
  forces change sign over the height and nearly cancel) and over-predicts the base shear. In L10
  the shortcut gave **16,814 kN, 29 % too high** against the correct **12,990 kN** (SRSS 12,890).
  Run *both* the right way and the shortcut, and show the 29 % error so the trap is visible.
- Report base shear, roof displacement at the CM, the largest interstorey drift **at the
  corners**, and the torsion ratio (L10's spectrum gave 12,990 kN, 123 mm, 0.75 %, $\eta =
  1.85$).

#### 3c. The modal response, treated as its own response (lighter alternative)

No time-history analysis is taken in this assignment. The **modal analysis** is therefore
treated as a response in its own right — the **displacement envelopes of the modes**, combined
by CQC / SRSS exactly as the spectrum combines them. State plainly that **quantity 7
(floor acceleration) is not available** and *why*: a static or spectrum analysis has no time
axis, and floor acceleration is the one quantity only a time-history analysis gives you.
The two responses you report side by side are the **equivalent static** ($x$-only, with and
without the ±5 % eccentricity) and the **response-spectrum** ($x$-only, CQC and SRSS).

### 4 · Post-processing, made easier: one function, one file, printed checks

L10's five habits (L10, §5). The model is read once; everything downstream reads
`results.json`; post-processing is where most errors in a *correct* model are made, so make it
the **same code every time**.

1. **Record little.** With rigid floors, three numbers per storey ($u_x, u_y, \theta$) are the
   whole motion; every corner drift follows. Record the **masters** (a $5 \times 3$ array); record
   members only where you need forces (quantities 4, 8).
2. **One function.** One `quantities()` turns floor motions and floor forces into storey shears,
   overturning moments and corner drifts — **for the static case, for every mode, and for every
   time step alike** — so a quantity is always computed the same way.
3. **Quantity first.** Compute the quantity per mode or per step, *then* combine or take the peak
   (the rule of §3b; the trap that broke the 29 %).
4. **A results file.** Every number into one `results.json`; figures and slides read the file,
   **never the model.** Re-running the model re-draws everything.
5. **Checks printed.** Mass, effective mass, base shear against the static value, reactions
   against the load, and the period against Rayleigh — **printed by the script, every run.**

### 5 · Judge the output, in the order L10 gives

Judging the output is the point of the lecture; a results table you did not check is not a result.
Run the checks **in this order** (L10, §6); checks 1 and 2 need no output beyond the period table
and caught both traps of this lecture:

1. **Mass.** $\Sigma$ masses $=$ floor area × mass per area. Print `ops.nodeMass` for one master.
2. **Periods.** Between the $C_t H^{0.75}$ estimates (EN 1998-1 4.3.3.2.2: $C_t = 0.05$ for walls,
   $0.075$ for concrete moment frames) and within 10 % of **Rayleigh's quotient**
   $T = 2\pi\sqrt{\sum m u^2 / \sum F u}$ from the equivalent-static displacements. *A period
   outside the range of its estimates is a modelling error until shown otherwise.*
3. **Modes.** The direction and torsion of each; the **effective mass adding up to the total**,
   90 % reached **in the $x$-direction** (the loaded direction). **Read each mode from the roof
   plan:** a plan that rotates is a mode with twist, a plan that only slides is a pure
   translation. The $y$- and torsion-mode contributions still appear in the mode table, but they
   are not loaded by the spectrum in this assignment. (In L10, mode 1 was 64 % $y$ + 14 %
   $\theta$, mode 2 a clean $x$ sway, mode 3 the twist on its own.)
4. **Base shear.** Spectrum against the equivalent-static value. ASCE 7-22 (12.9.1.4) scales the
   spectrum up to it; EN 1998-1 does not, but **a large gap needs a reason.**
5. **Drift.** At the **corners**; the torsion ratio; the storey with the largest value.
6. **Combination.** Quantity per mode first; CQC when the $x$-direction modes are close.

**Every check compares the model with something the model does not contain** — a code formula, a
hand sum, a second analysis. **Two outputs of one model can be wrong together**, so a number that
matches a target is **not** a check: confirm *how the building carries the load.*

### 6 · When a number is wrong: eliminate explanations, do not patch

For **one broken model** of your own — a stiffness or constraint you deliberately change (the two
L10 traps are the obvious candidates: a second constraint on the core, or `ops.mass` called
twice; or the cracked factor omitted; or one storey made soft) — report it in the **six-line
format** of L10's "when a number is wrong" table:

| Hypothesis | Test | Finding | Verdict |
| --- | --- | --- | --- |
| … | … | … | rejected / not this / **found** |

- *Before changing any line of the script, list the explanations and test each one cheaply.*
- **One change, one re-run, one check.** Accept the fix only when the number **and the mechanics
  both agree** (L10, §6).
- The mechanical check that catches a *fix that restores the period by the wrong mechanism*:
  **$M/(VH)$**, the base overturning moment over base shear × height — it says *where the
  resultant of the lateral force sits.* Expected by hand: a **roof load 1.0**, a **uniform load
  0.5**, the **equivalent-static forces in proportion to height on $n$ equal storeys**
  $(2n+1)/(3n) = 0.70$ for $n = 10$ (the spectrum, with higher modes, a little lower). And the
  **split by hand**: if the core alone and the frames alone deflect $\delta_c$ and $\delta_f$
  under the same roof load, the core should take $(1/\delta_c)/((1/\delta_c)+(1/\delta_f))$ of
  the base shear (in L10, the core took 64 % by hand; the spectrum gave 8,954 of 12,990 kN, 69 % —
  consistent). A fix that gives the right period but keeps the broken split is **rejected.**

### 7 · State what the model cannot settle

A review that leaves this box empty is not finished; it is the box most often left empty, and the
one that matters most when it is (L10, §6). For each assumption below, **state what it changes in
your output and what would settle it:**

| Assumption | What it changes in your model | What would settle it |
| --- | --- | --- |
| $E \times 0.5$ for every member | every period by $\sqrt{2}$, drifts and forces with them | cracked stiffness per member from the axial load (EN 1998-1 4.3.1(7) allows the single factor; it does not make it right) |
| rigid floors | the torsion ratio itself | the floor's in-plane stiffness against the core's, or a shell-floor model (HW3) |
| no rigid offsets | the frame stiffness, a few per cent | the same model with the offsets |
| elastic, $q = 1$ | everything past first yield | a nonlinear model — **a different course** |
| gravity not analysed | second-order effects | the stability coefficient $\theta$ from the drift (EN 1998-1 4.4.2.2) |
| $x$-direction loading only | the spectrum and the static response are one-directional; the $y$- and torsion-mode demand is not loaded | a two-direction spectrum combination ($\sqrt{E_x^2+(0.30\,E_y)^2}$ etc., EN 1998-1 4.3.3.5) — the step this assignment deliberately omits |
| no time-history analysis | quantity 7 (floor acceleration) is not read; the single-record peak is not available | a time-history run on one or more records, selected and scaled (EN 1998-1 4.3.3.4.3) — the step this assignment deliberately omits |

### 8 · Run the same model on a second building, and on one you find yourself

You have built the 3D model once, on your assigned building. Now build **the exact same model**
— the same element assembly, the same diaphragm, the same analyses, the same `quantities()`, the
same checks and the same "what it cannot settle" — on two buildings you have **not** tuned it for:

1. **A second floor plan from the course** (one of the other two `FloorPlan` figures — a different
   grid, a different wall set, a different CM–CR eccentricity), or a **building of your own
   specification** close to the L10 building (a frame and an eccentric core, five to ten storeys).
2. **A building you find and justify yourself** (an open-source model, a public building, or a
   structure you may use). State in the report: what the building is, where you got it, and its
   difference with your main building (a different storey count, a core vs. perimeter walls, a
   different eccentricity, …).

For each building use the same material and mass as the rest of the assignment, **the same
$x$-only seismic excitation and the same two analyses**, unless the building prints otherwise.
Then **discuss the results across the three buildings**: what generalised and what did not, how
the periods, the mode order, the drift and the torsion ratio compare, and which building is most
torsionally irregular and why.

## Deliverables

Submit a Markdown (`.md`) report containing:

- **The 3D model**: the briefing, the OpenSees input file, the list of modelling decisions
  (frames, core, floors, stiffness, size, the two traps and their fixes), and a check that the
  model's mass and DOF are what you intended.
- **The eight critical quantities**, each read where L10 names it, for each analysis you ran, in a
  table; figures and slides read `results.json`.
- **The two analyses, side by side**, in the L10 comparison table — equivalent static
  ($x$-only, $e=0$ and $e=+5\%$), response spectrum ($x$-only, CQC and SRSS): base shear, roof
  displacement at the CM, the largest interstorey drift **at the corners**, and the torsion
  ratio. Explain **every difference above 10 %** by the way the dynamics are approximated
  (not the building). State plainly that quantity 7 (floor acceleration) is **not read** for
  either analysis and why.
- **The period check**: model $T_1$ against the $C_t H^{0.75}$ estimates and Rayleigh's quotient;
  the effective-mass table; the roof plans of the first three modes with their direction and
  torsion.
- **The post-processing**: `quantities()`, the `results.json`, and the five habits; the printed
  checks of §5, every run.
- **The broken model** in the six-line "when a number is wrong" format, with $M/(VH)$ and the
  core's share by hand, and the verdict.
- **The "what this model cannot settle" box**, filled in for your building.
- **The agent prompt(s) and iteration log** for building the OpenSees model from the briefing.
- Units, assumptions and checks sufficient to reproduce: the element types, the mesh, the cracked
  stiffness, the mass definition, the load patterns and the spectra, with every quantity.
- **Git repository**, extended from your HW3 state, with the OpenSees input, the scripts,
  `results.json`, the figures, and the report.

## Required Tools & Workflow

- Use an **AI agent tool** (Claude Code, OpenCode, DeepSeek Harness, or an equivalent harness)
  that can read/write files, execute scripts, and iterate on results within a project environment.
- **OpenSees (OpenSeesPy)** is the solver, as in HW2 and HW3; the course's W5 examples
  (`A1_continuous_beam.py`, `A2_frame_lateral.py`) and the HW3 diaphragm model are the starting
  point. L10's reference model (a 10-storey frame + eccentric core, 237 nodes, 480 elements, 30
  DOF) is the target for *kind*, not for number: your five-storey building is smaller.
- **Briefing → model:** give the agent a plain-language structural briefing (the geometry, the
  supports, the loads, the section and the material), not a finished script, and have it transcribe
  that into the OpenSees input. Keep the briefing and the generated file both in the repository.
- Set up or extend a project structure that may include a `CLAUDE.md` (or equivalent) guidance
  file, a `skills.md` for reusable procedures, and hooks for deterministic actions.
- Use **Git** to track changes and **extend the HW3 repository; do not start a fresh tree.**
- **OpenSees is the check on your hand calculation**, not the answer: report the hand value
  (period by Rayleigh, base shear by the static formula, the split by hand) *first*, then the
  model; they must agree when the assumptions match.
- Review the agent's code and results yourself. Verify calculations, units, model interpretation
  and structural logic before the model is accepted. **Read the report file, not your own
  summary.**

## Suggested Workflow

1. Start from your **HW3 Git state**; do not re-derive the diaphragm, the CM, the CR or the
   element list.
2. Write the **briefing** for the 3D model; let the agent transcribe it into the OpenSees input
   (frames, core with stiff arms, rigid floors at the CM, mass assigned once, cracked stiffness).
3. **Read the eight quantities** with one `quantities()` function; write `results.json`; print the
   checks of §5 every run.
4. Run the **modal analysis** (setup step, $x$-direction), then the **two responses** (equivalent
   static, spectrum CQC/SRSS), **in that order**, and the comparison table.
5. **Predict before the solve:** the period by $C_t H^{0.75}$ and Rayleigh, the base shear by the
   static formula, the split by hand. Then check the model against them.
6. Build the **broken model** in the six-line format; fix it by *elimination*, not by patching.
7. Fill the **"what it cannot settle"** box.
8. Repeat on a **second building** and on one **you find yourself**; discuss across the three.
9. Commit to Git after each meaningful step and use `git diff` to inspect the changes.

## Rules & Expectations

- **Individual work.** The assignment must be completed individually so that you fully understand
  every step of the process.
- **You must be able to defend your submitted work**, including *which analysis is the standard*
  and *why the others differ*, *which broken model you chose and what it caught*, and *what your
  model cannot settle*.
- **Verify all AI outputs.** AI models can hallucinate or make errors with high confidence. The
  commonest errors in this assignment, in order, are the seven of L10's "common errors" — a
  multi-point constraint on a constrained node, `ops.mass` called twice, too few modes, floor
   forces combined first, drift from displacement envelopes, drift at the CM only — **all of
   which produce a tidy table of plausible numbers.** (The "no reset after a spectrum analysis"
   trap does not arise here because no time-history analysis is taken.) You are
  responsible for catching each.
- The **known input** (your assigned plan, repeated five storeys) is the major component of the
  grade. An **unknown input** — the same model on a *different* building (Task 8) — will account
  for approximately a third of the grade. Your method must therefore generalise beyond one
  building: the model assembly is fixed, the analyses are fixed, the reading is fixed; only the
  building changes. This is the course's **generalisation / distractor** criterion: a memorised
  procedure is not enough.
- **The OpenSees result is the check, not the answer.** Report the hand calculation first, then the
  model; a number that matches a target but fails the mechanical check ($M/(VH)$, the core's share)
  is **rejected.**
- A results table you did not check is not a result; a review that leaves the "what it cannot
  settle" box empty is not finished.

## Deadline & Checkpoint

| Milestone | Due |
| --- | --- |
| Checkpoint - the 3D model, the eight quantities for one analysis, a first comparison, and the period check | 26/11/2026 |
| Final submission - full report, the two analyses (modal as setup, static + spectrum as responses), the broken model, the "cannot settle" box, and the extended Git repository | 03/12/2026 |

## What to Submit

1. The final **Markdown report** containing the 3D model, the eight quantities, the comparison
   table of the analyses (static + spectrum + modal, $x$-only), the broken model, the "cannot settle"
   box, and the agent prompts.
2. The **project repository** (Git, extended from HW3) with the OpenSees input file, the scripts,
   `results.json`, the figures, the configuration files (`CLAUDE.md`, `skills.md`, hooks, etc.),
   and any intermediate outputs.
3. Be prepared to **demonstrate and discuss** your workflow in a follow-up session, including how
   you transcribed the briefing into the input file, how you read the eight quantities, and how
   you judged the output in L10's order.

## What Comes Next

This is the capstone of the two-dimensional work: the floor you read down into columns (HW1),
across onto beams (HW2) and stood into a diaphragm (HW3) is now a **3D building, analysed for an
earthquake and read in the eight numbers L10 gives.** The next work carries these quantities
forward — the demand at each storey and the member forces, the capacity that must carry them, and
the nonlinear response past first yield — into a building that yields and, if it must, into a
capacity check the drift alone would not catch.

---

*Note: the OpenSees environment and the W5 examples (`A1_continuous_beam.py`,
`A2_frame_lateral.py`) will be available in the next session; your assigned plan is the one from
HW1–HW3.*

---

<p align="center">Page 1</p>

---

## hint: the eight quantities, read the same way every time (from L10)

The eight critical quantities of L10 §2, and *where each is read* (§2, §3):

| # | Quantity | Read where | The check / the limit |
| --- | --- | --- | --- |
| 1 | periods and modes | the whole building | against $C_t H^{0.75}$ and Rayleigh |
| 2 | effective modal mass | the whole building | **90 % of the mass in the $x$-direction** (the loaded direction) |
| 3 | base shear, overturning | at the base | against the equivalent static value |
| 4 | storey shear (core / frame split) | a cut through each storey | the core takes most of it |
| 5 | interstorey drift | **at the plan corners**, not at the CM | ≤ h/400 to h/500 (wind); 0.005 h–0.010 h (earthquake, ×$\nu$) |
| 6 | torsion ratio $\eta = \delta_{\max}/\delta_{\text{avg}}$ | corner over the two edges | > 1.2 irregular · > 1.4 extreme |
| 7 | floor acceleration | each floor, **time histories only** | comfort, 0.15–0.25 m/s² (HK) — **not read in this assignment** (no time-history analysis) |
| 8 | member forces | core base; corner column | core base $M$, $V$; column $N$ from overturning |

> **Drift and the torsion ratio are at the corners, not the CM** — that is the single most common
> way a correct model is misread. The rigid floor rotates about a point near the core, so the far
> edge drifts far more than the centre; reading only the centre hides the twist.

## hint: the analyses in this assignment, what each assumes and takes in (from L10 §4)

**Scope of this assignment:** no time-history analysis, and the seismic excitation is applied
**in the $x$-direction only**. The modal analysis is the setup step; the static and the spectrum
are the two responses.

| Analysis | What it assumes | What it takes in | Gives |
| --- | --- | --- | --- |
| **equivalent static** | one mode, a code shape **along $x$**; accidental eccentricity ±5 %; allowed for regular buildings | **a force shape** ($F_b = S_e(T_1)m\lambda$, $x$-only) | the conservative base shear, drift, $\eta$ |
| **modal** | — | **mass and stiffness → mode shapes** | periods, shapes, effective mass (not a response by itself) |
| **response spectrum** | every mode's peak from the spectrum, **$x$-direction only**; peaks combined statistically | **a spectrum, read at each $x$-period** | the standard response, CQC/SRSS |
| ~~time history~~ | *not taken in this assignment* | — | — |

**All are linear.** The differences are about how the dynamics are approximated, **not about
the building.** The rule: **compute the quantity per mode, then combine (CQC); never combine the
ingredients and compute the quantity afterwards** — that is the 29 % error of the "combine the
forces first" shortcut.

## hint: the seven common errors that run without a warning (from L10 §6)

| Error | What you see | Caught by |
| --- | --- | --- |
| MP constraint on a constrained node | T1 0.28 s instead of 0.99 | Rayleigh / $C_t H^{0.75}$ |
| `ops.mass` called twice | translational mass gone; mode 1 torsion | $\Sigma$ effective mass |
| too few modes | base shear fine, top drifts low | the 90 % rule |
| floor forces combined first | base shear +29 % | combine the *quantity* |
| drift from displacement envelopes | drift −8 % | drift at each step |
| drift at the CM only | torsion hidden | **corner drifts** |

> Every one of these produces a **tidy table of plausible numbers.** A uniform, large error in
> *every* period points at a **constraint**, not at a member. (The "no reset after a spectrum
> analysis" error of L10 does not arise here, because no time-history analysis is taken.)

## hint: the model-building conventions (from W5 / HW3, as L10 uses them)

- **Units:** kN, m, kPa — so $E$ is entered in $\text{kN/m}^2$ ($30\ \text{GPa} = 30.0\times10^6$)
  and section $I$ in $\text{m}^4$. Cracked: **$E \times 0.5$ for every member**, one number, stated.
- **Frames:** columns and beams on the grid as `elasticBeamColumn`, **fixed at the base**; rigid
  offsets left out, a stated simplification.
- **Core / walls:** an **`ElasticTimoshenkoBeam`** on the wall's (or core's) centroid, with the
  box's $I$, $J$ and shear areas, and **stiff elastic arms to its four corners** where the beams
  frame in. **Get the orientation vector right, or a wall is 576× too soft.** One wall, one
  element, fixed at the base.
- **Floors:** `ops.rigidDiaphragm` at every floor; a **master node at the CM** carrying the floor's
  mass and rotational inertia $I = m(B_x^2 + B_y^2)/12$; `ops.constraints('Transformation')` to
  remove the slave freedoms. The floor is **declared**, not modelled as a very stiff slab.
- **Mass, once:** `ops.mass(m, M, M, 0, 0, 0, J)` — **call it once; it replaces, it does not add.**
- **The two traps:** (1) a node constrained by one MP constraint must **not** be the retained node
  of another (the core-corner `rigidLink` + `rigidDiaphragm` on the same centroid); fix with stiff
  elastic arms. (2) `ops.mass` **replaces** all six node entries — assign each master's mass once.
- **Speech → model:** the briefing is in words, the file is in code. Keep both. The agent
  transcribes; you confirm the deck, freeze the loads, and sign the briefing → models mapping.
- **Post-processing:** one `quantities()` function (master motions + floor forces → shears,
  moments, corner drifts), used for the static case and every mode alike; every number into one
  `results.json`; figures read the file; mass, periods, base shear and reactions **printed every
  run.**

## hint: the L10 reference building and its answers (the target for *kind*, not for number)

A **ten-storey** building, $24 \times 18$ m, storeys of $3.2$ m: moment frames on every grid line
(columns 600, beams $350 \times 650$), a $6 \times 6$ m core with 300 mm walls on the left edge;
floor mass 1 t/m² (432 t a floor, 4,320 t in all). The reference results, for you to *predict the
kind* and check your own against:

| Analysis | Base shear (kN) | Roof, CM (mm) | Largest drift | Torsion ratio |
| --- | --- | --- | --- | --- |
| equivalent static, $e = 0$ | 15,655 | 143 | 0.75 % | 1.81 |
| equivalent static, $e = +5\%$ | 15,655 | 148 | 0.81 % | 1.86 |
| response spectrum, CQC | 12,990 | 123 | 0.75 % | 1.85 |
| response spectrum, SRSS | 12,890 | 123 | 0.75 % | 1.85 |
| spectrum, forces combined first (the trap) | 16,814 (+29 %) | — | — | — |

*The reference building's two-direction time-history row (14,711 kN, 126 mm) is **not** reproduced
here because this assignment takes no time-history analysis and loads the $x$-direction only. The
"forces combined first" row is kept — it is the trap of §3b, not a fourth analysis.*

- **Modes:** 1 · T = 0.99 s, $y$ with twist (x 0 % · y 64 % · $\theta$ 14 %); 2 · T = 0.81 s,
  clean $x$ (69 % x); 3 · T = 0.49 s, twist about the core (65 % $\theta$); 4 · T = 0.29 s.
  **7 modes reach 90 % in $y$, 10 in $x$.** Period checks: model 0.99 s, EN 1998-1 0.67 s (walls)
  / 1.01 s (frames), Rayleigh 0.93 s (within 6 %).
- **Split:** the core alone deflects 21 mm and the frames alone 37 mm under a roof load, so the
  core should take $(1/21)/((1/21)+(1/37)) = 64\%$; the spectrum gave 8,954 of 12,990 kN, 69 % —
  consistent. **$M/(VH) = 0.70$** for the equivalent-static forces on ten equal storeys
  $(2n+1)/(3n)$; a roof load is 1.0, a uniform load 0.5.
- **What it cannot settle:** $E\times0.5$ (periods by $\sqrt2$), rigid floors (the torsion ratio
  itself), no offsets (a few per cent), $x$-direction loading only (the $y$- and torsion-mode
  demand is not loaded), no time-history analysis (quantity 7 not read), elastic $q=1$ (past
  first yield), gravity not analysed (second-order $\theta$).

*The numbers are the reference building's; your five-storey building is smaller and will read
lower. Predict the kind, and check the kind, not these numbers.*
