# Multi-Camera 3D Gaussian Reconstruction for Immersive Communication

**面向沉浸式通讯的多相机 3D 高斯重建研究**

用八台相机同步拍摄室内动态场景。每个时刻把六路画面送入预训练的 AnySplat，另外两路实拍留作验证。我主要做了多机位同步与标定核对、三维投影校正、头肩修正的时序控制，以及遮挡和背景露白的诊断。

Eight synchronized cameras captured indoor motion. Six views were used for reconstruction and two were held out for evaluation. The project investigates how camera alignment, temporal gating and source visibility affect novel-view quality with a frozen AnySplat model.

![Synthetic animation of the head-and-shoulder correction gate and the recorded regression counts](media/temporal-gate.gif)

*合成动画演示的是支持票数如何控制三维修正强度，右侧的 42 → 0 是真实序列的汇总结果。* [下载演示视频](media/temporal-gate.mp4)

## 主要结果

| 试验 | 结果 | 仍存在的问题 |
| --- | --- | --- |
| 共享三维仿射，group_10 的 5 个时刻 | 归一化全图 RGB L1，C1 **0.1319 → 0.1165**，C2 **0.1237 → 0.1014** | C1 人物区 L1 由 0.0583 上升到 0.0765，因此继续做局部修正 |
| 头肩修正的时序控制，group_10 的 1,740 帧 | 单帧触发 **42 → 0**，总启停 **198 → 48**。相对逐帧修正，两机的运动对齐头肩时序残差分别下降 **4.62%** 和 **3.52%** | 人物身份或锚点不可靠时立即回退，复杂遮挡仍可能闪动 |
| 共享三维静态背景，三种动作、两路留出 | 各段平均目标白区缩减均 **不足 1%**。后续归因中 **54.8%** 的残余白区缺少可靠纹理 | 遮挡、视野和纹理限制了可补区域 |

## 我是怎么做的

1. **建立留出评价。** 用拍手声同步八路录像，核对机位和标定；去畸变后按实际裁剪更新内参。预测及参数冻结后，再读取另外两台相机同一时刻的实拍。group_08 的官模基线覆盖 38 个时刻、76 张留出预测。
2. **定位整幅画面的偏位。** 对照窗框、桌边等静态结构，用独立的相机射线计算复核。根据源相机的投影约束拟合一份共享三维仿射，更新整场高斯的中心和协方差，再用原物理机位渲染。
3. **处理头肩漂移和启停跳动。** 根据多视角锚点限制修正范围和幅度。用连续支持、单帧缺口桥接和三帧渐变控制强度，保留身份不明时的当帧回退。
4. **检查失败分支。** 比较双头微调、替代深度、较高分辨率输入和遮挡分层。有些指标变好，但细节变软、边缘错位或接回视频时跳变。按同机位和同一时间段复核后决定是否采用。

[查看详细实验记录与失败分支](docs/experiments.md) · [查看复现范围和输入约定](docs/reproduction.md)

## 在本地运行

Python 3.10+。在仓库根目录运行：

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python -m reconstruction.verify_schedule data/group10_temporal_signals.csv
```

第三条命令用公开的逐帧支持票数和信任标记重新计算时序强度，对照归档中的 1,740 帧，并核对修正启停次数。仿射模块提供射线拟合、中心与协方差更新。单元测试用已知的合成变换验证这两步。

完整图像重建依赖原始录像、标定和 [AnySplat 上游实现](https://github.com/InternRobotics/AnySplat)。这里提供可运行的算法子模块、去图像的评估信号、汇总结果和实验说明。验证范围为同场地跨动作与跨片段。
