# metrics_demo.py — 외부 라이브러리 없이 직접 계산해 원리 익히기
from collections import Counter

def confusion(y_true, y_pred, positive=1):
    c = Counter()
    for t, p in zip(y_true, y_pred):
        if p == positive and t == positive: c["TP"] += 1
        elif p == positive and t != positive: c["FP"] += 1
        elif p != positive and t != positive: c["TN"] += 1
        else: c["FN"] += 1
    return c

def prf(y_true, y_pred):
    c = confusion(y_true, y_pred)
    tp, fp, tn, fn = (c[k] for k in ("TP", "FP", "TN", "FN"))
    acc = (tp + tn) / max(len(y_true), 1)
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {"accuracy": acc, "precision": p, "recall": r, "f1": f1}

if __name__ == "__main__":
    y_true = [1, 1, 0, 1, 0, 0, 1, 0, 1, 1]   # 사람이 라벨링한 정답
    y_pred = [1, 0, 0, 1, 1, 0, 1, 0, 1, 0]   # LLM의 판단
    print(prf(y_true, y_pred))
