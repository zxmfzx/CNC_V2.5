<p align="center">
  <a href="README.md">English</a> · <strong>简体中文</strong>
</p>

<h1 align="center">CNC_V2.5</h1>

<p align="center">
  <strong>《命令与征服：红色警戒 2 —— 尤里的复仇》新时代进化版</strong><br>
  <em>现代化 RTS 丝滑操作 · 自主大模型 AI 实时对战 · 零作弊公平智能 AI · 16 国 4 阵营扩展 · AI 高清重制管线 · 无服务器 IPv4/IPv6 直连联机</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Engine-VERA20K%20Fork%20(Rust)-orange?style=flat-square" alt="VERA20K Fork">
  <img src="https://img.shields.io/badge/License-GPL--3.0-blue?style=flat-square" alt="GPL-3.0 License">
  <img src="https://img.shields.io/badge/AI-自主大模型%20%2B%20公平智能AI-blueviolet?style=flat-square" alt="LLM AI & Smart AI">
  <img src="https://img.shields.io/badge/Factions-16%20国%20%2F%204%20大阵营-red?style=flat-square" alt="16 Countries">
  <img src="https://img.shields.io/badge/EA%20原版资源-不含任何版权资源-green?style=flat-square" alt="No EA Assets">
</p>

---

> **⚠️ 版权与法律声明（必读）：**
> 本仓库**仅包含**开源代码、引擎补丁、大模型 AI 指挥官工具链、Mod 构建脚本、汉化文件与社区自制地图。**本仓库不包含、不分发任何 Electronic Arts / Westwood Studios 的正版游戏版权资源**（如 `.mix`、`.big`、音频、过场动画、贴图或官方二进制文件）。游玩前请自行准备通过 Steam 或 EA App 购买的正版《红色警戒 2：尤里的复仇》游戏文件。

---

## 为什么选择 CNC_V2.5？

《红色警戒 2：尤里的复仇》是一代人的 RTS 经典，但 2001 年的操作手感、靠加钱作弊的电脑 AI 和过时的联机方式，早已配不上今天的玩家。

**CNC_V2.5** 基于支持同屏 20,000+ 单位的开源 Rust 新引擎 **[YuriPlanet/vera20k](https://github.com/YuriPlanet/vera20k)** 进行二次开发与深度魔改，在原汁原味保留红警灵魂的前提下，带来全方位的次世代体验升级：

### 1. 现代化 RTS 操控体验 —— 丝滑、跟手、电竞级手感
告别 2001 年别扭的键位习惯，CNC_V2.5 在客户端输入层打造了零延迟的现代 RTS 操控体系：

| 操作 | CNC_V2.5 快捷键 | 体验升级亮点 |
| :--- | :--- | :--- |
| **攻击移动（A 地板）** | `A` + 左键 *（支持轻点或按住）* | 媲美星际/现代 RTS 的顺滑 A 地板；右键或 `Esc` 随时取消并立即响应 |
| **路径点规划** | `Shift` + 右键 | 丝滑串联多段绕后、巡逻与包抄路线（松开 `Shift` 自动下达） |
| **卖建筑 / 断电 / 维修** | `Z` / `X` / `C` | 左手盲操三连，瞬间管理基地经济与电力，不再狂点侧边栏 |
| **设为主要建筑** | `H` | 一键切换兵营/重工集结出兵口 |
| **回基地 / 跳雷达事件** | `Space` / `L` | 毫秒级切回主基地或直达最新交火警报点 |
| **部队散开** | `K` | 躲避基洛夫与光棱溅射，不再与断电键 `X` 冲突 |
| **全图选战斗单位 / 全图选可移动单位** | `Ctrl+Shift+C` / `Ctrl+Shift+A` | 决战一键集结全军，绝不漏兵 |
| **选图浏览器 & 雷达** | 鼠标滚轮 + 方向键 + 雷达缩放 | 流畅滚动海量地图列表，小地图支持自由缩放 |

### 2. 与真正会思考、会飙垃圾话的「AI 大模型」实时对战
彻底告别机械套路的脚本人机！CNC_V2.5 首创**严格战争迷雾 + 局域网同步安全**的本地 HTTP/JSON AI 桥接协议（`127.0.0.1:27250`）与多智能体指挥官工具链（`ai/`）：
- **零 API Key、真正自主决策：** 直接接入任意支持工具调用的 AI Agent（Antigravity、Claude Code、Codex、Cursor 或 MCP 客户端），Agent 本身就是你的实时对手或队友！
- **双层“大脑 + 反射神经”架构：** 本地 `0.25s` 轻量反射层负责展开基地车、防断电、残血拉扯、残血建筑变卖；大模型大脑以事件驱动的 `<0.5s` 极速唤醒循环（`wait` → `act`）自主决定侦察、转兵克制、绕后偷矿车、抢中立油井与多线包抄。
- **100% 公平竞技：** 严格战争迷雾隔离，AI 只能看到自己单位的视野；人类与普通电脑席位由引擎硬锁定返回 `HTTP 403`。完美支持离线遭遇战与 **LAN 局域网联机**（仅房主电脑驱动 AI，其他联机玩家零配置直接开玩！）。
- **10 种人格 × 6 种战术流派 + 实时高频互动聊天：** 每局随机抽取隐藏人格（压力怪、阴阳怪气、甩锅侠、老六、乐子人、嘴硬哥等）与打法流派，记仇系统实时追踪谁炸了它的矿车，搭配局内 30 秒聊天显示与 `Enter` 键可滚动聊天记录，还原最真实的红警局域网黑房氛围！

### 3. 零作弊、纯靠技术的「公平智能 AI」（`Mod_SmartAI`）
不想挂载外部大模型？内置的 `Mod_SmartAI` 彻底摒弃传统 RTS 电脑靠偷钱、加属性作弊的陋习：
- **绝对零作弊：** `MultiplayerAICM=0,0,0`，简单 / 中等 / 困难三档电脑与人类玩家完全同经济、同属性。
- **像真人一样的段位分级：** 难度差异纯粹体现在“水平”上——矿车运营饱和度、侦察精准度、针对性反制出兵、偷袭矿车、精准拆电厂/高科、抢占中立油井与战术微操。
- **6 种每局随机隐藏性格：** *速推流 (Rusher)*、*游击流 (Guerrilla)*、*装甲平推 (Steamroller)*、*制空流 (AirDominance)*、*龟缩攀科技 (TurtleTech)*、*均衡运营 (Balanced)*，全 4 大阵营无缝适配。

### 4. *（可选）* 16 国 4 阵营经典扩展（`Mod_RomanovsVengeance`）
> **纯原版开箱即玩：** 所有 Mod 均为**完全可选**！你完全可以不装任何扩展 Mod 直接游玩纯正原版《红色警戒 2 / 尤里的复仇》——现代 RTS 操控、自主大模型 AI 对战、公平智能 AI、IPv4/IPv6 直连联机、中文汉化与 HD 高清包在原版下全部原生生效，**无需下载 `Romanovs-Vengeance` 仓库**。

如果你想体验更多国家与新阵营，可按需构建 `Mod_RomanovsVengeance`：坚持纯正红警 2 / 尤里的复仇玩法（无花哨指挥官技能树、不破坏原版单位平衡），移植自开源项目 [Romanov's Vengeance](https://github.com/MustaphaTR/Romanovs-Vengeance)（GPL-3.0），扩展至 **4 大阵营共 16 个完整可玩国家**：
- **盟军（5 国）：** 美国、英国、法国、德国、韩国
- **苏军（5 国）：** 苏联、古巴、利比亚、伊拉克 + **越南** *（风筝凝固汽油炮艇机）*
- **尤里 / 心灵军团（5 国）：** 尤里格勒 + **拉撒路军团** *（磁能飞碟）*、**南极洲** *（尤里巨石激光塔）*、**特兰西瓦尼亚要塞** *（变异蜘蛛）*、**月蚀军团** *（月球宇航员）*
- **巴库条约组织（独立第 4 阵营）：** 完整独立科技树（11 种建筑、8 种步兵、7 种载具/海战单位、2 种阵营超级武器）。

### 5. AI 超分高清重制管线 & GPU 实时增强着色器
- **离线全游戏 HD 超分脚本（`scripts/build-hd-pack.py` & `optimize-hd-pngs.py`）：** 基于玩家本地正版资源，结合 Real-ESRGAN 生成高清且体积优化的 `CNC_HD` 资源包。
- **GPU 实时后处理着色器（`post_enhance.wgsl`）：** 锐化细节与色彩对比度，让老素材在高分屏下焕然一新。
- **多 Mod 增量叠加：** 支持在游戏界面或 `config.toml` 中同时叠加 `CNC_HD`、`Mod_RomanovsVengeance` 与 `Mod_SmartAI`。

### 6. 无服务器 IPv4/IPv6 双栈 P2P 直连 & 完整简体中文化
- **极简直连联机：** 内置 IPv4/IPv6 双栈无服务器 P2P 直连与一键复制房间地址，告别繁琐平台与延迟中转。
- **完整简体中文（`assets/i18n/`）：** 精校游戏 UI 界面文本与过场动画中文字幕。
- **35+ 精选社区地图（`assets/maps/`）：** 涵盖 2P–8P 经典竞技、冰天雪地、小块地、生存防守、塔防与双人合作图。

---

## 上游开源项目与 Fork 说明

CNC_V2.5 诞生于活跃的开源红警社区，严格遵守所有上游项目的开源协议（GPL-3.0）并保留完整署名：

| 模块 | 上游主仓库 | 开源协议 | CNC_V2.5 派生与使用说明 |
| :--- | :--- | :--- | :--- |
| **游戏核心引擎** | [YuriPlanet/vera20k](https://github.com/YuriPlanet/vera20k) | GPL-3.0 | Fork 自上游 `upstream/main`（基准提交 `1a69621`），维护于本地 `cnc-v2.5` 分支。CNC_V2.5 全部 9,500+ 行引擎改动（现代操作、大模型 HTTP 桥接、多 Mod 叠加、HD 着色器、IPv4/IPv6 双栈联机、公平 Smart AI 微操、聊天记录等）均以标准 Git 补丁形式完整开源于 [`engine-patches/cnc-v2.5-engine.patch`](engine-patches/cnc-v2.5-engine.patch)。 |
| **16 国扩展 Mod** | [MustaphaTR/Romanovs-Vengeance](https://github.com/MustaphaTR/Romanovs-Vengeance) | GPL-3.0 | 通过 [`tools/mod_builder/build_romanovs_vengeance.py`](tools/mod_builder/build_romanovs_vengeance.py) 转换为纯正红警 2/尤里复仇风格 Mod。本仓库不打包上游二进制素材，构建时由开发者在本地自行拉取上游仓库。 |
| **社区地图** | CnCNet 及中文红警地图社区作者 | 社区共享 | [`assets/maps/`](assets/maps/) 中收录的 `.map` / `.yrm` 社区地图归属各自原作者。 |

---

## 仓库目录结构

```text
CNC_V2.5/
├── ai/                         # 自主大模型 AI 指挥官套件（CLI、MCP Server、0.25s 反射执行器、人格库、SKILL.md）
├── assets/
│   ├── i18n/                   # 简体中文界面与过场字幕（vera20k.zh-CN.*）
│   └── maps/                   # 35 张精选社区自制对战/合作地图（.map / .yrm）
├── engine-patches/
│   └── cnc-v2.5-engine.patch   # 基于 YuriPlanet/vera20k@1a69621 的完整引擎源码补丁
├── scripts/                    # 开发启动、HD 离线提取/超分/压缩与绿色版打包脚本
├── tools/mod_builder/          # Mod_RomanovsVengeance 与 Mod_SmartAI 自动化构建脚本
├── LICENSE                     # GNU General Public License v3.0
├── README.md                   # 英文主说明文档
└── README.zh-CN.md             # 简体中文说明文档
```

> **关于忽略目录（`.gitignore`）：** `assets/ra2_retail/`、`assets/hd_dump/`、`packages/`、`dist/`、`tools/realesrgan/`、`engine/` 及所有 `.mix` / `.big` / `.exe` / `.7z` 均已被严格排除，确保不上传任何版权资源或构建产物。

---

## 从源码构建与快速上手

### 环境准备
- 自行拥有正版《红色警戒 2：尤里的复仇》（Steam 或 EA App）
- **[Rust](https://rustup.rs/)**（1.97+）与 Visual Studio C++ 构建工具（Windows）
- **Git** 与 **Python 3.10+**

### 1. 克隆本仓库并应用 VERA20K 引擎补丁
```powershell
git clone https://github.com/zxmfzx/CNC_V2.5.git
cd CNC_V2.5

# 拉取上游 VERA20K 引擎至对应基准提交并打入 CNC_V2.5 补丁
git clone https://github.com/YuriPlanet/vera20k.git engine
cd engine
git checkout -b cnc-v2.5 1a69621dbb77c44882282993694054cebb94f28e
git apply ../engine-patches/cnc-v2.5-engine.patch
cargo build --profile dist
cd ..
```

### 2. 放入你自己的正版游戏资源
将你合法拥有的红警 2 / 尤里的复仇原版文件放入 `assets/ra2_retail/` 目录（该目录已被 `.gitignore` 忽略，请勿提交）。

### 3. 打包与运行（纯原版直接畅玩，所有 Mod 均为可选）
```powershell
# 打包绿色版至 dist/CNC_V2.5/
powershell -ExecutionPolicy Bypass -File scripts/package-dist.ps1

# 直接运行纯正原版红警 2 / 尤里的复仇（无需任何 Mod）：
powershell -ExecutionPolicy Bypass -File scripts/run-dev.ps1 -NoMod

# （可选）构建公平智能 AI Mod（纯本地脚本生成，不依赖外部仓库）：
python tools/mod_builder/build_smart_ai.py

# （可选）仅当你想玩 16 国扩展阵营时，才需克隆 MustaphaTR/Romanovs-Vengeance
# 至 packages/upstream/Romanovs-Vengeance 后运行：
python tools/mod_builder/build_romanovs_vengeance.py
```

### 4. 启动自主大模型 AI 对战
在遭遇战或局域网大厅中，将任意电脑席位设置为 **「AI 大模型」**，进入对局后让你的 AI Agent（Antigravity、Claude Code、Codex、Cursor 等）读取 [`ai/SKILL.md`](ai/SKILL.md) 即可自动接管开战，也可手动初始化：
```powershell
cd ai
python cnc_skill_cli.py status
python cnc_skill_cli.py party start
```

---

## 版权与免责声明

- *Command & Conquer*、*Red Alert 2*、*Yuri's Revenge* 为 **Electronic Arts Inc.** 的注册商标与版权所有作品。
- **CNC_V2.5** 为非商业性质的开源社区爱好者项目，与 Electronic Arts Inc. 无任何关联、授权或赞助关系。
- 本仓库不托管、不提供任何来自 EA / Westwood Studios 的正版游戏文件、`.mix` 归档、贴图、音效、语音或视频。
- 本仓库中的所有原创代码、补丁与构建脚本均依据 **GNU General Public License v3.0**（[`LICENSE`](LICENSE)）开源发布。
