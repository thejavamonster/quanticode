import ctypes
import math
import os
import sys
import tkinter as tk
from tkinter import ttk
import numpy as np

from main import (
    QuantumCircuit,
    QuantumSimulator,
    oracle_matrix,
)

ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("quantum.sim.gui.1")


def resource_path(relative_path):
  try:
    base_path = sys._MEIPASS
  except Exception:
    base_path = os.path.abspath(".")
  return os.path.join(base_path, relative_path)


DEFAULT_CODE = """
circuit = QuantumCircuit(2)
circuit.h(0) 
circuit.cx(0, 1)
circuit.x(1) 
circuit.measure(0, 0)
circuit.measure(1, 1)

"""


class QuantumGUI:

    def __init__(self, root):
        self.root = root
        self.root.title("Quanticode")

        # 3. Load and apply your PNG logo to the window corner and taskbar
        self.icon = tk.PhotoImage(file=resource_path("logo.png"))
        self.root.iconphoto(True, self.icon)

        self.root.geometry("1100x750")
        self.root.minsize(760, 520)

        self.bg = "#ffffff"
        self.panel = "#f4f4f4"
        self.editor_bg = "#ffffff"
        self.fg = "#222222"
        self.muted = "#777777"
        self.wire = "#333333"
        self.outline = "#555555"
        self.gate_fill = "#ffffff"

        self.circuit = None
        self.update_job = None

        self.setup_style()
        self.create_interface()

        self.editor.insert("1.0", DEFAULT_CODE)
        self.update_preview()

    # ==================================================
    # INTERFACE
    # ==================================================

    def setup_style(self):
        self.root.configure(bg=self.bg)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "TButton",
            background="#eeeeee",
            foreground=self.fg,
            bordercolor="#bbbbbb",
            padding=7,
        )
        style.map(
            "TButton",
            background=[("active", "#dddddd")],
        )

    def create_interface(self):
        self.main = tk.PanedWindow(
            self.root,
            orient=tk.VERTICAL,
            bg="#cccccc",
            sashwidth=4,
            bd=0,
        )
        self.main.pack(fill="both", expand=True)

        top = tk.PanedWindow(
            self.main,
            orient=tk.HORIZONTAL,
            bg="#cccccc",
            sashwidth=4,
            bd=0,
        )
        self.main.add(top, height=450)

        #code editor frame
        editor_frame = tk.Frame(
            top, bg=self.panel, padx=12, pady=12
        )
        top.add(editor_frame, width=470)

        tk.Label(
            editor_frame,
            text="CODE",
            bg=self.panel,
            fg=self.muted,
            font=("Arial", 10, "bold"),
        ).pack(anchor="w", pady=(0, 8))

        editor_container = tk.Frame(editor_frame, bg=self.editor_bg)
        editor_container.pack(fill="both", expand=True)

        self.editor = tk.Text(
            editor_container,
            bg=self.editor_bg,
            fg=self.fg,
            insertbackground=self.fg,
            font=("Consolas", 11),
            relief="flat",
            padx=10,
            pady=10,
            undo=True,
            wrap="none",
        )
        editor_scroll_y = ttk.Scrollbar(
            editor_container,
            orient="vertical",
            command=self.editor.yview,
        )
        editor_scroll_x = ttk.Scrollbar(
            editor_frame,
            orient="horizontal",
            command=self.editor.xview,
        )
        self.editor.configure(
            yscrollcommand=editor_scroll_y.set,
            xscrollcommand=editor_scroll_x.set,
        )
        self.editor.pack(side="left", fill="both", expand=True)
        editor_scroll_y.pack(side="right", fill="y")
        editor_scroll_x.pack(fill="x")

        self.editor.bind("<KeyRelease>", self.schedule_update)

        #cirdcuit drawer
        circuit_frame = tk.Frame(
            top, bg=self.panel, padx=12, pady=12
        )
        top.add(circuit_frame)

        tk.Label(
            circuit_frame,
            text="CIRCUIT",
            bg=self.panel,
            fg=self.muted,
            font=("Arial", 10, "bold"),
        ).pack(anchor="w", pady=(0, 8))

        canvas_frame = tk.Frame(circuit_frame, bg=self.bg)
        canvas_frame.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(
            canvas_frame,
            bg=self.bg,
            highlightthickness=0,
        )
        circuit_scroll_x = ttk.Scrollbar(
            canvas_frame,
            orient="horizontal",
            command=self.canvas.xview,
        )
        circuit_scroll_y = ttk.Scrollbar(
            canvas_frame,
            orient="vertical",
            command=self.canvas.yview,
        )
        self.canvas.configure(
            xscrollcommand=circuit_scroll_x.set,
            yscrollcommand=circuit_scroll_y.set,
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")
        circuit_scroll_y.grid(row=0, column=1, sticky="ns")
        circuit_scroll_x.grid(row=1, column=0, sticky="ew")
        canvas_frame.rowconfigure(0, weight=1)
        canvas_frame.columnconfigure(0, weight=1)

        # Results panel
        results_frame = tk.Frame(
            self.main, bg=self.panel, padx=12, pady=10
        )
        self.main.add(results_frame)

        header = tk.Frame(results_frame, bg=self.panel)
        header.pack(fill="x", pady=(0, 8))

        tk.Label(
            header,
            text="RESULTS",
            bg=self.panel,
            fg=self.muted,
            font=("Arial", 10, "bold"),
        ).pack(side="left")

        ttk.Button(
            header,
            text="Run",
            command=self.run_circuit,
        ).pack(side="right", padx=(12, 0))


        self.shots_entry = tk.Entry(
            header,
            width=8,
            bg=self.bg,
            fg=self.fg,
            relief="solid",
            bd=1,
        )
        self.shots_entry.insert(0, "1000")
        self.shots_entry.pack(side="right")

        tk.Label(
            header,
            text="Shots:",
            bg=self.panel,
            fg=self.fg,
        ).pack(side="right", padx=(14, 4))

        self.qubits_entry = tk.Entry(
            header,
            width=12,
            bg=self.bg,
            fg=self.fg,
            relief="solid",
            bd=1,
        )
        self.qubits_entry.pack(side="right")
        self.qubits_entry.insert(0, "")

        tk.Label(
            header,
            text="Qubits (blank=all):",
            bg=self.panel,
            fg=self.fg,
            font=("Arial", 8),
        ).pack(side="right", padx=(14, 4))

        results_body = tk.Frame(results_frame, bg=self.panel)
        results_body.pack(fill="both", expand=True)

        self.result_text = tk.Text(
            results_body,
            height=7,
            width=35,
            bg=self.bg,
            fg=self.fg,
            font=("Consolas", 10),
            relief="solid",
            bd=1,
            padx=10,
            pady=10,
            state="disabled",
        )
        self.result_text.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(0, 10),
        )

        self.histogram = tk.Canvas(
            results_body,
            bg=self.bg,
            highlightthickness=0,
            height=150,
        )
        self.histogram.pack(
            side="right",
            fill="both",
            expand=True,
        )

        self.status = tk.Label(
            self.root,
            text="Ready",
            bg=self.bg,
            fg=self.muted,
            anchor="w",
            padx=10,
            pady=5,
        )
        self.status.pack(fill="x")

    # ==================================================
    # BUILD CIRCUIT FROM EDITOR
    # ==================================================

    def schedule_update(self, event=None):
        if self.update_job is not None:
            self.root.after_cancel(self.update_job)

        self.update_job = self.root.after(
            450, self.update_preview
        )

    def build_circuit(self):
        code = self.editor.get("1.0", "end-1c")

        namespace = {
            "QuantumCircuit": QuantumCircuit,
            "QuantumSimulator": QuantumSimulator,
            "oracle_matrix": oracle_matrix,
            "np": np,
            "math": math,
        }

        exec(code, namespace)

        circuit = namespace.get("circuit")
        if not isinstance(circuit, QuantumCircuit):
            raise ValueError(
                "Your code must define a QuantumCircuit "
                "variable named 'circuit'."
            )

        return circuit

    def update_preview(self):
        self.update_job = None

        try:
            self.circuit = self.build_circuit()
            self.draw_circuit(self.circuit)
            self.status.config(
                text="Circuit updated",
                fg=self.muted,
            )
        except Exception as error:
            self.canvas.delete("all")
            self.status.config(
                text=f"Preview error: {error}",
                fg="#a33333",
            )

    # ==================================================
    # INSTRUCTION HELPERS AND SIMPLE PARALLEL GROUPING
    # ==================================================

    def instruction_qubits(self, instruction):
        name, args, condition = instruction

        if name in ("h", "x", "y", "z", "s", "t"):
            return [args[0]], list(args[1])

        if name in ("cx", "cz"):
            return [args[1]], [args[0]]

        if name == "ccx":
            return [args[2]], [args[0], args[1]]

        if name == "mcx":
            return [args[1]], list(args[0])

        if name == "swap":
            return [args[0], args[1]], []

        if name == "measure":
            return [args[0]], []

        if name == "unitary":
            matrix, targets, controls = args
            return list(targets), list(controls)

        return [], []
    
    def instruction_group_key(self, instruction):
        name, args, condition = instruction

        if name in ("h", "x", "y", "z", "s", "t"):
            return name, tuple(args[1]), condition

        if name == "measure":
            return name, condition

        if name in ("cx", "cz"):
            return name, args[0], condition

        if name == "ccx":
            return name, tuple(args[:2]), condition

        if name == "mcx":
            return name, tuple(args[0]), condition

        return None
    
    def group_instructions(self, instructions):
        columns = []

        for instruction in instructions:
            key = self.instruction_group_key(instruction)
            targets, controls = self.instruction_qubits(instruction)

            merged = False

            if key is not None and columns and columns[-1]["key"] == key:
                previous = columns[-1]["instructions"]

                previous_targets = set()
                previous_controls = set()

                for old in previous:
                    old_targets, old_controls = self.instruction_qubits(old)
                    previous_targets.update(old_targets)
                    previous_controls.update(old_controls)

                #dealing with stacking gates parallel to save space. have to be careful w/ controls
                safe = (
                    not (set(targets) & previous_targets)
                    and not (set(targets) & previous_controls)
                    and not (set(controls) & previous_targets)
                )

                if safe:
                    previous.append(instruction)
                    merged = True

            if not merged:
                columns.append({
                    "key": key,
                    "instructions": [instruction],
                })

        return columns

    # ==================================================
    # CIRCUIT RENDERING
    # ==================================================

    def draw_circuit(self, circuit):
        self.canvas.delete("all")

        n = circuit.n
        columns = self.group_instructions(circuit.instructions)

        start_x = 75
        start_y = 42
        wire_spacing = 58
        column_spacing = 68

        height = max(
            150,
            start_y * 2 + max(0, n - 1) * wire_spacing,
        )
        width = max(
            300,
            start_x + len(columns) * column_spacing + 65,
        )

        self.canvas.configure(
            scrollregion=(0, 0, width, height)
        )

        def y(q):
            return start_y + q * wire_spacing

        #dealing with classical bits after measurement
        measured_at = {}
        classical_sources = {}

        for column_index, column in enumerate(columns):
            for name, args, condition in column["instructions"]:
                if name == "measure":
                    q, bit = args
                    measured_at.setdefault(q, column_index)
                    classical_sources[bit] = q

        #label
        for q in range(n):
            self.canvas.create_text(
                30,
                y(q),
                text=f"q{q}",
                fill=self.fg,
                font=("Arial", 12),
            )

            if q in measured_at:
                measurement_x = (
                    start_x + measured_at[q] * column_spacing
                )

                # END quantum wire after measurement
                self.canvas.create_line(
                    start_x - 12,
                    y(q),
                    measurement_x - 22,
                    y(q),
                    fill=self.wire,
                    width=1.3,
                )

                # START classical wire after measurement, quantikz style
                self.draw_classical_wire(
                    measurement_x + 22,
                    y(q),
                    width - 20,
                )
            else:
                self.canvas.create_line(
                    start_x - 12,
                    y(q),
                    width - 20,
                    y(q),
                    fill=self.wire,
                    width=1.3,
                )

        #gates and measurement symbols
        for column_index, column in enumerate(columns):
            x = start_x + column_index * column_spacing

            for instruction in column["instructions"]:
                name, args, condition = instruction

                if name == "measure":
                    q, bit = args
                    self.draw_meter(x, y(q))
                    continue

                if condition is not None:
                    bit, expected = condition

                    if bit not in classical_sources:
                        # The condition references a bit that is not
                        # produced by a measurement in this circuit
                        continue

                    source = classical_sources[bit]
                    self.draw_conditional_gate(
                        x, source, name, args, y, expected
                    )
                    continue

                self.draw_instruction(x, name, args, y)

    def draw_instruction(self, x, name, args, y):
        if name in ("h", "x", "y", "z", "s", "t"):
            target = args[0]
            controls = list(args[1])

            if controls:
                self.draw_controlled(
                    x, controls, target, name.upper(), y
                )
            elif name == "x":
                self.draw_x_target(x, y(target))
            else:
                self.draw_box(x, y(target), name.upper())

        elif name in ("cx", "cz"):
            control, target = args
            self.draw_controlled(
                x,
                [control],
                target,
                "X" if name == "cx" else "Z",
                y,
            )

        elif name == "ccx":
            c1, c2, target = args
            self.draw_controlled(
                x, [c1, c2], target, "X", y
            )

        elif name == "mcx":
            controls, target = args
            self.draw_controlled(
                x, list(controls), target, "X", y
            )

        elif name == "swap":
            self.draw_swap(x, args[0], args[1], y)

        elif name == "unitary":
            matrix, targets, controls = args
            self.draw_unitary(
                x, matrix, targets, controls, y
            )

    # ==================================================
    # GATE SYMBOLS
    # ==================================================

    def draw_box(self, x, y, label):
        self.canvas.create_rectangle(
            x - 19,
            y - 19,
            x + 19,
            y + 19,
            fill=self.gate_fill,
            outline=self.outline,
            width=1.3,
        )
        self.canvas.create_text(
            x,
            y,
            text=label,
            fill="#111111",
            font=("Arial", 12),
        )

    def draw_x_target(self, x, y):
        self.canvas.create_oval(
            x - 15,
            y - 15,
            x + 15,
            y + 15,
            fill="#ffffff",
            outline="#333333",
            width=1.3,
        )
        self.canvas.create_line(
            x - 9, y, x + 9, y,
            fill="#111111",
            width=1.3,
        )
        self.canvas.create_line(
            x, y - 9, x, y + 9,
            fill="#111111",
            width=1.3,
        )

    def draw_controlled(self, x, controls, target, gate, y):
        control_ys = [y(q) for q in controls]
        target_y = y(target)

        self.canvas.create_line(
            x,
            min(control_ys + [target_y]),
            x,
            max(control_ys + [target_y]),
            fill=self.wire,
            width=1.3,
        )

        for cy in control_ys:
            self.draw_control_dot(x, cy, 1)

        if gate == "X":
            self.draw_x_target(x, target_y)
        else:
            self.draw_box(x, target_y, gate)

    def draw_control_dot(self, x, y, expected=1):
        if expected == 1:
            self.canvas.create_oval(
                x - 5, y - 5,
                x + 5, y + 5,
                fill="#111111",
                outline="#111111",
            )
        else:
            self.canvas.create_oval(
                x - 6, y - 6,
                x + 6, y + 6,
                fill="#ffffff",
                outline="#111111",
                width=1.3,
            )

    def draw_swap(self, x, q1, q2, y):
        self.canvas.create_line(
            x, y(q1), x, y(q2),
            fill=self.wire,
            width=1.3,
        )

        for q in (q1, q2):
            cy = y(q)
            self.canvas.create_text(
                x,
                cy,
                text="×",
                fill="#111111",
                font=("Arial", 21),
            )

    def draw_meter(self, x, y):
        #same as quirk
        self.canvas.create_rectangle(
            x - 21,
            y - 20,
            x + 21,
            y + 20,
            fill="#ffffff",
            outline=self.outline,
            width=1.3,
        )

        self.canvas.create_arc(
            x - 13,
            y - 12,
            x + 13,
            y + 14,
            start=0,
            extent=180,
            style=tk.ARC,
            outline="#222222",
            width=1.3,
        )

        self.canvas.create_line(
            x,
            y + 9,
            x + 9,
            y - 7,
            fill="#111111",
            width=1.5,
            arrow=tk.LAST,
        )

    def draw_classical_wire(self, x1, y, x2):
        gap = 2

        self.canvas.create_line(
            x1, y - gap,
            x2, y - gap,
            fill=self.wire,
            width=1,
        )
        self.canvas.create_line(
            x1, y + gap,
            x2, y + gap,
            fill=self.wire,
            width=1,
        )

    # ==================================================
    # CLASSICALLY CONTROLLED OPERATIONS
    # ==================================================

    def draw_classical_connector(self, x, source_y, target_y, expected):
        offset = 2

        self.canvas.create_line(
            x - offset, source_y,
            x - offset, target_y,
            fill=self.wire,
            width=1,
        )
        self.canvas.create_line(
            x + offset, source_y,
            x + offset, target_y,
            fill=self.wire,
            width=1,
        )

        self.draw_control_dot(x, source_y, expected)

    def draw_conditional_gate(
        self, x, source, name, args, y, expected
    ):
        source_y = y(source)

        if name in ("h", "x", "y", "z", "s", "t"):
            target = args[0]
            quantum_controls = list(args[1])

            self.draw_mixed_controlled(
                x,
                classical_controls=[(source, expected)],
                quantum_controls=quantum_controls,
                target=target,
                gate=name.upper(),
                y=y,
            )

        elif name in ("cx", "cz"):
            quantum_control, target = args

            self.draw_mixed_controlled(
                x,
                classical_controls=[(source, expected)],
                quantum_controls=[quantum_control],
                target=target,
                gate="X" if name == "cx" else "Z",
                y=y,
            )

        elif name == "ccx":
            c1, c2, target = args

            self.draw_mixed_controlled(
                x,
                classical_controls=[(source, expected)],
                quantum_controls=[c1, c2],
                target=target,
                gate="X",
                y=y,
            )

        elif name == "mcx":
            controls, target = args

            self.draw_mixed_controlled(
                x,
                classical_controls=[(source, expected)],
                quantum_controls=list(controls),
                target=target,
                gate="X",
                y=y,
            )

        elif name == "unitary":
            matrix, targets, controls = args

            self.draw_unitary(
                x,
                matrix,
                targets,
                controls,
                y,
                classical_controls=[(source, expected)],
            )

        elif name == "swap":
            q1, q2 = args
            middle_y = (y(q1) + y(q2)) / 2

            self.draw_classical_connector(
                x, source_y, middle_y, expected
            )
            self.draw_swap(x, q1, q2, y)
    def draw_mixed_controlled(
        self,
        x,
        classical_controls,
        quantum_controls,
        target,
        gate,
        y,
    ):
        target_y = y(target)
        quantum_control_ys = [y(q) for q in quantum_controls]

        if quantum_control_ys:
            self.canvas.create_line(
                x,
                min(quantum_control_ys + [target_y]),
                x,
                max(quantum_control_ys + [target_y]),
                fill=self.wire,
                width=1.3,
            )

        for q, expected in classical_controls:
            self.draw_classical_connector(
                x, y(q), target_y, expected
            )

        for q in quantum_controls:
            self.draw_control_dot(x, y(q), 1)

        if gate == "X":
            self.draw_x_target(x, target_y)
        else:
            self.draw_box(x, target_y, gate)

    # ==================================================
    # CUSTOM UNITARY GATES
    # ==================================================

    def draw_unitary(
        self,
        x,
        matrix,
        targets,
        controls,
        y,
        classical_controls=None,
    ):
        targets = list(targets)
        controls = list(controls)
        classical_controls = classical_controls or []

        if not targets:
            return

        matrix = np.asarray(matrix)
        if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
            raise ValueError("Unitary matrix must be square.")

        top = min(y(q) for q in targets)
        bottom = max(y(q) for q in targets)

        if len(targets) == 1:
            box_top = top - 19
            box_bottom = top + 19
        else:
            box_top = top - 20
            box_bottom = bottom + 20

        quantum_control_ys = [y(q) for q in controls]
        if quantum_control_ys:
            self.canvas.create_line(
                x,
                min(quantum_control_ys + [box_top]),
                x,
                max(quantum_control_ys + [box_bottom]),
                fill=self.wire,
                width=1.3,
            )

        for q, expected in classical_controls:
            self.draw_classical_connector(
                x, y(q), (box_top + box_bottom) / 2, expected
            )

        for q in controls:
            self.draw_control_dot(x, y(q), 1)

        dimension = matrix.shape[0]
        label = "U" if dimension <= 4 else f"U\n{dimension}×{dimension}"

        self.canvas.create_rectangle(
            x - 22,
            box_top,
            x + 22,
            box_bottom,
            fill="#ffffff",
            outline=self.outline,
            width=1.3,
        )
        self.canvas.create_text(
            x,
            (box_top + box_bottom) / 2,
            text=label,
            fill="#111111",
            font=("Arial", 10),
            justify="center",
        )

    # ==================================================
    # EXECUTION AND FILTERED RESULTS
    # ==================================================

    def get_measurement_map(self):
        """
        Return {qubit_index: classical_bit_name}.

        If a qubit is measured more than once, the last measurement
        is used for the results filter
        """
        qubit_to_bit = {}

        for name, args, condition in self.circuit.instructions:
            if name == "measure":
                q, bit = args
                qubit_to_bit[q] = bit

        return qubit_to_bit

    def run_circuit(self):
        try:
            self.circuit = self.build_circuit()
            self.draw_circuit(self.circuit)

            shots = int(self.shots_entry.get())
            if shots < 1:
                raise ValueError("Shots must be at least 1.")

            qubit_to_bit = self.get_measurement_map()
            if not qubit_to_bit:
                raise ValueError(
                    "This circuit does not contain any measurements."
                )

            selection_text = self.qubits_entry.get().strip()

            if selection_text:
                try:
                    selected_qubits = [
                        int(part.strip())
                        for part in selection_text.split(",")
                    ]
                except ValueError:
                    raise ValueError(
                        "Enter qubits as comma-separated numbers, e.g. 0,2,4."
                    )

                if len(set(selected_qubits)) != len(selected_qubits):
                    raise ValueError("A qubit was selected more than once.")

                for q in selected_qubits:
                    if q not in qubit_to_bit:
                        raise ValueError(
                            f"Qubit {q} is not measured by this circuit."
                        )
            else:
                selected_qubits = sorted(qubit_to_bit)

            selected_bits = [
                qubit_to_bit[q] for q in selected_qubits
            ]

            counts = {}

            for _ in range(shots):
                shot_result = self.circuit.run_once()
                classical = shot_result["classical"]

                try:
                    bitstring = "".join(
                        str(classical[bit]) for bit in selected_bits
                    )
                except KeyError as error:
                    raise ValueError(
                        f"Classical bit {error.args[0]!r} was not produced."
                    )

                counts[bitstring] = counts.get(bitstring, 0) + 1

            self.display_results(
                counts,
                shots,
                selected_qubits,
            )

            self.status.config(
                text=(
                    f"Execution complete -- "
                    f"showing qubits {selected_qubits}"
                ),
                fg=self.muted,
            )

        except Exception as error:
            self.status.config(
                text=f"Error: {error}",
                fg="#a33333",
            )

    # ==================================================
    # RESULTS DISPLAY
    # ==================================================

    def display_results(self, results, shots, selected_qubits):
        self.result_text.config(state="normal")
        self.result_text.delete("1.0", "end")

        self.result_text.insert(
            "end",
            f"Shots: {shots}\n"
            f"Qubits: {', '.join(map(str, selected_qubits))}\n\n",
        )

        for bitstring, count in sorted(results.items()):
            probability = count / shots
            self.result_text.insert(
                "end",
                f"|{bitstring}>   {count:>6}   ({probability:.2%})\n",
            )

        self.result_text.config(state="disabled")
        self.draw_histogram(results, shots)

    def draw_histogram(self, results, shots):
        self.histogram.delete("all")

        if not results:
            return

        self.root.update_idletasks()

        width = max(120, self.histogram.winfo_width())
        height = max(100, self.histogram.winfo_height())

        max_count = max(results.values())
        items = sorted(results.items())

        left_margin = 25
        right_margin = 15
        usable_width = width - left_margin - right_margin
        spacing = usable_width / max(1, len(items))
        bar_width = max(3, min(36, spacing * 0.65))

        for i, (label, count) in enumerate(items):
            x = left_margin + i * spacing + spacing / 2
            bar_height = (
                count / max_count
            ) * (height - 55)

            self.histogram.create_rectangle(
                x - bar_width / 2,
                height - 30 - bar_height,
                x + bar_width / 2,
                height - 30,
                fill="#888888",
                outline="",
            )

            self.histogram.create_text(
                x,
                height - 16,
                text=label,
                fill=self.fg,
                font=("Consolas", 8),
            )

            self.histogram.create_text(
                x,
                height - 35 - bar_height,
                text=f"{count / shots:.0%}",
                fill=self.fg,
                font=("Arial", 8),
            )


if __name__ == "__main__":
    root = tk.Tk()
    app = QuantumGUI(root)
    root.mainloop()