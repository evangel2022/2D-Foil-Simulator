# 2D FOIL — Dimensional Reduction Simulation

[中文](#中文) · [English](#english)

> **License**: Apache License 2.0 · **Copyright 2026 Lei Meng** · See [LICENSE](LICENSE)
>
> **现象学有效维度模型。** 本项目研究三维空间中**有效维度场**的演化、
> 空间度量变化与谱维度交叉。它**不是**真实时空维度坍缩的模拟，
> 不对任何物理现象作出主张。

![Workbench](docs/screenshots/b3-workbench.png)

> **发布状态**：本仓库已完成许可证与发布准备，**尚未正式公开发布**
> （GitHub 远程仓库尚未推送首个提交）。

---

## 中文

### 快速开始

双击 **`START-DEMO.bat`**，浏览器会自动打开 `http://127.0.0.1:8777/`。

- 无需安装任何依赖（使用系统已有的 Python 3.14 + NumPy + SciPy）
- 无需联网
- 关闭 "2D FOIL server" 窗口即可停止

手动启动：

```powershell
py -3.14 demo\server.py
# 浏览器打开 http://127.0.0.1:8777/
```

### 三种使用方式

| 模式 | 入口 | 用途 |
|---|---|---|
| **工作台** | 顶部「工作台」 | 手动调参、观察 3D 场与谱维度 |
| **对比视图** | 顶部「对比视图」 | 三场景并排比较 |
| **投资人演示** | 顶部「投资人演示」 | 8 步自动/手动演示，适合现场路演 |

键盘：<kbd>空格</kbd> 播放 · <kbd>F</kbd> 全屏 · <kbd>R</kbd> 重置 ·
<kbd>←</kbd><kbd>→</kbd> 切换演示步骤 · <kbd>Esc</kbd> 退出演示

### 三个演示场景

| 场景 | 参数 | 看点 |
|---|---|---|
| **各向同性退化** | a=0.10, f_c=0.30 | 二维化核心在三维空间中生长，D_eff 均值 2.67 |
| **各向异性传播** | a=0.30, f_c=0.35 | 平面波前扫过空间，使用**精确行波解** |
| **近奇异极限** | a=0.08, f_c=0.22 | 度量条件数 156，W₂ 最宽（5.05） |

### 数据真实性分级

界面中的每个数字都来自真实计算，但**计算类型不同**，界面有明确标识：

| 标识 | 内容 | 说明 |
|---|---|---|
| **REAL · 精确解** | 平面波前模式；谱维度曲线 | 由 B1 已验证的解析解/离散热迹计算 |
| **APPROXIMATE · 近似场** | 径向种子模式 | 线性扩散 + 解析反应偏置，**非完整三维非线性 PDE** |
| **CONCEPTUAL · 概念** | 立方体 z 向视觉压缩 | 仅为可视化，**不参与任何计算** |

详见界面「模型说明」页。

### 投资人材料

| 文档 | 内容 |
|---|---|
| [项目简介](docs/investor/PROJECT-PITCH.md) | 一页看懂项目定位与现状 |
| [技术白皮书](docs/investor/TECHNOLOGY.md) | 数学模型、算法、架构、已知限制 |
| [演示讲稿](docs/investor/DEMO-SCRIPT.md) | 5–8 分钟现场演示逐字稿 |
| [发展路线](docs/investor/ROADMAP.md) | 待完成事项与优先级 |
| [常见问题](docs/investor/FAQ.md) | 面向技术与非技术受众 |

### 核心公式

```
D_eff(x,t) = 3 − f(x,t),              0 ≤ f ≤ 1

∂f/∂t = κ∇²f + α f(1−f)(f−f_c)        反应扩散

d_s(σ) = 2σ Σ ωₖ λₖ e^(−σλₖ) / Σ ωₖ e^(−σλₖ)

λₙ = 4π²(n_x²/L_x² + n_y²/L_y² + n_z²/(a²L_z²))

c = √(2ακ)(½ − f_c)                   精确行波速度
```

### 技术架构

```
┌─────────────────────────────────────────────────────┐
│  Browser (single HTML file, zero dependencies)      │
│  ├─ WebGL2 renderer  (hand-written, no Three.js)    │
│  ├─ Canvas2D charts  (spectral dimension)           │
│  └─ Investor mode    (8-slide deck)                 │
├─────────────────────────────────────────────────────┤
│  HTTP  (Python stdlib ThreadingHTTPServer)          │
├─────────────────────────────────────────────────────┤
│  foil_core  (B1 math kernel, 47 tests)              │
│  ├─ spectral.py          spectral dimension         │
│  ├─ allen_cahn.py        reaction-diffusion         │
│  └─ laplace_beltrami.py  non-uniform geometry       │
├─────────────────────────────────────────────────────┤
│  NumPy / SciPy                                      │
└─────────────────────────────────────────────────────┘
```

**设计取舍**：刻意不使用 Tauri / React / Three.js。整个前端是一个 HTML 文件，
在浏览器原生运行；服务端只用 Python 标准库。代价是没有桌面安装包，
收益是零安装、零网络、3 秒内可见结果。

### API

| 端点 | 说明 |
|---|---|
| `GET /api/health` | 版本信息 |
| `GET /api/scenarios` | 三个场景配置 |
| `GET /api/investor` | 8 步演示脚本 |
| `POST /api/spectral` | 谱维度曲线 `{N, a, L}` |
| `POST /api/field` | 三维场快照 `{a, f_c, mode, t, N}` |
| `POST /api/compare` | 三场景对比指标 |

### 测试

```powershell
# B1 数学内核（47 项）
$env:PYTHONPATH = "$PWD\src"
py -3.14 -m pytest tests\ -q

# B2/B3 端到端 API
py -3.14 tools\e2e_test.py

# 数值证据
py -3.14 tools\evidence.py
```

### 系统要求

| 项 | 要求 |
|---|---|
| 操作系统 | Windows 11 |
| Python | 3.14（`py -3.14`） |
| NumPy / SciPy | 2.4.2 / 1.17.1 |
| 浏览器 | Chrome / Edge（需 WebGL2） |

### 许可证

本项目采用 **Apache License 2.0**，完整文本见 [LICENSE](LICENSE)。

```
Copyright 2026 Lei Meng
```

你可以在 Apache License 2.0 条款下使用、修改和分发本项目。该许可证
包含明示的专利授权（第 3 条），并要求再分发时保留许可证文本（第 4 条）。

本仓库**不包含任何第三方代码或素材**，因此无需 `NOTICE` 文件。
运行时依赖（NumPy、SciPy）以系统安装方式提供，遵循各自的 BSD-3-Clause
条款，不随本仓库分发。

### 发布状态

本仓库已完成许可证与发布准备，但**尚未正式公开发布**——
GitHub 远程仓库尚未收到首个提交。

---

## English

> **A phenomenological effective-dimension model.** This project studies the
> evolution of an *effective-dimension field* in three-dimensional space,
> together with metric deformation and spectral-dimension crossover. It is
> **not** a simulation of real spacetime dimensional collapse and makes no
> claim about any physical phenomenon.

### Quick start

Double-click **`START-DEMO.bat`**; the browser opens
`http://127.0.0.1:8777/` automatically.

- No installation (uses the existing Python 3.14 + NumPy + SciPy)
- No network access required
- Close the "2D FOIL server" window to stop

Manual start:

```powershell
py -3.14 demo\server.py
# then open http://127.0.0.1:8777/
```

### Three modes

| Mode | Entry | Purpose |
|---|---|---|
| **Workbench** | top tab「工作台」 | Manual parameter exploration |
| **Compare** | top tab「对比视图」 | Side-by-side scenario comparison |
| **Investor** | top tab「投资人演示」 | 8-slide auto/manual presentation |

Keys: <kbd>Space</kbd> play · <kbd>F</kbd> fullscreen · <kbd>R</kbd> reset ·
<kbd>←</kbd><kbd>→</kbd> step · <kbd>Esc</kbd> exit presentation

### Three scenarios

| Scenario | Parameters | What to look for |
|---|---|---|
| **Isotropic reduction** | a=0.10, f_c=0.30 | 2-D core grows inside a 3-D space; mean D_eff 2.67 |
| **Anisotropic front** | a=0.30, f_c=0.35 | Plane wave sweeps the volume — **exact travelling wave** |
| **Near-singular limit** | a=0.08, f_c=0.22 | Metric condition number 156, widest platform (W₂=5.05) |

### Data authenticity tiers

Every number in the UI comes from a real computation, but the *kind* of
computation differs. The UI labels each one:

| Tag | Content | Meaning |
|---|---|---|
| **REAL** | Plane-wave mode; spectral-dimension curve | Computed from B1's verified analytic solution / discrete heat trace |
| **APPROXIMATE** | Radial-seed mode | Linear diffusion + analytic reaction skew — **not a full 3-D nonlinear PDE solve** |
| **CONCEPTUAL** | Cube z-axis visual compression | Visualisation only; **not used in any computation** |

See the「模型说明」/ Model notes page in the UI for details.

### Investor materials

| Document | Contents |
|---|---|
| [Project pitch](docs/investor/PROJECT-PITCH.md) | One-page positioning and status |
| [Technology whitepaper](docs/investor/TECHNOLOGY.md) | Math model, algorithms, architecture, known limits |
| [Demo script](docs/investor/DEMO-SCRIPT.md) | 5–8 minute live walkthrough |
| [Roadmap](docs/investor/ROADMAP.md) | Outstanding work and priorities |
| [FAQ](docs/investor/FAQ.md) | For technical and non-technical readers |

### Core formulas

```
D_eff(x,t) = 3 − f(x,t),              0 ≤ f ≤ 1

∂f/∂t = κ∇²f + α f(1−f)(f−f_c)        reaction-diffusion

d_s(σ) = 2σ Σ ωₖ λₖ e^(−σλₖ) / Σ ωₖ e^(−σλₖ)

λₙ = 4π²(n_x²/L_x² + n_y²/L_y² + n_z²/(a²L_z²))

c = √(2ακ)(½ − f_c)                   exact traveling-wave speed
```

### Architecture

```
Browser (single HTML file, zero dependencies)
  ├─ WebGL2 renderer   (hand-written, no Three.js)
  ├─ Canvas2D charts   (spectral dimension)
  └─ Investor mode     (8-slide deck)
        ↕  HTTP (Python stdlib ThreadingHTTPServer)
foil_core  (B1 math kernel, 47 tests)
  ├─ spectral.py          spectral dimension
  ├─ allen_cahn.py        reaction-diffusion
  └─ laplace_beltrami.py  non-uniform geometry
        ↕
NumPy / SciPy
```

**Deliberate trade-off**: no Tauri / React / Three.js. The entire front end
is one HTML file running natively in the browser; the server uses only the
Python standard library. The cost is no desktop installer; the benefit is
zero install, zero network, results visible in under three seconds.

### API

| Endpoint | Description |
|---|---|
| `GET /api/health` | Version info |
| `GET /api/scenarios` | Three scenario configs |
| `GET /api/investor` | 8-step presentation script |
| `POST /api/spectral` | Spectral-dimension curve `{N, a, L}` |
| `POST /api/field` | 3-D field snapshot `{a, f_c, mode, t, N}` |
| `POST /api/compare` | Side-by-side scenario metrics |

### Tests

```powershell
# B1 math kernel (47 tests)
$env:PYTHONPATH = "$PWD\src"
py -3.14 -m pytest tests\ -q

# B2/B3 end-to-end API
py -3.14 tools\e2e_test.py

# Numerical evidence
py -3.14 tools\evidence.py
```

### Requirements

| Item | Requirement |
|---|---|
| OS | Windows 11 |
| Python | 3.14 (`py -3.14`) |
| NumPy / SciPy | 2.4.2 / 1.17.1 |
| Browser | Chrome / Edge (WebGL2 required) |

---

## Project layout

```
2D-Foil-Simulator\
├─ LICENSE                   Apache License 2.0
├─ START-DEMO.bat            one-click launcher
├─ demo\
│  ├─ server.py              demo server (stdlib HTTP + foil_core)
│  └─ index.html             single-page workstation (inline WebGL2)
├─ src\foil_core\            B1 math kernel (protected, 47 tests)
├─ tests\                    B1 test suite
├─ tools\
│  ├─ evidence.py            numerical evidence generator
│  ├─ e2e_test.py            end-to-end API tests
│  ├─ b3_test.py             B3 investor/compare API tests
│  ├─ probe_page.py          CDP page-error probe
│  ├─ shoot_investor.py      investor deck screenshots
│  └─ shoot_scenarios.py     scenario screenshots
└─ docs\
   ├─ investor\              5 investor documents
   └─ screenshots\           demo screenshots
```

## License

**Apache License 2.0** — see [LICENSE](LICENSE) for the full text.

```
Copyright 2026 Lei Meng
```

You may use, modify, and distribute this work under the terms of the
Apache License, Version 2.0. The license includes an express grant of
patent rights (Section 3) and requires that the license text be retained
in redistributions (Section 4).

No third-party code or assets are bundled in this repository, so no
`NOTICE` file is required. Runtime dependencies (NumPy, SciPy) are
installed separately under their own BSD-3-Clause terms and are not
distributed here.

## Limitations & disclaimer

1. This is a **phenomenological model**. It does not involve, verify, or claim
   any real physical spacetime dimensional collapse.
2. The radial-seed field is an approximation, used for visual demonstration only.
3. Volume rendering uses 7+7+7 orthogonal slices, not full voxel ray-casting.
4. Nothing here constitutes a scientific finding or an engineering feasibility claim.
5. **This repository has not been formally released yet** — the GitHub remote
   exists but has not received its first commit.
