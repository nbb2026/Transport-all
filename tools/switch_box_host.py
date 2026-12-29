"""What makes Transport_RT the program Transport-RT-Switch box (user, 2026-12-29: "based on the old program. generate a
new program ... Keep all other functional interfaces exactly as they are for now. Add a module selector and a display
of the current wiring configuration at the far left of the module interface. Ensure that the appropriate wiring
configuration is selected before proceeding with measurements using the other modules.", "name Transport-RT-Switch box").

tools/rt_host.py is Transport_RT's own file and reads this one last (its GLUE_FILES), so a change to Transport_RT is
taken over by merging its branch and running tools/extract_app.py again.  In here:

* the tab "Wiring", left of the measurements: four wirings of the pads 11 to 14 (I+ on 11, 12, 13 or 14; the other three
  lines go round with it), any other pads in the four boxes, Apply wiring, and a drawing of the closed crosspoints as the
  3706A reports them;
* the gate: a scan starts only with a wiring applied in this session, read back from the 3706A, with each of the four
  lines on a pad of its own, and the same as the one shown as chosen.  The 3706A is read again at the start of every
  scan, those of the automatic workflows too, and a scan whose pads are not the applied ones is not run;
* the soldering: pad 12 is on column 1 (COLUMNS pin 34) and pad 14 on column 16 (pin 45), because pins 11 and 13 leave no
  room for a solder joint (user, 2026-12-29); the other pads are on the column of their number.  Pads 3 to 14 only.
"""
APP_NAME = "the SHHV & Switch page, with the wiring chosen on the 3706A,"
# This program's own version; pyproject.toml must match.
APP_VERSION = "1.0"

MAIN_WINDOW_TITLE = "Transport-RT-Switch box"
RTE_WIRING_TAB = "Wiring"
RTE_WIRING_REQUIRED = True       # the inherited tests of Transport_RT's scans switch the gate off (Other-files/test_ppms_motor_debug.py)
# Pads of I+, I-, V+, V- (the order of K3706_LINES): 11I+_12V-_13I-_14V+ and the same turned by 90 degrees each time.
RTE_WIRING_CHOICES = (("11", "13", "14", "12"), ("12", "14", "11", "13"), ("13", "11", "12", "14"), ("14", "12", "13", "11"))
RTE_WIRING_COLORS = {"I+": "#d85a30", "I-": "#d85a30", "V+": "#0f8a5f", "V-": "#0f8a5f"}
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
        ttk.Label(choose, text='Pads chosen').grid(row=6, column=0, sticky='w', pady=(14, 4))
        for column, variable in enumerate(self.rte_matrix_pad_vars, 1):
            box = ttk.Entry(choose, textvariable=variable, width=4, justify='center')
            box.grid(row=6, column=column, padx=4, pady=(14, 4))
            widgets.append(box)
            variable.trace_add('write', lambda *_args: self._rte_wiring_show())
        buttons = ttk.Frame(choose)
        buttons.grid(row=7, column=0, columnspan=5, sticky='w', pady=(12, 0))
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
        for variable, pad in zip(self.rte_matrix_pad_vars, self.rte_wiring_choice.get().split()):
            variable.set(pad)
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
        self.rte_wiring_choice.set(' '.join(typed.values()))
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
        left, right, top, bottom = 24 * size, width - 3 * size, 3.5 * line_px, height - 5.5 * line_px
        step = (right - left) / len(K3706_COLUMN_OF_PAD)
        x_of = {pad: left + step * (index + 0.5) for index, pad in enumerate(K3706_COLUMN_OF_PAD)}
        y_of = {name: top + (bottom - top) * (index + 0.5) / len(K3706_LINES) for index, (name, _row) in enumerate(K3706_LINES)}
        canvas.create_rectangle(left - size, top - 1.2 * line_px, right + size, bottom, fill='#eef3fa', outline='#003d7c', width=2)
        canvas.create_text((left + right) / 2, top - 0.6 * line_px, text='3706A, 3730 card: rows x columns, HI terminals', font=bold, fill='#003d7c')
        canvas.create_rectangle(left - size, bottom + 0.8 * line_px, right + size, bottom + 4.6 * line_px, fill='#e3eefb', outline='#003d7c', width=2)
        line_of = {pad: name for name, _row in K3706_LINES for pad in found.get(name, ())}
        for pad, x in x_of.items():
            color = RTE_WIRING_COLORS.get(line_of.get(pad), '#c3d0e0')
            canvas.create_line(x, top, x, bottom + 0.8 * line_px, fill=color, width=3 if pad in line_of else 1)
            canvas.create_text(x, bottom + 1.5 * line_px, text=str(pad), font=large if pad in line_of else plain, fill=color if pad in line_of else '#003d7c')
            canvas.create_text(x, bottom + 2.7 * line_px, text=str(K3706_COLUMN_OF_PAD[pad]), font=plain, fill='#5f6b76')
            canvas.create_text(x, bottom + 3.8 * line_px, text=str(K3706_COLUMN_PINS[K3706_COLUMN_OF_PAD[pad]]), font=plain, fill='#5f6b76')
        for row, text in ((1.5, 'Sample pad'), (2.7, '3730 column'), (3.8, 'COLUMNS pin')):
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
    def _rte_build_matrix_rows(self, instruments):
"""),
)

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
}
