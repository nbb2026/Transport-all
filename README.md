# Transport-FMR

The FMR and STFMR pages of [Transport-all](https://github.com/nbb2026/Transport-all)
as a program of their own: ferromagnetic resonance with a PNA network analyser
(FMR) and spin-torque FMR with an R&S SMB100A source and an SR830 or Zurich
MFLI lock-in (STFMR), with a KEPCO or Lake Shore magnet supply, an LS475
gaussmeter and the Newmark rotation stage.

It runs without `Transport_all.py`. Everything it needs is in this branch:
the entry script [`Transport_FMR.py`](Transport_FMR.py) and the [`transport`](transport) package
beside it.

This is the `Transport-FMR` branch. The whole program, with its MOKE, CIDWM, Non-local, PPMS and SHHV & Switch pages,
stays on `main`.

## Running it

**Windows .exe (no Python needed).** Download from the release
[Transport_FMR v1.0](https://github.com/nbb2026/Transport-all/releases/tag/fmr-v1.0):

- `Transport_FMR.exe`: one file. Put it in a folder you keep and double-click it.
- `Transport_FMR-folder.zip`: the same program as one folder, which starts faster.
  Unzip it and double-click `Transport_FMR\Transport_FMR.exe`; keep the `_internal` folder
  beside it.

Both are rebuilt from this branch after every push that passes its checks; the
release notes give the commit and the SHA-256 of each file. The version is this
program's own (`APP_VERSION` in [`tools/fmr_host.py`](tools/fmr_host.py)), not the main
program's. Raising it starts a new release, once the owner has pushed the tag
`fmr-v<version>` (only the owner can make tags in this repository).

**From the source (64-bit Python 3.11):**

```bash
python -m pip install -r requirements.txt
```

```bash
python Transport_FMR.py
```

**As a package:** `pip install` the wheel built from `pyproject.toml`, then
start it with the `transport-fmr` command.

Still needed on the measuring PC, outside the program: NI-VISA and the GPIB driver, and LabOne for the Zurich MFLI. The Newmark
stage's `PerformaxCom.dll` and `SiUSBXp.dll`, kept beside the main program, go
beside this one.

## Keeping the lab computer's exe up to date

[`Update_Transport_FMR.bat`](Update_Transport_FMR.bat) puts the newest
`Transport_FMR.exe` into the folder the `.bat` is in (user, 2026-11-27). Copy
it once into the folder the program is kept in and double-click it:

- It reads this branch's version and the SHA-256 of that version's exe from
  GitHub. If the exe in the folder already has that SHA-256, nothing happens.
- If `Transport_FMR.exe` is running, nothing is changed (a measurement may be
  running): close the program and run it again.
- Otherwise it downloads the exe, checks its SHA-256, puts it in place and
  deletes the old one (user, 2026-11-27). A download that fails or does not
  match changes nothing: the old exe stays.

It uses only `curl`, `certutil` and `tasklist`, which are parts of Windows 10
and 11; nothing is installed. `Update_Transport_FMR.bat start` also starts the
program afterwards (or set `START_AFTER=1` in the file and use it as the
shortcut); `quiet` does not wait for a key. It is also a file of the release,
beside the exe. Tests: `test_update_bat.py`.

## What is in the window

- **FMR** and **STFMR**: the pages as in Transport-all, with the same scans,
  Set field, the stage controls and the plots. Files, columns, run logs and
  start questions are the main program's.
- **Log**: the communication log, with pause, copy and save.

**Magnet current cap** (2026-12-09, user: "For the FMR program, the max magnet current is 40A also."):
the LS648 is held to ±40 A by the program, as the LS643; the supply's own LIMIT? current still applies below it.

**FMR page, power sweep** (2026-12-10, user: "add P start end step in FMR module like STFMR pls"): the scan
box's one *PNA power dBm* is three boxes, **P start dBm**, **P stop dBm** and **P step dB**, a row of their own as
on the STFMR page.
- With P start = P stop the scan is the one it was.
- The page opens with 2 to 12 GHz in 1 GHz steps (again since 2026-12-11, as the PNA cal tab; 3 to 10 on 2026-12-10 night) and one power, -5 dBm (P start -5, P stop -5, P step 2; user,
  2026-12-10: "default 2GHz to 12GHz, step 1GHz", then "default -5dBm to -5dBm, step 2dBm").
- The scan's currents open at -20 to 20 A in 0.1 A steps (user, 2026-12-10 night: "default -20A to 20A"; before -15 to 15 A, "default -15A to 15A, step 0.1A"; were
  -1 to 1 A in 0.05). The page opens on the LS648; with the 4886 chosen the scan refuses more than its 10 A.
- **One connections panel above the tabs** (user, 2026-12-10: "make the connections panel common like RT &
  PPMS-magnon pls"; each instrument once): magnet supply (KEPCO 4886, LS643 or LS648, one choice for all tabs,
  starting on the LS648), LS475 (one row, GPIB0::12), PNA, SMB100A, SR830, MFLI, Motor; three columns in the 2000 px
  window, two in the 1101 px one (there the lamps without the state texts). The supply and the LS475 are
  connected once and used by the FMR, FMR frequency and STFMR tabs. While one tab uses the magnet (scan, ramp, field
  held, stage job) the other tab's magnet buttons wait; Zero / OFF on either tab acts on the tab that is using it;
  at closing the supply is zeroed and disconnected once. Reviewed independently (four findings fixed); not run on
  the instruments.
- FMR tab in two columns (user, 2026-12-10: "two column for the field output, readback and scan setting. put scan
  setting in the left column"): scan settings left (Settle s in the power row, four fields wide), the field output
  and the LS475 readback under each other right; stacked, scan settings first, where the window is too narrow.
  Two S vs field plots side by side under them (user, 2026-12-10: "default two figure for S vs magnetic field: S11
  and S21; S22 and S12"), one S-parameter each by the Output port since that night: Port 2 → S12 left, S22 right;
  Port 1 → S21 left, S11 right; one not measured says so.  Both are saved: <stem>_plot_snapshot.png + <stem>_plot_right_snapshot.png, Save CSV + PNG <name>.png +
  <name>_plot_right.png.
- "PNA cal" tab, left of FMR (user, 2026-12-11: "can you make a program to auto perform it?" with the N4694A ECal; one calibration
  per frequency, the user's choice).  Calibrate ports 1+2: for each frequency of Start/Stop/Step GHz it sets CW, 1 point, the typed
  power (both ports) and runs the one-shot ECal (SENS1:CORR:COLL:GUID:ECAL:ACQ SOLT,1,2), then saves it as cal set TFMR_5GHz (TFMR_2500MHz for 2.5 GHz; TFMR_<kHz>kHz before 2026-12-18: those sets are no longer used and are deleted on the PNA when a calibration run starts, user 2026-12-18; calibrate again).
  **Check** (2026-12-18) reads the error terms of every saved TFMR_ set by name (`CSET:ETER:CAT?`, `CSET:ETER?`: queries only,
  nothing is selected or changed on the PNA), lists them in dB with the change from the calibration before, marks with "!" a
  directivity above -10 dB, a source or load match above -6 dB, a tracking term more than 10 dB from 0 or 0.5 dB from the
  calibration before, and appends them to `PNA_cal_check.csv` in the folder asked for at each press (user, 2026-12-18; the change is taken from that file). Works on the lab PNA (bench 2026-12-18, 11 sets). The **List saved** and **Check** buttons were deleted the same day (user: "delete these two buttons pls."); the read-out stays as the end of a calibration run. **Calibrate** asks for that folder first and, with RF off at the end, adds the error terms of the run's own sets to the file (user, 2026-12-18).
  Channel 1's cal register is copied to FMRbackup_ch1_<date>_<time> first (bench 2026-12-11: CH1_CALREG exists; names starting with it are refused, +214).  Every CW set-up of the FMR and FMR frequency scans
  switches on the frequency's TFMR_ set if the PNA has one (logged; pna_cal_set in the scan log); none → as before.  No new CSV
  column.  Not yet tried on the PNA: the cal register's name CH1_CALREG and CSET:COPY from it are from Keysight's help only.
  The lab PNA has no one-shot ECal command (-113, bench 2026-12-11): the unguided ECal is used then (CALC1:PAR:SEL S21, SENS1:CORR:COLL:METH
  SPARSOLT, SENS1:CORR:PREF:ECAL:ORI ON, SENS1:CORR:COLL:ACQ ECAL1,CHAR0).
  The tab opens with 2 to 12 GHz (user, 2026-12-11), step and power as the FMR tab's.
  STFMR tab: no empty band under the tabs in the wide layout ("delete the gap and make it compact").
- The STFMR tab's live values (B, V, the Ref lamp, the MFLI Overload lamp) are on the tab row, right of the Log tab
  and left of "N of M instruments connected", while the STFMR tab is shown (user, 2026-12-10: "move the status of
  field, V, ref, MFLI to the right of log, the same row of instruments connected in STFMR"). One line: a dual lock-in
  reading's two lines are joined by " | "; cut at the right where the window is too narrow. The count on that row
  includes the connections panel's instruments.
- **Output port** beside the S-parameter ticks (FMR and FMR frequency tabs; user, 2026-12-10: "add a selection for
  port 1 output or port2. if port 1 output then measure the S11 and S21"): Port 1 ticks S11 and S21, Port 2 ticks S22
  and S12 ("Port 1 + 2" deleted 2026-12-10 night). The PNA drives only the port the ticked S-parameters
  need; the ticks can still be changed by hand.
- **IF BW Hz** box under the S-parameter ticks (user, 2026-12-18: "add the IF bandwidth box to Transport_FMR", "default 100Hz
  pls"): the PNA's IF bandwidth for the FMR and FMR frequency scans and for the PNA cal tab's calibrations, sent in
  each CW set-up (`SENS1:BAND`, read back; the PNA takes a step of its own, which is logged) and saved in the run's
  settings as `pna_if_bandwidth_hz`. It opens with 100; empty = the PNA keeps its own and is sent nothing. A set
  calibrated at another IF bandwidth still switches on; if setting the bandwidth switches correction off the scan
  stops and says so. Not tried on the PNA when written.
- Output port **Port 1+2** (user, 2026-12-18: "add a Port1+2 mode which first use port 1 to output to get data and
  then port 2."): ticks all four. The continuous scan then sweeps each frequency twice, first with port 1 driving
  (S11, S21 measured, the other two columns empty in those rows), then with port 2 (S22, S12); with the alternating
  direction port 1's sweeps all run Start A to Stop A and port 2's all back. Plots: S21 and S12 left, S11 and S22
  right. Log: `sweep_s_parameters` in the settings, `s_parameters` in each `sweep_saved`. The stepped scan and the FMR
  frequency scan measure the four at each point (the PNA drives port 1, then port 2), as four ticks always did.
- The pages open on Output port "Port 1", S11 and S21 ticked (user, 2026-12-18, after the PNA cal results showed the
  S12 path much weaker in raw signal than S21; 2026-12-10 night it was "default use port 2", earlier that day all
  four, "default click them all").
- The fixed-field frequency sweep is on its own tab, **FMR frequency**, with its plot (user, 2026-12-10: "move
  fixed-field frequency sweep to another individual module"). Its box also shows what the sweep reads from the FMR
  tab (the safety tick, the S-parameters, P start / P stop / P step, Comp. V: the same boxes, shown twice) and has a
  Stop / zero button. The FMR tab's scan box and plot take the whole width.
- Otherwise the whole f × A sweep runs at each power, in the order typed; P stop is always the last power (the
  step before it may be shorter). This holds for the stepped scan and for the continuous one (*Sweep A/s* above 0).
- One run, one CSV: every row has its power in `pna_power_dbm`, as before, and no column is new. The log's settings
  have the list in `pna_powers_dbm` (`pna_power_dbm` is P start). The plot draws one curve for each power and
  frequency.
- Nothing new is sent to an instrument: the power is what the PNA is given before every frequency's field sweep
  anyway, at most 0 dBm, and the magnet goes to 0 A between two sweeps as between two frequencies.
- The fixed-field frequency sweep has it too (user, 2026-12-10: "the P start end step should also be added into
  fixed-field sweep"): the field is set once, then the frequencies are measured at each power in turn, one curve
  for each power.
- The continuous sweep's status line shows the time left (2026-12-10, user: "add the remain time here and update it
  in situ pls"), e.g. `4 GHz: -110 G; 4335 readings; 12 min 31 s left`; it is worked out again after each
  finished sweep from the time the sweeps really took.

**Magnet supply temperature** (2026-12-09, user: "add a temperature status show of LS643 & LS648 in RT & FMR
program correspondingly", then "warning if it exceed 35 degree"): the Lake Shore supply's box has a line for the
supply's temperature state, e.g. `Temp < 40 °C`. On the FMR page it is right of **Set field**; on the STFMR page
under **Zero / OFF** (in a window wide enough for the wide layout, right of **Set field**).
- The 643 and the 648 send **no temperature over GPIB** (no such query in their manuals' command lists or in Lake
  Shore's own driver; the number is on the front panel only), so a warning at 35 °C cannot be made by the program.
- What they report is two bits of `ERST?`, which the program reads already (every half second while idle, and at every poll of a ramp): *temperature high*, cold plate above 40 °C, where the supply sets its output to 0 A and takes no
  setpoint until it is below 40 °C; and *temperature fault*, above 45 °C, where it turns itself off within 10 s.
- The line reads `< 40 °C` while neither bit is set, `> 40 °C` or `> 45 °C` in red when one is, with a WARNING line
  in the log each time it appears; `--` while the supply is not connected, and nothing with the KEPCO chosen.
- Nothing new is sent to the supply. During a scan the line is as new as the last ramp of the supply.

**FMR page, continuous field sweep** (2026-12-01, user: "make the Transport_FMR
measure like the labview pls. the field sweep should be very fast"). This is
what the lab's LabVIEW FMR program does, read from an NI I/O Trace of it:

- With the **LS648** chosen and a rate above 0 in **Sweep A/s** (in the row of
  the S-parameter ticks; it starts at 0.05 since 2026-12-18, user: "default Sweep A/s 0.05 pls."; 0.2, the LabVIEW program's ramp rate, before),
  Start makes one ramp for each frequency: the supply goes to Start A at the
  supply box's Rate A/s, then to Stop A at Sweep A/s, and to 0 A at the end.
  Since 2026-12-18 the next frequency's ramp runs straight back, Stop A to
  Start A, and so on in turn (user: "first frequency from -20A to 20A then next
  frequency 20A to -20A. it will save many times"): no ramp back between two
  frequencies. The 475's lag (below) is therefore to opposite sides for
  neighbouring frequencies; the log has `sweep_direction` and, for each
  `sweep_saved`, `current_to_a`, and `current_setpoint_a` is each ramp's own end.
- During the ramp the PNA sweeps its one point freely (no trigger) and the
  program reads it as Re and Im (`CALC1:DATA? SDATA`), then the 475
  (`RDGFIELD?`), and waits 20 ms: about 25 readings a second, about every 1 G
  at 0.2 A/s. Step A, Settle s and Acquire s are not used. A reading is not
  tied to a PNA sweep: when one PNA sweep takes longer than 0.04 s (a low IF
  bandwidth) readings repeat; the program log says so at the start of the
  sweep.
- **Faster since 2026-12-09** (user: "make it suitable for fast FMR and STFMR
  measurement"). Until then a reading took about 0.185 s here, 5 a second and
  not the LabVIEW program's 12: the 475 was asked two things (field, unit)
  with the VISA layer's 50 ms wait before each answer, and the PNA two (dB,
  then Re, Im). Now the dB column is worked out from the Re, Im read
  (20 log10 |S| of the corrected data; before, the two could come from
  neighbouring sweeps, and trace math or smoothing set on the PNA itself was
  in the dB number: it is not now), the 475 is asked for the field alone
  with no wait before the answer (as the LabVIEW program does: answered in
  6 ms in its trace; the unit is asked once a second and at the end of each
  ramp, and a change ends the scan), and the wait is 20 ms.
- **The 475 during a sweep**: found in DC mode at 5 3/4 digits (a 1 Hz filter,
  10 new readings a second: the field read would run behind a moving field)
  it is set to 4 3/4 digits (10 Hz, 30 readings a second; `RDGMODE`, the
  other four fields as they were, read back) before the ramp to Start A and
  put back after each frequency, and at a disconnect. Found at 4 3/4 or 3 3/4
  digits, or not in DC mode, it is sent nothing. What was set is in the
  program log; a 475 that could not be put back is said there too ("check its
  resolution on the front panel").
- **The field column runs a little behind a moving field.** The 475's own
  filter has a time constant of 0.1 s at 4 3/4 digits (its specification
  table; 1 s at 5 3/4 digits, which is why the resolution is changed), so
  its reading follows the field about 0.1 s late: about 2.4 G at 0.2 A/s on
  this magnet (24 G/s in the LabVIEW trace), to the other side on a sweep the
  other way. The program does not correct it. A sweep up and a sweep down
  (Start A and Stop A swapped) show it, and the mean of the two line positions
  is free of it; a lower Sweep A/s makes it smaller. Not measured on the
  instruments.
- **Sweep A/s 0** (or empty) is the stepped scan as before. With the **KEPCO
  4886** chosen the scan is always the stepped one: that supply has no ramp of
  its own.
- The CSV has the stepped scan's columns, then `S11_re`, `S11_im` ...
  `S22_im`. `current_setpoint_a` is the ramp's end current;
  `magnet_measured_current_a` is the supply's last reading by the ramp's own
  check (about every 0.5 s), so it lags the field column; `acquire_s` is 0. The
  run log has one `sweep_saved` entry for each frequency (with the PNA's IF
  bandwidth and sweep time) and none for each reading. The number of readings
  in the start question, in the log's `total_points` and behind the progress
  bar is an estimate (0.04 s for each reading).
- The magnet supply is sent nothing new: both ramps are the same `ramp_to` as
  every other ramp of the page, on the page's one worker, with its Stop,
  compliance, error and time-out checks. The readings are taken on a second
  thread that talks to the PNA and the 475 only; a reading or a CSV row that
  fails stops the ramp and ends the scan, zeroed. The window writes the new
  rows every 0.3 s, for 0.1 s at most each time, so Stop is answered on a slow
  disk too. The plot draws a continuous sweep of more than 300 points as small
  markers joined by a thin line (user: "Use markers connected by lines for
  real-time plotting."), one for each field step of the **Plot bin G** box (starts at 2 G,
  counted from 0 G; 0 = every reading its own point): the mean field and mean
  dB of the readings in the step, for the plot only, the CSV keeps every
  reading (user, 2026-12-18: "can you use point to show it?", "each field use
  one point pls.", "fixed field step, default 1 G"). At 0.2 A/s the readings
  are about 1 G apart, so a 1 G step holds about one reading: a slower sweep
  or a wider step is what averages. Readings of the last 0.3 s before the window is closed during a
  sweep are not written.
- Code: `tools/fmr_host.py` (the block "The continuous field sweep"). Tests:
  `test_fmr_continuous_sweep.py`. Not yet run on the instruments.

**STFMR page, continuous field sweep** (2026-12-09, user: "check the FMR raw
script. make it suitable for fast FMR and STFMR measurement. you can search
online to write the code and some settings for instruments").

- **Sweep A/s (0 = stepped)**, beside Start / Stop / Save CSV. It starts at
  **0: the stepped scan, exactly as before.** With the **LS643 or LS648**
  chosen and a rate above 0, each frequency is measured in ramps instead of
  points: the supply goes to Start A at the supply box's Rate A/s (the stepped
  scan's own set-up: SMB100A, lock-in, first reading thrown away), then ramps
  to Stop A at Sweep A/s while a second thread reads the 475 and then the
  lock-in about every 0.1 s (SR830: about every 0.15 s, MFLI + SR830: 0.2 s).
  **Loop** is the number of ramps for each frequency; they alternate in
  direction (Start→Stop, Stop→Start, ...). Step A and Acquire s are not used;
  Start A = Stop A is refused. With the KEPCO 4886 chosen the scan is always
  the stepped one.
- **What a sweep does to the signal.** A lock-in's output follows a moving
  signal late: with a 12 dB/oct filter by 2 time constants. At the page's 1 s
  time constants and 0.05 A/s that is 2 s = 0.1 A (about 20 G at 200 G/A): too
  much for a line. The start window says so in red when the lag is longer
  than the time between two readings (the curve is then shifted by more than
  one of its own points), and the run log has it (`lockin_lag_s`,
  `lockin_lag_a`). The 475's field reading is late too, by about 0.1 s (its
  time constant at 4 3/4 digits, `gauss475_time_constant_s` in the log; see
  the FMR page's sweep above), which moves a line the other way; neither is
  corrected. The up and the down ramp of Loop 2 show what is left of both,
  and the mean of the two line positions is free of both. Before each ramp
  the lock-in settles for 7 time constants (99 % at 12 dB/oct), or Settle s
  when that is longer (and at least 0.5 s before the first ramp of a
  frequency when the 475's resolution was just changed).
- **Settings to start from** (not made the defaults: the 1 s time constants
  are the page's own since 2026-10-14): SR830 TC 30 ms (the MFLI's box: 0.03),
  Sweep 0.05 A/s (about 10 G/s at 200 G/A), Loop 2. Then the lock-in's lag
  is 0.06 s (0.003 A, about 0.6 G) and the 475's about 0.1 s (about 1 G, the
  other way), a reading is taken about every 1 to 1.5 G, and the up and down
  ramps of the two loops show what is left. 0 → 1 A takes 20 s a ramp, where
  the stepped scan at its defaults takes 3 s a point.
- **Ranges.** A range change takes time: the reading that asked for it and
  those of the next 5 (SR830) or 10 (MFLI) time constants are not saved (a gap
  in the curve), and the action is written on the first row saved after it and
  in the run log (`sr830_autorange`, `mfli_autorange`). The MFLI's range is
  found by its autorange once, at Start A of the first frequency, and then
  only raised (overload, or 85 % of the range; more than 3 times in one
  frequency ends the scan); the SR830's is only raised, in the ramps and by
  the reading before each frequency (in the stepped scan that reading may
  lower it: here a range lowered off the line would be raised again at the
  line, with a gap there). So a range once raised stays for the rest of the
  scan. For curves without a gap: Loop 2 or more (the later ramps have the
  range), or the autorange ticks off with a range that fits the line.
  An SR830 out of lock or overloaded ends the scan, as in the stepped scan.
- **The 475** is set and read as in the FMR page's sweep (above): 4 3/4
  digits during the ramps of a frequency when it was found at 5 3/4, put back
  after them; the field alone at each reading.
- **The files.** The CSV has the stepped scan's 37 columns, no new one. `index`
  counts the readings (the MFLI's and the SR830's row of one reading share
  it), `loop` is the ramp and `point_in_loop` the reading in it, `acquire_s`
  0, `sample_count` 1, `effective_settle_s` the settle before the ramp.
  `current_a` is on the line between the supply's two own current readings
  around the row's time (the supply is read about every 0.65 s by the ramp's
  check, on the worker; each reading counts at the time its `RDGI?` was
  answered; a row is handed on once the later one is there);
  `magnet_measured_current_a` is the last of those readings as it was. The
  readings start a moment before the supply is given the ramp and end a
  moment after it has arrived, so each ramp has some rows at rest at both
  ends, with the ramp's `loop` number. The
  run log's settings have `sweep: "continuous"`, `sweep_rate_a_s`,
  `travel_rate_a_s`, `start_settle_s`, `read_interval_s`, the lag and
  `loops_alternate_direction`; `current_step_a` and `points_per_loop` are
  null and `expected_saved_points` is an estimate. Each frequency has the
  stepped scan's log entries (`frequency_configure`, `frequency_ready`,
  `frequency_complete` with its ramps) and none for each reading.
- **Nothing new is sent** to the magnet supply, the SMB100A or the lock-ins:
  the ramps are the page's `ramp_to` on its one worker (Stop, compliance,
  error and time-out checks; the reading thread talks to the 475 and the
  lock-in only), the set-up of a frequency, the zero between frequencies and
  the end of the scan are the stepped scan's own code. A reading or a CSV row
  that fails stops the ramp and ends the scan, zeroed; Stop during a ramp or
  during the settle ends it stopped, with the readings taken so far saved.
  Readings of about the last second before the window is closed during a
  sweep are not written (those not yet handed to the window: up to 0.3 s,
  and those still waiting for the supply's next current reading). A plot that
  cannot be drawn does not end a sweep: the rows are saved and the log says
  so. The FMR tab's plots draw a continuous sweep of more than 300 points as points alone, one for each field step of Plot bin G (user, 2026-12-18); the STFMR page draws it as its line alone.
- Code: `tools/fmr_host.py` (the block "The STFMR page's continuous field
  sweep"). Tests: `test_stfmr_continuous_sweep.py`. **Not yet run on the
  instruments**: the reading rate, the 475's answers without the wait and two
  threads on one GPIB board are from the LabVIEW trace and the manuals, not
  from a run of this program.

Closing the window stops a running scan, zeroes the magnet supply and
switches its output off, switches the RF source off and disconnects the
instruments.

**Beside Transport_all or another Transport program:** both can be open at
once. An instrument one program has connected is refused to the others, with
the holder's name, until it is disconnected there (a named object of Windows
per instrument address; it goes when the holder disconnects, closes or dies).

## How it is put together

| Part | What it holds |
|---|---|
| [`Transport_FMR.py`](Transport_FMR.py) | The entry script: starts the application. |
| [`transport/fmr/app.py`](transport/fmr/app.py) | The application: the two pages, the instrument controllers and the window. Generated (see below). |
| [`transport/core`](transport/core) | Scan sequences, the run recorder (run folder, live CSV, JSON-lines log), and the end-of-scan zeroing and close hand-off. |
| [`transport/common`](transport/common) | Harmonic planning, lock-in settling, and the check of the 6221 / SR830 scan settings. |
| [`transport/ppms`](transport/ppms) | PPMS limits and command checks, and the MultiPyVu controller (shared package modules; used where the application's code reaches them). |

The modules in `transport/core`, `transport/common` and `transport/ppms` are
Jiaze Li's, separated from the program in November 2026. The application
imports them; it holds no second copy of that logic.

### The application module is generated

`transport/fmr/app.py` is derived from the main program by
[`tools/extract_app.py`](tools/extract_app.py):

```bash
python tools/extract_app.py tools/fmr_host.py /path/to/main/Transport_all.py
```

Starting from the two pages, it keeps every function, class, constant and
method they reach, and nothing of the other pages: about 13,700 of the
main program's 40,600 lines. It works in two passes:

1. By name: whatever the pages, the window and what they use *name* is kept
   (14,191 lines).
2. By reach (`prune_unreachable`, turned on by `PRUNE_ROOTS` in the steering
   file, since 2026-11-28): from `main`, it follows which object each method
   is called on, as Python looks a method up, and takes out what the program
   cannot get to: the Non-local page's reading, sweep and nanovoltmeter code and the PPMS page's Zurich harmonics in the instrument class these pages share, and helpers only tests called. Their tests went with
   them. A method name used on an unknown object, or in a string, still keeps
   that method in every class that is used, so it errs on the side of keeping;
   code it cannot follow stops the tool instead of being guessed at.
   `Other-files/test_unreachable_pruning.py` tests each rule and checks that
   the program has no method look-up by a name built at run time, which is the
   one thing the pass cannot see.

Two small files steer it:

- [`tools/fmr_host.py`](tools/fmr_host.py): the window of this program
  and its close, and the list of parts left out.
- [`tools/ppms_package_glue.py`](tools/ppms_package_glue.py): which names come
  from the `transport` package, and the thin wrappers that keep the main
  program's names and signatures.

To bring a later change of the main program here, run the tool again on the
new `Transport_all.py`, then the tests. Do not edit `app.py` by hand: change
the two steering files.

## What the program saves, and under which names

One rule since 2026-11-28 (the same on the four programs):

- A scan's run is `<folder>/<name>/` (`<name>_01`, ... when taken) with
  `<name>.csv`, `<name>.log` and `<name>_<part>_snapshot.png`, all written by
  the run's recorder. A blank name is `STFMR_field_scan_<date>_<time>_<µs>`
  (ST-FMR), `FMR_field_<date>_<time>` or `FMR_frequency_<date>_<time>` (FMR):
  the analysis tools find the runs by these names, so they are as they were.
- A copy saved by hand on the FMR page is suggested as `<name>_copy.csv` in the
  run folder (its figure beside it as `<name>_copy.png`); ST-FMR's Save writes
  `STFMR_saved_<date>_<time>_<µs>.csv` and its figures into the folder chosen.
- The program log is suggested as `Transport_FMR_log_<date>_<time>.txt`.
- The names of the CSV's columns and of the log's fields are unchanged.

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
  each one it removes.
- Jiaze Li's tests of the package modules.
- `Other-files/ci/fmr_checks.py` builds the real window on GitHub's machines
  at the lab PC's screen sizes and saves screenshots.

GitHub runs all of it on Linux and Windows on every push
([`.github/workflows/fmr-tests.yml`](.github/workflows/fmr-tests.yml)), and
builds and checks the .exe
([`.github/workflows/fmr-windows-exe.yml`](.github/workflows/fmr-windows-exe.yml)).
The tests open windows, so run them on GitHub rather than on a desk computer.

Passing tests are not hardware acceptance: nothing here has been run on the
instruments.

License: GNU GPL v3.0 ([LICENSE](LICENSE)).
