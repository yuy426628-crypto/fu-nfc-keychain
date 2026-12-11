# 福字 NFC 天线端口交流扫频

在 Windows x64 电脑上，通过共享库接口运行嘉立创 EDA 专业版官方仿真引擎仓库随附的 NGspice 42。基准模型的端口阻抗幅值在 **14.197 MHz** 达到峰值，约为 **39.09 kΩ**。在 **13.56 MHz** 载波处，阻抗幅值约为 **2.024 kΩ**。这些数值来自线性等效电路，样板的谐振和装圈后的读写表现仍待实测。[嘉立创 EDA 仿真引擎](https://github.com/easyeda/easyeda-simulation-engine) · [NGspice 共享库接口](https://ngspice.sourceforge.io/shared.html)

![芯片输入电容为 50 pF 时的四条端口阻抗曲线。寄生电容从 0 增至 8 pF，峰值向低频移动。](resonance.png)

## 模型与边界

根据 PCB 的铜线几何尺寸估算，底层五匝线圈长约 **680.58 mm**，计入引线与过孔后总路径长约 **709.83 mm**。模型用 2.0875 µH 电感串联 0.887 Ω 电阻表示线圈，将这条支路与芯片输入电容、C1 及板上寄生电容并联在天线端口。交流电流源注入 1 mA，用端口复电压除以注入电流得到复阻抗。这一激励用于归一化阻抗，实际手机产生的磁场和芯片端电压需要单独测量。[单板 PCB 源文件](../hardware/新春福字钥匙扣/pcb/PCB1.epcb2)

| 参数 | 基准值 | 取值依据 |
| --- | ---: | --- |
| 线圈电感 | 2.0875 µH | 本次扫频采用的线圈估算值，待实测 |
| 线圈串联电阻 | 0.887 Ω | 本次采用的常数，频率相关铜损、附近金属和介质损耗尚待实测 |
| 芯片输入电容 | 50 pF | ST 数据表表 30，范围 47.5–52.5 pF，条件为 13.56 MHz、上电复位阈值、室温、晶圆 |
| 调谐电容 C1 | 8.2 pF | 当前首样 BOM 的标称值，在公差扫描中固定 |
| 板上寄生电容 | 2 pF | 基准假设，另算 0、5、8 pF |

ST 的产品介绍给出的推荐调谐范围为 13.6–14 MHz。模型用电容表示芯片的输入，未建模整流、随工作点变化的电阻负载、读卡器互感、钥匙圈涡流损耗、调制或 NDEF 协议。端口的高阻抗峰值与相位适合模型之间的比较。能否启动、可读距离和 NDEF 读写须用实物验证。[ST 数据表，第 26 页](https://www.st.com/resource/en/datasheet/st25tn01k.pdf#page=26) · [ST 产品介绍，第 15 页](https://www.st.com/resource/en/product_presentation/st25tn512_st25tn01k_product_presentation.pdf#page=15)

## 扫频与调谐比较

采用线性频率网格，10–18 MHz，每 1 kHz 一点，共 8001 点。结果中的峰值指该网格上端口阻抗幅值最大的频点。固定 C1 为 8.2 pF，取芯片电容 47.5、50、52.5 pF 与寄生电容 0、2、5、8 pF 的 12 种组合，得到 13.290–14.760 MHz 的峰值范围。

另固定芯片输入电容为 50 pF、板上寄生电容为 2 pF，在同一引擎比较四种 C1。10 pF 和 12 pF 在这组假设下落入 ST 给出的调谐范围，可供首样比较。首样 BOM 采用 8.2 pF，最终选值取决于装圈后的测量。

| C1 (pF) | 8.2 | 10 | 12 | 15 |
| --- | ---: | ---: | ---: | ---: |
| 阻抗幅值峰值频率 (MHz) | 14.197 | 13.990 | 13.769 | 13.458 |

## 文件

| 文件 | 内容 |
| --- | --- |
| [baseline.cir](baseline.cir) | 基准模型的 SPICE 网表，可独立运行 |
| [netlists](netlists/) | 12 组芯片公差与寄生电容组合的独立网表 |
| [baseline.csv](baseline.csv) | 基准模型每个频点的复阻抗、幅值和相位 |
| [sweep.csv](sweep.csv) | 12 组组合的全部 96012 条频点记录 |
| [summary.csv](summary.csv) | 每组峰值频率、峰值阻抗，以及 13.56 MHz 的幅值与相位 |
| [tuning.csv](tuning.csv) | 四种 C1 的比较，其中 8.2 pF 为重复基准 |
| [run_simulation.py](run_simulation.py) 和 [engine.log](engine.log) | 仿真驱动与实际引擎运行日志 |

## 在嘉立创 EDA 专业版查看基准模型

在工程树中新建仿真原理图，选择 NGspice 引擎。通过「高级 → NGspice电路仿真 → 打开仿真…」导入 [baseline.cir](baseline.cir)，运行后查看节点 `rf` 的电压幅值与相位。网表首行用 `* ` 标记标题，供插件识别为注释。激励为 1 mA，电压幅值以 V 计时，其数值等于端口阻抗幅值以 kΩ 计的数值。

嘉立创 EDA 专业版 v4.1.100 搭配官方 NGspice 插件 v1.11.2，已运行 10–18 MHz、8001 点的基准扫频。在界面游标显示 **14.1970 MHz** 处，`v(rf)` 的幅值为 **31.8416 dB**，与共享库在该频点的结果一致。界面显示相位 **+0.556911°**，共享库输出 **+0.395182°**，相差约 **0.162°**。[共享库逐频点数据](baseline.csv)

## 用脚本复现全部数据

在 Windows x64 使用 64 位 Python 3，除标准库外无需 Python 依赖。DLL 单独从嘉立创官方仓库取得。引擎自报 `ngspice-42 shared library`，编译时间为 2023-12-27 20:14:35。此次运行所用文件与嘉立创仓库列出的 Git blob 核对一致。[官方仿真引擎目录](https://github.com/easyeda/easyeda-simulation-engine/tree/main/config) · [本次使用的 Git 对象](https://api.github.com/repos/easyeda/easyeda-simulation-engine/git/blobs/a822ec630d0294e350b33e2f905de96632895951)

从本说明所在目录执行下列 PowerShell 命令。脚本会核对 DLL 的 SHA-256，并逐点对照解析式 `Z = 1 / (1/(R+jωL) + jωC总)`，要求复阻抗相对误差低于 0.0002%。日志中会有找不到可选启动脚本 `spinit` 的提示，本电路只使用内置的独立源与无源 RLC 元件。

```powershell
$engineFile = Join-Path $env:TEMP 'fu-ngspice42.dll'
$blobUri = 'https://api.github.com/repos/easyeda/easyeda-simulation-engine/git/blobs/a822ec630d0294e350b33e2f905de96632895951'
$blob = Invoke-RestMethod -Uri $blobUri
[IO.File]::WriteAllBytes($engineFile, [Convert]::FromBase64String($blob.content))
$expected = '5C846C55D043A9CDA783EF9D4CDB8CFCA449276A4EB4946F3C3C9C1A07DE821E'
if ((Get-FileHash -LiteralPath $engineFile).Hash -ne $expected) {
    throw 'Engine SHA-256 mismatch'
}
py -3 .\run_simulation.py --dll $engineFile
```
