# K3 仿真器保真度与 sim-to-real 差距量化协议 · 千界花园（K 系）


> [!NOTE]
> **📌 仓库状态** · 🟢 活跃 · `Python` · 最近推送 2026-12-25 · 提交历史见 [commits](https://github.com/YIMENGLAOSHI/garden-sim2real/commits/main) · **千界花园 K3 系**
> 🏠 [账户主页](https://github.com/YIMENGLAOSHI) ｜ 🗂 [全目录 garden-index](https://github.com/YIMENGLAOSHI/garden-index) ｜ 📜 [运营登记 garden-registry](https://github.com/YIMENGLAOSHI/garden-registry)

数字孪生/AI 势函数的 sim-real 差距必须在**留出的、未参与标定的条件**上单独量化；只报告标定点差距等于没有量化。

## 仓库档案

| 项 | 值 |
|---|---|
| 一句话定位 | 仿真器保真度与 sim-to-real 差距量化协议 |
| 所属体系 | 千界花园 K3 系 |
| 主语言 | Python |
| 提交 / 最近推送 | 30 次提交 / 2026-12-10 |
| 当前状态 | 🟢 活跃 |
| 根目录内容 | `LICENSE` `NOTICE.md` `docs/` `ledger/` `patents/` `templates/` `tools/` |

> 本仓公开的是**方法、模板与可核对记录**，不是既成结论。判定与数字以带锚点的 `docs/` / `ledger/` 记录为准；未经外部复核的主张一律默认 **Suspended**，编译或自检通过不等于语义正确。

## 目录说明

| 目录 | 用途 |
|---|---|
| `tools/` | `gap_metrics.py`（bias / RMSE / nRMSE / 最大差距）与夹具 `_pairs.csv` |
| `docs/` | 立项说明书、数据纪律、复用矩阵等治理文档 |
| `templates/` | 预注册模板、阶段门评审表 |
| `ledger/` | 追加式台账：每条判定的五态结论与原始文件哈希，只追加不改写 |
| `patents/` | 专利判定说明（不立/模板/草案） |

## 复现命令

```bash
# 自测（与 CI 一致）
python3 tools/selftest.py

# 对条件配对 CSV（列 condition,sim,real）算差距
python3 tools/gap_metrics.py --pairs tools/_pairs.csv
```

未在本机验证：无。

## 🔗 关联项目

| 项目 | 关系 |
|---|---|
| [garden-gatekeeper](https://github.com/YIMENGLAOSHI/garden-gatekeeper) | 适用域维度深化 |
| [garden-opt-baseline](https://github.com/YIMENGLAOSHI/garden-opt-baseline) | 预算对齐上游 |

**完整目录**：[garden-index](https://github.com/YIMENGLAOSHI/garden-index)
