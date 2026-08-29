# 本地评测环路 (rebuilt 2026-08-24)

## 编译（macOS 需要 bits/stdc++.h 垫片）
    g++ -O2 -std=c++17 -I shim -o v8 ../2251A_v8.cpp

## 单个配置
    python3 run1.py tests/t01_example1.json ./v8
Example 1 必须打出 score=500.000003 tp=0.022222222 tdr=30 span=45 —— 与 CF #1 逐位一致。

## 开关对比（env，不需重新编译）
    EORD=D python3 run1.py tests/t_audit_Ebound.json ./v8
    HOLD=1 ACOAL=0 python3 run1.py ...        # = v4 行为
    HOLD=0 ACOAL=0 python3 run1.py ...        # = v3 行为

## 策略批量对比
    python3 policy.py                          # 在 bankR/ 上比较多组 ACOAL 设置
    python3 sweep2.py <seed> <N>               # 生成新配置并比较 HOLD 0/1/5

## 文件
- interactor.py   逐条对照题面的评测器（原样来自 handoff bundle，已用 Example 1 验证）
- mkcfg.py        配置生成器 + ref_serial（一次一请求参考调度，用于 tp_base/dist_base）
- verdicts.json   v1..v5 的 22 个测试点真实 CF 数据（解析自 verdicts.md）
- solved.json     反解出的隐藏测试评分参数（SLO1/SLO2/tp_base/tp_UB/dist_base/w_tp）
- bankR/          28 个配置，落在 CF #5/#6 régime（prefill 饱和、conc 5-150）

## 重要：SLO1/SLO2 是精确解析量
    SLO2 = 3S + dpre(1) + dproc(1) + dpost(1) + 2*X(1)
    SLO1 = 3S + mean_i[ ppre(Lin) + pproc(Lin) + ppost(Lin) + 2*X(Lin) ]
    其中 X(n) = latency + 8*n*bytes_per_token/(bw_gbps*1e6)
在 Example 1 上验证：30.0 / 15.0，逐位相符。反解 CF 配置时这是硬约束。

## 别忘了
本地一定要覆盖 E-bound / remote-bound / link-latency-bound 三种 régime。
历史上 v5-v8 白改四次，直接原因就是旧测试集里没有 E-bound 配置，
E 侧开关（EORD/ADMIT_W/HOLD）在那些配置上根本测不出区别。

---

# 探针 + 默认值 lint（测试方案 v2 §4.2 / §4.3 / §4.4，2026-08-24 落地）

## 为什么

同一类失误发生过 5 次：给某个开关新增一个条件分支，但**没有把该开关的默认值切过去**。
CF 提交不设任何环境变量，所以每一次新逻辑都是死代码。
v5 `HOLD==5`、v6 `HOLD==6`、v7 `HOLD==7`、v8 `EORD=='D'`、v9 `HOLD==4`(`scoreTarget`)。
其中 v6/v7 的分支在 v8 重写时已被删除，源码里现在只剩 3 例，lint 全部报出。

## 文件

- `../2251A_v10.cpp` = v9 + 探针。**行为与 v9 逐位相同**（见下方负对照）。
- `../2251A_v9.cpp` / `v9_pristine.cpp` = 提交用的 pristine 版本，未插桩。
- `lint.py` = 默认 env 全量扫描 + 报告 + 五道门禁。

## 用法

    g++ -O2 -std=c++17 -I shim -o v10 ../2251A_v10.cpp
    g++ -O2 -std=c++17 -I shim -o v9  v9_pristine.cpp

    python3 lint.py --bin ./v10                              # 全量报告
    python3 lint.py --bin ./v10 --compare ./v9               # + 负对照（§4.4.4）
    python3 lint.py --bin ./v10 --touched HOLD,EORD          # + 门禁 4
    python3 lint.py --bin ./v10 --baseline v9_pristine.cpp --src ../2251A_v10.cpp
                                                             # 从 diff 自动推导 touched

`--dirs` 默认 `tests,bank,bankR,tiny`（156 个配置，约 13 秒）。退出码 0=通过，1=门禁失败。

## 探针契约（§4.2）

三个宏，**常驻编译、默认不输出**，仅 `PROBE=1` 时在退出前打印到 stderr（或 `PROBE_OUT` 指定的文件）：

    PROBE_HIT(id)        进入该分支                        -> L0 可达性
    PROBE_ACT(id)        该分支真的改变了结果              -> L1 生效性
    PROBE_HITA(id, cond) 两者合一

**ACT 的定义逐探针不同**（队列选择 vs hold 门控不是一回事），所以每个探针的
定义直接写在它自己的名字串里（`ACT=...`）。没有廉价反事实的探针声明 `ACT=n/a`。

L2 轨迹哈希：FNV-1a 64 折叠**输出缓冲区的原始字节** + frame 时刻。
不逐个 hook 发射点是刻意的 —— 那样可能漏掉一个；哈希输出流不可能漏。

**探针不可能改变行为**：以上没有任何一个量被调度决策读取。所以 `PROBE=1` 与
`PROBE=0` 逐位相同是**构造性保证**，不是测出来的。lint 仍然实测断言它。

## 报告分区

| 分区 | 含义 | 信号强度 |
|---|---|---|
| `ORPHAN` | **默认值满足了该分支的守卫，它却仍然零命中** ⇒ 外层代码本身不可达 | 最高 |
| `UNREACHABLE / ACTIVE` | 开关在 CF 默认路径上，这是它的其它臂。**新增分支落在这里 = 第 6 次白改** | 高 |
| `UNREACHABLE / EXPERIMENT` | env-only 实验旋钮，设计上就是关的 | 预期 |
| `LIVE-BUT-INERT` | L1：执行了 N 次，一次都没改变结果（"活着的死代码"） | 中 |

`LIVE-BUT-INERT` 的用途是判定「某个实验在结构上是否可测」——
一个 `acts=0` 的分支，在这个 bank 上做任何该分支的实验都只会测出 0。

## 五道门禁

1. `§4.3.1` 默认值 ∈ 该开关的比较字面量集合（TUNING/阈值型开关豁免；只对 ACTIVE 硬失败）
2. `§4.3.2` 该开关的默认值至少能走到一个已声明分支（只对 ACTIVE 硬失败）
3. `§4.2 ` `PROBE=1` 与 `PROBE=0` 在全部指标上逐位相同
4. `§4.3.4` **本次 diff 触碰的开关不得有零命中分支** —— 这一条是硬退出，
   也是唯一能自动抓住那 5 次历史失误的一条
5. `§4.4.4` 负对照：与基准二进制在全部配置 × 全部指标 + L2 轨迹哈希上逐位相同

注意 §4.3.2 不能按字面理解成"每个分支都要被命中"——
同一个开关的互斥臂在单一默认值下不可能全部命中。
逐分支的清单在 `UNREACHABLE-AT-DEFAULT` 报告里，硬退出交给门禁 4。

## 一个陷阱（已修）

`else` 臂的可达性**不能**无条件判为真：if/else-if 链里默认值可能先命中前面的臂。
不修这一条，`EORD=='D'` 在 `EORD='B'` 下会被误判成可达 —— 正是 lint 要抓的那个 bug。
`literal_admits()` 因此要看同一开关的兄弟字面量。

## 门禁 4 的正确用法（易误用）

`--baseline/--src` 是拿来对**行为 diff** 推导 touched 开关的。
拿 `v9_pristine.cpp` 对 `2251A_v10.cpp` 去 diff 会命中全部 29 个开关 ——
因为那个 diff 就是插桩本身，它碰了每一个开关所在的行。这个结果没有意义。

正确姿势：**对上一个已提交版本 diff 下一个候选版本**，例如

    python3 lint.py --bin ./v11 --compare ./v10 \
                    --baseline ../2251A_v10.cpp --src ../2251A_v11.cpp

或者在只改了少数开关时直接点名：`--touched HOLD,EORD`。

---

# CF 22×8 反馈矩阵（PLAN v2.3 §4.5a）

CF 每个测试直报 8 个字段：`tp / mean_tdr / mean_tpot / dist / norm_tp / norm_c /
normalized_score / points`。**吞吐侧与延迟侧分列直报，不需要反解。**

    python3 cf_baseline.py <protocol.txt> cf_xxx.json     # 解析成 22×8 JSON

- `cf_base22.json` —— v8/v3 基线（15928.810），提交 v9 前的完整状态
- `calib.md` —— 基线全表 + 返回后的差分表 + 判读顺序

**只记总分等于丢掉 95% 的信息。** 判读一律先看列、最后看总分。

## 由 22×8 直接反解出的精确参数（`params22.json`）

| 量 | 精确个数 | 恒等式 |
|---|---|---|
| `dist_base` | **18 / 22** | `dist/(1−norm_c)`，两个都是直报；`norm_c=1` 时不可定（#1 #2 #11），`norm_c=0` 时仅得界（#12 ≤5.511） |
| `SLO1` | **13 / 22 真·精确** | `ex2=0` 时 `dist=ex1` ⇒ `SLO1 = mean_tdr/(1+dist)` |
| `SLO1` / `SLO2` | 另 **6 个**：模长精确 + 比值拟合 | 双项测试只有一条方程 `dist=hypot(ex1,ex2)`、两个未知数 |

**双项测试（#7 #8 #12 #13 #16 #17）的 SLO1 不是精确解。** PLAN 附 B 说它们
"两个都能精确解出"是循环推理：`ex1/ex2` 本来就是从拟合的 `SLO1/SLO2` 算出来的，
除回去只会得到同一个拟合值。实测 6/6 复现不出 CF 直报的 `dist`（残差 0.013%–1.13%）。

能做的最好一步是：**保留拟合给出的 `ex1:ex2` 比值，把模长强制成 CF 直报的 `dist`**。
修正后 `hypot(ex1,ex2) = dist` 精确成立，`SLO1` 移动 0.012%–0.212%。
`params22.json` 的 `src` 字段标注每个值的来源，**不要把这 6 个当精确约束去反解 R**。

---

# 提交体积：minify 流水线（2026-08-25 落地）

## 为什么

**CF 提交框上限 65,535 字符。** `2251A_v12.cpp` 开发源码 111,972 字节 —— 装不下。
只删注释仍有 ~67KB，还是超。所以**提交的永远是 minify 产物，不是开发源码**。

## 用法

    python3 minify.py ../2251A_v12.cpp -o ../2251A_v12s.cpp --max-bytes 60000

只做三件事，全部是体积操作：去注释 / 去空行 / 去每行首尾缩进。
**不合并行**（预处理指令是行作用域的）、**不重命名**、**不删代码** ——
探针和 env 旋钮必须原样留着，因为 `lint.py` 还要对**真正被提交的那个文件**跑门禁。

无法安全 minify 的构造一律报错退出（退出码 2），**绝不静默改写**。
规则是「改 minifier 再重新生成」，永远不要手改产物。

## 当前预算

| 产物 | 字节 | 余量 |
|---|---|---|
| `2251A_v12s.cpp` | 53,549 | 11,986 字符 |
| `2251A_v11s.cpp` | 36,090 | 29,445 字符 |

`2251A_v11s.cpp` 是**止损回滚件**：law 4（跌破最佳分立刻回滚）要求回滚文件本身也装得下。
每次 v11 变动后要重新生成它。

## 每次提交前的验证（缺一不可）

    g++ -O2 -std=c++17 -I shim -o v12s ../2251A_v12s.cpp     # 干净编译
    g++ -O2 -std=c++17 -I shim -o d12  ../2251A_v12.cpp      # 同工具链现编基准
    python3 run1.py tests/t01_example1.json ./v12s           # 500.000003 / tdr 30 / span 45
    python3 lint.py --bin ./v12s --compare ./d12 \
            --dirs tests,bank,bankR,tiny,bankM4,bankM5       # 要 0/188 指标 + 0/188 轨迹
    python3 lint.py --bin ./v12s --baseline ../2251A_v11.cpp \
            --src ../2251A_v12.cpp --dirs ...                # 五道门禁全绿

注意 `--compare` 的基准必须是**现编的** dev 二进制（M4 基建教训：`harness/` 里存着的
旧二进制与源码已经对不上）。`--baseline/--src` 用 **dev 源码对 dev 源码**推导 touched ——
拿 minify 产物去 diff 会命中全部开关，等于没设门禁 4。

## 最强的那道检查

    g++ -E -std=c++17 -I shim <src>          # 保留行标记，只取本文件的行，比 token 流

dev 与 minify 产物的自身代码 token 流**逐个相同**，唯一差异是三处 `assert()` 展开里的
`__FILE__` / `__LINE__`（assert 是编译进去的，没有 `-DNDEBUG`）。那个差异只会出现在
断言失败的 abort 信息里，而断言失败两边都是 0 分。
