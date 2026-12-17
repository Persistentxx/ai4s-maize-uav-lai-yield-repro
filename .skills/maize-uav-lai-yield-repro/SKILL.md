---
name: maize-uav-lai-yield-repro
description: Reproduce the core LAI and yield-estimation figures, digitized statistics, and scientific claims of Wang et al. (2020) from the published PDF when raw UAV data are unavailable. Use for this repository's PDF digitization, audit, visualization, and GitHub Pages build; do not present digitized pixels as original observations or retrain models without raw data.
---

# 玉米无人机 LAI 与产量估算论文复现工作流

## 任务边界

复现王来刚等（2020）《基于无人机遥感的玉米叶面积指数与产量估算》的核心图表与统计结论：

- 表 1：5 种植被指数公式；
- 表 2：5 个 LAI 线性监测模型、R²、SE、RE、RMSE；
- 图 1：NDVI、EVI、GNDVI 的 LAI 实测值—预测值散点；
- 图 2：5 种植被指数 × 4 个时期/累积方案的 R² 与 RMSE 热图；
- 图 3–4 与正文：估产最优方程、应用范围和示范验证误差。

论文未提供原始小区反射率、逐株 LAI 或测产数据。因此：

1. 不重新拟合原模型，不虚构原始观测；
2. 从最终渲染页面数字化公开图件，生成可审计的派生数据；
3. 论文明确报告的表值、公式和结论作为“文献报告值”；
4. 数字化重算值单列为“数字复算值”，两者不一致时必须公开说明；
5. 不使用论文报告指标反向调参生成散点。

## 输入规范

- `--pdf`：合法获取的论文 PDF，6 页，文章编号 1005-0906(2020)06-0088-06。
- PDF SHA-256 写入 `data/source_metadata.json`，用于确认版次。
- 论文中的图是低分辨率嵌入位图：图 1 约 350×320 px/面板；图 2 由分段位图与蒙版组成。必须渲染最终页面，不能直接分析未应用蒙版的原始嵌入对象。
- 所有坐标只采用图内可见证据；不存在的原始数据不能补造。

## 执行流程

### 1. 论文抽取与出处审计

1. 用 PDF 解析工具提取全文、页码、DOI、表题、图题与报告指标。
2. 将表 1、表 2 和正文核心结论结构化到 `data/extracted/`。
3. 保留原文的特殊之处：表 1 的 OSAVI 分母文本层与图像均显示 `+0.6`；GNDVI 原表也按论文排印记录。不得悄悄改成教科书公式而不说明。
4. 计算 PDF 哈希并记录来源，不把受版权保护的整篇 PDF 复制到公开仓库。

### 2. 图 1 散点数字化

1. 按 xref 提取 GNDVI、EVI、NDVI 三张面板图。
2. 根据坐标轴长直线与成对刻度像素建立线性映射，轴范围均为 LAI 3–8。
3. 空心方形标记外框为 12×12 px、内白区为 8×8 px。用边框黑度与内部白度计算模板分数。
4. 只在绘图区内查找局部最大；采用模板分数阈值 0.79 和 5 px 非极大值抑制，按分数选取每面板 30 个最高置信标记，与正文独立验证 `n=30` 对齐。
5. 输出实测 LAI、预测 LAI、模板分数和像素坐标。
6. 对重叠标记导致的漏检、误检和轴映射约 ±0.02 LAI 的不确定性进行审计。

### 3. 图 2 热图数字化

1. 识别实际结构为两幅 5×4 灰度热图，而不是柱状图。
2. 行为 NDVI、EVI、SAVI、OSAVI、GNDVI；列为 T1、T2、T3、T1-3。
3. 在每格中心读取灰度，并在相邻色标渐变条上找到同灰度位置。
4. 左色标按可见端点与刻度解释为 R² 0.2–1.0；右色标按可见 200–1000 刻度解释为 RMSE。
5. 输出 20 个 R² 与 20 个 RMSE 数字化值、灰度和色标位置。
6. 灰度色标量化粗糙；数字化值只用于图表复现和趋势核对，不替代作者原始数值。

### 4. 定量复算与一致性检查

1. 对数字化散点计算均值、偏差、MAE、RMSE、MAPE 和相关系数；与论文报告的 RE/RMSE 并列，不强行一致。
2. 对热图检查 40 个单元格完整性、范围、最优点和单时期/累积方案差异。
3. 对论文明确值做独立核对：
   - LAI 最优报告指标：GNDVI，RE 8.3%，RMSE 1.021；
   - 估产最优报告指标：T1-3 GNDVI，R²=0.87，RMSE=405.42 kg/hm²；
   - 估产公式：`Y = 13226 × sum(GNDVI_T1..T3) + 3887`；
   - 示范区 LAI 2.8–5.1，产量 4800–8445 kg/hm²；
   - 18 样点 LAI 平均相对误差 7.5%，产量平均相对误差 8.8%。
4. 当数字化色标结果与文字报告值不一致，记录为“复现风险/图形量化差异”，不得通过改数据掩盖。

### 5. 可视化与发布

1. 生成响应式静态站点：原文脉络、方法、交互散点、交互热图、报告值与复算值对照、限制说明。
2. 图表支持按指数切换、查看点值/单元格值、R²/RMSE 切换；无网络依赖。
3. 页面必须可直接从仓库根目录 `index.html` 浏览，并由 GitHub Pages 发布。
4. 报告链接到自定义 SKILL、代码、数字化 CSV、结果 JSON 与运行日志。

## 质量检查

- Skill 校验器通过，frontmatter 只有合法 `name` 与 `description`。
- 散点 CSV 恰含 3×30 行；所有 LAI 位于 3–8；无 NaN。
- 热图 CSV 恰含 5×4×2=40 行；R² 位于 0.2–1.0；RMSE 位于 200–1000。
- 重新运行 `scripts/reproduce.py` 后，JSON 指标可由 CSV 确定性重算。
- 站点在桌面与 320 px 宽度无横向溢出，键盘可操作，色彩不是唯一编码。
- 所有页面文案区分“论文报告”“像素数字化”“本次复算”“局限/假设”。
- 仓库不含手机号、邮箱、密钥、未脱敏个人数据或整篇受版权保护 PDF。

## 输出

- `data/digitized/*.csv`
- `data/extracted/*.csv`、`paper_claims.json`
- `results/summary.json`、`results/digitization_audit.json`
- `index.html`、`assets/style.css`、`assets/app.js`、`assets/data.js`
- `workflow/invocation_log.md`

