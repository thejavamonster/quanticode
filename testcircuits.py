import math
import numpy as np
from main import (
    QuantumCircuit,
    QuantumSimulator,
    oracle_matrix
)


# -------------------------------
print("This circuit is initialized at |00> and goes to bell state psi_+")
circuit = QuantumCircuit(2) # creates a circuit with 2 qubits initialized to |00>
circuit.h(0) # Hadamard on first qubit
circuit.cx(0, 1) # Ctrl X, ctrl on first qubit and flip on second
circuit.x(1) # X gate on second qubit
circuit.measure(0, 0)
circuit.measure(1, 1)

print(circuit.run(shots=1000))
print("\n \n")
# -------------------------------


# ----------------------------
print("This is the quantum teleportation circuit")
alpha = math.sqrt(2/3)
beta = math.sqrt(1/3)

# Kronecker product of a0+b1, 0, and 0. simple way to set up a state vector
initial = np.kron( 
    np.kron(
        np.array([alpha, beta], dtype=complex),
        np.array([1, 0], dtype=complex)
    ),
    np.array([1, 0], dtype=complex)
)

circuit = QuantumCircuit(3, initial)
circuit.h(1)
circuit.cx(1,2)
circuit.cx(0,1)
circuit.h(0)
circuit.measure(0, "m0")
circuit.measure(1, "m1")
circuit.x(2, condition=("m1", 1))
circuit.z(2, condition=("m0", 1))
circuit.measure(2, "m2")

print(circuit.run(1000, 2))
print("\n \n")
# ----------------------------------


# ------------------------------
print("This is bernstein vazirani for secret string 11001")

a = int("11001", 2)

def f(x):
    return bin(a & x).count("1") % 2

U = oracle_matrix(5, 1, f)

circuit = QuantumCircuit(6)

circuit.x(5)
circuit.h([0,1,2,3,4,5])
circuit.unitary(U, [0,1,2,3,4,5])
circuit.h([0,1,2,3,4,5])
circuit.measure([0,1,2,3,4], ["m0", "m1", "m2", "m3", "m4"])

print(circuit.run(shots=1000))
print("\n \n")

# --------------------------------

# ------------------------------
print("This is Deutsch's algorithm")

f0 = lambda x: 0
f1 = lambda x: 1
fx = lambda x: x
fnotx = lambda x: 1-x

U = oracle_matrix(1,1,f0)

initial = np.kron(
    np.array([1,0], dtype=complex), 
    np.array([0,1], dtype=complex)
) # first qubit is |0> second is |1>

circuit = QuantumCircuit(2, initial)

circuit.h([0,1])
circuit.unitary(U, [0,1])
circuit.h(0)
circuit.measure(0, "m0")

print(circuit.run(1000, 0))
print("\n \n")
# --------------------------


#------------------------------
print("This is Grover's search for a=1001")


circuit = QuantumCircuit(5)
marked = int("1001", 2)

def f(x):
    return int(x == marked)

def W_matrix(n):
    N = 2**n
    return (2/N) * np.ones((N, N)) - np.eye(N)

U = oracle_matrix(4, 1, f)
W = W_matrix(4)


circuit.x(4)
circuit.h([0,1,2,3,4])

for i in range(math.floor((math.pi / 4) * math.sqrt(2 ** 4))): # N = 2^n, n = 4
    circuit.unitary(U, [0,1,2,3,4])
    circuit.unitary(W, [0,1,2,3])


circuit.measure([0,1,2,3], ["m0","m1","m2","m3"])
print(circuit.run(shots=1000))

# ------------------------
print("This is Deutsch-Jozsa with 5 qubits")

circuit=QuantumCircuit(5)

def fc(x): return 0 # constnat
def fb(x): return x & 1 # balanced

U = oracle_matrix(4,1,fb)

circuit.x(4)
circuit.h([0,1,2,3])
circuit.unitary(U, [0,1,2,3,4])
circuit.h([0,1,2,3])

circuit.measure([0,1,2,3], ["m0", "m1", "m2", "m3"])

print(circuit.run(shots=1000))

