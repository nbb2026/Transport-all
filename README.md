# Transport-RT-Switch-box

The SHHV & Switch page of [Transport-all](https://github.com/nbb2026/Transport-all) as
a program of its own: room-temperature harmonic Hall measurements (SHHV) and
current-pulse switching, with a Keithley 6221, an Avtech pulser, SR830 lock-ins
or a Zurich MFLI, a KEPCO or Lake Shore 643 magnet supply, an LS475 gaussmeter
and the Newmark rotation stage.

It runs without `Transport_all.py`. Everything it needs is in this branch:
the entry script [`Transport_RT_Switch_box.py`](Transport_RT_Switch_box.py) and the [`transport`](transport) package
beside it.

This is the `Transport-RT-Switch-box` branch. The whole program, with its MOKE, CIDWM, Non-local, PPMS, FMR and ST-FMR pages,
stays on `main`.

## The Wiring tab

This program is Transport_RT with one more tab, `Wiring`, left of the measurements; it opens on it. Everything else is
Transport_RT's (branch `Transport-RT`).

- **Choose the wiring:** I+ on pad 11, 12, 13 or 14, with I-, V+ and V- turned along; **Custom**, with
  I+, I-, V+ and V- each picked from pads 11 to 14 (a pad already in use changes places with the line that had it); or any
  other pads from 3 to 14 typed in the four boxes. **Apply wiring** closes them on the Keithley 3706A (3730 card); it is refused while the 6221's output
  is on.
- **Custom and the analysis:** the program corrects nothing for a custom wiring: V+ and V- exchanged change the sign of the
  measured voltages. Auto-SHHV-4I always uses its own four wirings, not the custom one.
- **Current wiring:** a drawing of the crosspoints the 3706A reports as closed, with the pads and the connector pins.
- **No scan starts without it:** the 3706A must be connected, a wiring applied since Connect with I+, I-, V+ and V- each on
  a pad of its own, and the chosen pads must be the applied ones. The pads are read again at the start of every scan.
- **Soldering:** pad 12 is on column 1 (COLUMNS pin 34) and pad 14 on column 16 (pin 45); every other pad is on the column of
  its number. The table is `K3706_COLUMN_OF_PAD` in [`tools/switch_box_host.py`](tools/switch_box_host.py). Transport_RT itself
  takes the pad number as the column.

First used on the real 3706A on 2026-12-30. The 6221 in compliance: check first that both D-sub plugs are fully in.

## Running it

**Windows .exe (no Python needed).** Download from the release
[Transport_RT_Switch_box v1.0](https://github.com/nbb2026/Transport-all/releases/tag/rt-switch-box-v1.0):

- `Transport_RT_Switch_box.exe`: one file. Put it in a folder you keep and double-click it.
- `Transport_RT_Switch_box-folder.zip`: the same program as one folder, which starts faster.
  Unzip it and double-click `Transport_RT_Switch_box\Transport_RT_Switch_box.exe`; keep the `_internal` folder
  beside it.

Both are rebuilt from this branch after every push that passes its checks; the
release notes give the commit and the SHA-256 of each file. The version is this
program's own (`APP_VERSION` in [`tools/switch_box_host.py`](tools/switch_box_host.py)), not the main
program's. Raising it starts a new release, once the owner has pushed the tag
`rt-switch-box-v<version>` (only the owner can make tags in this repository).

**From the source (64-bit Python 3.11):**

```bash
python -m pip install -r requirements.txt
```

```bash
python Transport_RT_Switch_box.py
```

**As a package:** `pip install` the wheel built from `pyproject.toml`, then
start it with the `transport-rt-switch-box` command.

Still needed on the measuring PC, outside the program: NI-VISA and the GPIB driver, and LabOne for the Zurich MFLI. The Newmark
stage's `PerformaxCom.dll` and `SiUSBXp.dll`, kept beside the main program, go
beside this one.

## Keeping the lab computer's exe up to date

[`Update_Transport_RT_Switch_box.bat`](Update_Transport_RT_Switch_box.bat) puts the newest
`Transport_RT_Switch_box.exe` into the folder the `.bat` is in (user, 2026-11-27). Copy
it once into the folder the program is kept in and double-click it:

- It reads this branch's version and the SHA-256 of that version's exe from
  GitHub. If the exe in the folder already has that SHA-256, nothing happens.
- If `Transport_RT_Switch_box.exe` is running, nothing is changed (a measurement may be
  running): close the program and run it again.
- Otherwise it downloads the exe, checks its SHA-256, puts it in place and
  deletes the old one (user, 2026-11-27). A download that fails or does not
  match changes nothing: the old exe stays.

It uses only `curl`, `certutil` and `tasklist`, which are parts of Windows 10
and 11; nothing is installed. `Update_Transport_RT_Switch_box.bat start` also starts the
program afterwards (or set `START_AFTER=1` in the file and use it as the
shortcut); `quiet` does not wait for a key. It is also a file of the release,
beside the exe. Tests: `test_update_bat.py`.

## What is in the window

After Wiring, the tabs are the measurements; each offers its own scans in the
Scan box (user, 2026-11-27; SSE since 2026-12-02; in this order since 2026-12-28, the four Auto tabs
together left of Log; user; the second Auto-SHHV tab since 2026-12-30):

| Tab | Scans |
|---|---|
| **PHE** | Angle+Field, Angle+Current |
| **SHHV** | Angle+Field, Single-Angle, Angle+Current |
| **SSE** | Field, Field+Angle, Field+Current |
| **Switch-IP** | Switch, Switch-loop, Switch2 |
| **NLH** | Current |
| **AHE** | Field, Field+Angle, Field+Current |
| **Switch-OOP** | Switch, Switch-loop, Switch2 |
| **Auto-SHHV-1I** | one button: the SHHV workflow for the applied wiring (below; named Auto-SHHV before 2026-12-30) |
| **Auto-SHHV-4I** | one button: the same workflow for I+ on pad 11, 12, 13 and 14, one after another (below) |
| **Auto-Switch-IP-FF** | one button: PHE, two SSE sweeps, Switch, Switch-loop (below) |
| **Auto-Switch-OOP** | as Auto-Switch-OOP-FF, with the pulses sent in assist fields in the plane (below) |
| **Auto-Switch-OOP-FF** | one button: OOP/IP angle, AHE, Switch, Switch-loop (below) |

**Switch-IP's Switch-loop** (user's figure, 2026-12-02: "default use the setting in figure for Switch-IP
switch-loop") starts at 12 to -12 mA in 2 mA and back, Loops 3, Settle s 10, Acquire s 10, Outer field 0 G,
Pulse µs 50, Pulses 1 (before: 14 to -14 mA, Loops 1, 30 s, 30 s, 200 G, 30 µs). Its read current is 1.5 mA RMS (user, same day: "switch-IP default 6221 1.5mA RMS for readout pls."; 0.5 mA before). Loops is set when the scan is
chosen in this tab only; elsewhere Loops keeps what it held.

**SSE** (user, 2026-12-02: "add a SSE module between AHE and NLH in the RT. the default is -1A to +1A 0.02 A
step, SR830-1 harmonic 2, 1.5 mA. Other remains the same pls.") opens on the Field scan from -2 to 2 A in 0.05 A (the user's figure of the Scan box, later that day; first -1 to 1 A in 0.02 A)
with a 1.5 mA RMS read current and SR830-1 on the 2nd harmonic; its scans are AHE's, and everything else is the
page's (Settle s 0.5, Acquire s 2, Round trip). A blank file name gives `SSE_<date>_<time>`. Its place, between
Switch-OOP and Switch-IP, is the user's too ("put the module between Switch-OOP and Switch-IP pls.").
In SSE the stage row has **H ∥ I** and **H ⊥ I** in place of Set stage 0°, and its stage line has no
"(10000 steps/°)" (user, 2026-12-02). Pressing one picks it (the other is dropped; pressing it again drops
it; the picked one shows ✓). A blank file name is then `SSE_H∥I_<date>_<time>` or `SSE_H⊥I_<date>_<time>`
("|" cannot be in a Windows file name; ∥ and ⊥ can). The buttons send nothing to the stage. Since the
same day no tab shows Set stage 0° or "(N steps/°)" (user: "delete the set stage 0 button and the (10000
steps/degree) in all module in RT program."); the stage's zero is the one the controller keeps.

**Auto-SHHV-4I** (user, 2026-12-30: "add a Auto-SHHV-4I module between Auto-SHHV and Auto-Switch-IP-FF. which is performing 11I+ to
14I+ four direction autoSHHV. and add two additional summary plots show four direction's unconventional torque efficiency and
damping-like torque efficiency pls.") runs the whole Auto-SHHV-1I workflow once per wiring of the Wiring tab, with one question at the start.
Every plot on the two Auto-SHHV tabs has equally large axes (user, the same day: "same width and height for each part pls.").
**Measure I+** (user, the same day: "add an additional selection in Auto-SHHV-4I to select measure which current direction. default is
all from 11I+ to 14I+ pls."): a tick for each direction, all on at the start; only the ticked ones are run and shown.
Only the 3706A and the instruments need to be connected; no wiring has to be applied first. Before each direction the program checks that the 6221
(and 2400) output is off, sets the four pads and reads them back; if that fails, no scan runs. A direction that is stopped or fails ends the whole
run; the finished directions are kept. The last wiring stays applied at the end.

- Files: choose the cross's folder. All is saved in one folder `All-I` in it (user, 2026-12-31; `All-I` itself can be chosen too): the runs go into `11I+/AutoSHHV_<date>_<time>/` to `14I+/...`, as Auto-SHHV-1I makes them, and
  `AutoSHHV-4I_<date>_<time>.json` beside them holds the four directions' results (written again after each direction).
- One pre-scan for all (user, 2026-12-31: "only do once pre-scan, then you can get other three measure current scan angle range"): the first
  ticked direction runs it; the others run their field sequence and 1ω scan over its stage range turned by -90° for each step to the next pad.
- Every direction has its own 1ω scan and R_PHE (user, the same day: "add step 1w scan for all current direction."; files of the exe before this
  one have the first direction's for all, see `R_PHE_of_I_plus`).
- The V_2ω, V_ω, damping-like and field-like plots show all the directions, each in its colour (V_2ω: a small plot for each, coloured by field). A
  click on one of them shows the first direction alone, the next click the next one, after the last all of them again; the single-field fit
  and its terms follow. It works during a run too and changes only what is shown. A direction is in the field-like plot after its 1ω scan.
- Damping-like efficiency ξ_DL: as on Auto-SHHV-1I, from A / R_AHE against 1/(H_k + H).
- Unconventional efficiency ξ_z (spins along z): from the C cos 2α term, C / R_PHE = H_DLz / H + constant, a line against 1/H with a free
  offset at the fields from 990 Oe, times the same ξ per Oe (as the analysis script shhv_hdlz_limit.py). Bars are ± 1 standard error.
- Fit α0: empty, each direction finds its own; typed, it is that of I+ 11 (measured or not) and each step to the next pad adds 90°. In red above the plots: they
  are not in 90° steps, or one does not suit its scans.
- A click on a direction in a summary plot shows it alone in the other plots (red ring).

**Auto-Switch-IP-FF** (FF: field-free; user, 2026-12-23: "add an Auto-switch-IP module between switch-IP and NLH. First it will scan PHE
from 0 to -360 to find out the angle which H || I. then at the H || I angle do the SSE scan. then H perpendicular to I
angle do SSE scan. get the real zero field point and delta-V at the real zero field point. Finally at the real zero
field point use switch-IP function to gradually increase the pulse current, let's say +500G, +-2mA, -500G, +-4mA,+500G,
+-6mA"; "show the PHE, two SSE, and two Switch: one is pulse field to see the switch ratio and the other is direct
switch loop plot pls. five figure pls."). Start scan runs five ordinary scans with one question and one folder,
`AutoSwitchIP-FF_<date>_<time>`:
1. `PHE_…`: Angle+Field at 1000 G, 0° to -360° in 5°, 1ω. SR830-1 X / I is fitted with 1 to 4 times α; the zeros of the
   sin 2α part give the two angles, 90° apart, where the field is along and across the current: angle 1 (between -175° and
   5°) and angle 2 (90° below it). The PHE alone does not say which is which.
2. and 3. `SSE_<stage angle>deg_…`: the stage is turned to angle 1, then angle 2; Field scan -2 to 2 A in 0.05 A and back, 2ω.
   **Which angle is H ∥ I is judged from these two sweeps** (user, 2026-12-23: "some times you cannot distinguish the H || I and
   H |- I, so you can judge it after the two angle SSE results come out."): the H ∥ I loop is odd about its centre, the H ⊥ I
   one even. Checked on eight saved pairs of B23A and B26B, in either order and with noise added. The **real zero field** is the
   mean of the H ∥ I branches' half-level crossings and **ΔV** the difference of the branches there.
4. `Switch-IP_…`: Switch scan at the H ∥ I angle (user, same day: "when do switch test, the stage angle should be at H || I pls."). For each amplitude of the Pulses box the field preset (+, -, + ...), then
   +pulse and -pulse, both sent and read at the real zero field. Switched part = |V(+) - V(-)| / |ΔV|.
5. `Switch-IP_…`: Switch-loop at the same angle and field, + Loop ± to - Loop ± and back.

Boxes: read currents for 1ω and 2ω (0.5 and 1.5 mA RMS), Field ± 600 G, Max pulse 6 mA (user, 2026-12-23; typing it fills Pulses ±
in the loop's steps and Loop ±; no pulse above it is accepted at Start), Pulses ± 2, 4, 6 mA, Pulse 30 µs, Loop ± 6 mA in
2 mA steps, **Delay** 10 s (user, 2026-12-24: "add a delay time with default 10s, which is delay after pulse applied": the whole wait from the
pulse, or from the field preset where none is sent, to the read, never under 5 lock-in time constants; until then it was 10 s and the 5 time
constants); the other settle and acquire times are the PHE, SSE and Switch-IP tabs'. They are read at Start. No pulse is sent when
the PHE has no clear sin 2α, the two sweeps do not show clearly which one is H ∥ I, that loop has no centre within 150 G of
zero, or it is open by less than 50 nV or twice its mismatch: the workflow ends with a dialog. It also ends when a scan is
stopped or fails (Stop stage stops every scan of it), the stage is not within 0.1° of the angle, or an output is not
confirmed at zero. Pulses at which the 6221 reached its compliance are named in red. The supply is zeroed after every scan. Five plots and the results' text take the
place of the page's plots; `AutoSwitchIP-FF_summary_<date>_<time>.json` has the angles, the zero field, ΔV, the reads and the
switched parts. Tests: `Other-files/test_rt_auto_switch.py`. First complete run on the instruments: 2026-12-24, SRO16 135B.

**Repeat switch** (user, 2026-12-23: "when do step 1 and 2, the data can be saved, then I can repeat step 3 to find the best
condition for switching"): after the PHE and the two sweeps, the H ∥ I angle, the real zero field and ΔV are kept, and this button
runs Switch-4 and Switch-5 alone with what the boxes say then. **Switch-4** (the pulses after a field preset) and **Switch-5** (the
loop) are ticks (user, 2026-12-23: "split switch to switch-4 and switch-5 two selections pls."): Start scan and Repeat switch run the
ticked ones; with neither, Start scan takes and keeps the PHE and the SSE sweeps and sends no pulse. Its runs and a summary of their own (`repeat_of` names the first run) go
into the same folder, and the results' text lists the earlier repeats' switched parts. I_2ω and the frequency must be those ΔV was measured with.
**Load PHE/SSE** takes the results back from a summary file, after a restart too. They hold only for the same sample, wiring and
stage zero. A new Start scan, a new stage zero and a change of the 3706A's pads drop them.

**Repeat SSE** (user, 2026-12-24: "add a line on the top of repeat switch: repeat SSE, give SSE-2 and SSE-3 two selections pls.")
takes the ticked ones of the two sweeps again at the angles of the kept PHE and sends no pulse. The H ∥ I angle, the real zero field and
ΔV are then found anew from the new sweeps (with SSE-2 or SSE-3 alone, from the new one and the kept other one, which must have the same
I_2ω and frequency), and Repeat switch uses them. New sweeps that do not show them, or a Stop, leave the ΔV kept before as it
was. It can be used as soon as the PHE is done, so also after a Start scan that ended in the sweeps. Runs and a summary go into the
same folder. The two ticks do not change Start scan, which needs both sweeps.

**Auto-Switch-OOP-FF** (user, 2026-12-23: "also add a similar module named Auto-switch-OOP-FF, it use AHE to read out.") is the same
workflow for a sample whose M is out of the plane, read by the AHE: SR830-1 X, 1ω, one read current (0.5 mA RMS) for all scans. Start
scan runs, in one folder `AutoSwitchOOP-FF_<date>_<time>`:
1. `OOP-PHE_…` (user, 2026-12-28: "add the scan and find full OOP, IP direction step to auto-switch-OOP-FF"): Angle+Field at 1000 G, 0° to
   -360° in 5°, 1ω, to find the stage angles with the field out of the plane (OOP, H ⊥ film) and in the plane (IP). V_ω is two flat levels.
   Their jumps come late (M turns over only after the field has passed the plane), so they are not used; M tilts a little towards the field,
   evenly about the film's normal, and that curvature of the levels gives the normal (`rte_asw_normal`: a fit with the Stoner-Wohlfarth tilt,
   H_k free, the planar Hall part, and a straight and curved drift; points within 10° of the plane or next to a jump, and up to 4 single bad readings, left out). IP is 90° from it. On the user's run of
   that day: OOP +3.4° ± 0.3° (fit error; about ±2° in all), the RT analysis has 3.8°. The scans after it run at the OOP angle on the same side of the film as
   the typed **H ⊥ film** angle (the other side would turn the AHE's sign), the nearest one within ±360°; it is written into that box. The IP
   angles are shown and saved (summary `angles`: `out_of_plane_deg`, `in_plane_deg`, `error_deg`). The workflow ends here, with a dialog, when
   the scan does not show two flat levels half a turn apart, or the fit error is above 5°. One angle scan sees only a turn about the stage's axis, not a sideways tilt.
2. `AHE_…`: the stage at that angle, where it stays; Field scan -3 to 3 A in 0.1 A and back. The **real zero field** is the mean of the two branches' half-level crossings,
   **ΔV** the difference of the branches there. Checked on the AHE runs of B24B (-51 to -79 G).
3. `Switch-OOP_…` (**Switch-3**): for each amplitude the field preset (±600 G in turn), then +pulse and -pulse, sent and read at the
   real zero field. Switched part = |V(+) - V(-)| / |ΔV|.
4. `Switch-OOP_…` (**Switch-4**): Switch-loop at the real zero field.

All Auto-Switch tabs start with the same pulse boxes since 2026-12-28 (user, with a figure: "default use this for all switch pls."): Field ± 600 G, Max
pulse 6 mA, Pulses ± 2, 4, 6 mA, 30 µs, Loop ± 6 mA in 2 mA, Delay 10 s. **AHE-2** and **Repeat AHE** (user, the same day: "change this to AHE-2 pls."; in place of
a tick that left the angle scan out) take the AHE again at the kept angle, with the read current in the box and no pulse; the real zero field and ΔV are then the
new ones for Repeat switch, and a new sweep that does not show them leaves the kept ones. It can be used as soon as the angle scan is done. No pulse is sent when the AHE sweep is not an open
loop, odd about its centre and closed at its ends (its branches there apart by less than a fifth of ΔV), or its centre is further than
150 G from zero, or ΔV is under 5 times the noise, or the LS475 stands at the end of its range. Each AHE reading is taken as the median of
three neighbours, so one bad reading does not move the zero field. **Repeat switch**, **Load AHE**, the ticks, the summary file (`AutoSwitchOOP-FF_summary_…json`, run logs' `auto_switch_oop_ff`)
and what drops the kept results are as in Auto-Switch-IP-FF; a repeat also needs the stage angle and the read current of the kept AHE.

**Auto-Switch-OOP** (user, 2026-12-28: "add a new module named Auto-Switch-OOP which is the same as FF. but when do step3 & 4 switch it
should be switched to the full in-plane angle and add a input asisted field sequence.") is Auto-Switch-OOP-FF with one more box, **Assist
field** (G; a list in the order to run, up to 10, start value 100, -100), in the folder `AutoSwitchOOP_<date>_<time>`. Scans 1 and 2 are the same. The pulses are sent
with the field in the plane: the stage +90° from the AHE's angle (-360° gives -270°, as in Switch-OOP's states), always the same side.
- **Switch-3**, for each assist field and in it for each amplitude: the preset ±600 G with the stage at the AHE's angle (only a field out of
  the plane sets M), then the stage in the plane, +pulse and -pulse in the assist field. Every read is made at the real zero field with
  the assist field off, as the Switch-OOP tab's states are (Delay counts from when the field is back). The stage goes there and back once for each amplitude and field.
- **Switch-4**: one Switch-loop in each assist field, pulsed and read in the field, as the Switch-loop scan does it.

The switched parts have a sign here, (V(+) - V(-)) / |ΔV|: it turns over with the assist field's where the current switches M. The assist fields are
counted from the real zero field that the AHE shows (user, the same day: "add the real zero field to the assist fields automatically pls"): with a real
zero of -50.7 G, 100, -100 is set as 49.3 and -150.7 G on the LS475, and 0 is field-free. The ±600 G presets are LS475 readings. Summary: `assist_fields_g`
(as typed), `assist_targets_g` (LS475), `switch_stage_deg`, `switch_ratios` with `assist_field_g`, and `loops` (one an assist field) in place of `loop`; run logs `auto_switch_oop`. Repeat switch can take
other assist fields at the kept AHE.

The Auto-Switch tabs are one code with one description each (`RTE_ASW_FLOWS` in `tools/rt_host.py`). Not yet tried on the instruments.

- They are one page: the instruments stay connected, and the settings stay as
  they are, when another measurement's tab is chosen. Only the list of scans
  and the plots' title follow the measurement. The measurement chosen at the start is Auto-SHHV-1I (since 2026-12-19; before, on SHHV).

  **Auto-SHHV-1I's workflow** (user, 2026-12-19: "first scan 2w at 7000Oe from 0 to -360degree, then calculate the max 2w
  corresponding angle. then scan a new angle to set the max at the middle of the scan. the angle range is from -360 to
  360degree. scan a 2w field sequence at1.5mA then 1w at 1000Oe/0.5mA. ... only a start button and can show the
  process of workflow pls."). Start scan on that tab runs three Angle+Field scans, one question (expected time and
  the stage warning) and one folder at the start, in which the workflow makes its own
  AutoSHHV_<date>_<time> folder for the three runs' folders and the fit:
  1. 2ω pre-scan at 7000 G, stage 0° to -360°, the tab's read current (1.5 mA at start-up), SR830-1 harmonic 2;
  2. 2ω at the tab's Outer field G list, from centre - 180° to centre + 180°: centre is the stage angle of the
     pre-scan's 2ω maximum (least-squares offset + cosine fit of SR830-1 **Y**, where the 2ω signal is; to 0.1°, not
     rounded to the step; taken in -180° ... 180° so the scan stays inside ±360°). The plots and the fit then count α'
     from the maximum the field sweeps of 995 Oe and more give themselves (same fit, joined by amplitude);
  3. 1ω at 1000 G, 0.5 mA, SR830-1 harmonic 1, same stage range.
  Step, Loops, Round trip, Settle s and Acquire s are the tab's. Each scan is an ordinary run (`SHHV_<date>_<time>`, the 1ω scan `PHE_<date>_<time>`)
  whose log's `run_prepared` has `auto_shhv` (step, name, and from step 2 `maximum_fit_deg`, `centre_deg`, the fit,
  the pre-scan's folder). A line under the scan's status shows each step (done / running with its % and field /
  waiting) and the whole workflow's %, at every point. The workflow ends when a scan is stopped or fails, an output
  is not confirmed at zero, Stop / an OFF button / Stop stage was pressed (also while a scan was ending), or the
  pre-scan has no clear cosine (dialog). The boxes it wrote (Start, End, field list, read current, SR830-1 harmonic)
  go back to what they held; the tab cannot be changed between its scans. Not changed: SR830-2 and the Zurich keep
  their own harmonics in all three scans. Tests: `Other-files/test_rt_auto_shhv.py`.

  **Auto-SHHV-1I's four plots and fit** (user, 2026-12-19: "so there're four plotting to show: V2w vs alpha, Vw vs alpha,
  two fitting plots"; "when finish scan, direct fit and plot the R2w_FL & R2w_DL, add a input of parameters, default
  using the B26B parameters."; "for this fitting, no need to know current direction"; "the parameter boxes should only
  input R_AHE, u_0Hk. no ξ_DL. the ξ_DL is the output by the program."). On that tab the plot area has, right of
  the single-field fit (below), 2 x 2 plots:
  V_2ω (SR830-1 Y) for each field and V_ω (SR830-1 X) against the stage angle, A / R_AHE against 1/(μ0H_k + μ0H), B / R_PHE against
  1/μ0H. All angle plots have the raw stage angle on their axis (since 2026-12-20). Each field's sweep is fitted with A cos α + B cos 2α cos α + C cos 2α + D sin 2α + offset, α = -stage - α0
  with α0 typed in the "Fit α0" box (empty: chosen by the program, see below; the SHHV decks' fit, since 2026-12-20), when the next field starts (R = V / I_rms), so the
  two line plots get a point after each field. Damping-like: straight line with a free intercept through the fields
  of 990 Oe and above (the others hollow), H_DL = 2 x slope, ξ_DL = (2e/ħ) μ0M_s t_Py H_DL / J_c with the Py's
  μ0M_s and thickness from two more boxes (user, 2026-12-19: "make the magnetisation and thickness of the Py layer also
  as input pls. also set a default values."; 1 T and 6 nm; user: "Py default u0Ms use 1 T pls, SRO 14nm."). J_c
  is the peak current density in the SRO: √2 I_rms x SRO's share of the sheet conductance / (width x SRO thickness),
  with its inputs in boxes as well (user, 2026-12-19: "yes, add those boxes too with default values pls including SRO, Py
  thickness and its resistivity."): bar width 10 µm, SRO 14.1 nm at 250 µΩ·cm, Py at 70 µΩ·cm. The defaults give 0.2430 per Oe at 1.5 mA (the analysis scripts, with 0.99 T and 14.1 nm: 0.2406). Field-like: line through the origin, H_FL + H_Oe = slope;
  R_PHE is the sin 2α' amplitude of R_ω from the 1ω scan, so until that scan has ended the fourth plot shows B in µΩ.
  Boxes above the plots: R_AHE (1.105 Ω) and μ0H_k (7371 Oe) of B23B (the Sample box fills in B23B, B26A or B26B), Py μ0M_s and Py t, each with its unit right of the box; changing one redraws the lines and the result
  line (H_DL, ξ_DL, H_FL + H_Oe, R_PHE). **Repeat 2 fields if ξ_DL error >** (user, 2026-12-31: "automatically identifies the
  two magnetic field values with the largest deviations from the linear fit when the fitting uncertainty of the damping-like
  torque is excessively large. Repeat the measurements at these two field values ..."): after the field sequence (and any field with a bad
  point), a ± of ξ_DL above the box (0.05; empty: never) has the two fields farthest from the damping-like line measured once more, in
  one run of its own (`auto_shhv.repeat_of`). The new sweeps are added as fields 9, 10, ...; the first ones stay, and the lines use both (diamonds:
  the repeats). It is done once per direction, whatever the error is then. `dl_repeat` in the fit file has the fields and the result before.
  At the end the fit is saved as `AutoSHHV_fit_<date>_<time>.json` in the
  workflow's folder. The other tabs' plots are unchanged.
  The left column shows one field's points with the whole fit and its four terms (a click: the next field), and under it
  what the terms are, with the field's values:
  - A = R_AHE H_DL / 2(H_k + H) + R_ANE: damping-like torque, and the anomalous Nernst effect (constant with H).
  - B = R_PHE (H_FL + H_Oe) / H: field-like torque and the Oersted field.
  - C = R_PHE H_DL^z / H: unconventional torque (user, 2026-12-20: "C is a unconventional torque part"). H_DL^z is the
    damping-like effective field of spins polarized along z; it tilts m in the plane, which the planar Hall effect reads
    as cos 2α, and grows as 1/H like B (Gong et al. 2026, Eq. 2). A non-zero C that does not grow as 1/H is not by
    itself a torque.
  - D: thermal, constant with H.

  **Fit α0** = 90° - the direction of the current (I+ to I-). The program chooses it from the scans while the box is
  empty; a typed one is used as it is:

  | Current direction | -135° | -90° | -45° | 0° | 45° | 90° | 135° | 180° |
  |---|---|---|---|---|---|---|---|---|
  | Fit α0 | -135° | 180° | 135° | 90° | 45° | 0° | -45° | -90° |

  | Cross, I+→I- | 11→13 | 13→11 | 12→10 | 10→12 |
  |---|---|---|---|---|
  | 0 | 0° | 180° | 90° | -90° |
  | 15 | -15° | 165° | 75° | -105° |
  | 30 | -30° | 150° | 60° | -120° |
  | 45 | 45° | -135° | 135° | -45° |

  This holds for any device, by the angle of its cross.

  α0 and α0 + 180° fit equally well, but the signs of H_DL and of H_FL + H_Oe are then the other way round; the program
  takes the one that puts the high-field 2ω maximum at α = 180° (A < 0), as measured on these samples with the known pads
  (V+ and V- swapped do not matter then; a sample with A > 0 needs its α0 typed). With the
  box empty it chooses the best of the 16 angles of the table and says so under the results. During the field sweeps it is the
  multiple of 45° nearest to the pre-scan's; after the 1ω scan, whose sin 2α gives the cross's angle to about 6°, it is that
  cross's, and the sweeps are fitted again if it changed. A typed α0 is never changed, only warned
  about in red ("CHECK Fit α0 ...") under the results and in the single-field plot, and in the two line plots, in the log and in the fit's json
  (`alpha0_warning`) when the typed α0 is more than 25° from the pre-scan's (-stage angle of the maximum - 180°), or when
  the 1ω signal at that α0 is mostly not sin 2α. Typing another α0 refits at once.
- **How a run is saved** (one rule since 2026-11-28). The folder and the file
  name are asked under the measurement's name ("AHE: folder to save the run
  in", "AHE: file name"). The run is `<folder>/<name>/` (`<name>_01`, ... when
  taken) with `<name>.csv` (one row per point), `<name>.log` (JSON lines) and,
  for the rest, `<name>_<part>.<ext>`: `<name>_trace.csv` (Switch scans: every
  lock-in reading), `<name>_plots_snapshot.png`. A blank name is
  `<measurement>_<date>_<time>`. One object, the run's recorder, makes the
  folder and writes the CSV, the log and the trace CSV: under one lock, each
  write on the disk before it returns, the CSVs as UTF-8 with a byte-order
  mark (the trace CSV had none before). Save CSV as suggests
  `<name>_copy.csv` in the run folder; the program log `Transport_RT_Switch_box_log_<date>_<time>.txt`.
  The names of the CSV's columns and of the log's fields are unchanged.
- **Switch-OOP** opens on Switch-loop as the user's figure of 2026-12-28 ("use
  this parameter for default in switch-OOP"): from 8 to -8 mA in 1 mA steps and
  back, 1 loop, Settle s 10, Acquire s 10, outer field 0 G, 30 µs, 1 pulse (24 to
  -24 mA in 2 mA, 500 G and 1000 µs before). Its Switch scan keeps the states of
  the user's latest figure of 2026-11-28 (below), 1000 µs each. Read
  current 0.5 mA RMS, SR830-1 on the 1st harmonic. The SR830-1 harmonic
  is 2 in SHHV and NLH; every box is each tab's own (below). The 10 s, 10 s and 0 G are this tab's
  Switch-loop scan's: its Switch2 scan keeps 30 s, and the Switch scan has its
  own 10 s (below). The safety tick is never set by the program.
- **AHE** opens as the user's third figure of 2026-11-27: the Field scan from
  -3 to 3 A in 0.1 A steps and back, 1 loop, Settle s 0.5, Acquire s 2, read
  current 0.5 mA RMS, SR830-1 on the 1st harmonic and the only lock-in
  measured. The figure is the Field scan: Field+Angle and Field+Current keep
  -1 to 1 A in 0.02 A.
- **Switch-IP** is Switch-OOP with three values of its own: Switch-loop from
  14 to -14 mA in 2 mA steps and back, 30 µs pulses, SR830-1 on the 2nd
  harmonic. It keeps what Switch-OOP had on 2026-11-27 for the rest (200 G,
  Settle s 30, Acquire s 30, 0.5 mA RMS read current): the figure of
  2026-11-28 was for Switch-OOP. Between the two tabs the loop, Settle s,
  Acquire s, the field, the pulse width and the harmonic follow the tab, and
  a value typed in one of them stays with that tab (below). Pulse µs shows
  1000 in the other tabs.
- **The Switch scan runs states** (since 2026-11-28; Switch-loop and Switch2
  are as before). The Scan box shows a table in place of "Pulses mA", "Outer
  field G" and the Pulse µs box:

  | | Angle ° | Field G | Pulse mA | Pulse µs |
  | --- | --- | --- | --- | --- |
  | 1 | -360 | 600 | 0 | 1000 |
  | 2 | -270 | 100 | -17 | 1000 |
  | 3 | -270 | 100 | 17 | 1000 |
  | 4 | -360 | -600 | 0 | 1000 |

  These are the Switch-OOP tab's states (the user's second figure of
  2026-11-28; the first had 1000 G, 200 G, ±10 mA and 50 µs). In
  the other tabs the table shows 0°, 0°, 90°, 90°; 500 G; ±20 mA; 1000 µs
  (50 µs on Switch-IP since 2026-12-02, 30 µs before). A typed cell stays with the tab it was typed in.

  - **Settle s and Acquire s** start at 10 s in the Switch scan, on both
    Switch tabs (user, 2026-11-28); a typed value stays with its tab.
  - **States** sets how many rows the scan has (1 to 12; a row past the first
    four is empty until it is typed). The states run in their order, and
    **Cycles** repeats the whole list.
  - **One state:** the read current off; the stage to the state's angle; the
    field to the state's; one write of **Pulses** pulses at the state's
    current and width (0 mA sends none); the field back to 0 G; the read
    current on again, the settling (5 time constants and Settle s) and the
    read for Acquire s. So every state is read at 0 G, as MS-fourState reads,
    and the stage only turns at 0 G with the read current off.
  - **Zero G** (where Loops is in the other scans; since 2026-12-02, user: "the readback
    zero field may not be the real zero field to my sample. can you add a
    input to define my own zero field like -62G? so after you set each state
    then return to -62G to read the state.", on Switch-OOP and Switch-IP):
    the field every state is read at and the stage turns at, in place of the
    0 G above. It starts at 0 and is each tab's own. It is found on the
    LS475 like every other field of the scan, and a state written at that
    field leaves the field alone. Rows have it in `outer_target_field_g`; the
    run log's `pulse.read_field_g`.
  - **The read current**, its frequency, the compliance and the lock-ins are
    the Settings boxes', unchanged by a state.
  - **Angle °:** typed for every state, or left empty in every state. Empty
    means the stage is not moved and need not be connected.
  - **Each field**, 0 G too, is found on the LS475 as Set field finds it,
    within the Tol. box, so a state with a field takes two field settings. A
    state written at 0 G leaves the field alone.
  - **Plots:** X and Y against the state's number, the cycles side by side on
    one line: with 6 states and 2 cycles the axis reads 1 2 3 4 5 6 1 2 3 4 5 6
    (user, 2026-11-28; until then the cycles were drawn over each other). The
    axis is as long as States x Cycles from the start of the scan. Where the
    numbers would touch, every second, third ... state is numbered, from 1
    again in each cycle. X and Y against time as before. The saved `state`
    and `loop` columns are unchanged.
  - **Saved:** besides the Switch scan's columns, `state`,
    `write_target_field_g`, `write_field_g` and `write_current_a` (the LS475
    field and the supply current the state was written at), and the stage's
    columns when the states have angles. `measured_field_g` is the field at the
    read, and `outer_target_field_g` is the 0 G every state is read at. The
    run's settings list the states under `pulse.states`.
  - In a wide Scan box the scan list and the table stand at the left and the boxes, Start scan, Stop, the progress bar and
    the status lines right of the table's "Pulse µs" column (user, 2026-12-23: "put left scan/stop, progress bar, etc on
    the right of pulse us pls."); in a narrow one the table is in the first row, beside the scan list.
- **SHHV** opens on Angle+Field 0 to -360 in 5, Loops 1, and every SHHV scan (Angle+Field,
  Single-Angle, Angle+Current) starts with **Settle s 1, Acquire s 3** (user's figure, 2026-12-04: "use settle 1s acquire 3s
  for all SHHV scan's default settings pls."; 0.5 and 2 from 2026-12-03, Angle+Current had 0.5 and 5).
- **PHE**'s Outer field G list opens as `200, 1000` (user's figure, 2026-12-04: "PHE default use this
  settings pls."; it was 1000).
- **PHE** opens as the user's figure of 2026-11-28: Angle+Field from 0
  to -360° in 5° steps, 1 loop, Settle s 0.5, Acquire s 2, no round trip,
  outer field 1000 G (one field), read current 0.5 mA RMS (1.5 until
  2026-11-29), SR830-1 on the 1st
  harmonic and the only lock-in measured (until 2026-11-28: Acquire s 5 and
  200 G). The outer field, Acquire s and the harmonic differ from SHHV, which
  shows the field list 200 to 1000 G, 5 s and harmonic 2. Angle+Current on
  this tab keeps Acquire s 5.
- **Every box of the Scan box and the measurement values of the Settings box
  are each tab's own** (user, 2026-12-01: "make the all boxes in the RT
  program separate too pls"; the read current since 2026-11-29 and the
  Angle+Field "Outer field G" list since earlier on 2026-12-01).
  - The first time a tab is opened it shows its start-up values, whatever was
    typed in another tab: what a newly started program shows on that tab.
  - A value typed in a tab stays with that tab and is there again when you
    come back, together with the scan the tab was left on. It is not taken to
    the next tab (until 2026-12-01 most typed values were).
  - The tab's boxes: Start, End, Step, Loops / Cycles, Settle s, Acquire s,
    Round trip, the pulse lists, the Avtech width and count, every scan's
    outer boxes, the states table, 6221 mA RMS, Frequency Hz, Pulse mA,
    Pulse µs, Pulses, the four harmonics and the four Measure ticks.
  - Not a tab's, one for the program as before: the instrument addresses
    (with the Zurich's reference and TC), the supply choice, Set field and its
    tolerance, Magnet current A, Voltage limit V / Rate A/s, Compliance V,
    Stage °, the safety tick, and the file name and folder. A limit typed to
    protect the magnet or the sample stays in every tab.
  - A box left empty or unreadable when its tab is left (a cleared Loops box)
    comes back with its start-up value.
  - A tab change only fills the boxes: nothing is sent to the 6221 or the
    magnet until Set 6221, Apply or a scan. The one exception is as before: a
    harmonic box that the tab change alters is sent to its connected lock-in,
    as choosing in the box does (SR830-1 already was; now also SR830-2,
    SR830-3 and the Zurich when the tabs hold different harmonics).
  - Inside a tab nothing changed: choosing a scan puts its range back, and
    Settle s / Acquire s follow the scan until a value is typed.
- While a scan runs, or the page is busy, the measurement cannot be changed:
  the page stays where it is and says so. The Log tab can always be opened.
- **Instrument readings** is a box at the right of every measurement's tab (user, 2026-12-23: "put the status on the right
  like auto-SHHV for all modules pls."): the supply's current and temperature state, the LS475 field, the 6221's output, the
  stage angle, and each lock-in's range and reference lock (the Zurich's range line too, before in the Settings box).
- The Scan box is on the left and the Settings box on the right (stacked, Scan
  first, in a narrow window).
- Everything else is the SHHV & Switch page of Transport-all: Set field, the
  stage controls, the pulse row, the files, run logs and start questions. The
  saved rows and the run's settings have one more entry, `measurement` (PHE,
  SHHV, SSE, Switch-IP, NLH, AHE or Switch-OOP); the `module` column still says SHHV.
- **Magnet supply temperature** (2026-12-09, user: "add a temperature status show of LS643 & LS648 in RT & FMR
  program correspondingly", then "warning if it exceed 35 degree"): there is a line
  for the Lake Shore supply's temperature state, e.g. `LS643 temp < 40 °C` (since 2026-12-23
  in the Instrument readings box).
  - The 643 and the 648 send **no temperature over GPIB** (no such query in their manuals' command lists or in Lake
    Shore's own driver; the number is on the front panel only), so a warning at 35 °C cannot be made by the program.
  - What they report is two bits of `ERST?`, which the program reads already (every second while idle, and at every poll of a ramp): *temperature high*, cold plate above 40 °C, where the supply sets its output to 0 A and takes no
    setpoint until it is below 40 °C; and *temperature fault*, above 45 °C, where it turns itself off within 10 s.
  - The line reads `< 40 °C` while neither bit is set, `> 40 °C` or `> 45 °C` in red when one is, with a WARNING line
    in the log each time it appears; `--` while the supply is not connected, and nothing with the KEPCO chosen.
  - Nothing new is sent to the supply. During a scan the line is as new as the last ramp of the supply: while a field is held with no ramp, the supply is not asked.
- **Lock-in ranges** (2026-12-02, user: "Automatically decrease the lock-in amplifier's sensitivity range by
  one step when the measured signal falls below 10% of the current full-scale range. Implement appropriate
  hysteresis and a minimum delay between range adjustments ... In the RT program."; then "use 3 s minimum
  delay pls"). In this program only: an SR830 steps down one range when the signal is under 10 % of full scale
  (1 % in the other programs) for 3 readings in a row with the reference locked, and not within 3 s of its
  last range change, up or down. It steps up on overload, at once. One step is x2 or x2.5, so the signal is
  then at 20-25 % of the finer range; a range that overloaded is not stepped down to again until the next
  pass or outer step. The Zurich uses the same 10 % and 3 s, but its own autorange chooses the range (it can
  move more than one step). The first point's settling floor stays 0.05 % of full scale.
  **At a scan's first point the range is made right** (2026-12-03, user: "the SR830 autorange should be
  applied or checked at each point pls.", then "maybe not every point. but in the initial scan point, it
  should be right."): during the first point of a pass or outer step every reading is a check, and under
  10 % the SR830 steps down at once, waits 5 time constants and at least 3 s, and is read again, until the
  reading is in range. The later points keep the rule above (three low points in a row).
- **Angle+W-Field** (SHHV tab, 2026-12-04 to 2026-12-07) is deleted (user, 2026-12-07: "delete the Wfield scan
  mode. only use this for Angle+Field scan pls."); older SHHV files may say `scan_mode` "Angle+W-Field".
  SHHV's and Auto-SHHV's **Angle+Field** "Outer field G" list opens as 7000, 5900, 4900, 4000, 3300, 2600,
  2000, 1500, 1000 (user, 2026-12-08; 6500 … 1000 in 7 fields before); PHE's opens as 1000.
- **Single-Angle** (SHHV tab; 2026-12-04, user: "add a single angle scan in SHHV, the field is only 200 Oe
  default."): the same angle scan with its own "Outer field G" box, which opens as the one field 200 G (a
  typed list still works). The sweep starts at whichever end is nearer to the stage. Rows say `scan_mode`
  "Single-Angle".
- **The stage and the field go together** (2026-12-23, user: "Enable parallel execution wherever possible to improve
  measurement efficiency, such as adjusting the rotation angle and ramping the magnetic field simultaneously."): where a
  scan's next point has both a new field and a new angle (a scan's first point, each new field of Angle+Field, each new angle
  of Field+Angle), the field is set on a thread beside the stage's move. The settling and the reading begin when both have
  arrived; Stop stops both, and a failure of one stops the other. The Switch scans keep one after the other: a field on its
  way while the sample turns would be another magnetic history.
  The next field of a list starts from the G per A the field before it measured, when the current and the LS475 reading are
  still where that field left them: about 4 corrections, where the probe steps from 0.02 A up took 7 to 13 (40 to 67 s in the
  run logs of that day). Each step's response is checked as before. The Switch
  scans' fields keep the probe steps: there the way to a field is part of what is measured. The field before a reading is read in the last moments of
  the lock-ins' settling, not after it (0.15 s per point).
- **Angle+Field sweeps alternate** (2026-12-03, user: "First, move to either 0° or −360°, depending on
  which angle is closer to the current position ... Continue alternating the sweep direction for subsequent
  magnetic fields."): the stage is read when the scan (each harmonic pass) starts; the first field's sweep
  starts at whichever of the first and the last angle of Start / End / Step is nearer (as far from both: the
  first), and each next field's sweep runs the other way, so the stage is not turned back between fields.
  The rows of every second field are therefore in the opposite angle order (`point` counts in the order
  measured; `stage_angle_deg` says where). Round trip ends where it starts and is not reversed; with Loops
  above 1 the whole of a field's angles is reversed; a stage that cannot be read starts at Start. The log
  has `angle_sweep_order`. Angle+Current still goes back to Start for each current.
- **The sample angle is in every results file** (2026-12-02, user: "the RT
  program should save the sample angle in the results file correspondingly.").
  The scans that turn the stage (the Angle scans, Field+Angle, a Switch scan
  whose states have angles) have `stage_target_deg`, `stage_angle_deg`,
  `stage_position_steps` and `stage_steps_per_degree` at each point, as before.
  The others (Field, Field+Current, Current, Switch-loop, Switch2, a Switch
  scan without angles) had no angle: they now read the stage once when the
  scan starts (it cannot be turned by hand during a scan) and write
  `stage_angle_deg`, `stage_position_steps` and `stage_steps_per_degree` in
  every row, after `measured_field_g`. With the stage not connected, or when
  it cannot be read, the three columns are blank and the scan runs all the
  same; the run log's `stage_read` entry says which. The angle is the stage's
  own (from its zero), as in the Angle scans. Nothing is moved: one read of
  the stage's status and position.
- A run whose file name is left blank is named after its measurement:
  `PHE_<date>_<time>`, `AHE_…`, `NLH_…`, `SHHV_…`, `Switch-OOP_…`, `SSE_…`, `Switch-IP_…` (the run
  folder, its `.csv` and its `.log`). Save CSV as suggests the same name. A
  typed name is used as typed.
- In a wide window three things take one row instead of two: the scan note
  sits beside Round trip, the stage block (Stage °, Move, Stop, Go to 0°, Set
  stage 0°, the stage's line) is one row under the settings, and the supply's
  live line ("Field 1/1 +200 G, step 6: …") is wide enough for one line. A
  narrow window keeps the two rows.
- **Log**: the communication log, with pause, copy and save.

Closing the window stops a running scan and the stage, switches the 6221 (and
the Avtech) off and zeroes the magnet supply. The stage stays where it is.

**Beside Transport_all or another Transport program:** both can be open at
once. An instrument one program has connected is refused to the others, with
the holder's name, until it is disconnected there (a named object of Windows
per instrument address; it goes when the holder disconnects, closes or dies).

## How it is put together

| Part | What it holds |
|---|---|
| [`Transport_RT_Switch_box.py`](Transport_RT_Switch_box.py) | The entry script: starts the application. |
| [`transport/rt/app.py`](transport/rt/app.py) | The application: the SHHV & Switch panel, the instrument controllers and the window. Generated (see below). |
| [`transport/core`](transport/core) | Scan sequences, the run recorder (run folder, live CSV, JSON-lines log), and the end-of-scan zeroing and close hand-off. |
| [`transport/common`](transport/common) | Harmonic planning, lock-in settling, and the check of the 6221 / SR830 scan settings. |
| [`transport/ppms`](transport/ppms) | PPMS limits and command checks (a shared package module; the application uses its field-command check). The MultiPyVu controller is not here: this program reaches no PPMS. |

The modules in `transport/core`, `transport/common` and `transport/ppms` are
Jiaze Li's, separated from the program in November 2026. The application
imports them; it holds no second copy of that logic.

### The application module is generated

`transport/rt/app.py` is derived from the main program by
[`tools/extract_app.py`](tools/extract_app.py):

```bash
python tools/extract_app.py tools/rt_host.py /path/to/main/Transport_all.py
```

Starting from the SHHV & Switch panel, it keeps every function, class, constant and
method they reach, and nothing of the other pages: about 11,900 of the
main program's 40,600 lines. It works in two passes:

1. By name: whatever the panel, the window and what they use *name* is kept.
   This alone left about 16,900 lines, because the panel is built on the PPMS
   page and shares names with it.
2. By reach (`prune_unreachable`, turned on by `PRUNE_ROOTS` in the steering
   file): from `main`, it follows which object each method is called on, as
   Python looks a method up, and takes out what the program cannot get to:
   the PPMS page's own window, scans, macro, cryostat and rotator code that
   this page replaces, the parts of the instrument classes only other pages
   use, and helpers only tests called. Their tests went with them. A method
   name used on an unknown object, or in a string, still keeps that method in
   every class that is used, so it errs on the side of keeping.
   `Other-files/test_unreachable_pruning.py` tests each rule and checks that
   the program has no attribute look-up by a name built at run time, which is
   the one thing the pass cannot see.

Two small files steer it:

- [`tools/rt_host.py`](tools/rt_host.py): the window of this program
  with its measurement tabs (`RTE_MEASUREMENTS`: which scans each offers) and
  its close, the list of parts left out, and `SOURCE_REPLACE`: what this
  program's page has and the main program's does not (the measurements, the
  Scan box on the left), as changes to the main program's text made before
  the extraction. The main program itself is not changed for them.
- [`tools/ppms_package_glue.py`](tools/ppms_package_glue.py): which names come
  from the `transport` package, and the thin wrappers that keep the main
  program's names and signatures.

To bring a later change of the main program here, run the tool again on the
new `Transport_all.py`, then the tests. Do not edit `app.py` by hand: change
the two steering files.

## Tests

Offline only; no instrument, port or VISA session is opened.

```bash
cd Other-files
```

```bash
python ci/run_suite.py
```

- The main program's tests of these pages, run against this application. Tests
  of other pages in the same files were taken out with
  [`tools/prune_tests.py`](tools/prune_tests.py), which prints the reason for
  each one it removes, and the tests of the PPMS page's own code went when
  that code did (2026-11-28).
- Jiaze Li's tests of the package modules.
- `Newmark_motor_test.py`, the stage's own test script with its simulator,
  which the stage tests use.
- `Other-files/ci/rt_checks.py` builds the real window on GitHub's machines
  at the lab PC's screen sizes and saves screenshots.

GitHub runs all of it on Linux and Windows on every push
([`.github/workflows/rt-switch-box-tests.yml`](.github/workflows/rt-switch-box-tests.yml)), and
builds and checks the .exe
([`.github/workflows/rt-switch-box-windows-exe.yml`](.github/workflows/rt-switch-box-windows-exe.yml)).
The tests open windows, so run them on GitHub rather than on a desk computer.

Passing tests are not hardware acceptance: nothing here has been run on the
instruments.

License: GNU GPL v3.0 ([LICENSE](LICENSE)).
