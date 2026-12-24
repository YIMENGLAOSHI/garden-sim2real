# 实验 1 结果指针

本实验的完整判读与反例仓名写在
[`../2026-12-25-structure-archival/RESULT.md`](../2026-12-25-structure-archival/RESULT.md)
（同一份报告覆盖两项检验，避免结论分叉）。

一句话结论：**判定无效** —— `real` 在映射的 30 仓上零方差（模型预测被卡的 7 个仓
14 天内全部有非 `ci:` 提交），且零模型 RMSE=0 优于模型 0.483，
预注册增益门槛（≤0.85）不达标。产物：`map.json`、`pairs.csv`、`run_backtest.py`。
