"""独立复核课堂实验。直接运行打印结果，加 --embed 可重建网页中的随机样本。"""
import argparse
import base64
from pathlib import Path
import re
import numpy as np

T = np.arange(101)
TRUE = np.column_stack([np.minimum(T, 50), np.maximum(T - 50, 0)])
D = np.diff(np.eye(len(T)), n=2, axis=0)
LAMBDAS = [0, .1, 1, 10, 100, 1000, 10000]


def smooth(y, lam):
    """y 为 (轨迹数, 采样点数, 2)。多条轨迹共享一个系数矩阵。"""
    a = np.eye(len(T)) + lam * D.T @ D
    rhs = y.transpose(1, 0, 2).reshape(len(T), -1)
    return np.linalg.solve(a, rhs).reshape(len(T), -1, 2).transpose(1, 0, 2)


def moving_average(y):
    return np.stack([y[:, max(0, i-2):i+3].mean(1) for i in T], axis=1)


def score(z):
    squared = ((z - TRUE)**2).sum(axis=-1)
    return [np.sqrt(part.mean(axis=1)).mean() for part in (squared, squared[:, 45:56])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--embed', action='store_true')
    args = parser.parse_args()
    noise = np.stack([np.random.default_rng(s).standard_normal((20, 101, 2))
                      for s in (2026, 2027)])
    train, test = TRUE + 3 * noise
    scores = np.array([score(smooth(train, k)) for k in LAMBDAS])
    print("选参组  λ        全程(m)    弯道(m)")
    for k, (full, bend) in zip(LAMBDAS, scores):
        print(f"{k:>9}       {full:.5f}    {bend:.5f}")
    full, bend = [LAMBDAS[i] for i in scores.argmin(axis=0)]
    print(f"全程选 λ={full}，弯道选 λ={bend}")
    print("独立测试组       全程(m)    弯道(m)")
    results = [score(z) for z in (test, moving_average(test), smooth(test, bend), smooth(test, full))]
    for label, (a, b) in zip(['原始观测', '五点平均', f'λ={bend}', f'λ={full}'], results):
        print(f"{label:<12}    {a:.5f}    {b:.5f}")
    assert (full, bend) == (1000, 100)
    np.testing.assert_array_equal(np.round(results, 2),
        [[4.26, 4.31], [1.98, 1.84], [1.32, 1.14], [1.14, 1.60]])
    if args.embed:
        html = Path(__file__).with_name('index.html')
        data = base64.b64encode(noise.astype('<f8').tobytes()).decode()
        content, count = re.subn(r'const encodedNoise = "[^"]*";',
                                  f'const encodedNoise = "{data}";',
                                  html.read_text(encoding='utf-8-sig'))
        assert count == 1
        html.write_text(content, encoding='utf-8')


if __name__ == '__main__':
    main()
