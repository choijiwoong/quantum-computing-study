import pennylane as qml
import numpy as np
import matplotlib.pyplot as plt
import time

def oracle(marked_bits, wires):
    """정답 항목에만 '마이너스 표시(위상 반전)'를 몰래 붙이는 연산"""
    zero_bits = [w for w, b in zip(wires, marked_bits) if b == 0]
    for w in zero_bits:
        qml.PauliX(wires=w)

    control_wires = wires[:-1]
    target_wire = wires[-1]
    qml.Hadamard(wires=target_wire)
    qml.MultiControlledX(wires=control_wires + [target_wire])
    qml.Hadamard(wires=target_wire)

    for w in zero_bits:
        qml.PauliX(wires=w)


def diffusion(wires):
    """평균에서 벗어난 항목(=오라클이 표시한 정답)을 증폭시키는 연산"""
    for w in wires:
        qml.Hadamard(wires=w)
        qml.PauliX(wires=w)

    control_wires = wires[:-1]
    target_wire = wires[-1]
    qml.Hadamard(wires=target_wire)
    qml.MultiControlledX(wires=control_wires + [target_wire])
    qml.Hadamard(wires=target_wire)

    for w in wires:
        qml.PauliX(wires=w)
        qml.Hadamard(wires=w)


def build_circuit(n_qubits, dev):
    wires = list(range(n_qubits))

    @qml.qnode(dev)
    def circuit(marked_bits, n_iterations):
        for w in wires:
            qml.Hadamard(wires=w)
        for _ in range(n_iterations):
            oracle(marked_bits, wires)
            diffusion(wires)
        return qml.probs(wires=wires)

    return circuit


# ============================================================
# 1부: 12큐비트(4096개 항목)로 "확률이 파도처럼 커지는" 곡선 그리기
# ============================================================
print("=== 1부: 12큐비트, 반복 횟수별 확률 변화 ===\n")

n1 = 12
N1 = 2 ** n1
target1 = 777  # 찾을 항목 (아무 숫자나 가능, 0~4095)
marked_bits1 = [int(b) for b in format(target1, f'0{n1}b')]
optimal_iters1 = int(np.floor(np.pi / 4 * np.sqrt(N1)))

print(f"탐색 공간 크기: {N1:,}개")
print(f"찾을 항목 인덱스: {target1}")
print(f"이론상 최적 반복 횟수: {optimal_iters1}")
print(f"(참고: 고전적으로는 평균 {N1//2:,}번 확인해야 함)\n")

dev1 = qml.device("lightning.qubit", wires=n1)
circuit1 = build_circuit(n1, dev1)

sample_points = sorted(set(list(range(0, optimal_iters1 + 15, 3)) + [optimal_iters1]))
probs_at_target = []

for it in sample_points:
    probs = circuit1(marked_bits1, it)
    p_target = probs[target1]
    probs_at_target.append(p_target)
    marker = "  ← 이론상 최적점" if it == optimal_iters1 else ""
    print(f"  반복 {it:3d}회: 정답을 찾을 확률 = {p_target:.4f}{marker}")

# 그래프
plt.figure(figsize=(9, 6))
plt.plot(sample_points, probs_at_target, 'o-', color='#2563eb', linewidth=2)
plt.axvline(x=optimal_iters1, color='#dc2626', linestyle='--', alpha=0.7,
            label=f'이론상 최적 반복 횟수: {optimal_iters1}')
plt.axhline(y=1/N1, color='gray', linestyle=':', alpha=0.7,
            label=f'초기 확률(무작위 추측): {1/N1:.5f}')
plt.xlabel('반복 횟수', fontsize=12)
plt.ylabel('정답을 측정할 확률', fontsize=12)
plt.title(f'Grover 탐색: {N1:,}개 항목 중 1개 찾기', fontsize=13)
plt.legend(fontsize=10)
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('grover_probability_curve.png', dpi=150)
print("\n그래프 저장됨: grover_probability_curve.png")


# ============================================================
# 2부: 실제 20큐비트(약 105만 개 항목)로 스케일 테스트
# ============================================================
print("\n\n=== 2부: 20큐비트, 실제 스케일 테스트 ===")
print("(연산량이 커서 몇 분 정도 걸릴 수 있습니다)\n")

n2 = 20
N2 = 2 ** n2
target2 = 424242
marked_bits2 = [int(b) for b in format(target2, f'0{n2}b')]
optimal_iters2 = int(np.floor(np.pi / 4 * np.sqrt(N2)))

print(f"탐색 공간 크기: {N2:,}개")
print(f"찾을 항목 인덱스: {target2}")
print(f"이론상 최적 반복 횟수: {optimal_iters2}")
print(f"고전적으로 필요한 평균 확인 횟수: {N2//2:,}번\n")

dev2 = qml.device("lightning.qubit", wires=n2)
circuit2 = build_circuit(n2, dev2)

print("계산 시작... (진행 상황 표시 없이 끝까지 기다려주세요)")
start_time = time.time()
probs2 = circuit2(marked_bits2, optimal_iters2)
elapsed = time.time() - start_time

p_found = probs2[target2]

print(f"\n=== 2부 결과 ===")
print(f"소요 시간: {elapsed:.1f}초")
print(f"{optimal_iters2}번의 양자 반복만으로 정답을 찾을 확률: {p_found:.4f} ({p_found*100:.2f}%)")
print(f"\n비교:")
print(f"  고전 방식 평균 확인 횟수 : {N2//2:,}번")
print(f"  Grover 반복 횟수         : {optimal_iters2}번")
print(f"  이론적 배수 차이         : 약 {(N2//2)/optimal_iters2:,.0f}배")
