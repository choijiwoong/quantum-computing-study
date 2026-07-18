import pennylane as qml
import numpy as np

# 시뮬레이터 준비: 큐비트 2개짜리 "가상의 양자컴퓨터"를 만든다고 생각하면 됩니다
dev = qml.device("lightning.qubit", wires=2)

@qml.qnode(dev)
def chsh_circuit(angle_a, angle_b):
    """
    두 개의 큐비트를 '얽힘' 상태로 만든 뒤,
    각각을 angle_a, angle_b라는 서로 다른 각도로 측정하는 회로.
    """
    # --- 여기가 '얽힘'을 만드는 핵심 두 줄 ---
    qml.Hadamard(wires=0)      # 큐비트 0을 '동전을 공중에 띄운 상태(중첩)'로 만듦
    qml.CNOT(wires=[0, 1])     # 큐비트 0과 1을 서로 얽어버림 (이제 둘은 하나처럼 행동)
    # -----------------------------------------

    # 측정 각도를 다르게 주는 부분 (동전을 어느 각도에서 관찰할지 정하는 것과 비슷)
    qml.RY(angle_a, wires=0)
    qml.RY(angle_b, wires=1)

    # 두 큐비트의 측정 결과가 얼마나 '같이 움직이는지(상관관계)' 반환
    return qml.expval(qml.PauliZ(0) @ qml.PauliZ(1))


def run_chsh_experiment():
    # 벨 부등식 위반을 최대로 끌어내는 표준 각도 조합 (라디안 단위)
    a  = 0
    a2 = np.pi / 2
    b  = np.pi / 4
    b2 = 3 * np.pi / 4

    # 4가지 각도 조합에서 각각 상관관계를 측정
    E_ab   = chsh_circuit(a, b)
    E_ab2  = chsh_circuit(a, b2)
    E_a2b  = chsh_circuit(a2, b)
    E_a2b2 = chsh_circuit(a2, b2)

    # CHSH 부등식: 이 조합값(S)이 고전 물리에서는 절대 2를 못 넘음
    S = E_ab - E_ab2 + E_a2b + E_a2b2

    print("=== 개별 상관관계 측정값 ===")
    print(f"E(a,b)   = {E_ab:.4f}")
    print(f"E(a,b')  = {E_ab2:.4f}")
    print(f"E(a',b)  = {E_a2b:.4f}")
    print(f"E(a',b') = {E_a2b2:.4f}")
    print()
    print(f"CHSH 값 S = {S:.4f}")
    print(f"고전 물리 한계(벨 부등식)  : 2.0000")
    print(f"양자역학 이론 최댓값       : {2*np.sqrt(2):.4f}")
    print()
    if S > 2.0:
        margin = ((S - 2.0) / 2.0) * 100
        print(f"✅ 벨 부등식 위반 확인! 고전 한계를 {margin:.1f}% 초과했습니다.")
        print("   → 이 결과는 '숨겨진 고전적 설명'으로는 재현 불가능합니다.")
    else:
        print("❌ 위반이 감지되지 않음 (회로나 각도 설정을 확인하세요)")


if __name__ == "__main__":
    run_chsh_experiment()
