
import numpy as np
import math

# ============================================================
# GATE DEFINITIONS TODO add more
# ============================================================

I = np.eye(2, dtype=complex)

H = np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2)
X = np.array([[0, 1], [1, 0]], dtype=complex)
Y = np.array([[0, -1j], [1j, 0]], dtype=complex)
Z = np.array([[1, 0], [0, -1]], dtype=complex)

S = np.array([[1, 0], [0, 1j]], dtype=complex)
T = np.diag([1, np.exp(1j * np.pi / 4)]).astype(complex)

SWAP = np.array([
    [1, 0, 0, 0],
    [0, 0, 1, 0],
    [0, 1, 0, 0],
    [0, 0, 0, 1]
], dtype=complex)


# ============================================================
# QUANTUM SIMULATOR
# ============================================================

class QuantumSimulator:

    def __init__(self, num_qubits, initial_state=None):
        self.n = num_qubits
        self.dim = 2 ** num_qubits

        if initial_state is None:
            self.state = np.zeros(self.dim, dtype=complex)
            self.state[0] = 1.0
        else:
            self.state = np.asarray(initial_state, dtype=complex).copy()

            if self.state.shape != (self.dim,):
                raise ValueError("Initial state has incorrect dimensions.")

            norm = np.linalg.norm(self.state)
            if not np.isclose(norm, 1):
                raise ValueError("Initial state must be normalized.")

    def _bit(self, index, qubit):
        return (index >> (self.n - 1 - qubit)) & 1

    def apply_gate(self, gate, targets, controls=()):
        """
        Apply an arbitrary k-qubit unitary gate

        targets: the target qubits
        controls: any control qubits (checks if theyre |1>)
        """

        if isinstance(targets, int):
            targets = [targets]

        targets = list(targets)
        controls = list(controls)

        if not targets:
            raise ValueError("At least one target is required")

        if len(set(targets + controls)) != len(targets + controls):
            raise ValueError("Targets and controls must be distinct")

        if any(q < 0 or q >= self.n for q in targets + controls):
            raise ValueError("Invalid qubit index")

        k = len(targets)
        gate = np.asarray(gate, dtype=complex)

        if gate.shape != (2**k, 2**k):
            raise ValueError("Gate matrix has incorrect dimensions")

        target_shifts = [self.n - 1 - q for q in targets]

        target_mask = sum(1 << s for s in target_shifts)

        control_mask = sum(
            1 << (self.n - 1 - q) for q in controls
        )

        # iterate over groups of basis states
        # all possible target bit combinations

        for base in range(self.dim):

            if base & target_mask:
                continue

            if (base & control_mask) != control_mask:
                continue

            indices = []

            for pattern in range(2**k):
                index = base

                for j, shift in enumerate(target_shifts):
                    bit = (pattern >> (k - 1 - j)) & 1
                    index |= bit << shift

                indices.append(index)

            indices = np.array(indices)

            self.state[indices] = gate @ self.state[indices]

    # --------------------------------------------------------
    # STANDARD GATES TODO expand perhaps
    # --------------------------------------------------------

    def h(self, target, controls=()):
        self.apply_gate(H, target, controls)

    def x(self, target, controls=()):
        self.apply_gate(X, target, controls)

    def y(self, target, controls=()):
        self.apply_gate(Y, target, controls)

    def z(self, target, controls=()):
        self.apply_gate(Z, target, controls)

    def s(self, target, controls=()):
        self.apply_gate(S, target, controls)

    def t(self, target, controls=()):
        self.apply_gate(T, target, controls)
    # --------------------------------------------------------
    # CONTROLLED GATES 
    # NOTE these are just the most commonly
    # used ones you're not locked into these - ie its very
    # easy to make custom ones
    # --------------------------------------------------------

    def controlled(self, gate, controls, targets):
        self.apply_gate(gate, targets, controls)

    def cx(self, control, target):
        self.apply_gate(X, target, [control])

    def cz(self, control, target):
        self.apply_gate(Z, target, [control])

    def ccx(self, control1, control2, target):
        self.apply_gate(X, target, [control1, control2])

    def mcx(self, controls, target):
        self.apply_gate(X, target, controls)

    # --------------------------------------------------------
    # SWAP
    # --------------------------------------------------------

    def swap(self, q1, q2):
        self.apply_gate(SWAP, [q1, q2])

    # --------------------------------------------------------
    # MEASUREMENT
    # --------------------------------------------------------

    def measure(self, qubit):
        """
        Measure, collapse, return 0/1
        """

        p1 = sum(
            abs(self.state[i])**2
            for i in range(self.dim)
            if self._bit(i, qubit) == 1
        )

        result = int(np.random.random() < p1)

        # bring amplitudes inconsistent with the measurement to 0
        for i in range(self.dim):
            if self._bit(i, qubit) != result:
                self.state[i] = 0

        # renormalize |psi>
        norm = np.linalg.norm(self.state)
        if norm > 0:
            self.state /= norm

        return result

    def measure_all(self):
        return [self.measure(q) for q in range(self.n)]

    # --------------------------------------------------------
    # PROBABILITIES
    # --------------------------------------------------------

    # debugging functions

    def probabilities(self):
        return np.abs(self.state)**2

    def print_state(self, threshold=1e-10):
        for i, amplitude in enumerate(self.state):
            if abs(amplitude) > threshold:
                bits = format(i, f"0{self.n}b")
                print(f"|{bits}>: {amplitude:.4f}")

    def print_probabilities(self):
        for i, probability in enumerate(self.probabilities()):
            if probability > 1e-10:
                bits = format(i, f"0{self.n}b")
                print(f"|{bits}>: {probability:.4f}")



# ============================================================
# ORACLE FUNCTION
# ============================================================

def oracle_matrix(n_inputs, n_outputs, f):
    """
    Construct the matrix for Uf: |x>|y> -> |x>|y XOR f(x)>

    f receives an integer x and returns an integer
    representing its output bitstring
    """

    dim = 2 ** (n_inputs + n_outputs)
    output_mask = 2**n_outputs - 1

    U = np.zeros((dim, dim), dtype=complex)

    for index in range(dim):
        x = index >> n_outputs
        y = index & output_mask

        fx = f(x)

        output = (y ^ fx) & output_mask
        new_index = (x << n_outputs) | output

        U[new_index, index] = 1

    return U





# ============================================================
# QUANTUM CIRCUIT
# ============================================================


# storage and executor class


class QuantumCircuit:

    def __init__(self, num_qubits, initial_state=None):
        self.n = num_qubits
        self.initial_state = initial_state
        self.instructions = []

    def _add(self, name, *args, condition=None):
        self.instructions.append(
            (name, args, condition)
        )
        return self

    def _add_to_targets(self, name, target, *args, controls=(), condition=None):
        targets = target if isinstance(target, (list, tuple)) else [target]

        if not targets:
            raise ValueError("At least one target is required.")

        for qubit in targets:
            self._add(
                name, qubit, *args, list(controls),
                condition=condition
            )

        return self    
    # --------------------------------------------------------
    # GATE INSTRUCTIONS
    # --------------------------------------------------------


    # condition variable is classical, like only execute h gate if classical bit "m0" is 1. Probably a better way to do this
    # but its helpful for something like quantum teleportation where you run operations on Bob's qubit if alice measures a certain thing


    def h(self, target, controls=(), condition=None):
        return self._add_to_targets(
            "h", target, controls=controls, condition=condition
        )

    def x(self, target, controls=(), condition=None):
        return self._add_to_targets(
            "x", target, controls=controls, condition=condition
        )

    def y(self, target, controls=(), condition=None):
        return self._add_to_targets(
            "y", target, controls=controls, condition=condition
        )

    def z(self, target, controls=(), condition=None):
        return self._add_to_targets(
            "z", target, controls=controls, condition=condition
        )

    def s(self, target, controls=(), condition=None):
        return self._add_to_targets(
            "s", target, controls=controls, condition=condition
        )

    def t(self, target, controls=(), condition=None):
        return self._add_to_targets(
            "t", target, controls=controls, condition=condition
        )


    # --------------------------------------------------------
    # CONTROLLED GATES (CONVENIENCE METHODS)
    # --------------------------------------------------------

    def cx(self, control, target, condition=None):
        return self.x(target, controls=[control], condition=condition)

    def cz(self, control, target, condition=None):
        return self.z(target, controls=[control], condition=condition)

    def ccx(self, control1, control2, target, condition=None):
        return self.x(
            target, controls=[control1, control2], condition=condition
        )

    def mcx(self, controls, target, condition=None):
        return self.x(target, controls=controls, condition=condition)

    def swap(self, q1, q2, condition=None):
        return self._add("swap", q1, q2, condition=condition)

    def unitary(self, matrix, targets, controls=(), condition=None):
        if isinstance(targets, int):
            targets = [targets]

        return self._add(
            "unitary", matrix, list(targets), list(controls),
            condition=condition
        )

    # --------------------------------------------------------
    # MEASUREMENT
    # --------------------------------------------------------

    def measure(self, qubit, classical_bit):
        qubits = qubit if isinstance(qubit, (list, tuple)) else [qubit]
        classical_bits = (
            classical_bit
            if isinstance(classical_bit, (list, tuple))
            else [classical_bit]
        )

        if not qubits:
            raise ValueError("At least one qubit is required")
        if len(qubits) != len(classical_bits):
            raise ValueError(
                "The number of qubits must match the number of classical bits"
            )

        for target, bit in zip(qubits, classical_bits):
            self._add("measure", target, bit)

        return self

    # --------------------------------------------------------
    # EXECUTION
    # --------------------------------------------------------

    def run_once(self, qubit=None):
        sim = QuantumSimulator(self.n, self.initial_state)
        classical = {}

        for name, args, condition in self.instructions:

            if condition is not None:
                bit, expected = condition
                if classical.get(bit) != expected:
                    continue

            if name == "measure":
                q, key = args
                classical[key] = sim.measure(q)

            elif name == "unitary":
                matrix, targets, controls = args
                sim.apply_gate(matrix, targets, controls)

            else:
                getattr(sim, name)(*args)

        result = {
            "state": sim.state.copy(),
            "classical": classical
        }

        if qubit is not None:
            result["measurement"] = classical[f"q{qubit}"]

        return result

    def run(self, shots=1000, qubit=None):
        counts = {}

        for _ in range(shots):
            sim = QuantumSimulator(self.n, self.initial_state)
            classical = {}

            # run circuit instructions
            for name, args, condition in self.instructions:

                if condition is not None:
                    bit, expected = condition
                    if classical.get(bit) != expected:
                        continue

                if name == "measure":
                    q, key = args
                    classical[key] = sim.measure(q)

                elif name == "unitary":
                    matrix, targets, controls = args
                    sim.apply_gate(matrix, targets, controls)

                else:
                    getattr(sim, name)(*args)

            # Record results
            if qubit is None:
                key = "".join(str(v) for v in classical.values())
            else:
                key = str(classical[f"m{qubit}"])

            counts[key] = counts.get(key, 0) + 1

        return counts

    def draw(self):
        """
        text representation of circuit instructions
        """

        for i, (name, args, condition) in enumerate(self.instructions):
            line = f"{i:02d}: {name} {args}"

            if condition is not None:
                line += f" IF {condition[0]} == {condition[1]}"

            print(line)



# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=

