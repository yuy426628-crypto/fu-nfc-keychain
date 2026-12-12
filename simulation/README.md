# 三阳开泰 · NFC 天线扫频

参数取自 [V6 单板的实际布线](../hardware/新春福字钥匙扣_三阳开泰/pcb/PCB1.epcb2)。五匝线圈长约 680.58 mm。计入引线、跨线和两个过孔，芯片两端之间的铜路径长约 721.74 mm。根据单板布线估算，端口等效电感约 **2.107 µH**，直流串联电阻约 **0.907 Ω**。

本次用嘉立创 EDA 的 NGspice 42 共享库独立运行等效电路。芯片输入电容取 50 pF，调谐电容 C1 取 8.2 pF。板上总寄生电容需实测，先比较三组假定值。

| 寄生电容 | 阻抗峰值频率 | 13.56 MHz 时的阻抗幅值 |
| ---: | ---: | ---: |
| 2 pF | 14.132 MHz | 2.261 kΩ |
| 5 pF | 13.792 MHz | 5.320 kΩ |
| 8 pF | 13.476 MHz | 13.292 kΩ |

![不同寄生电容下的阻抗幅值曲线](resonance.png)

**首样建议**　C1 先装 8.2 pF。先临时固定背盖和挂环，测量谐振并用手机验证实际读写，再封盖。若需下移谐振频率，增大 C1。若需上移，减小 C1。可对照 [C1 调谐比较](tuning.csv) 选择下一档试装值。

## 如何理解结果

- 线圈支路用电感和电阻串联表示，另将芯片电容、C1 和寄生电容并联到端口。交流电流源为 1 mA，端口复电压除以电流得到复阻抗。
- 铜厚假设为 35 µm，过孔铜厚为 20 µm，板厚为 1.6 mm。电感来自布线中心线积分，电阻为 20 °C 的直流近似值。单独线圈的分布电容估算没有计入背盖、焊盘、引线或金属环。三种寄生值分别代表整个端口的寄生，已包含线圈贡献。
- 每组从 10 到 18 MHz 扫描 8001 点，步进 1 kHz。固定 C1 后，将芯片电容分别设为 47.5、50、52.5 pF，各与三种寄生值组合，阻抗峰值频率范围为 13.229–14.435 MHz。
- 模型没有模拟芯片整流、频率相关交流损耗、近旁金属、手机耦合和通信协议。上述峰值仅供调谐参考，无法据此判定读写距离或启动性能。

## 复核

以下命令在仓库的 `simulation` 目录执行。

1. [geometry.txt](geometry.txt) 记录单板哈希、布线提取值与积分收敛检查。用 Node.js 运行 `node extract_coil.cjs --cap`，将输出与记录比对。脚本默认读取仓库中的单板，也可以在 `--cap` 前传入自己的 PCB 文件路径。若修改过布线，需同步调整 [run_simulation.py](run_simulation.py) 的 `L_COIL` 和 `R_COIL`。
2. [baseline.cir](baseline.cir) 对应 50 pF 芯片与 2 pF 寄生，[netlists](netlists/) 包含全部九组独立网表。对应结果在 [baseline.csv](baseline.csv)、[summary.csv](summary.csv) 和 [sweep.csv](sweep.csv)。
3. 在 Windows x64 上，使用 64 位 Python 3 运行 `python run_simulation.py --dll "ngspice.dll 的实际路径"`。引擎来源为[嘉立创仿真引擎仓库](https://github.com/easyeda/easyeda-simulation-engine/tree/main/config)，脚本会核对 DLL 的 SHA-256。每一点都与解析式 `Z = 1 / (1/(R+jωL) + jωC总)` 核对。此次 [引擎日志](engine.log) 提示找不到可选启动文件 spinit，所有 21 次扫频均通过逐点检查。
4. 可选运行 `python plot_results.py` 从 CSV 重画曲线。绘图使用 Pillow 和微软雅黑字体。
