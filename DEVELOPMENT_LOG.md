# DEVELOPMENT_LOG

## 2027-01-02 巡检与维护记录（Asia/Shanghai）

### 本次核验范围
- 仓库：`cn-wanmei/Popular-Rules-Source`
- 默认分支：`main`
- 本次读取的 main HEAD：`b831a352658db45f0ea9a6d67661284b73a116d1`（提交时间 2026-12-17T00:09:05Z）
- 最新 Generate Official Sources 真实 schedule run：[#53121721917](https://github.com/cn-wanmei/Popular-Rules-Source/actions/runs/53121721917)，2027-01-01T09:50:47Z，结论 success。
- 该 workflow 文件仍为 active；本次读取的 workflow runs 中没有 2027-01-02 的新 schedule run。

### 已确认问题与根因
1. **P1 — schedule delivery delay**：workflow 声明 02:20 UTC，run #53121721917 实际于 09:50:47Z 创建，较声明时刻延迟约 7 小时 30 分 47 秒。GitHub Actions 可见事件记录未暴露平台 scheduler 内部投递原因；目前不能归因于 workflow runtime、concurrency 或代码。
2. **P1 — bot PR approval/policy gate**：生成 run 创建 PR #268，head `960f9ca07e4e345de440320456bf329f8565618f`，base main `b831a352658db45f0ea9a6d67661284b73a116d1`，涉及 239 files。关联 CI run #53122285596 结论为 `action_required`，实际 jobs=0。该结果是审批/策略阻塞，不是测试失败，也不是 CI green。
3. **P0 — durable seal freshness**：Source main 仍停留在 2026-12-17 的提交；Collection 当前 read model 指向 durable persistence ref `c4564197ddabc37d6e241072fb3acf652742d548`，创建于 2026-12-17T00:08:15Z，已超过 7-day hard freshness SLA。新生成快照尚未进入 main，也尚未经过 Durable Bridge persist/seal/Phase-2 exact-ref 验证，因此不能宣称 Source freshness 已恢复。

### 本次安全推进
- 已从生成器精确 head `960f9ca07e4e345de440320456bf329f8565618f` 创建 owner review 分支 `review/source-refresh-53121721917-owner-20270102`。
- 该分支只复用生成器 commit，不重写任何 immutable snapshot、manifest、provenance 或 checksum。
- 下一步以该 exact head 建立 owner-authored review PR，触发正常 CI；不得绕过 approval gate。即使 CI 通过，仍须独立 review、branch protection、mergeability 全部满足后才可合并。
- 不关闭 PR #267：本次尚未完成 #267 与 #268 的逐服务/逐文件覆盖证明，两个生成批次可能包含不同服务变化。
- 未修改 lifecycle SSOT、production binding、Collection LKG、immutable release 历史或 Icon pointers。

### 验证与未完成项
- 已验证：main HEAD、workflow active、schedule run #53121721917 success、PR #268 exact base/head、CI #53122285596 action_required/0 jobs。
- 尚未验证：PR #269 CI 结果、独立 review、merge、Durable Bridge persist/seal、Phase-2 exact-ref report、Collection handoff 与 freshness。
- 当前无修复 commit；本记录属于巡检与安全重启 review 流程。失败处理方式是保留 bot run 作为审计证据，owner PR 正常触发 CI，不改变 GitHub approval policy。

### 后续安排
1. 运行 PR #269 exact-head 全量 Source CI，检查每个 job/step/log。
2. 比较 PR #267 与 #269 的服务集、snapshot IDs、release/provenance/checksum/generator/evidence/policy digests；只有完全替代时才关闭旧批次。
3. PR 合并后核验 main push CI、Durable Bridge 每个 matrix job、Persist/Seal artifact 和 Phase-2 report。
4. 仅当 exact-ref 生命周期及 digest 全部合格时，才允许 Collection handoff 生成小范围 binding PR；所有 review/canary 保持隔离。


## Branch lifecycle audit — 2027-01-02
- REST branch enumeration: 40 refs; protected refs reported by branch API: main.
- Non-default branch comparison: all unique non-default heads compared to main. Safe-to-delete candidates are listed in `BRANCH_CLEANUP_SAFE_TO_DELETE.json`; all other ahead/diverged/P1/P2/open-PR branches are retained.
- Actual deletions: 0. The connected write API has no delete-branch/delete-ref operation; no update_ref/force-push workaround was used.
- Classic branch protection API returned 403 Resource not accessible by integration; detailed required-review/check rules are unknown. Branch API protected flags are reported separately.


## Branch comparison summary update — 2027-01-02 09:55 Asia/Shanghai
Source latest refs=40; non-default=39; 34 unique heads (5 duplicate refs): ahead=18, behind=3, diverged=13, no-common-ancestor=0.
