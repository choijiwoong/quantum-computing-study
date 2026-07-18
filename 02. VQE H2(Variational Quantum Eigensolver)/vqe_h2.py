import pennylane as qml
from pennylane import qchem
from pennylane import numpy as np

symbols = ["H", "H"]
coordinates = np.array([0.0, 0.0, -0.37, 0.0, 0.0, 0.37])

print("분자 정보를 계산 중 (해밀토니안 생성)...")
H, qubits = qchem.molecular_hamiltonian(symbols, coordinates, unit="angstrom")
print(f"필요한 큐비트 수: {qubits}")
print(f"해밀토니안 항 개수: {len(H.terms()[0])}")

electrons = 2
hf_state = qchem.hf_state(electrons, qubits)
print(f"\n초기 상태 (Hartree-Fock): {hf_state}")

singles, doubles = qchem.excitations(electrons, qubits)
print(f"단일/이중 여기 연산 개수: {len(singles)}개 / {len(doubles)}개")

dev = qml.device("lightning.qubit", wires=qubits)

@qml.qnode(dev)
def circuit(params):
    qml.BasisState(hf_state, wires=range(qubits))
    for i, excitation in enumerate(doubles + singles):
        if len(excitation) == 4:
            qml.DoubleExcitation(params[i], wires=excitation)
        else:
            qml.SingleExcitation(params[i], wires=excitation)
    return qml.expval(H)

n_params = len(doubles) + len(singles)
params = np.zeros(n_params, requires_grad=True)

optimizer = qml.GradientDescentOptimizer(stepsize=0.4)
max_iterations = 60
conv_tol = 1e-7

print("\n=== VQE 최적화 시작 ===")
energy_history = []

for it in range(max_iterations):
    params, energy = optimizer.step_and_cost(circuit, params)
    energy_history.append(energy)

    if it % 10 == 0 or it == max_iterations - 1:
        print(f"  Step {it:3d}:  에너지 = {energy:.8f} Hartree")

    # 최소 5번은 돌려본 뒤부터 수렴 체크 (초기 오탐 방지)
    if it > 5 and np.abs(energy_history[-1] - energy_history[-2]) < conv_tol:
        print(f"  → 수렴 완료 (step {it})")
        break

# 최종 에너지는 마지막으로 업데이트된 params로 다시 계산 (진짜 최종값)
final_energy = circuit(params)

exact_energy = -1.1361894539

print("\n=== 최종 결과 ===")
print(f"VQE로 계산한 바닥상태 에너지  : {final_energy:.8f} Hartree")
print(f"고전 화학의 정확한 참값(FCI)  : {exact_energy:.8f} Hartree")
print(f"오차                          : {abs(final_energy - exact_energy):.8f} Hartree")
print(f"오차(%)                       : {abs((final_energy-exact_energy)/exact_energy)*100:.4f} %")

chem_accuracy = 0.0016
if abs(final_energy - exact_energy) < chem_accuracy:
    print("\n✅ '화학적 정확도(chemical accuracy)' 기준을 통과했습니다.")
else:
    print("\n⚠️  화학적 정확도에는 못 미칩니다 (반복 횟수를 늘려보세요).")
