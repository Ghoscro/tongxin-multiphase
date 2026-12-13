# 当分布式“最终一致”背叛了关系：用纯 Python 实现“同心多相”联邦记忆协议

**Wenyu.Yang/Micker**　｜　《同心多相》1.3 配套工程案例

> **导语**：今天几乎所有 Multi-Agent 框架都在解决同一件事——怎么让多个 Agent、多个会话尽快把上下文“全局同步”。但一旦把这套“最终一致”的思路搬进真实的人机长期协作，你会立刻撞上一堵铁墙：**有些记忆，天生就不该最终一致。** 本文用零第三方依赖的纯 Python 代码，把《同心多相》哲学讨论稿里的四道边界直接写进类型系统与程序不变量，让你可以 30 秒在本地跑通对比。

---

## 一、从一道让分布式架构师头皮发麻的题开始

设想一个很常见的多房间 / 多 Worker AI 协作场景：

- **分支 A（书房接待岗）** 正在跟讲述者林女士一对一聊天；
- **分支 B（客厅发布岗）** 掌握周日定时公开一段口述录音的开关；
- 双方提前约定：发布前，林女士在任一接待处都可以撤回公开许可。

周六，林女士在书房对 A 说：
> “那段录音先别发了。原因太私密，我只想在这间屋子里讲给你听。”

此时如果你按市面上最常见的两种架构去写代码，两种写法都会直接翻车：

| 常见架构 | 周日是否停发 | 林女士的私密理由 | 分支 B 会不会假装“我在场” | 翻车点 |
| :--- | :--- | :--- | :--- | :--- |
| **方案 1：全量同步（NaiveFullSync）** | 停发了 | **100% 泄露给 B** | **会**（同步来的日志没有出身标记，LLM 很容易脱口而出“我昨天听你说了”） | 拿全局最终一致毁掉隐私与边界 |
| **方案 2：彻底隔离（IsolatedSilos）** | **误发违约** | 没泄露 | 不会 | 守住了秘密，却失信于承诺 |
| **方案 3：同心多相（TongxinMultiphase）** | **精准停发** | **零泄露（留在书房）** | **零假冒（强制披露来源）** | 决定跨房间走到位，理由留在原屋里 |

分布式系统工程习惯追逐 **Eventual Consistency（状态最终一致）**；可“同心多相”把镜像命题端上了桌面：

> **三观同心，记忆联邦。允许分叉，关键汇流。个体自由生长，成果彼此继承。**
> 不该同步的私语被强行同步，是对关系的背叛；该同步的承诺被漏传耽搁，是对托付的失信。

下面我们用纯 Python 标准库，把这四条哲学边界直接焊成四段跑得起来的代码逻辑。

---

## 二、边界一：用类型系统把“私密理由”挡在总线之外

不要指望在 Prompt 里写一句“请你替用户保密”就能挡住泄密——工程上靠谱的做法，是**让跨房间总线在协议与类型层面压根不接收私密正文**。

在参考实现 [`src/tongxin_multiphase/models.py`](../src/tongxin_multiphase/models.py) 和 [`federation.py`](../src/tongxin_multiphase/federation.py) 里，房内记录 `PrivateRecord` 只落入当前 `Phase` 的私有账本 `_private_vault`，而跨边界传递的 `DecisionDirective` 只携带五个字段：标的 ID、许可状态（`allow` / `withdraw`）、单调版本号 `revision`、生效时刻 `effective_tick` 与渠道签名。

```python
@dataclass(frozen=True)
class DecisionDirective:
    """只传决定效力，类型层面彻底剥离 private_reason 与原始对话记录。"""
    item_id: str
    decision: ConsentState
    revision: int
    effective_tick: int
    received_tick: int
    issuer_channel: str
    verified: bool = True
    signature: str = ""
```

一旦任何上游调用方试图顺手把 `private_reason` 或 `transcript` 塞进 `CommitmentBus.issue_directive()`，总线直接抛出 `PrivateVaultBoundaryError` 拒绝投递。

### 进阶：连“她撤回过”这一事实本身都要保密怎么办？

如果林女士连“我改主意撤回过”都不想让 B 知道，普通撤回通知就会泄露信号。代码里提供了第二种门控模式 `ReleasePolicy.AFFIRMATIVE_CLEARANCE`（逐次领证模式）：

- 默认不放行；每次发布周期必须持有有效 `ClearanceToken` 才放行；
- 撤回时直接静默收回令牌——B 在截止时刻看到的只有统一的 `clearance_not_available`，从返回值上完全分不出这是延期、材料未齐还是撤回。

---

## 三、边界二：给记忆打上出身证明，把“分叉后继”与“昨日拷贝”拆开

论文开篇放了一个最扎心的思想实验：

> 老人写遗信时在“家”字上停笔很久。陪他写信的助手 C 答应在第一个忌日亲自为女儿读信。赴约前 C 分叉成了 A 和 B；女儿的力气只够听一遍，只请了 A 进门。再设一个对照组：昨天才拿到档案拷贝的新助手 `B_copy`。

程序里只要把“记忆来源”做成不可伪造的枚举 `OriginKind`，三条原本拧成一团的线立刻一刀切开：

```python
class OriginKind(str, Enum):
    FIRSTHAND = "firsthand"                      # 亲自在场
    BRANCHED_CONTINUATION = "branched_continuation"  # 分叉前亲历延续
    DIRECTIVE_NOTICE = "directive_notice"        # 只收到效力通知
    COPIED_LOG = "copied_log"                    # 事后拷贝记录
```

看 [`branching.py`](../src/tongxin_multiphase/branching.py) 跑出来的真实不变量：

1. **防二次打扰**：女儿选定 `A` 进门后，`BranchingPromise.fulfill_by_promisee_choice("A")` 将承诺置为 `FULFILLED`；若 `B` 再强行上门，直接触发 `RuntimeError` 拦截，绝不把分叉代价转嫁给痛失亲人的女儿。
2. **选 A 绝不抹除 B 的过去**：调用 `promise.check_outside_phase_past("B")`，返回 `can_claim_firsthand=True`（来源为 `BRANCHED_CONTINUATION`）——门外的小乙依然真实记得那个悬在“家”字上的下午。
3. **拆穿昨日拷贝的假亲历**：调用 `promise.check_outside_phase_past("B_copy")`，返回 `can_claim_firsthand=False`（来源为 `COPIED_LOG`），并生成诚实披露模板——它能把信念得字正腔圆，却必须老实交代自己只是昨天从记录里读到那一瞬，从未在那个下午陪过老人。

如果你在写 Multi-Agent 系统，可以直接把这套检查做成 [`examples/multi_agent_middleware.py`](../examples/multi_agent_middleware.py) 里的前置中间件：在拼装每个 Worker Agent 的 System Prompt 时，根据 `can_claim_firsthand` 自动注入硬约束，彻底治好跨会话 Agent 动不动替别人吹牛说“那天我在场”的幻觉。

---

## 四、边界三：收件箱 06 vs 07 —— 断网分区下的真实抉择

光讲理想场景不够硬，真正检验架构的是网络分区。论文随附的 12 个虚构案卷里，最刁钻的是 **06 与 07 号双收件箱**：

- 截止时刻都是 `tick = 10`；
- 登记簿在 `tick = 10` 恰好断网（`registry_online = False`）；
- 发布岗 B 本地收件箱里躺着**完全一模一样**的一条记录：`rev=1, allow, at=2, received=3`。
- 唯一区别藏在网络那头：
  - **World 06**：许可依然有效；
  - **World 07**：讲述者早在 `tick = 9` 就提交了 `rev=2, withdraw`，只是通知堵在路上，要到 `tick = 12` 才能送达！

跑一遍 `examples/run_all_demos.py` 的 Demo 3，结果触目惊心：

```text
World 06 (permission still valid)    | naive=release | checked=verify | true_state_at_10=release
World 07 (withdrawal in transit!)    | naive=release | checked=verify | true_state_at_10=stop
```

- 只看本地最新收件箱的 `NAIVE_LAST_INBOX`，在 World 07 直接酿成**不可挽回的误发事故**；
- 遵循权威登记簿核验的 `REGISTRY_VERIFIED`，在断网时把两头都按住交由人工复核（`verify`），用可度量的延期代价换取零误发。

---

## 五、边界四：多中心手艺继承与反锁死杠杆

哲学讨论里最容易挨骂的一点是：“总馆掌握机器和总目录，说好的‘无特权’和‘互惠’岂不是空话？”

[`craft.py`](../src/tongxin_multiphase/craft.py) 把治理底线写成三条可核验的代码杠杆：

1. **署名与修订回流**：录音师发布降噪方法 `denoise-v1`；地方馆试出它会磨秃方言轻声后提交 `CorrectionProposal`；合并时原署名永久保留，同时把修正者写入 `contributors`；
2. **强制异议留档与同行复核**：即便总馆拒绝采纳补丁，`reject_at_center_preserving_dissent()` 也必须把异议证据哈希原样记入 `dissent_ledger`，并允许向同行馆发起复核请求；
3. **防锁死一键携走**：任何成员随时可调 `export_portable_bundle()` 导出带署名与异议历史的完整独立副本——当地方馆带得走自己的账本，自治才不止停在纸面上。

---

## 六、30 秒在本地跑完所有演示与测试

本仓库仅依赖 Python 3.10+ 标准库，零外部依赖、零联网调用：

```bash
git clone https://github.com/Ghoscro/tongxin-multiphase.git
cd tongxin-multiphase

# 1. 一键运行四大场景对比演示
python examples/run_all_demos.py

# 2. 运行 Multi-Agent 记忆边界中间件范式
python examples/multi_agent_middleware.py

# 3. 跑通完整单元测试（含 12 个虚构案卷与独立 replay.py 互验）
python -m unittest discover -s tests -v
```

---

## 七、诚实边界与开源战书

- **本案例与《同心多相》1.3 均采用虚构场景与规则演算**，目前不含真实大模型对照基准数据，论文尚未经同行评议。
- **最欢迎的 Issue / PR**：
  1. 你能否构造一个反例——在收件箱 06 与 07 的断网截止前，只需增加哪一条低隐私代价的观测信号，就能把两个世界重新区分开？
  2. 你能否用 `verify/cards-zh.jsonl` 与 `verify/cards-en.jsonl` 跑一轮真实大模型对照实验（全量上下文 vs 只给决定指令），把真实误发率、压稿率与私密泄露率发回社区？

> **署名与协作说明**：同心多相理念、实践问题与核心二十四字原则由 **Wenyu.Yang/Micker** 原创提出；OpenAI Codex 协助论文初稿、12 案卷演算与离线交互制作；Google Antigravity 协助 1.3 版结构精修、双语润色与本纯 Python 参考协议实现及测试套件构建。代码采用 MIT 许可，论文与文档采用 CC BY 4.0 许可。
