# AI4S 玉米无人机遥感论文复现

复现王来刚等（2020）《基于无人机遥感的玉米叶面积指数与产量估算》的核心图表与统计结论。项目以自建 SKILL 先规定科学边界与执行流程，再用 Python 完成公开图件数字化、确定性复算、审计和交互网页构建。

**在线交互报告：** <https://persistentxx.github.io/ai4s-maize-uav-lai-yield-repro/>

## 文献

王来刚, 徐建华, 贺佳, 李冰, 杨秀忠, 王利军, 郭燕. 基于无人机遥感的玉米叶面积指数与产量估算[J]. 玉米科学, 2020, 28(6): 88–93. DOI: 10.13597/j.cnki.maize.science.20200613.

本仓库不分发受版权保护的论文 PDF。需要使用数字化脚本时，请自行合法获取同版 6 页 PDF；其 SHA-256 应为：

```text
553800d5f1e1a3b1ca71215393de6c75512ce30cd9fbcc86da4a9456d25ad6c3
```

## 复现了什么

- 表 1：NDVI、EVI、SAVI、OSAVI、GNDVI 五种植被指数的论文排印公式与审计注记。
- 表 2：5 个 LAI 线性监测模型、R²、SE、RE、RMSE。
- 图 1：GNDVI、EVI、NDVI 三个实测—预测散点面板，每面板 30 个高置信数字化标记。
- 图 2：5 个植被指数 × 4 个时期/累积方案的两幅热图，共 40 个 R²/RMSE 单元。
- 图 3–4 与正文：最优估产方程、示范 LAI/产量范围、18 样点验证误差。

## 自建 SKILL

项目专用工作流位于：

```text
.skills/maize-uav-lai-yield-repro/SKILL.md
```

它不是安装后未使用的说明文档。项目先创建并校验该 SKILL，再重新加载它驱动后续步骤；阶段输出见 [workflow/invocation_log.md](workflow/invocation_log.md)。

SKILL 的核心约束：

1. 无原始反射率、逐株 LAI 与测产数据时，不重新训练原模型，不虚构原始观测；
2. 论文明确表格值、最终图像像素数字化值和本次复算值必须分开；
3. 数字化必须记录轴标定、模板、阈值、色标和非极大值抑制；
4. 复算差异作为发现公开，不能为了贴合论文而反向改点或调色标；
5. 结果必须由静态网页、CSV、JSON 和浏览器测试共同验收。

## 主要结果

### LAI 监测

论文表 2 报告 GNDVI 验证最优：RE 8.3%，RMSE 1.021；NDVI、EVI 也保持较高拟合与验证稳定性。

从图 1 可分离散点得到的复算结果为：

| 指数 | 数字化 RMSE | 论文报告 RMSE | 数字化 MAPE | 论文报告 RE |
|---|---:|---:|---:|---:|
| NDVI | 0.411 | 1.113 | 6.84% | 9.7% |
| EVI | 0.305 | 1.177 | 4.55% | 9.5% |
| GNDVI | 0.424 | 1.021 | 6.52% | 8.3% |

数字化点只保留高置信、可分离的空心方形标记；重叠会漏掉部分离群点，因此像素复算显著低估原始数据误差。论文表 2 是作者原始数据的结果，数字化值只用于核验范围和趋势。

### 估产模型

论文文字报告最优方案为 **GNDVI T1–T3 累积三时期**：

```text
R² = 0.87
RMSE = 405.42 kg/hm²
Y = 13226 × sum(GNDVI_Ti, i=1..3) + 3887
```

灰度色标数字化得到的最优单元同样是 GNDVI T1–T3，反算 R² 约为 0.996；RMSE 最低梯队为 GNDVI T1–T3 与 NDVI T1–T3，约为 209.1 kg/hm²。GNDVI 的数字化趋势为：

```text
R²:   T1 0.472 < T3 0.735 < T2 0.864 < T1-3 0.996
RMSE: T1 867.8 > T3 594.3 > T2 337.9 > T1-3 209.1
```

这支持“累积多时期改善估产”的方向性结论，但热图灰度分箱不能精确还原作者报告的 0.87/405.42。

## 审计发现

- **报告值 ≠ 像素复算值**：散点和热图都存在数值差异，项目将其明确列为限制，而非通过调整数字化结果隐藏。
- **OSAVI 公式排印**：论文表内分母显示 `+0.6`，不同于常见的 `+0.16` 形式。
- **GNDVI 公式排印**：论文表内可见项为 `(Rred-Rg)/(Rred+Rgreen)`，不同于常见的 `(NIR-Green)/(NIR+Green)`。
- 没有原始反射率时，不能绕过这些歧义重新计算指数；项目按原文记录并提醒复核。

## 仓库结构

```text
.
|-- .skills/maize-uav-lai-yield-repro/SKILL.md
|-- assets/
|   |-- app.js
|   |-- data.js
|   |-- favicon.svg
|   `-- style.css
|-- data/
|   |-- digitized/
|   |   |-- lai_scatter_digitized.csv
|   |   |-- yield_heatmap_digitized.csv
|   |   `-- digitization_audit.json
|   |-- extracted/
|   |   |-- paper_claims.json
|   |   |-- table1_vegetation_indices.csv
|   |   `-- table2_lai_models.csv
|   `-- source_metadata.json
|-- results/
|   |-- digitization_audit.json
|   |-- summary.json
|   |-- validation_report.md
|   `-- browser_test.json
|-- scripts/
|   |-- digitize_paper.py
|   |-- reproduce.py
|   |-- build_site.py
|   `-- test_site.py
|-- workflow/invocation_log.md
|-- favicon.ico
|-- index.html
`-- requirements.txt
```

## 本地复现

```powershell
python -m pip install -r requirements.txt

# 需要自行准备同版论文 PDF
python scripts/digitize_paper.py --pdf C:\path\to\paper.pdf

# 仅用仓库内数字化 CSV 也可完成确定性复算与建站
python scripts/reproduce.py
python scripts/build_site.py
```

把 `index.html` 放到任意静态服务器即可查看。浏览器测试脚本通过 Chrome DevTools Protocol 检查桌面、320 px 移动视口、指数切换、R²/RMSE 切换、热图选择和控制台错误。

## 数据说明

- `measured_lai`、`predicted_lai` 是坐标轴像素经线性标定后的图件数字复刻值，不是原始试验记录。
- 每个散点附 `template_score` 与图内像素坐标。
- 每个热图单元附 `gray_level` 与 `gradient_position_px`。
- 所有数据均无个人联系方式、密钥或未公开研究数据。

本项目面向教学与方法复现。引用论文结论时，应以作者原文和原始表值为准，并把本仓库的数字化值注明为派生估计。
