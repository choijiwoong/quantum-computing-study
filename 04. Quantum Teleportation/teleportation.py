import pennylane as qml
import numpy as np

# ============================================================
# 큐비트 배치
#   wire 0: 앨리스가 "전달하고 싶은" 원본 큐비트
#   wire 1: 앨리스가 갖는 얽힌 큐비트 (밥의 것과 한 쌍)
#   wire 2: 밥이 갖는 얽힌 큐비트 (최종적으로 원본 상태가 복제될 자리)
# ============================================================

dev = qml.device("lightning.qubit", wires=3)


@qml.qnode(dev)
def teleport_circuit(theta, phi):
    """
    theta, phi: 앨리스가 전달하고 싶은 '알 수 없는 상태'를 만드는 각도.
    이 두 각도로 원본 큐비트의 상태가 정해진다.
    """

    # --- 1단계: 앨리스가 전달할 '원본 상태' 준비 (wire 0) ---
    qml.RY(theta, wires=0)
    qml.RZ(phi, wires=0)

    # --- 2단계: 앨리스와 밥이 나눠 가질 얽힌 쌍 생성 (wire 1, 2) ---
    qml.Hadamard(wires=1)
    qml.CNOT(wires=[1, 2])

    # --- 3단계: 앨리스가 자기 큐비트 두 개(원본+얽힌쪽)를 '벨 측정' ---
    # 이 측정 자체가 "결과를 고전 2비트로 뽑아내는" 과정을 회로로 흉내낸 것
    qml.CNOT(wires=[0, 1])
    qml.Hadamard(wires=0)

    # --- 4단계: 밥이 (측정 결과 대신) 조건부 보정 연산을 적용 ---
    # 실제 실험에서는 앨리스가 측정한 고전 비트를 '전화로 알려주고' 이 보정을 하지만,
    # 시뮬레이터 안에서는 얽힘을 그대로 유지한 채 '제어 게이트'로 같은 효과를 재현한다
    qml.CNOT(wires=[1, 2])
    qml.CZ(wires=[0, 2])

    # wire 2(밥의 큐비트)가 원본과 같은 상태인지 확인하기 위해
    # 원본을 만들 때 쓴 것과 같은 축으로 기댓값을 측정
    return qml.expval(qml.PauliZ(2)), qml.expval(qml.PauliX(2)), qml.expval(qml.PauliY(2))


def reference_state_expectations(theta, phi):
    """검증용: 원본 큐비트 하나만 놓고 같은 각도로 만들었을 때 기댓값이 어떻게 나오는지 직접 계산"""
    dev_ref = qml.device("lightning.qubit", wires=1)

    @qml.qnode(dev_ref)
    def ref_circuit():
        qml.RY(theta, wires=0)
        qml.RZ(phi, wires=0)
        return qml.expval(qml.PauliZ(0)), qml.expval(qml.PauliX(0)), qml.expval(qml.PauliY(0))

    return ref_circuit()


def run_teleportation_test(theta, phi, label):
    print(f"=== 테스트: {label} (theta={theta:.3f}, phi={phi:.3f}) ===")

    bob_z, bob_x, bob_y = teleport_circuit(theta, phi)
    ref_z, ref_x, ref_y = reference_state_expectations(theta, phi)

    print(f"  밥의 큐비트 상태   : Z={bob_z:.4f}  X={bob_x:.4f}  Y={bob_y:.4f}")
    print(f"  원본 상태(참값)    : Z={ref_z:.4f}  X={ref_x:.4f}  Y={ref_y:.4f}")

    diff = np.sqrt((bob_z-ref_z)**2 + (bob_x-ref_x)**2 + (bob_y-ref_y)**2)
    print(f"  차이(오차)         : {diff:.6f}")

    if diff < 1e-6:
        print("  ✅ 원격전송 성공 — 밥의 큐비트가 원본과 완전히 동일한 상태가 됨\n")
    else:
        print("  ❌ 불일치 발생 — 회로 확인 필요\n")


if __name__ == "__main__":
    # 여러 임의의 상태로 테스트 (특정 값 하나만 우연히 맞은 게 아님을 확인)
    run_teleportation_test(theta=1.2, phi=0.7, label="임의 상태 1")
    run_teleportation_test(theta=2.5, phi=1.9, label="임의 상태 2")
    run_teleportation_test(theta=np.pi/3, phi=np.pi/5, label="임의 상태 3")
    run_teleportation_test(theta=0.0, phi=0.0, label="기본 상태(|0>)")
