"""Day 2: metrics_demo.py(학습자료 그대로)의 확정 정답 값. 정답지의 변형 3종 표를 그대로 재현한다."""
import pytest

from conftest import run_script
from metrics_demo import confusion, prf

Y_TRUE = [1, 1, 0, 1, 0, 0, 1, 0, 1, 1]

# (이름, y_pred, TP, FP, TN, FN, accuracy, precision, recall, f1)  — 정답지 Day 2 표
CASES = [
    ("기본", [1, 0, 0, 1, 1, 0, 1, 0, 1, 0], 4, 1, 3, 2, 0.7, 0.8, 2 / 3, 8 / 11),
    ("precision 낮춤", [1, 1, 0, 1, 1, 1, 1, 1, 1, 1], 6, 3, 1, 0, 0.7, 6 / 9, 1.0, 0.8),
    ("recall 낮춤", [1, 0, 0, 0, 0, 0, 1, 0, 0, 0], 2, 0, 4, 4, 0.6, 1.0, 1 / 3, 0.5),
]


@pytest.mark.parametrize("name,pred,tp,fp,tn,fn,acc,p,r,f1", CASES, ids=[c[0] for c in CASES])
def test_answer_key_table(name, pred, tp, fp, tn, fn, acc, p, r, f1):
    c = confusion(Y_TRUE, pred)
    assert (c["TP"], c["FP"], c["TN"], c["FN"]) == (tp, fp, tn, fn)
    m = prf(Y_TRUE, pred)
    assert m == pytest.approx({"accuracy": acc, "precision": p, "recall": r, "f1": f1})


def test_rounded_values_match_the_printed_table():
    """정답지는 소수 셋째 자리까지 적었다(0.667, 0.727, 0.333)."""
    base = prf(Y_TRUE, CASES[0][1])
    assert round(base["recall"], 3) == 0.667 and round(base["f1"], 3) == 0.727
    assert round(prf(Y_TRUE, CASES[1][1])["precision"], 3) == 0.667
    assert round(prf(Y_TRUE, CASES[2][1])["recall"], 3) == 0.333


def test_same_accuracy_different_error_type():
    """기본과 'Precision 낮춤'은 Accuracy가 같지만(0.7) 오류 성격(FP 늘고 FN 사라짐)이 다르다."""
    a, b = prf(Y_TRUE, CASES[0][1]), prf(Y_TRUE, CASES[1][1])
    assert a["accuracy"] == b["accuracy"] == 0.7
    assert b["precision"] < a["precision"] and b["recall"] > a["recall"]


def test_f1_is_harmonic_mean():
    m = prf(Y_TRUE, CASES[0][1])
    assert m["f1"] == pytest.approx(2 * m["precision"] * m["recall"] / (m["precision"] + m["recall"]))


def test_all_negative_predictions_gives_zero_not_zerodivision():
    m = prf(Y_TRUE, [0] * 10)
    assert m == {"accuracy": 0.4, "precision": 0.0, "recall": 0.0, "f1": 0.0}     # 양성 6, 음성 4 → 정답 4/10


def test_empty_input_is_safe():
    assert prf([], []) == {"accuracy": 0.0, "precision": 0.0, "recall": 0.0, "f1": 0.0}


def test_perfect_prediction():
    assert prf(Y_TRUE, Y_TRUE) == {"accuracy": 1.0, "precision": 1.0, "recall": 1.0, "f1": 1.0}


def test_confusion_positive_parameter_swaps_roles():
    """positive를 0으로 바꾸면 TP/TN, FP/FN의 의미가 뒤바뀐다(prf는 기본값 1만 사용)."""
    c1, c0 = confusion(Y_TRUE, CASES[0][1], positive=1), confusion(Y_TRUE, CASES[0][1], positive=0)
    assert (c0["TP"], c0["TN"], c0["FP"], c0["FN"]) == (c1["TN"], c1["TP"], c1["FN"], c1["FP"])


def test_script_prints_the_dict_documented_in_the_material():
    r = run_script("metrics_demo.py")
    assert r.returncode == 0
    assert "'accuracy': 0.7" in r.stdout and "'precision': 0.8" in r.stdout
    assert "0.6666666666666666" in r.stdout and "0.7272727272727272" in r.stdout


def test_hand_calculation_cross_check_without_the_demo_code():
    """손계산 검산: TP=4 FP=1 TN=3 FN=2 → P=4/5, R=4/6, F1=2·0.8·(2/3)/(0.8+2/3)."""
    p, r = 4 / 5, 4 / 6
    assert prf(Y_TRUE, CASES[0][1])["f1"] == pytest.approx(2 * p * r / (p + r))
