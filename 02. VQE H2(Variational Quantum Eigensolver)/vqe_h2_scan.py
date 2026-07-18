import pennylane as qml
from pennylane import qchem
from pennylane import numpy as np
import matplotlib.pyplot as plt

def compute_energy_at_distance(distance):
    """주어진 원자 간 거리(Å)에서 VQE로 바닥상태 에너지를 계산"""
    symbols = ["H", "H"]
    coordinates = np.array([0.0, 0.0, -distance/2, 0.0, 0.0, distance/2])

    H, qubits = qchem.molecular_hamiltonian(symbols, coordinates, unit="angstrom")
    electrons = 2
    hf_state = qchem.hf_state(electrons, qubits)
    singles, doubles = qchem.excitations(electrons, qubits)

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

    energy_history = []
    for it in range(60):
        params, energy = optimizer.step_and_cost(circuit, params)
        energy_history.append(energy)
        if it > 5 and abs(energy_history[-1] - energy_history[-2]) < 1e-7:
            break

    return circuit(params)


# ============================================================
# 결합 길이를 0.3Å ~ 2.5Å까지 스캔
# ============================================================
distances = np.arange(0.3, 2.6, 0.15)
energies = []

print("=== 결합 길이별 에너지 스캔 시작 ===")
print(f"총 {len(distances)}개 지점 계산 (지점당 몇 초, 전체 1~2분 예상)\n")

for i, d in enumerate(distances):
    e = compute_energy_at_distance(d)
    energies.append(e)
    print(f"  [{i+1:2d}/{len(distances)}] 거리 = {d:.2f} Å  →  에너지 = {e:.6f} Hartree")

energies = np.array(energies)

# 최저 에너지 지점 = 가장 안정적인 결합 거리
min_idx = np.argmin(energies)
optimal_distance = distances[min_idx]
min_energy = energies[min_idx]

print("\n=== 결과 ===")
print(f"계산으로 찾은 최적 결합 거리 : {optimal_distance:.2f} Å")
print(f"그 지점의 에너지              : {min_energy:.6f} Hartree")
print(f"실제 실험값(참고)             : 약 0.74 Å")

# ============================================================
# 그래프 그리기
# ============================================================
plt.figure(figsize=(9, 6))
plt.plot(distances, energies, 'o-', color='#2563eb', linewidth=2, markersize=6)
plt.axvline(x=optimal_distance, color='#dc2626', linestyle='--', alpha=0.7,
            label=f'계산된 최적 거리: {optimal_distance:.2f} Å')
plt.axvline(x=0.74, color='#16a34a', linestyle=':', alpha=0.7,
            label='실측 결합 거리: 0.74 Å')
plt.xlabel('원자 간 거리 (Å)', fontsize=12)
plt.ylabel('에너지 (Hartree)', fontsize=12)
plt.title('H₂ 분자의 포텐셜 에너지 곡선 (VQE 계산)', fontsize=13)
plt.legend(fontsize=10)
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('h2_energy_curve.png', dpi=150)
print("\n그래프 저장됨: h2_energy_curve.png")
