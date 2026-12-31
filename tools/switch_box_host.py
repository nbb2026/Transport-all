"""What makes Transport_RT the program Transport-RT-Switch box (user, 2026-12-29: "based on the old program. generate a
new program ... Keep all other functional interfaces exactly as they are for now. Add a module selector and a display
of the current wiring configuration at the far left of the module interface. Ensure that the appropriate wiring
configuration is selected before proceeding with measurements using the other modules.", "name Transport-RT-Switch box").

tools/rt_host.py is Transport_RT's own file and reads this one last (its GLUE_FILES), so a change to Transport_RT is
taken over by merging its branch and running tools/extract_app.py again.  In here:

* the tab "Wiring", left of the measurements: four wirings of the pads 11 to 14 (I+ on 11, 12, 13 or 14; the other three
  lines go round with it), a Custom one with each line on any of these pads, any other pads in the four boxes, Apply wiring, and a drawing of the closed crosspoints as the
  3706A reports them;
* the gate: a scan starts only with a wiring applied in this session, read back from the 3706A, with each of the four
  lines on a pad of its own, and the same as the one shown as chosen.  The 3706A is read again at the start of every
  scan, those of the automatic workflows too, and a scan whose pads are not the applied ones is not run;
* the soldering: pad 12 is on column 1 (COLUMNS pin 34) and pad 14 on column 16 (pin 45), because pins 11 and 13 leave no
  room for a solder joint (user, 2026-12-29); the other pads are on the column of their number.  Pads 3 to 14 only.
* Auto-SHHV-4I (user, 2026-12-30: "add a Auto-SHHV-4I module between Auto-SHHV and Auto-Switch-IP-FF. which is performing 11I+
  to 14I+ four direction autoSHHV. and add two additional summary plots show four direction's unconventional torque efficiency
  and damping-like torque efficiency pls.", and "rename before Auto-SHHV as Auto-SHHV-1I pls."): Transport_RT's Auto-SHHV
  workflow once per wiring, the 3706A set and read back before each.  Both tabs share the page's controls and plots.  The two
  pre-scans are the first direction's only (user, 2026-12-31: "for Auto-SHHV-4I, only do once pre-scan, then you can get other
  three measure current scan angle range."): α0 grows by 90° with each step to the next pad, so the 2ω maximum's stage angle,
  -α0 - 180°, goes back by 90°.
"""
APP_NAME = "the SHHV & Switch page, with the wiring chosen on the 3706A,"
# This program's own version; pyproject.toml must match.
APP_VERSION = "1.0"

MAIN_WINDOW_TITLE = "Transport-RT-Switch box"
RTE_WIRING_TAB = "Wiring"
RTE_WIRING_REQUIRED = True       # the inherited tests of Transport_RT's scans switch the gate off (Other-files/test_ppms_motor_debug.py)
# Pads of I+, I-, V+, V- (the order of K3706_LINES): 11I+_12V-_13I-_14V+ and the same turned by 90 degrees each time.
RTE_WIRING_CHOICES = (("11", "13", "14", "12"), ("12", "14", "11", "13"), ("13", "11", "12", "14"), ("14", "12", "13", "11"))
# The Custom row: every line on any of these pads (user, 2026-12-31).  It fills the same four boxes as the wirings above.
RTE_WIRING_CUSTOM = "custom"
RTE_WIRING_CUSTOM_PADS = ("11", "12", "13", "14")
RTE_WIRING_COLORS = {"I+": "#d85a30", "I-": "#d85a30", "V+": "#0f8a5f", "V-": "#0f8a5f"}
# The two Auto-SHHV tabs; the files of their scans keep their names (SHHV_..., PHE_..., AutoSHHV_...).
RTE_FOUR_TAB = "Auto-SHHV-4I"
RTE_FOUR_FOLDER = "All-I"     # in the chosen folder, all that a run saves (user, 2026-12-31: "save to one folder name All-I for Auto-SHHV-4I pls.")
RTE_AUTO_TABS = ("Auto-SHHV-1I", "Auto-SHHV-4I")
RTE_DEFAULT_MEASUREMENT = "Auto-SHHV-1I"
RTE_MATRIX_TABS = ("Auto-SHHV-1I", "Auto-SHHV-4I")
RTE_RUN_NAMES = {"Auto-SHHV-1I": "SHHV", "Auto-SHHV-4I": "SHHV"}
# From one wiring to the next the current turns 90 deg clockwise (pads 11, 12, 13, 14 clockwise on every cross), so Fit α0 = 90 deg - its direction grows by this.
RTE_FOUR_TURN_DEG = 90.0
RTE_FOUR_PLOTS = (("Damping-like torque efficiency ξ_DL vs current direction", "xi_DL", "ξ_DL", 3), ("Unconventional torque efficiency ξ_z (spins along z) vs current direction", "xi_z", "ξ_z", 4))
RTE_FOUR_COLORS = ("#1f5fa8", "#d85a30", "#0f8a5f", "#7b3fa0")       # of the four directions, in every plot that has them all
# A damping-like line with a large error: the fields farthest from it are measured once more (user, 2026-12-31).  The limit is of
# ξ_DL's error; 30 saved Auto-SHHV fits (SRO16, SRO20, B23B, B26A) have 0.037 as the median and five above 0.05 (0.06 to 0.16).
RTE_AUTO_DL_LIMIT = "0.05"
RTE_AUTO_DL_REPEAT_FIELDS = 2
RTE_WIRING_SOURCES = {"I+": "6221 HI (centre)", "I-": "6221 LO (inner shield)", "V+": "SR830 A (centre)", "V-": "SR830 B (centre)"}
# The column of the 3730 each pad is soldered to, and the pins of the card's two connectors (HI only; Series 3700 User's
# Manual 3700S-900-01 Rev. C, Fig. 9-42).
K3706_COLUMN_OF_PAD = {3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 8, 9: 9, 10: 10, 11: 11, 12: 1, 13: 13, 14: 16}
K3706_COLUMN_PINS = {1: 34, 2: 1, 3: 18, 4: 3, 5: 20, 6: 5, 7: 22, 8: 7, 9: 24, 10: 9, 11: 26, 12: 11, 13: 28, 14: 13, 15: 15, 16: 45}
K3706_ROW_PINS = {1: 1, 2: 4, 3: 7, 4: 10}

SOURCE_REPLACE = (
    ("    def _rte_build_matrix_rows(self, instruments):\n", r"""    def _rte_wiring_build(self, tab):
        tab.columnconfigure(1, weight=1)
        tab.rowconfigure(0, weight=1)
        choose = ttk.LabelFrame(tab, text='Choose the wiring', padding=10)
        choose.grid(row=0, column=0, sticky='nsw', padx=(8, 4), pady=8)
        shown = ttk.LabelFrame(tab, text='Current wiring', padding=10)
        shown.grid(row=0, column=1, sticky='nsew', padx=(4, 8), pady=8)
        shown.columnconfigure(0, weight=1)
        shown.rowconfigure(1, weight=1)
        self.rte_wiring_choice = tk.StringVar(value='')
        self.rte_wiring_state = tk.StringVar(value='')
        self.rte_wiring_connect_text = tk.StringVar(value='')
        widgets = []
        for column, (name, _row) in enumerate(K3706_LINES, 1):
            ttk.Label(choose, text=name, foreground=RTE_WIRING_COLORS[name]).grid(row=0, column=column, padx=8, pady=(0, 4))
        for row, pads in enumerate(RTE_WIRING_CHOICES, 1):
            pick = ttk.Radiobutton(choose, text=f'I+ on pad {pads[0]}', variable=self.rte_wiring_choice, value=' '.join(pads), command=self._rte_wiring_pick)
            pick.grid(row=row, column=0, sticky='w', padx=(0, 8), pady=4)
            widgets.append(pick)
            for column, pad in enumerate(pads, 1):
                ttk.Label(choose, text=pad, foreground=RTE_WIRING_COLORS[K3706_LINES[column - 1][0]]).grid(row=row, column=column, padx=8)
        pick = ttk.Radiobutton(choose, text='Custom', variable=self.rte_wiring_choice, value=RTE_WIRING_CUSTOM, command=self._rte_wiring_pick)
        pick.grid(row=5, column=0, sticky='w', padx=(0, 8), pady=4)
        widgets.append(pick)
        self.rte_wiring_custom_on = False
        self.rte_wiring_custom_vars = [tk.StringVar(value=pad) for pad in RTE_WIRING_CHOICES[0]]
        self.rte_wiring_custom = list(RTE_WIRING_CHOICES[0])      # as last set: a pad picked twice changes places with the line that had it
        for column, variable in enumerate(self.rte_wiring_custom_vars, 1):
            box = ttk.Combobox(choose, textvariable=variable, values=RTE_WIRING_CUSTOM_PADS, width=3, justify='center', state='readonly')
            box.grid(row=5, column=column, padx=4)
            box.bind('<<ComboboxSelected>>', lambda _event, line=column - 1: self._rte_wiring_custom_pick(line))
            self.rte_edit_widgets.append((box, 'readonly'))
        ttk.Label(choose, text='Custom: a pad already in use changes places.', foreground='#5f6b76').grid(row=6, column=0, columnspan=5, sticky='w')
        ttk.Label(choose, text='Pads chosen').grid(row=7, column=0, sticky='w', pady=(14, 4))
        for column, variable in enumerate(self.rte_matrix_pad_vars, 1):
            box = ttk.Entry(choose, textvariable=variable, width=4, justify='center')
            box.grid(row=7, column=column, padx=4, pady=(14, 4))
            widgets.append(box)
            variable.trace_add('write', lambda *_args: self._rte_wiring_show())
        buttons = ttk.Frame(choose)
        buttons.grid(row=8, column=0, columnspan=5, sticky='w', pady=(12, 0))
        for column, (text, command) in enumerate(((self.rte_wiring_connect_text, self._rte_wiring_connect), ('Apply wiring', self._rte_matrix_apply), ('Open all', lambda: self._rte_matrix_apply(open_all=True)))):
            button = ttk.Button(buttons, command=command, **({'text': text} if isinstance(text, str) else {'textvariable': text, 'width': 17}))
            button.grid(row=0, column=column, padx=(0, 6))
            widgets.append(button)
        self.rte_edit_widgets += [(widget, 'normal') for widget in widgets]
        self.rte_wiring_label = ttk.Label(shown, textvariable=self.rte_wiring_state)
        self.rte_wiring_label.grid(row=0, column=0, sticky='w', pady=(0, 6))
        self.rte_wiring_canvas = tk.Canvas(shown, width=600, height=360, background='white', highlightthickness=0)
        self.rte_wiring_canvas.grid(row=1, column=0, sticky='nsew')
        self.rte_wiring_canvas.bind('<Configure>', lambda _event: self._rte_wiring_draw())
        self._rte_wiring_show()
    def _rte_wiring_pick(self):
        choice = self.rte_wiring_choice.get()
        self.rte_wiring_custom_on = choice == RTE_WIRING_CUSTOM
        for variable, pad in zip(self.rte_matrix_pad_vars, self.rte_wiring_custom if self.rte_wiring_custom_on else choice.split()):
            variable.set(pad)
    def _rte_wiring_custom_set(self, pads):
        self.rte_wiring_custom = list(pads)
        for variable, pad in zip(self.rte_wiring_custom_vars, pads):
            variable.set(pad)
    def _rte_wiring_custom_pick(self, line):
        pads, pad = list(self.rte_wiring_custom), self.rte_wiring_custom_vars[line].get()
        other = pads.index(pad)
        pads[line], pads[other] = pad, pads[line]
        self._rte_wiring_custom_set(pads)
        self.rte_wiring_choice.set(RTE_WIRING_CUSTOM)
        self._rte_wiring_pick()
    def _rte_wiring_connect(self):
        if not self.rte_controllers['matrix'].connected:
            self._rte_matrix_connect()
    def _rte_wiring_typed(self):
        return {name: str(variable.get()).strip() for (name, _row), variable in zip(K3706_LINES, self.rte_matrix_pad_vars)}
    def _rte_wiring_note(self, found, extra, applied):
        # What the 3706A reported last; it is the wiring of the next scans only after Apply, with each line on a pad of its own.
        self.rte_wiring_closed = None if found is None else (found, extra)
        pads = [pad for name, _row in K3706_LINES for pad in (found or {}).get(name, ())]
        whole = applied and not extra and len(pads) == len(set(pads)) == len(K3706_LINES) and all(len(found[name]) == 1 for name, _row in K3706_LINES)
        self.rte_wiring = {name: str(found[name][0]) for name, _row in K3706_LINES} if whole else None
        closed = tuple(str(pad) for pad in pads)
        if self.__dict__.get('rte_wiring_canvas') is not None and sorted(closed) == list(RTE_WIRING_CUSTOM_PADS) and all(len(found[name]) == 1 for name, _row in K3706_LINES) and closed not in RTE_WIRING_CHOICES:
            self.rte_wiring_custom_on = True      # typed by hand and applied, or found closed at Connect: the Custom row shows it
            self._rte_wiring_custom_set(closed)
        self._rte_wiring_show()
    def _rte_wiring_problem(self):
        matrix, applied = self.rte_controllers['matrix'], self.__dict__.get('rte_wiring')
        if not matrix.connected:
            return 'the 3706A is not connected'
        if applied is None:
            closed = self.__dict__.get('rte_wiring_closed')
            return 'no complete wiring is applied' + (f' ({self._rte_matrix_text(*closed)})' if closed else '')
        typed = self._rte_wiring_typed()
        if typed != applied:
            return f"the chosen wiring is not applied (chosen: {self._rte_wiring_text(typed)}; applied: {self._rte_wiring_text(applied)})"
        return None
    @staticmethod
    def _rte_wiring_text(pads):
        return ', '.join(f"{name} {pads[name] or '-'}" for name, _row in K3706_LINES)
    def _rte_wiring_check(self):
        if self._rte_four_shown() and not self._rte_auto_launching():      # it sets the wirings itself; each of its scans is checked below
            problem = self._rte_four_problem()
            if not self._rte_four_chosen():
                raise RuntimeError(f'{RTE_FOUR_TAB}: no current direction is chosen. Tick at least one of Measure I+ {", ".join(pads[0] for pads in RTE_WIRING_CHOICES)}.')
            if problem:
                raise RuntimeError(f'{RTE_FOUR_TAB} sets the wiring itself, but {problem}. Connect it first (the 3706A in the {RTE_WIRING_TAB} tab).')
            return
        problem = self._rte_wiring_problem() if RTE_WIRING_REQUIRED else None
        if problem:
            app = self.parent_app
            if app.__dict__.get('rte_wiring_tab') is not None:
                app.notebook.select(app.rte_wiring_tab)
            raise RuntimeError(f'Set the wiring first: {problem}. In the {RTE_WIRING_TAB} tab connect the 3706A, choose the wiring and press Apply wiring.')
    def _rte_wiring_show(self):
        if self.__dict__.get('rte_wiring_canvas') is None:
            return
        typed, problem = self._rte_wiring_typed(), self._rte_wiring_problem()
        custom = self.rte_wiring_custom_on and list(typed.values()) == self.rte_wiring_custom
        self.rte_wiring_choice.set(RTE_WIRING_CUSTOM if custom else ' '.join(typed.values()))
        self.rte_wiring_connect_text.set('3706A connected' if self.rte_controllers['matrix'].connected else 'Connect 3706A')
        self.rte_wiring_state.set(f'Scans are blocked: {problem}.' if problem else f'Applied and read back: {self._rte_wiring_text(typed)}. Scans can start.')
        self.rte_wiring_label.configure(style='Warning.TLabel' if problem else 'Success.TLabel')
        self._rte_wiring_draw()
    def _rte_wiring_draw(self):
        canvas = self.rte_wiring_canvas
        width, height = canvas.winfo_width(), canvas.winfo_height()
        canvas.delete('all')
        if width < 200 or height < 150:
            return
        size = max(9, min(15, int(min(width / 95, height / 32))))
        plain, bold, large = (('Arial', size), ('Arial', size, 'bold'), ('Arial', size + 4, 'bold'))
        found = (self.__dict__.get('rte_wiring_closed') or ({}, ()))[0]
        typed, applied = self._rte_wiring_typed(), self._rte_wiring_problem() is None
        line_px = 2.2 * size
        left, right, top, bottom = 24 * size, width - 3 * size, 3.5 * line_px, height - 4.3 * line_px
        step = (right - left) / len(K3706_COLUMN_OF_PAD)
        x_of = {pad: left + step * (index + 0.5) for index, pad in enumerate(K3706_COLUMN_OF_PAD)}
        y_of = {name: top + (bottom - top) * (index + 0.5) / len(K3706_LINES) for index, (name, _row) in enumerate(K3706_LINES)}
        canvas.create_rectangle(left - size, top - 1.2 * line_px, right + size, bottom, fill='#eef3fa', outline='#003d7c', width=2)
        canvas.create_text((left + right) / 2, top - 0.6 * line_px, text='3706A, 3730 card: rows x columns, HI terminals', font=bold, fill='#003d7c')
        canvas.create_rectangle(left - size, bottom + 0.8 * line_px, right + size, bottom + 3.4 * line_px, fill='#e3eefb', outline='#003d7c', width=2)
        line_of = {pad: name for name, _row in K3706_LINES for pad in found.get(name, ())}
        for pad, x in x_of.items():
            color = RTE_WIRING_COLORS.get(line_of.get(pad), '#c3d0e0')
            canvas.create_line(x, top, x, bottom + 0.8 * line_px, fill=color, width=3 if pad in line_of else 1)
            canvas.create_text(x, bottom + 1.5 * line_px, text=str(pad), font=large if pad in line_of else plain, fill=color if pad in line_of else '#003d7c')
            canvas.create_text(x, bottom + 2.7 * line_px, text=str(K3706_COLUMN_PINS[K3706_COLUMN_OF_PAD[pad]]), font=plain, fill='#5f6b76')
        for row, text in ((1.5, 'Sample pad'), (2.7, 'COLUMNS pin')):
            canvas.create_text(left - 2 * size, bottom + row * line_px, text=text, font=bold, fill='#003d7c', anchor='e')
        for name, row in K3706_LINES:
            y, color, closed = y_of[name], RTE_WIRING_COLORS[name], found.get(name, ())
            canvas.create_text(size, y - 0.5 * line_px, text=RTE_WIRING_SOURCES[name], font=plain, fill='#1f2933', anchor='w')
            canvas.create_text(size, y + 0.5 * line_px, text=f'ROWS pin {K3706_ROW_PINS[row]}', font=plain, fill='#5f6b76', anchor='w')
            canvas.create_text(left - 2 * size, y - 0.5 * line_px, text=name, font=large, fill=color, anchor='e')
            canvas.create_line(left - 5 * size, y, right, y, fill=color if closed else '#c3d0e0', width=3 if closed else 1)
            chosen = int(typed[name]) if typed[name].isdigit() else None
            if chosen in x_of and not applied:
                canvas.create_oval(x_of[chosen] - 0.9 * size, y - 0.9 * size, x_of[chosen] + 0.9 * size, y + 0.9 * size, outline=color, dash=(4, 3), width=2)
            for pad in closed:
                canvas.create_oval(x_of[pad] - 0.6 * size, y - 0.6 * size, x_of[pad] + 0.6 * size, y + 0.6 * size, fill='#c00000', outline='')
        canvas.create_text((left + right) / 2, height - 0.4 * line_px, text='Red dot: closed, as the 3706A reports.  Dashed ring: chosen, not applied yet.', font=plain, fill='#5f6b76')
    # ---- Auto-SHHV-4I: the Auto-SHHV workflow once per wiring.  rte_four is there while it runs (number: which wiring);
    # rte_four_results are the finished directions' data, each as Auto-SHHV's rte_auto_data with its pads and folder.
    def _rte_four_build(self, frame, top):
        # Which directions are run (user, 2026-12-30: "add an additional selection in Auto-SHHV-4I to select measure which current
        # direction. default is all from 11I+ to 14I+ pls."): a tick for each, right of the two currents.
        choice = ttk.Frame(top)
        choice.grid(row=0, column=6, columnspan=6, sticky='w', padx=(8, 0))
        ttk.Label(choice, text='Measure I+:').grid(row=0, column=0, padx=(0, 4))
        self.rte_four_ticks = [tk.BooleanVar(value=True) for _pads in RTE_WIRING_CHOICES]
        for column, (pads, variable) in enumerate(zip(RTE_WIRING_CHOICES, self.rte_four_ticks), 1):
            tick = ttk.Checkbutton(choice, text=pads[0], variable=variable)
            tick.grid(row=0, column=column, padx=(0, 6))
            self.rte_edit_widgets.append((tick, 'normal'))
        choice.grid_remove()
        self.rte_auto_dl_limit = tk.StringVar(value=RTE_AUTO_DL_LIMIT)      # on both tabs; an empty box: never
        repeat = ttk.Frame(top)
        repeat.grid(row=3, column=6, columnspan=6, sticky='w', padx=(8, 0))
        rte_subscript_label(repeat, f'Repeat {RTE_AUTO_DL_REPEAT_FIELDS} fields if ξ_DL error >').grid(row=0, column=0, padx=(0, 2))
        ttk.Entry(repeat, textvariable=self.rte_auto_dl_limit, width=6).grid(row=0, column=1)
        self.rte_four_boxes, self.rte_four_canvases = [choice], []
        for canvas in self.rte_auto_canvases:
            canvas.bind('<Button-1>', lambda _event: self._rte_four_next_view())
        for row, (title, *_rest) in enumerate(RTE_FOUR_PLOTS, 1):
            box = ttk.LabelFrame(frame, text=title, padding=2)
            if isinstance(box, tk.Widget):
                box.configure(labelwidget=rte_subscript_label(box, title, 'TLabelframe.Label', level=True))
            box.grid(row=row, column=3, sticky='nsew')
            box.rowconfigure(0, weight=1)
            box.columnconfigure(0, weight=1)
            canvas = tk.Canvas(box, height=PPMS_PLOT_ROW_MIN_HEIGHT_PX, width=300, background='white', highlightthickness=0)
            canvas.grid(row=0, column=0, sticky='nsew')
            canvas.bind('<Configure>', lambda _event: self._rte_auto_request_redraw())
            canvas.bind('<Button-1>', self._rte_four_pick)
            box.grid_remove()
            self.rte_four_boxes.append(box)
            self.rte_four_canvases.append(canvas)
    def _rte_four_shown(self) -> bool:
        return self.__dict__.get('rte_measurement') == RTE_FOUR_TAB
    def _rte_four_even(self):
        # Every plot's axes equally wide and high (user, 2026-12-30: "same width and height for each part pls."): the same margins, and
        # columns that ask for the same width, the one with the colour bar for the bar's more; the spare width is shared equally.
        state, four = self.__dict__, self._rte_four_shown()
        canvases = [*(state.get('rte_auto_canvases') or ()), *(state.get('rte_auto_fit_canvases') or ()), *((state.get('rte_four_canvases') or ()) if four else ())]
        margins = RTE_FOUR_MARGINS if four else RTE_ONE_MARGINS
        for canvas in (*canvases, state.get('rte_auto_colorbar')):
            if canvas is not None:
                canvas.rte_margins = margins
        if canvases and all(isinstance(canvas, tk.Widget) for canvas in canvases):
            boxes = [canvas.nametowidget(canvas.winfo_parent()) for canvas in canvases]
            widest = max(box.nametowidget(str(box.cget('labelwidget'))).winfo_reqwidth() for box in boxes)
            for canvas in canvases:
                canvas.configure(width=max(300, widest + 20))
    def _rte_four_tab(self, tab):
        # Each of the two tabs shows its own last run: its data and its status line are put aside when the other is chosen.
        state = self.__dict__
        was = state.get('rte_four_tab_shown')
        if tab not in RTE_AUTO_TABS or tab == was:
            return
        self.rte_four_tab_shown = tab
        self.rte_auto_side.configure(text=tab)
        frame, four = state.get('rte_auto_plot_frame'), tab == RTE_FOUR_TAB
        if frame is not None:
            for box in self.rte_four_boxes:
                (box.grid if four else box.grid_remove)()
            frame.columnconfigure(3, weight=int(four))
            self._rte_four_even()
        if was is None:
            return
        kept = state.setdefault('rte_four_kept', {})
        kept[was] = (state.get('rte_auto_data'), state.get('rte_auto_parts'), self.rte_auto_now.get(), self.rte_auto_whole.get())
        self.rte_auto_data, self.rte_auto_parts, now, whole = kept.get(tab) or (None, None, '', '')
        self.rte_auto_fit_shown = None
        self._rte_auto_show()
        if now:
            self.rte_auto_now.set(now)
            self.rte_auto_whole.set(whole)
        self._rte_auto_refit()      # Fit α0 is one box for both tabs: it may have been typed on the other
    def _rte_four_chosen(self) -> tuple:
        return tuple(pads for pads, variable in zip(RTE_WIRING_CHOICES, self.rte_four_ticks) if variable.get())
    def _rte_four_problem(self):
        source = self.ppms_instrument_controllers.get('6221')
        return ('the 3706A is not connected' if not self.rte_controllers['matrix'].connected else
                'the 6221 is not connected, so its output cannot be read before the relays switch' if source is None or not source.connected else None)
    def _rte_four_wire(self):
        # Before a direction's first scan: its pads on the 3706A (the sources' outputs read as off first), read back, then the scans.
        auto, four = self.__dict__.get('rte_auto'), self.__dict__.get('rte_four')
        if not auto or not four or auto['step'] or auto.get('wiring'):
            return
        if self.closing or self.rte_closed or not self._rte_four_shown():
            self._rte_auto_end(f'ended: the {RTE_FOUR_TAB} tab was left')
            return
        if self._rte_auto_stop_pressed():
            self._rte_auto_end('ended: Stop, an OFF button or Stop stage was pressed before the wiring was set')
            return
        if self.ppms_environment_busy or self.ppms_field_scan_running:
            self.root.after(RTE_AUTO_WATCH_MS, self._rte_four_wire)
            return
        problem = self._rte_four_problem()
        if problem:
            self._rte_auto_end(f'ended: {problem}')
            return
        for variable, pad in zip(self.rte_matrix_pad_vars, four['wirings'][four['number']]):
            variable.set(pad)
        auto['wiring'] = 'asked'
        def wired(_result):
            auto['wiring'] = 'set'
            if self.__dict__.get('rte_auto') is not auto:
                return
            wrong = self._rte_wiring_problem()
            if self._rte_auto_stop_pressed():
                self._rte_auto_end('ended: Stop, an OFF button or Stop stage was pressed while the wiring was set')
            elif wrong:
                self._rte_auto_end(f'ended: {wrong}')
            else:
                self._rte_auto_next()
        def not_wired(error):
            auto['wiring'] = 'failed'
            if self.__dict__.get('rte_auto') is auto:
                self._rte_auto_end(f'ended: the wiring was not set ({error})')
        self._rte_matrix_apply(then=wired, not_done=not_wired)
        if auto['wiring'] == 'asked' and not self.ppms_environment_busy:
            self._rte_auto_end('ended: the wiring was not set')
    def _rte_four_next(self, auto) -> bool:
        # A direction is complete: keep it, save the summary, go on with the next wiring.  False: that was the last one.
        four = self.__dict__.get('rte_four')
        if not four:
            return False
        self.rte_auto_data.update(pads=four['wirings'][four['number']], folder=auto['folder'])
        four['results'].append(self.rte_auto_data)
        four.setdefault('pre', dict(fit=auto['fit'], place=RTE_WIRING_CHOICES.index(four['wirings'][0]), folders={key: auto.get(key, '') for key in ('pre_scan_folder', 'second_pre_scan_folder')}))
        try:
            self._rte_four_save(four)
            self._rte_four_draw()
        except Exception as error:
            self.thread_log(f'{RTE_FOUR_TAB}: the summary could not be made ({error!r}); every direction has its own fit file')
        if four['number'] + 1 >= len(four['wirings']) or self.closing or self.rte_closed:
            return False
        four['number'] += 1
        self.rte_auto = None
        self._rte_auto_begin(four['folder'], *four['plan'], saved=auto['saved'])
        if self.__dict__.get('rte_auto') is None:
            self.rte_auto = auto
            self._rte_auto_end('ended: the folder of the next direction could not be made')
        return True
    def _rte_four_turned(self, auto, four):
        # The first direction's pre-scans give this one's stage range too: its 2ω maximum is 90° back for each step to the next pad.
        pre, pads = four.get('pre'), four['wirings'][four['number']]
        if not pre:
            return
        first, turn = RTE_WIRING_CHOICES[pre['place']][0], -RTE_FOUR_TURN_DEG * (RTE_WIRING_CHOICES.index(pads) - pre['place'])
        found = rte_auto_range(pre['fit']['angle_deg'] + turn, auto['step_deg'])
        maximum = rte_wrap_deg(pre['fit']['angle_deg'] + turn)
        auto.update(pre['folders'], fit=dict(pre['fit'], angle_deg=maximum, pre_scan_of_I_plus=first, turned_deg=turn), range=found)
        self.rte_auto_data.update(maximum_deg=maximum, stage_range=found[:2], pre_scan_of=first, pre_scan_turned_deg=turn)
        self.thread_log(f"{RTE_FOUR_TAB}: I+ {pads[0]} has no pre-scan of its own: the 2ω maximum of I+ {first}, stage {pre['fit']['angle_deg']:.2f}°, turned by {turn:g}° is {maximum:.2f}°; its scans run from {found[0]:g}° to {found[1]:g}°")
    def _rte_four_own_maximum(self):
        # A direction without a pre-scan: its highest field's sweep, 360° at the pre-scan's field, says where the maximum really is.  α0 and the check use that.
        data = self.rte_auto_data
        if not data.get('pre_scan_of'):
            return
        sweeps = sorted(((rte_four_mean_field(points), points) for points in data['v2w'].values() if points), key=lambda item: -item[0])
        for field, points in sweeps:
            if field < RTE_AUTO_LINE_MIN_FIELD_OE:
                break
            try:
                own = rte_auto_maximum([p[4] for p in points], [p[1] for p in points])['angle_deg']
            except ValueError:
                continue
            off = rte_wrap_deg(own - data['maximum_deg'])
            data['own_maximum_deg'] = own
            self.thread_log(f"{RTE_FOUR_TAB}: the sweep at {field:.0f} Oe has its 2ω maximum at stage {own:.2f}°, {off:+.2f}° from the one turned from I+ {data['pre_scan_of']}" + (' (MORE THAN 45° AWAY: check the wiring and the signs)' if abs(off) > RTE_AUTO_SHIFT_MAX_DEG else ''))
            return
        self.thread_log(f"{RTE_FOUR_TAB}: no 2ω maximum from this direction's own sweeps; the one turned from I+ {data['pre_scan_of']} is kept")
    def _rte_auto_find_dl_repeat(self, auto):
        # A damping-like line with a large error (user, 2026-12-31: "automatically identifies the two magnetic field values with the
        # largest deviations from the linear fit when the fitting uncertainty of the damping-like torque is excessively large. Repeat
        # the measurements at these two field values and update the linear fit and error bars using the additional data, while
        # retaining the original measurement data."): once in a workflow, after the fields with a bad point were scanned again.  The
        # new sweeps get numbers of their own after the field sequence's, so nothing is replaced and the line has both.
        if auto.get('rescan_next'):
            return
        data, lines = self.rte_auto_data, self._rte_auto_lines()
        found = {key: lines[key] for key in ('H_DL_oe', 'H_DL_se_oe', 'xi_DL', 'xi_DL_se')}
        said = lambda values: f"ξ_DL = {values['xi_DL']:+.3f} ± {values['xi_DL_se']:.3f}, H_DL = {values['H_DL_oe']:+.2f} ± {values['H_DL_se_oe']:.2f} Oe"
        if auto.get('dl_repeat'):
            if found['xi_DL_se'] is not None:
                self.thread_log(f"Auto-SHHV: with the repeated fields {said(found)} (before {said(data['dl_repeat']['before'])})")
            return
        limit = self._rte_auto_number(self.__dict__.get('rte_auto_dl_limit'))
        if limit is None or limit < 0.0 or found['xi_DL_se'] is None or found['xi_DL_se'] <= limit:
            return
        plan = rte_outer_list_plan(auto['fields'])
        worst = [(index, off) for index, off in rte_auto_dl_worst(data['fits'], lines) if 1 <= index <= len(plan)]
        if not worst:
            return
        repeat = [dict(field_index=index, field_g=plan[index - 1], A_over_R_AHE_off_the_line=off, new_field_index=len(plan) + number) for number, (index, off) in enumerate(worst, 1)]
        data['dl_repeat'] = dict(xi_DL_error_limit=limit, fields=repeat, before=found)
        auto['dl_repeat'] = auto['rescan_next'] = tuple((field['new_field_index'], field['field_g']) for field in repeat)
        self.thread_log(f"Auto-SHHV: {said(found)}: the error is above {limit:g}. The fields farthest from the line, {' and '.join(format(field['field_g'], 'g') + ' G' for field in repeat)}, are measured once more; the first sweeps are kept")
    def _rte_auto_repeat_of(self) -> dict:       # the number of a repeated sweep -> that of the first one at its field
        return {field['new_field_index']: field['field_index'] for field in ((self.__dict__.get('rte_auto_data') or {}).get('dl_repeat') or {}).get('fields', ())}
    def _rte_auto_sweeps_left(self, auto) -> float:
        # In 360° sweeps, all the same length: a direction has two pre-scans (4I: the first one only), its fields and the 1ω scan.
        four, fields, share = self.__dict__.get('rte_four'), auto['fields_count'], auto.get('share', 0.0)
        later = (len(four['wirings']) - four['number'] - 1) * (fields + 1) if four else 0
        if auto['step'] == 0:
            return later + fields + 1 + (0 if auto.get('range') else 2)
        if auto['step'] == 1:
            return later + fields + 1 + (1 if auto.get('pass') == 2 else 2) - share
        return later + (len(auto.get('rescan') or ()) or fields) * (1.0 - share) + 1 if auto['step'] == 2 else later + 1.0 - share
    def _rte_auto_show_left(self, ended):
        shown, auto, clock = self.__dict__.get('rte_auto_left'), self.__dict__.get('rte_auto'), self.__dict__.get('rte_auto_clock')
        if shown is None:
            return
        running = auto and clock and not ended and auto.get('kind') != 'switch'
        shown.set(f"Whole remaining: {rte_auto_left_text(rte_auto_left_s(clock, self._rte_auto_sweeps_left(auto), time.monotonic()))}" if running else '')
    def _rte_four_show(self, said, ended):
        # The status line and the bar count all the chosen directions; the three steps are the present direction's.
        four = self.__dict__.get('rte_four')
        if not four:
            return
        own, count = said.get('own') or said, len(four['wirings'])
        number, data, auto = four['number'], self.__dict__.get('rte_auto_data') or {}, self.__dict__.get('rte_auto')
        whole = 1.0 if ended == 'completed' or not auto else min(1.0, max(0.0, 1.0 - self._rte_auto_sweeps_left(auto) / (count * (len(four['plan'][2]) + 1) + 2)))
        if number and four.get('pre'):
            first = RTE_WIRING_CHOICES[four['pre']['place']][0]
            taken = f"from I+ {first}, turned by {data.get('pre_scan_turned_deg', 0.0):g}°"
            own = dict(own, values=('done', *own['values'][1:]), details=(taken, *own['details'][1:]), states=('done', *own['states'][1:]))
            self.rte_auto_value_vars[0].set('done')
            self.rte_auto_detail_vars[0].set(taken)
            self.rte_auto_value_labels[0].configure(foreground=RTE_AUTO_STATE_COLOURS['done'])
        if ended == 'completed':
            now = f"Finished: I+ {', '.join(pads[0] for pads in four['wirings'])} and the summary are saved"
        else:
            now = 'setting the wiring on the 3706A' if not ended and not (self.__dict__.get('rte_auto') or {}).get('step') else self.rte_auto_now.get()
            now = f"I+ {four['wirings'][four['number']][0]} ({four['number'] + 1} of {count}): {now}"
        self.rte_auto_parts = dict(own, own=own, now=now, whole=whole, whole_text=f'{100 * whole:.0f} %' + (', ended' if ended and ended != 'completed' else ''))
        self.rte_auto_now.set(now)
        self.rte_auto_whole.set(self.rte_auto_parts['whole_text'])
        self.rte_auto_bar.configure(value=100 * whole)
    def _rte_four_each(self, work, every=None):
        shown = self.__dict__.get('rte_auto_data')
        try:
            for data in (self.__dict__.get('rte_four_results') or ()) if every is None else every:
                self.rte_auto_data = data
                work(data)
        finally:
            self.rte_auto_data = shown
    def _rte_four_refit(self):
        def again(_data):
            self._rte_auto_fit_fields()
            self._rte_auto_fit_rphe()
        self._rte_four_each(again)
    def _rte_four_values(self) -> list:
        found = []
        def one(data):
            lines, fits = self._rte_auto_lines(), data.get('fits') or []
            current = sum(fit['current_ma'] for fit in fits) / len(fits) if fits else None
            found.append(dict(dict(zip(('I_plus', 'I_minus', 'V_plus', 'V_minus'), data['pads'])), folder=data['folder'], alpha0_deg=self._rte_auto_alpha0(), alpha0_warning=self._rte_auto_alpha0_warning() or None,
                              current_2w_rms_ma=current, dl_repeat=data.get('dl_repeat'), R_PHE_ohm=data.get('rphe_ohm'), R_PHE_of_I_plus=data['pads'][0], **{key: lines[key] for key in ('H_DL_oe', 'H_DL_se_oe', 'xi_DL', 'xi_DL_se', 'H_FL_plus_Oe_oe', 'H_FL_plus_Oe_se_oe')},
                              **rte_four_z(fits, data.get('rphe_ohm'), current, self._rte_auto_number(self.rte_auto_ms), self._rte_auto_number(self.rte_auto_py), **self._rte_auto_stack_numbers())))
        self._rte_four_each(one)
        return found
    def _rte_four_save(self, four):
        path = Path(four['folder']) / f"AutoSHHV-4I_{four['stamp']}.json"
        summary = dict(program=f'Transport_RT_Switch_box, {RTE_FOUR_TAB}', sample=self.rte_auto_sample.get(), complete=len(four['results']) == len(four['wirings']), directions_chosen=[pads[0] for pads in four['wirings']],
                       damping_like='xi_DL from A / R_AHE against 1 / (H_k + H), slope H_DL / 2, free intercept', unconventional='xi_z (spins along z) from C / R_PHE against 1 / H, slope H_DLz, free intercept',
                       line_min_field_oe=RTE_AUTO_LINE_MIN_FIELD_OE, R_AHE_ohm=self._rte_auto_number(self.rte_auto_rahe), mu0Hk_oe=self._rte_auto_number(self.rte_auto_hk), Py_mu0Ms_T=self._rte_auto_number(self.rte_auto_ms),
                       Py_thickness_nm=self._rte_auto_number(self.rte_auto_py), Jc_inputs=self._rte_auto_stack_numbers(), directions=self._rte_four_values())
        path.write_text(json.dumps(summary, indent=1), encoding='utf-8')
        self.thread_log(f"{RTE_FOUR_TAB}: {len(four['results'])} of {len(four['wirings'])} directions done; summary saved in {path}")
    def _rte_four_draw(self):
        if not self._rte_four_shown() or self.__dict__.get('rte_four_canvases') is None:
            return
        values, results = self._rte_four_values(), self.__dict__.get('rte_four_results') or ()
        shown = next((RTE_WIRING_CHOICES.index(data['pads']) for data in results if data is self.__dict__.get('rte_auto_data')), None)
        warning = rte_four_alpha0_warning(values)
        for canvas, (_title, key, name, digits) in zip(self.rte_four_canvases, RTE_FOUR_PLOTS):
            rte_four_draw_plot(canvas, {rte_four_place(value): (value[key], value[key + '_se']) for value in values}, name, digits, self._draw_plot_grid, warning, shown)
    def _rte_four_pick(self, event):       # a click on a direction in a summary plot: the other plots show it
        left, right = RTE_FOUR_MARGINS[:2]
        index = int((event.x - left) / max(1, self.rte_four_canvases[0].winfo_width() - left - right) * len(RTE_WIRING_CHOICES)) if event.x >= left else -1
        picked = [data for place, data in self._rte_four_directions() if place == index]
        if picked:
            self.rte_four_view = picked[0]
            self._rte_auto_redraw()
    # The V_2ω, V_ω, damping-like and field-like plots have all the directions at once (user, 2026-12-31: "this UI direct show all four
    # current direction results"); a click on one of them goes through the single directions and back to all ("add a click next current
    # direction function to this four UI like single-field fit pls.").  rte_four_view is the clicked direction's data; the data being
    # measured, rte_auto_data, is changed only while a picture is drawn, so this can be used during a run.
    def _rte_four_directions(self) -> list:     # (place, data) in the order measured, the running direction's last
        found, now = list(self.__dict__.get('rte_four_results') or ()), self.__dict__.get('rte_auto_data')
        if now is not None and not any(now is data for data in found):
            found.append(now)
        return [(rte_four_data_place(data), data) for data in found]
    def _rte_four_viewed(self):     # the clicked direction's data, None: all are shown
        view = self.__dict__.get('rte_four_view') if self._rte_four_shown() else None
        return next((data for _place, data in self._rte_four_directions() if data is view), None) if view is not None else None
    def _rte_four_next_view(self):
        if not self._rte_four_shown():
            return
        every, viewed = [data for _place, data in self._rte_four_directions()], self._rte_four_viewed()
        after = next((number for number, data in enumerate(every) if data is viewed), -1) + 1
        self.rte_four_view = every[after] if after < len(every) else None
        self._rte_auto_redraw()
    def _rte_auto_redraw(self) -> None:        # around the inherited one, _rte_auto_redraw_one (REPLACE)
        if not self._rte_four_shown():
            self._rte_auto_redraw_one(None)
            return
        now, every, viewed = self.__dict__.get('rte_auto_data'), self._rte_four_directions(), self._rte_four_viewed()
        if viewed is not None:
            self.rte_auto_data = viewed
        try:
            self._rte_auto_redraw_one(every)
            self._rte_four_hints(every, viewed)
        finally:
            self.rte_auto_data = now
    def _rte_four_fields(self, every) -> list:      # one colour for a field in every direction
        return [round(rte_four_mean_field(points), -2) for _place, data in every or () for points in data['v2w'].values() if points]
    def _rte_four_draw_every(self, canvases, every, field_colors):
        usual, ranges = tuple(sorted(float(v) for v in RTE_AUTO_PRE_RANGE)), {place: data.get('stage_range') for place, data in every}
        sweeps = {}
        for place, data in every:
            curves = [(field_colors.get(round(rte_four_mean_field(points), -2)), [(p[4], p[1]) for p in points]) for points in data['v2w'].values() if points]
            before = data.get('pre2') or data.get('pre')
            sweeps[place] = (ranges[place] or usual, curves or ([(PPMS_METER_COLORS['830_a'], list(before))] if before else []))
        rte_four_draw_sweeps(canvases[0], sweeps, self._draw_plot_grid)
        one_w = {f'I+ {RTE_WIRING_CHOICES[place][0]}': (place, [(p[4], p[1]) for p in data['v1w']]) for place, data in every if data.get('v1w')}
        spans = [ranges[place] or usual for place, _points in one_w.values()] or [usual]
        self._draw_nonlocal_series(canvases[1], {name: points for name, (_place, points) in one_w.items()}, 'Stage angle (°)', 'X voltage', 'Waiting for the 1ω scans', markers=True, marker_radius=1.5, auto_voltage_unit=True,
                                   show_legend=False, series_colors={name: RTE_FOUR_COLORS[place] for name, (place, _points) in one_w.items()}, angle_x_range=(min(low for low, _high in spans), max(high for _low, high in spans)))
        points, slopes, said = {'dl': [], 'fl': []}, {'dl': [], 'fl': []}, {'dl': {}, 'fl': {}}
        def one(data):
            lines, place = self._rte_auto_lines(), rte_four_data_place(data)
            fits = [fit for fit in data.get('fits') or () if fit['field_oe'] > 0.0]
            for kind, value in (('dl', 'H_DL_oe'), ('fl', 'H_FL_plus_Oe_oe')):
                if kind == 'fl' and not data.get('rphe_ohm'):       # B is over R_PHE: after the direction's 1ω scan
                    continue
                points[kind] += [(x, y * 1e3, keep, RTE_FOUR_COLORS[place], 'repeat_of_field_index' in fit) for (x, y, keep), fit in zip(lines[kind + '_points'], fits)]
                if lines[kind + '_line']:
                    slopes[kind].append((*(1e3 * number for number in lines[kind + '_line']), RTE_FOUR_COLORS[place]))
                if lines[value] is not None:
                    said[kind][place] = lines[value]
        self._rte_four_each(one, [data for _place, data in every])
        for canvas, kind, x_label, y_label, name, digits, fixed in ((canvases[2], 'dl', '1/(μ0H_k + μ0H) (1/T)', 'A (10⁻³)', 'H_DL (Oe):', 2, dict(y_span=RTE_AUTO_DL_Y_SPAN, y_tick=RTE_AUTO_DL_Y_TICK)),
                                                                   (canvases[3], 'fl', '1/μ0H (1/T)', 'B (10⁻³)', 'H_FL + H_Oe (Oe):', 3, {})):
            rte_auto_draw_line_plot(canvas, points[kind], None, x_label, y_label, '', self._draw_plot_grid, more_lines=slopes[kind], **fixed)
            rte_four_draw_values(canvas, name, {place: f'{value:+.{digits}f}' for place, value in said[kind].items()})
    def _rte_four_hints(self, every, viewed):
        names = {place: f'I+ {RTE_WIRING_CHOICES[place][0]} → I- {RTE_WIRING_CHOICES[place][1]}' for place, _data in every}
        shown = next((place for place, data in every if data is self.__dict__.get('rte_auto_data')), None)
        after = next((number for number, (_place, data) in enumerate(every) if data is viewed), -1) + 1
        hint = '' if not every else f"click: {names[every[after][0]] if after < len(every) else 'all directions'}"
        places = list(names) if viewed is None else [shown]
        for index, canvas in enumerate(self.rte_auto_canvases):
            rte_four_draw_hint(canvas, () if index == 0 and viewed is None else places, hint)      # the four small plots name themselves
        if shown is not None:
            rte_four_draw_hint(self.rte_auto_fit_canvases[0], (), names[shown], RTE_FOUR_COLORS[shown])
    def _rte_build_matrix_rows(self, instruments):
"""),
)

RTE_ONE_MARGINS = (86, 24, 26, 44)       # left, right, top, bottom of every plot on Auto-SHHV-1I
RTE_FOUR_MARGINS = (86, 24, 26, 66)      # ... on Auto-SHHV-4I: the directions' values are under their axis


def rte_canvas_margins(canvas, usual) -> tuple:
    """The margins given to this canvas, else the plot's usual ones."""
    margins = getattr(canvas, "rte_margins", None)
    return margins if isinstance(margins, tuple) else usual


def rte_canvas_drawable(canvas) -> bool:
    """False for the tests' stand-ins and for a canvas not on the screen yet."""
    return callable(getattr(canvas, "create_line", None)) and min(canvas.winfo_width(), canvas.winfo_height()) > 1


def rte_wrap_deg(angle) -> float:
    """The angle in [-180, 180)."""
    return (angle + 180.0) % 360.0 - 180.0


def rte_four_z(fits, rphe_ohm, current_ma, ms_t=None, py_nm=None, **stack) -> dict:
    """The unconventional torque of one direction: C / R_PHE = H_DLz / H + constant (the analysis scripts' shhv_hdlz_limit.py: a
    torque grows as 1/H, the thermal, wiring and instrument parts do not), the same fields, line, errors and ξ per Oe as the
    damping-like one's: rte_auto_lines with C for A, R_PHE for R_AHE and no H_k; its H_DL is twice the slope, H_DLz the slope."""
    lines = rte_auto_lines([dict(fit, A=fit["C"], A_se=fit["C_se"]) for fit in fits], rphe_ohm, 0.0, None, current_ma, ms_t, py_nm, **stack)
    return {new: None if lines[old] is None else lines[old] / 2.0 for new, old in (("H_DLz_oe", "H_DL_oe"), ("H_DLz_se_oe", "H_DL_se_oe"), ("xi_z", "xi_DL"), ("xi_z_se", "xi_DL_se"))}


def rte_auto_dl_worst(fits, lines, count=RTE_AUTO_DL_REPEAT_FIELDS) -> list:
    """The ``count`` fields farthest from the damping-like line, (field_index, A / R_AHE off the line), in the order measured; of the
    fields the line uses only.  [] where a line through them says nothing about its points (fewer than three)."""
    if not lines["dl_line"]:
        return []
    slope, intercept = lines["dl_line"]
    off = [(fit["field_index"], y - slope * x - intercept) for (x, y, keep), fit in zip(lines["dl_points"], [fit for fit in fits if fit["field_oe"] > 0.0]) if keep]
    return sorted(sorted(off, key=lambda item: -abs(item[1]))[:count]) if len(off) >= 3 else []


def rte_auto_left_s(clock, left, now) -> float:
    """The seconds the ``left`` sweeps take (user, 2026-12-31: "add a whole remaining time to here row pls."): at the time per sweep
    measured since the start; before one whole sweep is done, partly at the start window's estimate.  A field scanned again adds
    sweeps, which do not count as undone work."""
    if clock["left"] is not None:
        clock["done"] += max(0.0, clock["left"] - left)
    clock["left"] = left
    guess = max(0.0, 1.0 - clock["done"])
    return left * (now - clock["start"] + guess * clock["sweep_s"]) / (clock["done"] + guess)


def rte_auto_left_text(seconds) -> str:
    minutes = math.ceil(seconds / 60.0)
    return f"{minutes // 60} h {minutes % 60:02d} min" if minutes >= 60 else f"{minutes} min"


def rte_four_alpha0(typed, turn_deg) -> float:
    """The typed Fit α0 (that of I+ 11) turned to a direction's own, in (-180, 180]."""
    return typed if not turn_deg else 180.0 - (180.0 - typed - turn_deg) % 360.0


def rte_four_data_place(data) -> int:
    """The place among the four of a direction's measured data."""
    return round((data.get("turn_deg") or 0.0) / RTE_FOUR_TURN_DEG)


def rte_four_mean_field(points) -> float:
    return sum(p[3] for p in points) / len(points)


def rte_four_place(value) -> int:
    """A direction's place among the four, whichever were measured."""
    return [pads[0] for pads in RTE_WIRING_CHOICES].index(value["I_plus"])


def rte_four_alpha0_warning(values) -> str:
    """What to say when the directions' α0 are not 90° apart, or one does not suit its scans; else ""."""
    if any(abs(rte_wrap_deg(value["alpha0_deg"] - values[0]["alpha0_deg"] - RTE_FOUR_TURN_DEG * (rte_four_place(value) - rte_four_place(values[0])))) > 1.0 for value in values):
        return "CHECK Fit α0, not in 90° steps: " + ", ".join(f"{value['alpha0_deg']:g}°" for value in values)
    wrong = [value["I_plus"] for value in values if value["alpha0_warning"]]
    return f"CHECK Fit α0 of I+ {', '.join(wrong)}" if wrong else ""


def rte_four_draw_hint(canvas, places, hint, color="#5f6670") -> None:
    """Over the axes the directions' names in their colours, under the axis' name what a click does."""
    if not rte_canvas_drawable(canvas):
        return
    left, right, top, bottom = RTE_FOUR_MARGINS
    plot_width, height = max(1, canvas.winfo_width() - left - right), canvas.winfo_height()
    for place in places:
        canvas.create_text(left + (place if len(places) > 1 else 0) * plot_width / len(RTE_WIRING_CHOICES), top - 13, text=" → ".join(RTE_WIRING_CHOICES[place][:2]), fill=RTE_FOUR_COLORS[place], anchor="w")
    if hint:
        canvas.create_text(left + plot_width / 2, height - bottom + 54, text=hint, fill=color)


def rte_four_draw_values(canvas, name, values) -> None:
    """In the axes' first line one number per direction, {place: text}, in the directions' colours."""
    if not values or not rte_canvas_drawable(canvas):
        return
    left, right, top, _bottom = RTE_FOUR_MARGINS
    plot_width = max(1, canvas.winfo_width() - left - right)
    rte_draw_subscript_text(canvas, left + 8, top + 10, name, anchor="w")
    for place, text in values.items():
        canvas.create_text(left + plot_width * (0.36 + 0.16 * place), top + 10, text=text, fill=RTE_FOUR_COLORS[place], anchor="w")


def rte_four_draw_sweeps(canvas, sweeps, grid) -> None:
    """The four directions' V_2ω against the stage angle in four small plots, {place: (stage range, [(colour, [(stage, V)])])}.  Each has
    its own range and voltage axis (the offsets differ); together they are as large as the other plots' axes."""
    if not rte_canvas_drawable(canvas):
        return
    canvas.delete("all")
    width, height = canvas.winfo_width(), canvas.winfo_height()
    left, right, top, bottom = RTE_FOUR_MARGINS
    gap_x, gap_y = 62, 44
    plot_width, plot_height = max(1, (width - left - right - gap_x) / 2), max(1, (height - top - bottom - gap_y) / 2)
    every = [abs(value) for _axis, curves in sweeps.values() for _color, points in curves for _stage, value in points]
    unit, factor = ("nV", 1e9) if every and max(every) < 1e-6 else ("µV", 1e6)
    canvas.create_text(16, top + (height - top - bottom) / 2, text=f"Y voltage ({unit})", angle=90)
    canvas.create_text(left + (width - left - right) / 2, height - bottom + 32, text="Stage angle (°)")
    for place, pads in enumerate(RTE_WIRING_CHOICES):
        x0, y0 = left + (place % 2) * (plot_width + gap_x), top + (place // 2) * (plot_height + gap_y)
        grid(canvas, x0, y0, plot_width, plot_height)
        canvas.create_rectangle(x0, y0, x0 + plot_width, y0 + plot_height, outline="#444444")
        canvas.create_text(x0, y0 - 13, text=f"{pads[0]} → {pads[1]}", fill=RTE_FOUR_COLORS[place], anchor="w")
        axis, curves = sweeps.get(place) or (None, [])
        if not curves:
            canvas.create_text(x0 + plot_width / 2, y0 + plot_height / 2, text="not measured", fill="#666666")
            continue
        stages, volts = [stage for _color, points in curves for stage, _value in points], [value * factor for _color, points in curves for _stage, value in points]
        x_min, x_max, x_ticks, x_step = angle_axis_ticks(min([*axis, *stages]), max([*axis, *stages]))
        y_min, y_max, y_ticks, y_step = nice_linear_ticks(min(volts), max(volts), 3)
        to_x = lambda stage: x0 + (stage - x_min) / (x_max - x_min) * plot_width
        to_y = lambda value: y0 + (y_max - value * factor) / (y_max - y_min) * plot_height
        for value in x_ticks:
            canvas.create_line(to_x(value), y0 + plot_height, to_x(value), y0 + plot_height + 4)
            canvas.create_text(to_x(value), y0 + plot_height + 14, text=format_nice_tick(value, x_step))
        for value in y_ticks:
            canvas.create_line(x0 - 4, to_y(value / factor), x0, to_y(value / factor))
            canvas.create_text(x0 - 7, to_y(value / factor), text=format_nice_tick(value, y_step), anchor="e")
        for color, points in curves:
            if len(points) > 1:
                canvas.create_line(*(at for stage, value in points for at in (to_x(stage), to_y(value))), fill=color or "#1976a3")


def rte_four_draw_plot(canvas, values, name, digits, grid, warning="", shown=None) -> None:
    """One efficiency, {place: (value, standard error)}; the four directions' places are always there, one not measured is empty."""
    if not rte_canvas_drawable(canvas):
        return
    canvas.delete("all")
    width, height = canvas.winfo_width(), canvas.winfo_height()
    left, right, top, bottom = RTE_FOUR_MARGINS
    plot_width, plot_height = max(1, width - left - right), max(1, height - top - bottom)
    grid(canvas, left, top, plot_width, plot_height)
    canvas.create_rectangle(left, top, left + plot_width, top + plot_height, outline="#444444")
    rte_draw_subscript_text(canvas, left + plot_width / 2, top + plot_height + 56, "Current direction (I+ → I-)")
    rte_draw_subscript_text(canvas, 6, top + plot_height / 2, name, anchor="w")
    to_x = lambda index: left + (index + 0.5) * plot_width / len(RTE_WIRING_CHOICES)
    for index, pads in enumerate(RTE_WIRING_CHOICES):
        canvas.create_text(to_x(index), top + plot_height + 13, text=f"{pads[0]} → {pads[1]}")
    if warning:
        canvas.create_text(left, 12, text=warning, fill="#c00000", anchor="w")
    points = [(index, value, error or 0.0) for index, (value, error) in values.items() if value is not None]
    for index, (value, _error) in values.items():
        if value is None:
            canvas.create_text(to_x(index), top + plot_height + 27, text="no fit", fill="#666666")
    if not points:
        if not values:
            canvas.create_text(left + plot_width / 2, top + plot_height / 2, text="A point after each direction", fill="#666666")
        return
    y_min, y_max, y_ticks, y_step = nice_linear_ticks(min(0.0, *(value - error for _index, value, error in points)), max(0.0, *(value + error for _index, value, error in points)))
    to_y = lambda value: top + (y_max - value) / (y_max - y_min) * plot_height
    for value in y_ticks:
        canvas.create_line(left - 4, to_y(value), left, to_y(value))
        canvas.create_text(left - 7, to_y(value), text=format_nice_tick(value, y_step), anchor="e")
    canvas.create_line(left, to_y(0.0), left + plot_width, to_y(0.0), fill="#888888", dash=(4, 3))
    for index, value, error in points:
        x, high, low = to_x(index), to_y(value + error), to_y(value - error)
        color = RTE_FOUR_COLORS[index]
        canvas.create_line(x, high, x, low, fill=color, width=2)
        for y in (high, low):
            canvas.create_line(x - 5, y, x + 5, y, fill=color, width=2)
        canvas.create_oval(x - 5, to_y(value) - 5, x + 5, to_y(value) + 5, fill=color, outline=color)
        if index == shown:
            canvas.create_oval(x - 9, to_y(value) - 9, x + 9, to_y(value) + 9, outline="#d32f2f", width=2)
        canvas.create_text(x, top + plot_height + 27, text=f"{value:+.{digits}f}")
        canvas.create_text(x, top + plot_height + 41, text=f"± {error:.{digits}f}", fill="#5f6670")


REPLACE = {
    '"Transport_RT.py"': '"Transport_RT_Switch_box.py"',
    "'NH.ProfChen.TransportRT'": "'NH.ProfChen.TransportRTSwitchBox'",
    'APPLICATION_ICON_BASENAME = "Transport_RT"': 'APPLICATION_ICON_BASENAME = "Transport_RT_Switch_box"',
    "Transport_RT_log_": "Transport_RT_Switch_box_log_",
    'program=f"Transport_RT, ': 'program=f"Transport_RT_Switch_box, ',
    # The pads and their columns.
    "not 1 <= int(text) <= K3706_COLUMNS:": "int(text) not in K3706_COLUMN_OF_PAD:",
    "is not a pad number from 1 to {K3706_COLUMNS}'": "is not a pad number from {min(K3706_COLUMN_OF_PAD)} to {max(K3706_COLUMN_OF_PAD)}'",
    "        rows = {row: name for name, row in K3706_LINES}\n":
        "        rows = {row: name for name, row in K3706_LINES}\n        pad_of = {column: pad for pad, column in K3706_COLUMN_OF_PAD.items()}\n",
    "row in rows and 1 <= column <= K3706_COLUMNS:\n                found[rows[row]].append(column)": "row in rows and column in pad_of:\n                found[rows[row]].append(pad_of[column])",
    "{row}{pads[name]:02d}": "{row}{K3706_COLUMN_OF_PAD[pads[name]]:02d}",
    # The tab, left of the measurements' tabs.
    "        for name in RTE_MEASUREMENTS:\n            if name == RTE_DEFAULT_MEASUREMENT:\n                self.notebook.add(":
        "        self.rte_wiring_tab = ttk.Frame(self.notebook)\n        self.notebook.add(self.rte_wiring_tab, text=RTE_WIRING_TAB)\n"
        "        for name in RTE_MEASUREMENTS:\n            if name == RTE_DEFAULT_MEASUREMENT:\n                self.notebook.add(",
    "        self.rte_panel = RTEPanel(self, self.rte_panel_tab)\n        self.notebook.select(self.rte_panel_tab)\n":
        "        self.rte_panel = RTEPanel(self, self.rte_panel_tab)\n        self.rte_panel._rte_wiring_build(self.rte_wiring_tab)\n        self.notebook.select(self.rte_wiring_tab)\n",
    "        wanted = self.notebook.index(shown)\n        held = self.notebook.index(self.rte_panel_tab)\n":
        "        first = self.notebook.index(self.rte_wiring_tab) + 1\n        wanted = self.notebook.index(shown) - first\n        held = self.notebook.index(self.rte_panel_tab) - first\n",
    "            self.notebook.insert(wanted, self.rte_panel_tab)\n            self.notebook.insert(held, shown)\n":
        "            self.notebook.insert(first + wanted, self.rte_panel_tab)\n            self.notebook.insert(first + held, shown)\n",
    "                self.notebook.tab(index, text=name)\n": "                self.notebook.tab(first + index, text=name)\n",
    # What was applied, from the 3706A's own report.
    "            closed = any(result[0].values()) or bool(result[1])\n": "            self._rte_wiring_note(*result, applied=False)\n            closed = any(result[0].values()) or bool(result[1])\n",
    "        def disconnected(_result):\n            self.rte_connections['matrix'].set('Not connected')\n":
        "        def disconnected(_result):\n            self.rte_connections['matrix'].set('Not connected')\n            self._rte_wiring_note(None, (), applied=False)\n",
    "            self._rte_matrix_sources_off()\n            matrix.apply(pads)\n":
        "            self._rte_matrix_sources_off()\n            self.rte_wiring = self.rte_wiring_closed = None      # not known until it is read back\n            matrix.apply(pads)\n",
    "            self._rte_matrix_show_pads(result[0])\n            self.thread_log(f'{self.ppms_page_name} {matrix.label}: {self._rte_matrix_text(*result)} (as the 3706A reports)')\n":
        "            self._rte_matrix_show_pads(result[0])\n            self._rte_wiring_note(*result, applied=True)\n"
        "            self.thread_log(f'{self.ppms_page_name} {matrix.label}: {self._rte_matrix_text(*result)} (as the 3706A reports)')\n",
    "            self.rte_connections['matrix'].set('Not confirmed')\n": "            self.rte_connections['matrix'].set('Not confirmed')\n            self._rte_wiring_show()\n",
    "Set the pads with Apply pads, or disconnect the 3706A if the sample is wired without it.": "Choose the wiring in the Wiring tab and press Apply wiring.",
    # The gate: at the three starts, and in the scan itself.
    "            self._require_ppms_control_ready()\n            newmark = self.rte_controllers.get('newmark')\n":
        "            self._require_ppms_control_ready()\n            self._rte_wiring_check()\n            newmark = self.rte_controllers.get('newmark')\n",
    "            self._require_ppms_control_ready()\n            if self.ppms_field_scan_running or self.__dict__.get('rte_auto'):\n                raise RuntimeError('A scan is running')\n":
        "            self._require_ppms_control_ready()\n            if self.ppms_field_scan_running or self.__dict__.get('rte_auto'):\n                raise RuntimeError('A scan is running')\n            self._rte_wiring_check()\n",
    "            self._rte_log('matrix_read', connected=False)\n            self._rte_log_check()\n":
        "            self._rte_log('matrix_read', connected=False)\n            self._rte_log_check()\n"
        "            if RTE_WIRING_REQUIRED:\n                raise RuntimeError(f'{self.ppms_page_name} {mode} scan not run: the 3706A is not connected')\n",
    "            self._rte_log('matrix_read', connected=True, error=str(error))\n            self._rte_log_check()\n":
        "            self._rte_log('matrix_read', connected=True, error=str(error))\n            self._rte_log_check()\n"
        "            if RTE_WIRING_REQUIRED:\n                raise RuntimeError(f'{self.ppms_page_name} {mode} scan not run: the 3706A pads could not be read ({error})') from error\n",
    "                   f\"other channels are closed too ({', '.join(extra)})\" if extra else None)\n":
        "                   f\"other channels are closed too ({', '.join(extra)})\" if extra else\n"
        "                   'its pads are not the applied wiring' if RTE_WIRING_REQUIRED and {name: '+'.join(str(pad) for pad in pads) for name, pads in found.items()} != self.__dict__.get('rte_wiring') else None)\n",
    # The two Auto-SHHV tabs.
    '    "Auto-SHHV": ("Angle+Field", "Single-Angle", "Angle+Current"),\n': '    "Auto-SHHV-1I": ("Angle+Field", "Single-Angle", "Angle+Current"),\n    "Auto-SHHV-4I": ("Angle+Field", "Single-Angle", "Angle+Current"),\n',
    '    "Auto-SHHV": dict(settle_s={scan: "1" for scan in ("Angle+Field", "Single-Angle", "Angle+Current")}, acquire_s={scan: "3" for scan in ("Angle+Field", "Single-Angle", "Angle+Current")}),\n':
        '    "Auto-SHHV-1I": dict(settle_s={scan: "1" for scan in ("Angle+Field", "Single-Angle", "Angle+Current")}, acquire_s={scan: "3" for scan in ("Angle+Field", "Single-Angle", "Angle+Current")}),\n'
        '    "Auto-SHHV-4I": dict(settle_s={scan: "1" for scan in ("Angle+Field", "Single-Angle", "Angle+Current")}, acquire_s={scan: "3" for scan in ("Angle+Field", "Single-Angle", "Angle+Current")}),\n',
    "        shown = state.get('rte_measurement') if state.get('rte_measurement') in panels else ''\n":
        "        self._rte_four_tab(state.get('rte_measurement'))\n        tab = RTE_AUTO_TABS[0] if state.get('rte_measurement') in RTE_AUTO_TABS else state.get('rte_measurement')\n        shown = tab if tab in panels else ''\n",
    "        self.rte_auto_plot_frame = frame\n": "        self._rte_four_build(frame, top)\n        self.rte_auto_plot_frame = frame\n        self._rte_four_even()\n",
    # Every plot of the two tabs with the same margins (_rte_four_even).
    "            frame.columnconfigure(column, weight=1, uniform='rte_auto_plots')\n": "            frame.columnconfigure(column, weight=1)\n",
    "        hide_x_labels = getattr(canvas, \"ppms_hide_x_labels\", False) is True\n": "        left, right, top, bottom = rte_canvas_margins(canvas, (left, right, top, bottom))\n        hide_x_labels = getattr(canvas, \"ppms_hide_x_labels\", False) is True\n",
    "            canvas.create_text(left + plot_width / 2, height - 10, text=x_label)\n":
        "            canvas.create_text(left + plot_width / 2, top + plot_height + 32 if isinstance(getattr(canvas, 'rte_margins', None), tuple) else height - 10, text=x_label)\n",
    "    top, bottom, left, bar = 14, 44, 2, 12       # the plot's own top and bottom\n": "    (_left, _right, top, bottom), left, bar = rte_canvas_margins(canvas, (86, 24, 14, 44)), 2, 12       # the plot's own top and bottom\n",
    "    left, right, top, bottom = 86, 24, 14, 44\n": "    left, right, top, bottom = rte_canvas_margins(canvas, (86, 24, 14, 44))\n",
    "    rte_draw_subscript_text(canvas, left + plot_width / 2, height - 12, x_label)\n": "    rte_draw_subscript_text(canvas, left + plot_width / 2, top + plot_height + 32, x_label)\n",
    "    left, right, top, bottom = 70, 20, 32, 44\n": "    left, right, top, bottom = rte_canvas_margins(canvas, (70, 20, 32, 44))\n",
    "    canvas.create_text(left + plot_width / 2, height - 12, text=\"Stage angle (°)\")\n": "    canvas.create_text(left + plot_width / 2, top + plot_height + 32, text=\"Stage angle (°)\")\n",
    # Its own start: four times the time, the wiring said, and the cross's folder with All-I in it.
    "    def _rte_auto_start(self):\n": "    def _rte_auto_start(self):\n        four = self._rte_four_shown()\n        wirings = self._rte_four_chosen() if four else ()\n",
    "        sweeps = (len(fields) + 3) * loops * trips": "        sweeps = ((len(wirings) if four else 1) * (len(fields) + 1) + 2) * loops * trips",
    "            messagebox.showerror('Auto-SHHV', str(error), parent=self.root)\n            return\n        least_text": "            messagebox.showerror(self.rte_measurement, str(error), parent=self.root)\n            return\n        least_text",
    "        if not self._ask_scan_start('Auto-SHHV', question,":
        "        if four:\n"
        "            pads = ', '.join(pads[0] for pads in wirings)\n"
        "            question = (f'{RTE_FOUR_TAB} runs the Auto-SHHV workflow below for each current direction, I+ on pad {pads}. The pre-scan (1.) is run for I+ {wirings[0][0]} only; the others have its stage range turned by {-RTE_FOUR_TURN_DEG:g}° for each step to the next pad. Before each one the program itself sets the pads on the 3706A, with the 6221 output read as off, and reads them back. '\n"
        "                        f'A typed Fit α0 is that of I+ {RTE_WIRING_CHOICES[0][0]}; each step to the next pad adds {RTE_FOUR_TURN_DEG:g}°. All is saved in the folder {RTE_FOUR_FOLDER} inside the folder chosen next: a folder for each direction, such as 11I+, and one summary file. '\n"
        "                        'A direction that does not end well ends the whole run; the directions done are kept.\\n\\n') + question\n"
        "            warning = f'The Auto-SHHV workflow is run for I+ on pad {pads}, the pre-scan for I+ {wirings[0][0]} only; the program itself changes the wiring on the 3706A between them, with the 6221 output off.\\n\\n' + warning\n"
        "        if not self._ask_scan_start(self.rte_measurement, question,",
    "title='Auto-SHHV: folder to make the AutoSHHV_<date>_<time> folder in')\n        if not folder:\n            return\n":
        "title=f'{RTE_FOUR_TAB}: the folder of the cross ({RTE_FOUR_FOLDER} is made in it)' if four else f'{self.rte_measurement}: folder to make the AutoSHHV_<date>_<time> folder in')\n        if not folder:\n            return\n"
        "        if four and Path(folder).name != RTE_FOUR_FOLDER:\n            folder = str(Path(folder) / RTE_FOUR_FOLDER)\n"
        "        plan = (step, fields_text, fields, current_text, current_1w)\n"
        "        self.rte_four = dict(number=0, wirings=wirings, folder=folder, plan=plan, results=[], stamp=time.strftime('%Y%m%d_%H%M%S')) if four else None\n"
        "        if four:\n            self.rte_four_results = self.rte_four['results']\n"
        "        self.rte_auto_clock = dict(start=time.monotonic(), left=None, done=0.0, sweep_s=least_s * loops * trips / sweeps)\n"
        "        self._rte_auto_begin(folder, *plan)\n"
        "        if self.__dict__.get('rte_auto') is None:\n            self.rte_four = None\n"
        "    def _rte_auto_begin(self, folder, step, fields_text, fields, current_text, current_1w, saved=None):\n"
        "        four = self.__dict__.get('rte_four')\n"
        "        if four:\n            folder = Path(folder) / f\"{four['wirings'][four['number']][0]}I+\"\n",
    "saved=[variable.get() for variable in self._rte_auto_boxes()], launching=False)\n        self.rte_auto_data = dict(pre=[], pre2=[], v2w={}, v1w=[], fits=[], rphe_ohm=None)\n":
        "saved=saved or [variable.get() for variable in self._rte_auto_boxes()], launching=False)\n        self.rte_auto_data = dict(pre=[], pre2=[], v2w={}, v1w=[], fits=[], rphe_ohm=None, turn_deg=RTE_FOUR_TURN_DEG * RTE_WIRING_CHOICES.index(four['wirings'][four['number']]) if four else 0.0)\n        if four:\n            self._rte_four_turned(self.rte_auto, four)\n",
    "        self.thread_log(f'Auto-SHHV started: 2ω pre-scan at {RTE_AUTO_PRE_FIELD_G} G, then 2ω at": "        self.thread_log(f'Auto-SHHV started: ' + ('' if self.rte_auto.get('range') else f'2ω pre-scan at {RTE_AUTO_PRE_FIELD_G} G, then ') + f'2ω at",
    # The whole workflow's remaining time, right after the words of the Start/Stop row (user, 2026-12-31: "put the remaining near the left words pls.").
    "        show_trimmed(now_label, now)\n":
        "        left, line = tk.StringVar(value=''), tk.StringVar(value=now.get())\n        def joined(*_args):\n            line.set(f'{now.get()}      {left.get()}' if left.get() else now.get())\n"
        "        for part in (now, left):\n            if callable(getattr(part, 'trace_add', None)):      # the window-free tests' stand-ins have none\n                part.trace_add('write', joined)\n        show_trimmed(now_label, line)\n",
    "details=details, value_labels=value_labels, stage_stop=stage_stop)\n": "details=details, value_labels=value_labels, stage_stop=stage_stop, left=left)\n",
    "        line = ttk.Frame(made['status'])\n": "        self.rte_auto_left = made['left']\n        line = ttk.Frame(made['status'])\n",
    # A direction whose range is known already starts at the field sequence.
    "        auto['step'] += 0 if again or rescan else 1\n": "        auto['step'] += 0 if again or rescan else 2 if not auto['step'] and auto.get('range') else 1\n",
    "                self._rte_auto_fit_fields()\n                self._rte_auto_find_rescan(auto)\n": "                self._rte_four_own_maximum()\n                self._rte_auto_fit_fields()\n                self._rte_auto_find_rescan(auto)\n                self._rte_auto_find_dl_repeat(auto)\n",
    # The two fields measured once more: their sweeps are numbered after the field sequence's.
    "        plan = rte_outer_list_plan(auto['fields'])\n        bad = []\n": "        plan = (*rte_outer_list_plan(auto['fields']), *(value for _index, value in auto.get('dl_repeat') or ()))\n        bad = []\n",
    "                    field = f'{again[field - 1][0]} again'\n": "                    field = f'{self._rte_auto_repeat_of().get(again[field - 1][0], again[field - 1][0])} again'\n",
    "        if auto['step'] == 2 and auto.get('rescan'):\n            details['rescan_of'] =":
        "        if auto['step'] == 2 and auto.get('rescan') and auto['rescan'] is auto.get('dl_repeat'):\n            details['repeat_of'] = [dict(field_index=self._rte_auto_repeat_of()[index], field_g=value, new_field_index=index) for index, value in auto['rescan']]       # kept beside the first sweeps\n"
        "        elif auto['step'] == 2 and auto.get('rescan'):\n            details['rescan_of'] =",
    "        fits, sweeps = [], [(index, points) for": "        repeat_of = self._rte_auto_repeat_of()\n        fits, sweeps = [], [(index, points) for",
    "            fits.append(dict(fit, field_index=index, ": "            fits.append(dict(fit, **({'repeat_of_field_index': repeat_of[index]} if index in repeat_of else {}), field_index=index, ",
    "rescanned_fields_g=data.get('rescanned') or [], ": "rescanned_fields_g=data.get('rescanned') or [], dl_repeat=data.get('dl_repeat'), ",
    # ... and drawn as diamonds.
    "field_colors.get(round(fit['field_oe'], -2))) for (x, y, keep), fit in zip(points,": "field_colors.get(round(fit['field_oe'], -2)), 'repeat_of_field_index' in fit) for (x, y, keep), fit in zip(points,",
    "(more or (None,))[0] or \"#1976a3\") for x, y, keep, *more in points if": "(more or (None,))[0] or \"#1976a3\", len(more) > 1 and more[1]) for x, y, keep, *more in points if",
    "    for x, y, keep, color in points:\n        canvas.create_oval(to_x(x) - 4, to_y(y) - 4, to_x(x) + 4, to_y(y) + 4, fill=color if keep else \"white\", outline=color)\n":
        "    for x, y, keep, color, repeated in points:\n        if repeated:\n            canvas.create_polygon(to_x(x) - 6, to_y(y), to_x(x), to_y(y) - 6, to_x(x) + 6, to_y(y), to_x(x), to_y(y) + 6, fill=color if keep else \"white\", outline=\"#222222\")\n            continue\n"
        "        canvas.create_oval(to_x(x) - 4, to_y(y) - 4, to_x(x) + 4, to_y(y) + 4, fill=color if keep else \"white\", outline=color)\n",
    "in a run of its own; the new sweep replaces the bad one. '\n":
        "in a run of its own; the new sweep replaces the bad one. '\n                    + (f'If the error of ξ_DL is then above {self._rte_auto_number(self.rte_auto_dl_limit):g}, the {RTE_AUTO_DL_REPEAT_FIELDS} fields farthest from the damping-like line are measured once more, and the line uses both sweeps of each. '\n"
        "                       if self._rte_auto_number(self.__dict__.get('rte_auto_dl_limit')) is not None else '') +\n                    ''\n",
    "        return (self.__dict__.get('rte_auto_data') or {}).get('maximum_deg')\n": "        data = self.__dict__.get('rte_auto_data') or {}\n        return data.get('own_maximum_deg', data.get('maximum_deg'))\n",
    "        return 'pre-scan' if (self.__dict__.get('rte_auto_data') or {}).get('phe_deg') is None else 'pre-scan and 1w scan'\n":
        "        data = self.__dict__.get('rte_auto_data') or {}\n        source = 'highest field' if data.get('own_maximum_deg') is not None else f\"pre-scan of I+ {data['pre_scan_of']}\" if data.get('pre_scan_of') else 'pre-scan'\n"
        "        return source if data.get('phe_deg') is None else f'{source} and 1w scan'\n",
    "        return rte_auto_alpha0_warning(self._rte_auto_alpha0(), self._rte_auto_maximum_deg(), data.get('rphe_share'), self._rte_auto_found_alpha0())\n":
        "        said = rte_auto_alpha0_warning(self._rte_auto_alpha0(), self._rte_auto_maximum_deg(), data.get('rphe_share'), self._rte_auto_found_alpha0())\n"
        "        return said.replace('the pre-scan gives', 'the highest field gives') if data.get('own_maximum_deg') is not None else said\n",
    "maximum_stage_deg=None if pre_scan is None else pre_scan - data.get('shift_deg', 0.0), pre_scan_maximum_stage_deg=pre_scan,":
        "maximum_stage_deg=data.get('own_maximum_deg', None if pre_scan is None else pre_scan - data.get('shift_deg', 0.0)), pre_scan_maximum_stage_deg=pre_scan, pre_scan_of_I_plus=data.get('pre_scan_of'), pre_scan_turned_deg=data.get('pre_scan_turned_deg'),",
    "centred on the 2ω maximum; runs in {folder}')\n        self._rte_auto_next()\n":
        "centred on the 2ω maximum; runs in {folder}')\n        if four:\n            self.ppms_field_scan_stop_event.clear()\n            self.rte_stage_stop_event.clear()\n            self._rte_auto_show()\n            self._update_ppms_control_ui()\n"
        "            self.root.after(RTE_AUTO_GAP_MS, self._rte_four_wire)\n            return\n        self._rte_auto_next()\n",
    "            self._rte_asw_end(text, dialog)\n            return\n": "            self._rte_asw_end(text, dialog)\n            return\n        if text == 'completed' and self._rte_four_next(auto):\n            return\n",
    "            self._rte_auto_show(text)\n        finally:\n            self.rte_auto = None\n": "            self._rte_auto_show(text)\n        finally:\n            self.rte_auto = self.rte_four = None\n",
    "            label.configure(foreground=RTE_AUTO_STATE_COLOURS[said['states'][index]])\n    @staticmethod\n    def _rte_auto_scan_number":
        "            label.configure(foreground=RTE_AUTO_STATE_COLOURS[said['states'][index]])\n        self._rte_four_show(said, ended)\n        self._rte_auto_show_left(ended)\n    @staticmethod\n    def _rte_auto_scan_number",
    # The fit: α0 of the direction, all finished directions fitted again with a new α0, the summary plots.
    "        value = self._rte_auto_number(self.__dict__.get('rte_auto_alpha0'))\n        if value is not None:\n            return value\n":
        "        value = self._rte_auto_number(self.__dict__.get('rte_auto_alpha0'))\n        if value is not None:\n            return rte_four_alpha0(value, (self.__dict__.get('rte_auto_data') or {}).get('turn_deg'))\n",
    "                self._rte_auto_fit_rphe()\n        self._rte_auto_redraw()\n    def _rte_auto_stack_numbers": "                self._rte_auto_fit_rphe()\n        self._rte_four_refit()\n        self._rte_auto_redraw()\n    def _rte_auto_stack_numbers",
    "        self._rte_auto_draw_fit(field_colors)\n    def _rte_auto_shown_fit": "        self._rte_auto_draw_fit(field_colors)\n        self._rte_four_draw()\n    def _rte_auto_shown_fit",
    # The plots of all the directions (_rte_auto_redraw is this program's own; every: the directions, None on Auto-SHHV-1I).
    "    def _rte_auto_redraw(self):\n": "    def _rte_auto_redraw_one(self, every):\n",
    "        field_colors = rte_auto_field_colors(colors.values())\n": "        field_colors = rte_auto_field_colors([*colors.values(), *self._rte_four_fields(every)])\n",
    "        for canvas, drawn, label, shades, (x_label, x_range) in ((canvases[0], series, 'Y voltage', colors, first_axis), (canvases[1], first, 'X voltage', {name: base for name in first}, centred)):\n":
        "        both = ((canvases[0], series, 'Y voltage', colors, first_axis), (canvases[1], first, 'X voltage', {name: base for name in first}, centred))\n        if every is not None and self._rte_four_viewed() is None:\n            self._rte_four_draw_every(canvases, every, field_colors)\n"
        "            canvases, both = (None,) * 4, ()       # the two line plots below are drawn too: nothing on no canvas\n        for canvas, drawn, label, shades, (x_label, x_range) in both:\n",
    "        order = [fit['field_index'] for fit in (self.__dict__.get('rte_auto_data') or {}).get('fits') or []]\n": "        order = [fit['field_index'] for fit in (self._rte_four_viewed() or self.__dict__.get('rte_auto_data') or {}).get('fits') or []]\n",
    "text, grid, y_span=None, y_tick=None) -> None:\n": "text, grid, y_span=None, y_tick=None, more_lines=()) -> None:\n",
    "nice_linear_ticks(0.0 if line and line[1] == 0.0 else min(p[0] for p in points), max(p[0] for p in points))\n    ys = [p[1] for p in points] + ([line[0] * x + line[1] for x in (x_min, x_max)] if line else [])\n":
        "nice_linear_ticks(0.0 if any(each[1] == 0.0 for each in lines) else min(p[0] for p in points), max(p[0] for p in points))\n    ys = [p[1] for p in points] + [each[0] * x + each[1] for each in lines for x in (x_min, x_max)]\n",
    "    if line:\n        canvas.create_line(to_x(x_min), to_y(line[0] * x_min + line[1]), to_x(x_max), to_y(line[0] * x_max + line[1]), fill=\"#d32f2f\", width=2)\n":
        "    for slope, intercept, shade in lines:\n        canvas.create_line(to_x(x_min), to_y(slope * x_min + intercept), to_x(x_max), to_y(slope * x_max + intercept), fill=shade, width=2)\n",
    "    canvas.create_text(16, top + plot_height / 2, text=y_label, angle=90)\n    points = [(float(x)": "    canvas.create_text(16, top + plot_height / 2, text=y_label, angle=90)\n    lines = [(*line, \"#d32f2f\")] if line else list(more_lines)\n    points = [(float(x)",
    # A field already within tolerance gives no G per A: the known one stays, or the next field starts with the 0.02 A probes
    # (7000 to 5900 G: 13 corrections, runs of 2026-12-30).  _take_known still uses it only at the same current and field.
    "current_a=reached['current_a'], field_g=reached['field_g'])\n            return reached\n":
        "current_a=reached['current_a'], field_g=reached['field_g'])\n            elif follow and known:\n                self.rte_field_known = known\n            return reached\n",
    # The held supply is ramped to zero before this box waits for an answer, as before the one for the scan's parameters.
    "            messagebox.showerror(f'{self._rte_run_name()}: run log', f'Could not gather": "            self._rte_auto_zero_held()\n            messagebox.showerror(f'{self._rte_run_name()}: run log', f'Could not gather",
    "    def _rte_matrix_apply(self, open_all=False):\n": "    def _rte_matrix_apply(self, open_all=False, then=None, not_done=None):\n",
    "            self.rte_connections['matrix'].set('Not confirmed')\n            self._rte_wiring_show()\n        self._rte_submit(switch, switched, failed=failed)\n":
        "            self.rte_connections['matrix'].set('Not confirmed')\n            self._rte_wiring_show()\n            if not_done is not None:\n                not_done(_error)\n        self._rte_submit(switch, switched, then=then, failed=failed)\n",
}
