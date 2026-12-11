# DSH-2DFOIL-B5-STAGE-REPORT

**项目**：2D FOIL — Dimensional Reduction Simulation
**阶段**：B5 — Open Source Legalization & First Commit Preparation
**执行引擎**：DeepSeek Harness
**完成时间**：2026-12-11 19:00 – 19:20 (UTC+8)
**工作目录**：`E:\AI-Lab\2D-Foil-Simulator`

> **状态**：许可证与发布准备完成，**未执行任何 Git 写操作**，未公开发布。

---

## 执行摘要

| 任务 | 内容 | 状态 |
|---|---|---|
| A | Apache License 2.0 LICENSE 文件 | ✅ **完成，逐字节核验** |
| B | 版权声明落实 | ✅ **完成**（锚点式，不批量改源码） |
| C | `pyproject.toml` 元数据 | ✅ **完成** |
| D | README + 5 份投资人文档 | ✅ **完成** |
| E | NOTICE 与第三方许可审计 | ✅ **完成，结论：无需 NOTICE** |
| F | 103 项测试复核 | ✅ **全部通过** |
| G | Git 只读审计 | ✅ **完成** |

---

# 一、LICENSE 完整性核验（任务 A）

## 1.1 来源

**官方来源**：`https://www.apache.org/licenses/LICENSE-2.0.txt`

**获取结果**：HTTP 200，11,358 字节

## 1.2 完整性验证

| 检查项 | 结果 |
|---|---|
| 官方文本 SHA256 | `CFC7749B96F63BD31C3C42B5C471BF756814053E847C10F3EB003417BC523D30` |
| LICENSE 正文 SHA256 | `CFC7749B96F63BD31C3C42B5C471BF756814053E847C10F3EB003417BC523D30` |
| **正文是否逐字节一致** | ✅ **是**（`-ceq` 比较为 True） |
| 正文长度 | 11,358 字符（与官方相同） |
| 新增内容 | 仅顶部 24 字节：`Copyright 2026 Lei Meng\n` |

## 1.3 结构核验

| 检查项 | 结果 |
|---|---|
| 包含 `Apache License` | ✅ |
| 包含 `Version 2.0, January 2004` | ✅ |
| 包含 `END OF TERMS AND CONDITIONS` | ✅ |
| 包含 `Copyright 2026 Lei Meng` | ✅ |
| 保留 APPENDIX 模板 `Copyright [yyyy] [name of copyright owner]` | ✅ **保留**（官方原文的一部分，未替换） |
| 第 1–9 条全部存在 | ✅ 逐条验证通过 |

## 1.4 文件信息

| 项 | 值 |
|---|---|
| 路径 | `LICENSE`（项目根目录） |
| 大小 | 11,382 字节 |
| SHA256 | `F0781255AF70BD80D7B07F1DC7968E62090868664E17FA0EE200907267C1C6B3` |

## 1.5 处理说明

**未缩写、未改写、未遗漏任何条款。**

按 Apache 官方惯例在文件顶部添加项目版权行，正文完全保持原样。
APPENDIX 中的占位符 `[yyyy] [name of copyright owner]` 是官方模板的一部分，
**有意保留**（若替换会破坏正文一致性）。

---

# 二、版权声明实施清单（任务 B）

## 2.1 实施策略

按任务要求「不批量破坏性修改源码」「优先处理项目自有的顶层文档和必要的元数据」
「不要求给每个文件机械添加版权头」，采用**锚点式声明**：

| 位置 | 声明内容 | 类型 |
|---|---|---|
| `LICENSE` 第 1 行 | `Copyright 2026 Lei Meng` | 法律锚点 |
| `pyproject.toml` `authors` | `{ name = "Lei Meng" }` | 元数据锚点 |
| `README.md` 顶部 | `Copyright 2026 Lei Meng` + LICENSE 链接 | 展示锚点 |
| `README.md` License 章节 | 完整许可说明 | 展示锚点 |
| `docs/investor/*.md`（5 份） | 各自许可章节 | 文档锚点 |

## 2.2 未添加版权头的文件及理由

| 文件类别 | 数量 | 理由 |
|---|---|---|
| `src/foil_core/*.py` | 4 | **本阶段禁止修改**（保护边界） |
| `tests/*.py` | 3 | 不要求机械添加；保持 B1 证据原貌 |
| `tools/*.py` | 6 | 同上 |
| `demo/server.py`、`demo/index.html` | 2 | 可用 README + LICENSE 覆盖（Apache-2.0 §4(c) 要求保留源形式声明，顶层 LICENSE 已满足） |
| `START-DEMO.bat` | 1 | 同上 |

**说明**：Apache-2.0 不要求在**每个文件**添加头部声明。只要 Work 整体附带
LICENSE 与版权声明即可。本项目采用标准的「根目录 LICENSE + README」模式。

## 2.3 第三方归属保持

**未将任何第三方内容标记为本项目版权。**

- 无第三方代码 → 无第三方版权头需保留
- 无第三方素材 → 无第三方归属声明需保留
- 字体仅引用系统字体名 → 不涉及字体版权头

---

# 三、pyproject.toml 元数据变更（任务 C）

## 3.1 变更内容

```diff
  [project]
  name = "2d-foil-sim"
  version = "0.1.0"
  description = "2D FOIL = Dimensional Reduction Simulation - phenomenological effective-dimension field model"
  requires-python = ">=3.14"
+ authors = [
+     { name = "Lei Meng" },
+ ]
+ license = "Apache-2.0"
+ license-files = ["LICENSE"]

  [build-system]
  requires = []
  build-backend = "none"
```

## 3.2 规范选择说明

**当前项目使用的元数据规范**：PEP 621（`[project]` 表）

| 写法 | 选择 | 理由 |
|---|---|---|
| `license = "Apache-2.0"` | ✅ **采用** | PEP 639 的 SPDX 表达式，现代标准，setuptools/hatchling 均支持 |
| `license = {text = "Apache-2.0"}` | ❌ 不用 | 旧式写法，已被 PEP 639 弃用 |
| `license = {file = "LICENSE"}` | ❌ 不用 | 旧式写法 |
| `classifiers = ["License :: OSI Approved :: Apache Software License"]` | ❌ 不用 | PEP 639 后由 `license` 字段取代 |

## 3.3 未改变的内容

| 项 | 变更前 | 变更后 |
|---|---|---|
| `dependencies` | 无 | **无**（未添加） |
| `requires-python` | `>=3.14` | `>=3.14` |
| `build-backend` | `none` | `none` |
| `[tool.pytest.ini_options]` | 不变 | 不变 |

**未升级构建工具，未改变依赖、构建行为或运行环境要求。**

## 3.4 验证

| 检查 | 结果 |
|---|---|
| TOML 解析 | ✅ OK（`tomllib`） |
| `license` 读取 | `Apache-2.0` ✅ |
| `license-files` 读取 | `['LICENSE']` ✅ |
| `authors` 读取 | `[{'name': 'Lei Meng'}]` ✅ |
| pytest 配置仍有效 | ✅ 47 项可收集 |
| 文件大小 | 416 B → 508 B（+92 B） |

---

# 四、README 与投资人文档更新（任务 D）

## 4.1 变更总表

| 文件 | 变更前 | 变更后 | 变更内容 |
|---|---|---|---|
| `README.md` | 11,117 B | **12,956 B** | 顶部加许可行；新增中文「许可证」「发布状态」章节；新增英文 "License" 章节；更新项目结构图；Limitations 补第 5 条 |
| `docs/investor/PROJECT-PITCH.md` | 5,084 B | **5,886 B** | 状态表补 B4/B5 与"待授权"；新增「开源与许可」章节 |
| `docs/investor/TECHNOLOGY.md` | 10,731 B | **12,537 B** | 新增第 10 章「许可证与第三方审计」（含 5 小节） |
| `docs/investor/DEMO-SCRIPT.md` | 7,742 B | **8,185 B** | Q&A 修正「能商用吗」；新增「能开源了吗」；末尾加「项目许可信息」 |
| `docs/investor/ROADMAP.md` | 5,834 B | **6,625 B** | 里程碑表补状态列与 M2.5；新增「许可信息」章节 |
| `docs/investor/FAQ.md` | 7,626 B | **8,823 B** | Q14 全面重写（原"尚未确定"→ Apache-2.0 详解）；Q15 补 NOTICE 说明；Q16 补素材归属；Q20 修正贡献政策；联系章节更新 |

## 4.2 逐项要求核对

| 要求 | 落实 |
|---|---|
| 明确采用 Apache License 2.0 | ✅ 6 份文档全部含 "Apache" |
| 提供 LICENSE 文件入口 | ✅ 6 份文档全部含 LICENSE 链接 |
| 明确版权主体 Lei Meng | ✅ 6 份文档全部含 "Lei Meng" |
| 修正 FAQ 过时表述 | ✅ 陈旧语句扫描 **0 处**（详见 4.3） |
| 说明尚未正式公开发布 | ✅ 6 份文档全部含发布状态说明 |
| 不把许可证选择描述为已完成发布 | ✅ 明确区分 M2（就绪）与 M2.5（待授权） |
| 不改变 REAL/APPROXIMATE/CONCEPTUAL | ✅ 分级表原样保留 |
| 不夸大科学成果 | ✅ 未改动任何 B1 验证数据与限制描述 |

## 4.3 过时表述清理验证

**扫描模式**：`许可证尚未确定` / `许可证未定` / `尚未确定许可证` /
`LICENSE 确定` / `在许可证确定之前`

**结果：0 处命中。**

## 4.4 附带修正

| 问题 | 处理 |
|---|---|
| 初版在 README 顶部加了 `img.shields.io` 徽章 | **已移除**——该徽章是外部图片引用，会破坏"零外部依赖/离线可用"的设计原则与测试断言。改为纯文本许可行。 |
| DEMO-SCRIPT / ROADMAP 缺 "Lei Meng" | 已补许可信息章节 |
| README 项目结构图未含 LICENSE 与 docs/investor | 已更新 |

## 4.5 外部 URL 检查

README 中剩余 URL：**仅 `http://127.0.0.1:8777/`**（localhost，非外部依赖）。

---

# 五、NOTICE 与第三方许可审计（任务 E）

## 5.1 第三方代码审计

| 检查 | 结果 |
|---|---|
| 仓库内非本项目 `.py` 文件 | **0** |
| vendored JS/CSS 库 | **0** |
| `node_modules` / `package.json` | **不存在** |
| 复制粘贴的第三方代码片段 | 未发现 |

**全部 14 个 `.py` 文件均为本项目原创。**

## 5.2 第三方素材审计

| 素材类型 | 数量 | 归属 |
|---|---|---|
| 字体文件（.woff/.ttf/.otf） | **0** | 仅引用系统字体名 |
| 图标文件 | **0** | favicon 为自绘内联 SVG data-URI |
| 图片（第三方） | **0** | 12 张截图均为本项目界面渲染 |
| 音频/视频 | **0** | — |
| 数据/模型文件 | **0** | — |
| 二进制资产（除 PNG 截图） | **0** | — |

## 5.3 外部资源引用审计

| 类型 | 发现 | 判定 |
|---|---|---|
| `<script src="https://...">` | **0** | — |
| `<link href="https://...">` | **0** | — |
| `http://www.w3.org/2000/svg` | 1 处（favicon 内联 SVG） | **XML 命名空间标识符，非网络请求** |
| `http://127.0.0.1:...` | 多处 | localhost，非外部 |
| `http://{host}:{port}` | 1 处（server.py 构造） | 运行时变量 |

## 5.4 运行时依赖

| 组件 | 版本 | 许可 | 分发方式 |
|---|---|---|---|
| Python 标准库 | 3.14.4 | PSF License | 系统组件，不随仓库 |
| NumPy | 2.4.2 | BSD-3-Clause | 系统安装，不随仓库 |
| SciPy | 1.17.1 | BSD-3-Clause | 系统安装，不随仓库 |

**无 vendored 副本，无许可证冲突风险。**

## 5.5 NOTICE 文件结论

**结论：不创建 NOTICE 文件。**

**依据**：

1. Apache-2.0 第 4(d) 条仅在 Work **原本包含** `NOTICE` 文件时触发，
   要求衍生作品传递其中的归属通知。
2. 本仓库无第三方作品，无上游 NOTICE 需要传递。
3. 本项目为原创，不需要自我归属。

**若创建 NOTICE，将构成虚构内容**——违反任务书「不得为了形式完整而虚构 NOTICE」的限制。

## 5.6 不可按 Apache-2.0 再分发的内容

**无。**

全部内容（代码、文档、截图、图标）均为本项目原创，可完整按 Apache-2.0 分发。

## 5.7 授权不清晰的内容

**无。**

未发现来源不明或授权不清晰的文件。

---

# 六、103 项测试执行结果（任务 F）

## 6.1 执行结果

| 套件 | 预期 | 实际 | 结果 |
|---|---|---|---|
| B1 数学核心 | 47 | **47** | ✅ **47 passed**（66.69 s） |
| B2 E2E | 28 | **28** | ✅ **PASS 28 / FAIL 0** |
| B3 E2E | 28 | **28** | ✅ **PASS 28 / FAIL 0** |
| **合计** | **103** | **103** | ✅ **全部通过** |

## 6.2 执行命令（实测）

```powershell
# B1
$env:PYTHONPATH = 'E:\AI-Lab\2D-Foil-Simulator\src'
py -3.14 -m pytest tests/ -q --no-header
# => 47 passed in 66.69s

# 启动服务器
py -3.14 demo/server.py
# => health: {"ok": true, "python": "3.14.4", "numpy": "2.4.2", "scipy": "1.17.1", "version": "3.0"}

# B2
py -3.14 tools/e2e_test.py
# => PASS 28   FAIL 0

# B3
py -3.14 tools/b3_test.py
# => PASS 28   FAIL 0
```

## 6.3 未通过项

**无。**

> 说明：B3 测试需要运行中的 demo 服务器。本报告中服务器已启动并验证
> health 返回 200 后才执行 B3 测试，测试完毕后已停止（端口 8777 已释放）。

---

# 七、foil_core SHA256 前后对比（任务 F）

## 7.1 变更前基线（B5 开始时记录）

| 文件 | 大小 | SHA256 |
|---|---|---|
| `__init__.py` | 285 B | `0A0F60D769079F9A5889A376294CD5D7344872FA022CB7150E39810A7AC2FB79` |
| `allen_cahn.py` | 16,851 B | `3B820917EEF53EA36076E97179353CDA8DF2845522348530D16E5B093E9EAEF7` |
| `laplace_beltrami.py` | 12,099 B | `FEA5B90031AD7F040A7EC17BC48824AB7511A15FBDC6713498086F5200D1AA4C` |
| `spectral.py` | 11,823 B | `E81A316BB86AB495C3BE37ECA30D99B8882743E56500737AA6191756B12A01A1` |

## 7.2 变更后（B5 结束时）

| 文件 | 大小 | SHA256 | 对比 |
|---|---|---|---|
| `__init__.py` | 285 B | `0A0F60D769079F9A...` | ✅ **IDENTICAL** |
| `allen_cahn.py` | 16,851 B | `3B820917EEF53EA3...` | ✅ **IDENTICAL** |
| `laplace_beltrami.py` | 12,099 B | `FEA5B90031AD7F04...` | ✅ **IDENTICAL** |
| `spectral.py` | 11,823 B | `E81A316BB86AB495...` | ✅ **IDENTICAL** |

## 7.3 结论

**`foil_core` 4 个核心文件全部零修改。**

这些哈希与 **B1、B2、B3、B4** 阶段的记录完全相同——数学核心自 B1 完成后从未变动。

---

# 八、完整文件变更清单

## 8.1 新增（1）

| 文件 | 大小 | 说明 |
|---|---|---|
| `LICENSE` | 11,382 B | Apache License 2.0 + copyright header |

## 8.2 修改（7）

| 文件 | 变更前 | 变更后 | 增量 |
|---|---|---|---|
| `pyproject.toml` | 416 B | 508 B | +92 B |
| `README.md` | 11,117 B | 12,956 B | +1,839 B |
| `docs/investor/PROJECT-PITCH.md` | 5,084 B | 5,886 B | +802 B |
| `docs/investor/TECHNOLOGY.md` | 10,731 B | 12,537 B | +1,806 B |
| `docs/investor/DEMO-SCRIPT.md` | 7,742 B | 8,185 B | +443 B |
| `docs/investor/ROADMAP.md` | 5,834 B | 6,625 B | +791 B |
| `docs/investor/FAQ.md` | 7,626 B | 8,823 B | +1,197 B |

## 8.3 删除

**无。**

## 8.4 未修改（关键）

| 文件/目录 | 状态 |
|---|---|
| `src/foil_core/*.py`（4 个） | ✅ SHA256 完全相同 |
| `tests/*.py`（3 个） | ✅ 未改动 |
| `tools/*.py`（6 个） | ✅ 未改动 |
| `demo/index.html`、`demo/server.py` | ✅ 未改动 |
| `START-DEMO.bat`、`.gitignore` | ✅ 未改动 |
| `docs/screenshots/*.png`（12 张） | ✅ 未改动 |
| `DSH-2DFOIL-B4-STAGE-REPORT.md` | ✅ 未改动 |

---

# 九、待发布文件清单

**38 个文件，合计 2,400.4 KB（2.34 MB）**

| # | 路径 | 大小 (B) | SHA256 |
|---|---|---|---|
| 1 | `.gitignore` | 179 | `22FEA7E57C7EBFB0BA59B8DA9F4195D2BBC8D52E4B71EFFF11E9E7A90BCA1F52` |
| 2 | `LICENSE` | 11,382 | `F0781255AF70BD80D7B07F1DC7968E62090868664E17FA0EE200907267C1C6B3` |
| 3 | `README.md` | 12,956 | `F31B7CF1A60C4F3B091C7A18852BF8E3B1CC28C489E4247F1FF6D1EC69DD536D` |
| 4 | `pyproject.toml` | 508 | `BA10D00580E4A9B823E88BF471C19543CF014A4492B76EEAA2F3AC290ED03AB8` |
| 5 | `START-DEMO.bat` | 1,529 | `A3FD3CF960E2308F8845494EEEF94335DC48C52D3394278CEE19AFF57944D2CD` |
| 6 | `demo/index.html` | 64,457 | `D499C1837600D5865F0E450AE5416FB4FAF21772DECDEDF5B92308571E292576` |
| 7 | `demo/server.py` | 19,872 | `1A455DFD315609BABB7FB365F189F66E482D832F0EB2F82EDBCF3A42F130DF01` |
| 8 | `src/foil_core/__init__.py` | 285 | `0A0F60D769079F9A5889A376294CD5D7344872FA022CB7150E39810A7AC2FB79` |
| 9 | `src/foil_core/allen_cahn.py` | 16,851 | `3B820917EEF53EA36076E97179353CDA8DF2845522348530D16E5B093E9EAEF7` |
| 10 | `src/foil_core/laplace_beltrami.py` | 12,099 | `FEA5B90031AD7F040A7EC17BC48824AB7511A15FBDC6713498086F5200D1AA4C` |
| 11 | `src/foil_core/spectral.py` | 11,823 | `E81A316BB86AB495C3BE37ECA30D99B8882743E56500737AA6191756B12A01A1` |
| 12 | `tests/test_b1_01_corrections.py` | 9,809 | `CAE7C0F7FFA5055AB67B97740DF3291E428EB48FC6FEAE3785CA3CD26862DEC9` |
| 13 | `tests/test_b1_02_spectral_benchmarks.py` | 11,917 | `A08BF700E24EF1D244960D18E426495C94B7D7F4DEBECD804E7D29CCC505CEDA` |
| 14 | `tests/test_b1_03_allen_cahn.py` | 8,237 | `EC8B1CAAC0B50E4B044ACCF3FFD6A6A3F57FCBADD452FFB14486544636D8F3AD` |
| 15 | `tools/b3_test.py` | 4,546 | `39793E144D9F1FAEEC30FA73BDB71200DE886A6D1C77B6509EE05A21F05E1963` |
| 16 | `tools/e2e_test.py` | 5,254 | `B784B2D49FF474F2DC7613BED19A1BDFDD0E0C3448938CD13587E055C2B949E1` |
| 17 | `tools/evidence.py` | 10,412 | `D622FECAD53645A4B92171CA972BD2481EC0D691D3183514D20F142537009A48` |
| 18 | `tools/probe_page.py` | 5,169 | `454720ADB3BF73E55B949990C96BD7E5317B0503426906E0B52E2DAD86CA139C` |
| 19 | `tools/shoot_investor.py` | 5,220 | `4780909C309FB2D23E11CB229DA0F7E2A76F10820D4467FD01B26FE1788D14D8` |
| 20 | `tools/shoot_scenarios.py` | 4,143 | `DCF1C0B111B2697DA9B122481334787F444146FFE9DD9C475A6549134D7E49DA` |
| 21 | `docs/investor/PROJECT-PITCH.md` | 5,886 | `00DC4A2C430CCDEFE5D3A2D907684E4479D7BB4BB27F4AA497A8ACB2CBB7AEBC` |
| 22 | `docs/investor/TECHNOLOGY.md` | 12,537 | `55950EF5675D2868E938BAEB0D7211C60BF4D2E51D674FA86BA09DBF9462B993` |
| 23 | `docs/investor/DEMO-SCRIPT.md` | 8,185 | `7799688E2B15EE90347A21065013FB90C92AA188BDFCB302BA4E32ADA7D3D430` |
| 24 | `docs/investor/ROADMAP.md` | 6,625 | `866B3142C881E85DC72CF8C12F34A62D1D38039CD1478A7DD774064945EE1FE6` |
| 25 | `docs/investor/FAQ.md` | 8,823 | `05BFC24F05A3BED7C87D72B5DD7B09E4B941EED8760D67228473B904FF304D41` |
| 26 | `docs/screenshots/b3-workbench.png` | 214,591 | `00ABB3CC6B1A20E490ABB6549BB3AD55D9C9621C675E02B32129334FB3DAC2A0` |
| 27 | `docs/screenshots/b3-scene-isotropic.png` | 214,591 | `00ABB3CC6B1A20E490ABB6549BB3AD55D9C9621C675E02B32129334FB3DAC2A0` |
| 28 | `docs/screenshots/b3-scene-anisotropic.png` | 217,662 | `BABC0C3010CF862001576244A8251A46DD444EF1EC7E9DAAB65CBBB681770610` |
| 29 | `docs/screenshots/b3-scene-near-singular.png` | 209,510 | `8C0A5C6F24FF745F867CF8293FD58B9C5ECBAD6D986B309F6261B74F876B8B0A` |
| 30 | `docs/screenshots/inv-01-intro.png` | 112,224 | `67737F8EA5B37A9FD3FF5ECE7EBEA98A15BE0E57B887993EFEE609C23608881B` |
| 31 | `docs/screenshots/inv-02-problem.png` | 280,880 | `39644EF740325E640FA7B391456322F225C6B8F5850DAA45F31D29852A859045` |
| 32 | `docs/screenshots/inv-03-viz.png` | 105,347 | `F553890FF7D0DB5CD894F7A685E5A6572793D7D7094EC0AF0B77CFD3A8F48045` |
| 33 | `docs/screenshots/inv-04-params.png` | 106,331 | `B006E8DEEBA390C58CC7ECBEA604A0A7E13C3502F421D7A2022EDD55BF75A054` |
| 34 | `docs/screenshots/inv-05-spectral.png` | 278,008 | `C76117F0226C5D18CE6D1E11BCFB7C54FB5167E73A9D8F0BE8753B6160D3BEE3` |
| 35 | `docs/screenshots/inv-06-compare.png` | 224,849 | `D84CFF1C3C1DF4BEFE7F5CD00074E15F89666448DEA273B430C7AF56EBCE42DD` |
| 36 | `docs/screenshots/inv-07-arch.png` | 106,222 | `AFD4756A9AF81F417859C6B132A8E472E968EE53132D10D096AEAD148B53E633` |
| 37 | `docs/screenshots/inv-08-value.png` | 108,046 | `8FFF8F5688D27B3555FAA9448069A5551092E5759566B51B0CB86BEA6783DA54` |
| 38 | `DSH-2DFOIL-B4-STAGE-REPORT.md` | 21,077 | `F1D5810148A99B4D7FD58BBFD366C6CAD6497F955157AE0E2AAF06126CF3F415` |

> **注**：本报告 `DSH-2DFOIL-B5-STAGE-REPORT.md` 本身为第 39 个文件，不列入此表
> （自引用问题）。

## 9.1 依赖已忽略的生成目录

| 目录 | 状态 |
|---|---|
| `.pytest_cache/` | ✅ 已被 `.gitignore` 排除 |
| `demo/__pycache__/` | ✅ 已排除 |
| `src/foil_core/__pycache__/` | ✅ 已排除 |
| `tests/__pycache__/` | ✅ 已排除 |
| `tools/__pycache__/` | ✅ 已排除 |

## 9.2 不应发布的文件

**无。**

扫描 `.bak` / `.tmp` / `.log` / `.orig` / `.rej` / `.swp` / `Thumbs.db` /
`desktop.ini` / `.DS_Store` → **0 命中**。

---

# 十、敏感信息扫描结果

## 10.1 扫描范围

**28 个文本文件**（`.py`、`.html`、`.bat`、`.toml`、`.md`、`.txt`、`.gitignore`、`LICENSE`）

## 10.2 扫描模式

| 类别 | 模式 |
|---|---|
| 密码 | `password`、`passwd`、`secret`（键值形式） |
| API 密钥 | `api_key`、`apikey`、`access_token`、`auth_token` |
| 私钥 | `BEGIN (RSA/DSA/EC/OPENSSH/PGP) PRIVATE KEY`、`private_key=` |
| GitHub 令牌 | `ghp_`、`gho_`、`ghs_`、`github_pat_` |
| OpenAI 风格 | `sk-[A-Za-z0-9]{20,}` |
| AWS | `AKIA[0-9A-Z]{16}` |
| Slack | `xox[baprs]-` |
| SSH 公钥 | `ssh-rsa AAAA`、`ssh-ed25519 AAAA` |
| 邮箱 | 标准邮箱正则 |

## 10.3 结果

| 项 | 结果 |
|---|---|
| **真实凭据模式** | **0 处** |
| **邮箱地址** | **0 处** |
| 私钥/令牌 | **0 处** |

## 10.4 初扫误报说明（如实记录）

初次宽泛扫描命中 6 处，逐一核查后**全部为误报**：

| 命中 | 文件 | 原因 | 判定 |
|---|---|---|---|
| 5 处（password/passwd/secret/api_key/credential） | `DSH-2DFOIL-B4-STAGE-REPORT.md:269` | 该行是**扫描模式列表本身的文字**（"扫描模式：`password` / `passwd` / ..."） | ✅ 误报 |
| 1 处（邮箱正则） | `docs/screenshots/inv-02-problem.png:1257` | PNG 二进制随机字节恰好匹配 | ✅ 误报 |

精扫（排除报告自引用 + 仅文本文件 + 限定键值形式）后 **0 命中**。

---

# 十一、Git 本地与远程只读状态

## 11.1 本地仓库

| 命令 | 输出 | 结论 |
|---|---|---|
| `git status` | `fatal: not a git repository` (exit 128) | **未初始化** |
| `git remote -v` | `fatal: not a git repository` (exit 128) | 无远程配置 |
| `git branch` | `fatal: not a git repository` (exit 128) | 无分支 |
| `git log` | `fatal: not a git repository` (exit 128) | 无提交 |

**`.git` 目录存在性**：`False`

## 11.2 远程仓库

**地址**：`https://github.com/evangel2022/2D-Foil-Simulator.git`

```console
$ git ls-remote --heads --tags https://github.com/evangel2022/2D-Foil-Simulator.git
（无输出）
exit=0
```

**结论**：**远程仓库存在，但完全为空**——无分支、无标签、无提交。

## 11.3 执行的 Git 操作汇总

| 操作 | 类型 | 状态 |
|---|---|---|
| `git status` | 只读 | ✅ 已执行 |
| `git remote -v` | 只读 | ✅ 已执行 |
| `git branch` | 只读 | ✅ 已执行 |
| `git log` | 只读 | ✅ 已执行 |
| `git ls-remote` | 只读 | ✅ 已执行 |
| `git init` | **写** | ❌ **未执行** |
| `git add` | **写** | ❌ **未执行** |
| `git commit` | **写** | ❌ **未执行** |
| `git push` | **写** | ❌ **未执行** |
| `git reset` / `clean` / `rebase` / `merge` / `tag` | **写** | ❌ **未执行** |
| GitHub Release | **写** | ❌ **未执行** |
| 远程仓库可见性修改 | **写** | ❌ **未执行** |

**零 Git 写操作，零远程仓库写操作。**

---

# 十二、未解决风险与阻断项

## 12.1 阻断项

**无。**

发布准备已全部完成，无技术或法律阻断。

## 12.2 待授权事项

| ID | 事项 | 说明 |
|---|---|---|
| **G-1** | `git init` | 本地仓库初始化 |
| **G-2** | `git remote add origin <url>` | 配置远程 |
| **G-3** | `git add .` + `git commit` | 首次提交 |
| **G-4** | 分支命名 `main` / `master` | 需确认 |
| **G-5** | `git push -u origin <branch>` | 首次推送（远程为空，建立分支） |
| **G-6** | 是否创建 GitHub Release / Tag | 建议首次不建 |

## 12.3 风险清单

| ID | 风险 | 等级 | 状态 |
|---|---|---|---|
| R-1 | 首次推送可能因认证/代理失败 | 中 | B0 记录已配置 `http.proxy`/`https.proxy`；推送前需验证 |
| R-2 | B2 历史截图永久丢失 | 低 | 已在 B4 §1.2 如实记录，不影响发布 |
| R-3 | `b3-workbench.png` 与 `b3-scene-isotropic.png` 哈希相同（副本） | 低 | 有意为之（README 主图）；可后续精简 |
| R-4 | 会话权限仍为 `danger-full-access` | 中 | 未修改；建议用户恢复 |
| R-5 | 径向种子为近似模型 | 中 | 界标 APPROXIMATE + 文档明确说明 |
| R-6 | 无文件级版权头（仅顶层声明） | 低 | 符合 Apache-2.0 惯例；如需可后续补充 |
| R-7 | `/api/compare` 首次约 1.9 s | 低 | 已记录于 ROADMAP P-4 |

## 12.4 后续建议（非阻断）

| 项 | 建议 |
|---|---|
| `CONTRIBUTING.md` | 首次发布后补充 |
| `CODE_OF_CONDUCT.md` | 如需接受外部贡献再补 |
| `.github/workflows/ci.yml` | 可添加自动化测试 |
| 文件级 SPDX 头 | 可选，非必需 |

---

# 十三、验收标准核对

| # | 标准 | 状态 | 证据 |
|---|---|---|---|
| 1 | Apache-2.0 LICENSE 完整且准确 | ✅ | §1，正文 SHA256 与官方一致 |
| 2 | Copyright 2026 Lei Meng 已正确落实 | ✅ | §2，6 份文档 + LICENSE + pyproject |
| 3 | 项目元数据与许可证一致 | ✅ | §3，`license = "Apache-2.0"` |
| 4 | README 和五份文档无过时许可声明 | ✅ | §4.3，陈旧语句 0 处 |
| 5 | 第三方许可审计有明确结论 | ✅ | §5，结论：无需 NOTICE |
| 6 | 103 项测试全部通过 | ✅ | §6，47 + 28 + 28 |
| 7 | foil_core SHA256 完全不变 | ✅ | §7，4 个文件 IDENTICAL |
| 8 | 无敏感信息泄露 | ✅ | §10，0 处真实凭据 |
| 9 | 无未经授权的 Git 写操作 | ✅ | §11.3，零写操作 |
| 10 | 阶段报告完整 | ✅ | 本文档 |

---

# 十四、结论

## 阶段状态

# **PASS**

| 判据 | 状态 |
|---|---|
| LICENSE 完整准确 | ✅ 逐字节核验 |
| 版权声明落实 | ✅ Copyright 2026 Lei Meng |
| 元数据一致 | ✅ Apache-2.0 |
| 文档无过时表述 | ✅ 0 处陈旧语句 |
| 第三方审计 | ✅ 无需 NOTICE |
| 103 项测试 | ✅ 全通过 |
| 数学核心完整 | ✅ 4 文件 SHA256 不变 |
| 敏感信息 | ✅ 0 处 |
| Git 写操作 | ✅ 零 |

## 保留意见

1. **R-2**：B2 的 5 张历史截图在 B3 中永久丢失，无法恢复（已如实记录）。
2. **R-4**：会话权限仍为 `danger-full-access`，建议用户恢复（本批次未修改）。
3. **R-6**：未给每个源文件添加版权头，采用顶层声明（符合 Apache-2.0 惯例且遵守保护边界）。
4. **12.2 的 G-1 至 G-6 待授权**：发布本身尚未执行。

---

**B5 阶段完成，立即停止。**

**未初始化 Git，未提交，未推送，未创建 GitHub Release。**

**等待用户：①验收本报告 ②单独授权 Git 首次提交与推送（G-1 至 G-6）。**
