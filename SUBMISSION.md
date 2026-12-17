# 作业提交信息

以下字段可直接用于作业提交表；仓库与页面均为公开访问。

## 1. GitHub 用户名

```text
Persistentxx
```

## 2. 仓库名称

```text
ai4s-maize-uav-lai-yield-repro
```

## 3. 完整 GitHub 仓库链接

```text
https://github.com/Persistentxx/ai4s-maize-uav-lai-yield-repro
```

## 4. GitHub Pages 访问链接

```text
https://persistentxx.github.io/ai4s-maize-uav-lai-yield-repro/
```

## 5. SKILL 与项目说明

本项目复现王来刚等（2020）《基于无人机遥感的玉米叶面积指数与产量估算》的核心图表与统计结论。论文没有公开原始 UAV 反射率、逐株 LAI 和测产数据，因此项目不虚构观测或重新拟合原模型，而是先建立项目专用 SKILL，再调用它驱动论文抽取、图件数字化、确定性复算、批判审计与交互网页发布。SKILL 位于 `.skills/maize-uav-lai-yield-repro/SKILL.md`，明确限定输入、科学边界、步骤、质量断言和输出。数据预处理阶段结构化表 1 的 5 个公式、表 2 的 5 个 LAI 模型及正文报告指标；对图 1 使用 12×12 空心方形边框与 8×8 内部白区模板匹配，只在绘图区内选择高置信中心，得到 GNDVI、EVI、NDVI 各 30 点，共 90 行。图 2 经最终页面渲染后识别为两幅 5×4 灰度热图，通过单元格灰度与相邻色标渐变匹配，得到 20 个 R² 和 20 个 RMSE。Python 复算脚本对范围、行数和缺失值作确定性断言，并计算散点 RMSE、MAE、MAPE、偏差与相关。论文报告 GNDVI 的 LAI 验证最优，RE 为 8.3%，RMSE 为 1.021；累计三时期 GNDVI 估产最优，R²=0.87，RMSE=405.42 kg/hm²，公式为 Y=13226×ΣGNDVI_Ti+3887。数字化热图的趋势比较支持累计多时期改善，但粗灰度色标反算值与文字报告值不完全一致，项目将其作为限制公开，而不反向调参。项目还发现 OSAVI 和 GNDVI 原表公式排印异常并保留原文注记。网页提供可交互散点、R²/RMSE 热图、模型表、复现流程、代码与开放数字化数据，并通过桌面、320 px 移动视口与交互自动化测试。整个项目区分论文报告值、像素数字化值与本次复算值，强调透明、可重复、可质疑的 AI4S 科研工作流。
