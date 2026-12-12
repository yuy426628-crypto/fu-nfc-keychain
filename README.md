# 新春福字 NFC 钥匙扣 · 三阳开泰

一枚 60 × 60 mm 的无源 NFC 钥匙扣。红底金色的大福两侧各有一只剪纸羊，挂孔下的卷角羊首凑成「三阳开泰」。翻到背面，酒红色背盖上印着 **YANG**，盖内的凹槽容纳 NFC 芯片和调谐电容。

![三阳开泰 V6 成品 3D 渲染，左侧为红金福字正面，右侧为酒红色 YANG 背盖](3d/三阳开泰_正反面.png)

[下载完整工程](https://github.com/yuy426628-crypto/fu-nfc-keychain/archive/refs/heads/main.zip) · [装配与首样检查](ASSEMBLY.md) · [天线仿真](simulation/README.md) · [早期正面贴芯版](https://github.com/yuy426628-crypto/fu-nfc-keychain/tree/37365398727e668e2d99f9b9421e51e28236421f)

## 查看 3D 成品

**[下载完整 3D 包（约 12 MB）](https://github.com/yuy426628-crypto/fu-nfc-keychain/raw/refs/heads/main/3d/三阳开泰_V6_3D成品.zip)**　解压后用 Chrome 或 Edge 打开 `三阳开泰_3D实物预览.html`，可以离线旋转、缩放、翻面。选「拆解」后点击「芯片特写」，可查看背盖下的 NFC 芯片和调谐电容。

[高清斜视图](3d/三阳开泰_斜视.png) · [正面图案细节](images/三阳开泰正反面.png) · [全彩装配 GLB](https://github.com/yuy426628-crypto/fu-nfc-keychain/raw/refs/heads/main/3d/三阳开泰_全彩装配.glb) · [嘉立创单板 STEP](https://github.com/yuy426628-crypto/fu-nfc-keychain/raw/refs/heads/main/3d/嘉立创导出_单板.step) · [全部 3D 文件](3d/)

全彩装配包含 PCB、元件、胶膜、背盖和银色双环。嘉立创导出的 STEP 仅用于核对单板。元件和双环按封装及试配尺寸建模，颜色按设计稿渲染，实际色泽和反光以打样为准。详见[预览说明](3d/预览说明.txt)。

## 打开 V6 工程

下载并解压整个仓库，在嘉立创 EDA 专业版中打开下列工程。请保留每个 `.eprj3` 旁的 `pcb`、`sch` 和 `panel` 文件夹。

| 用途 | 文件与尺寸 |
| --- | --- |
| 查看或修改单板 | [单板工程](hardware/新春福字钥匙扣_三阳开泰/新春福字钥匙扣_三阳开泰.eprj3)的菱形板横向、纵向尖到尖各 60 mm，挂孔直径 3.6 mm。 |
| 核对生产布局 | [工艺框工程](hardware/新春福字钥匙扣_三阳开泰_工艺框/新春福字钥匙扣_三阳开泰_工艺框.eprj3)在 80 × 80 mm 的可拆框里放一枚钥匙扣。预览中外围的白色框在分板时去掉。 |
| 查看图案 | [正面原寸图](images/正面原寸.svg)可放大查看七枚小福和右下角的 Y 回纹。[背盖原寸图](images/背盖原寸预览.svg)用于核对字标朝向。 |

## 制作一枚钥匙扣

**PCB 和背盖分开加工。** U1 和 C1 都贴在板背面，装好不透光的背盖后才会隐藏。主体由 1.60 mm 双层 FR-4 板、0.10 mm 绝缘胶膜和 1.50 mm 聚碳酸酯背盖组成，总厚度约 3.20 mm。

![背盖、胶膜与板心元件的装配关系](images/三阳开泰工程示意.png)

| 工序 | 配套文件 | 要点 |
| --- | --- | --- |
| PCB 彩印 | [80 × 80 mm 工艺框 Gerber ZIP](fabrication/新春福字钥匙扣_三阳开泰_80x80工艺框_彩印Gerber.zip) | 制板时只上传这份 ZIP，保留专用彩印层。正面金色由油墨呈现。 |
| 背面贴片 | [BOM](fabrication/BOM.csv) 和 [CPL](fabrication/CPL.csv) | U1 为 ST25TN01K-AFH5，C1 首样用 8.2 pF、C0G、0402。两者都在底面。 |
| 背盖与胶膜 | [背盖 STEP](fabrication/背盖/Fu_V2_back_cover.step)、[加工 DXF](fabrication/背盖/Fu_V2_back_cover.dxf)、[胶膜 DXF](fabrication/背盖/Fu_V2_adhesive.dxf) | 沿用 V2 机械图。背盖朝向 PCB 的一面铣直径 8 mm、深 1 mm 的盲槽。 |
| 背盖印字 | [YANG 外侧印刷稿](fabrication/背盖/YANG_背盖外侧印刷_1比1.svg) | 按原尺寸印刷，挂孔朝上，字母从左到右正读。保留透明留白。 |

分板修边后，先试装背盖和银色双环，测完 NFC 再压合。材料、贴片方向和检查步骤见[装配说明](ASSEMBLY.md)。

## 天线与验证

五匝螺旋天线由 PCB 底层铜线构成，经过两个过孔和顶层跨线接回板心。打开 [板背走线图](images/板背走线.png) 可以追踪铜线。根据实际布线估算，芯片端口的等效电感约为 **2.107 µH**，直流串联电阻约为 **0.907 Ω**。

已复核单板和工艺框的铜层、钻孔、彩印与贴片位置。用 NGspice 42 扫频时，芯片输入电容取 50 pF，C1 取 8.2 pF，寄生电容取 2、5、8 pF，阻抗峰值频率分别为 14.132、13.792、13.476 MHz。[模型、波形与复现步骤](simulation/README.md)

**实物读写尚未验证。** 首样装环后需测量谐振，用支持 NFC 的手机写入一条 NDEF 文本，移开手机，再从正反面分别读回。根据实测结果调整 C1。

## 许可与素材

贡献者原创的电路、天线、布线、板框和工艺框沿用 [CERN-OHL-P-2.0](LICENSE)。图案、字形和元件库素材的来源及使用范围见[图案与第三方素材](ARTWORK.md)。
