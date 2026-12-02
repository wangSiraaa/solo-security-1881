# 展室防护配置单：取消升级后真正回到展厅的区域、双路径复役与回查

本记录由 `scripts/protection_demo.py` 实际执行生成。状态取自 CLI 与持久 JSON；两种经营办法各跑一遍，并演示实启回查的反事实与撤权回查。

## 自动核对点

- ✅ 办法一：旧甲展室已回到展厅
- ✅ 办法一：撤展的新乙项未开
- ✅ 办法一：撤权的旧丙区仍关着
- ✅ 办法一：旧丁区尚未到适用班点
- ✅ 办法一：旧丁已授予但等待接班测试确认
- ✅ 办法一：接班测试失败仍待核
- ✅ 办法一：接班测试通过后旧丁已开放
- ✅ 办法二：旧甲展室已回到展厅
- ✅ 办法二：旧丙区仍关着
- ✅ 办法二：旧丁经现场重新授予并确认后开放
- ✅ 办法二：末笔批准已标记取消
- ✅ 办法二：柜门仍为独立安全状态
- ✅ 反事实：装置不支持甲区时，甲柜继续留锁
- ✅ 反事实：柜门故障时配置被拒绝

## 实际命令与输出

### 办法一：同一起点

`$ python3 -m museum_update --state-dir <state> init --force`

```text
馆内终端本地更新控制器
逻辑班点: 第 0 班 / 统一停用点: 第 3 班 / 剩余班数: 3

机器号  名称  当前状态  现役槽/代次  试启槽  最低代次  桥  最近实际开机
------  ----  --------  -----------  ------  --------  --  ------------
M1  甲机  第六代已接班但未烧桥；后续失败仍可回退第五代  b:6代  -  5  未烧  6代/pass@班0
M2  乙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录
M3  丙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录

持久状态: /workspace/state/protection-preapproved/controller-state.json
```

### 载入预先签妥复役票的配置单（升级前按中止阶段预签）

`$ python3 -m museum_update --state-dir <state> protection-plan orders/protection-plan.preapproved.json`

```text
# 防护配置单 PLAN-A-PREAPPROVED（办法=preapproved）

- 机器: M1；当前班点: 第 0 班
- 法务凭单: LEGAL-2026-1202-A
- 保护测试时窗: {'start': 0, 'end': 5}
- 柜门当前状态: locked

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: in_service；在役 b:6代/field-ops-v6
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: closed；仍关着
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: not_applicable；第 4 班才适用

## 转班回查
- legal_order: ✅ 有效（到第 6 班前有效）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ✅ 有效（柜门当前 locked）

## 跳班点检查
- ✅ legal-order: 法务凭单 LEGAL-2026-1202-A
- ✅ test-window: 时窗 0..5，当前 0
- ✅ presigned-ticket: 预签复役票到第 3 班有效
```

### 进入第 1 班

`$ python3 -m museum_update --state-dir <state> advance-shift --by 1`

```text
🕘 已前进到第 1 班。
馆内终端本地更新控制器
逻辑班点: 第 1 班 / 统一停用点: 第 3 班 / 剩余班数: 2

机器号  名称  当前状态  现役槽/代次  试启槽  最低代次  桥  最近实际开机
------  ----  --------  -----------  ------  --------  --  ------------
M1  甲机  第六代已接班但未烧桥；后续失败仍可回退第五代  b:6代  -  5  未烧  6代/pass@班0
M2  乙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录
M3  丙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录
```

### 当班许可实用：按实启回执与机上组件字节判定适用项（旧甲开，新乙/旧丙关）

`$ python3 -m museum_update --state-dir <state> protection-authorize PLAN-A-PREAPPROVED`

```text
# 防护配置单 PLAN-A-PREAPPROVED（办法=preapproved）

- 机器: M1；当前班点: 第 1 班
- 法务凭单: LEGAL-2026-1202-A
- 保护测试时窗: {'end': 5, 'start': 0}
- 柜门当前状态: locked

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: in_service；在役 b:6代/field-ops-v6
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: open；实启回查=通过；已回到展厅
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: not_applicable；第 4 班才适用

## 转班回查
- legal_order: ✅ 有效（到第 6 班前有效）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ✅ 有效（柜门当前 locked）

## 跳班点检查
- ✅ legal-order: 法务凭单 LEGAL-2026-1202-A
- ✅ test-window: 时窗 0..5，当前 1
- ✅ presigned-ticket: 预签复役票到第 3 班有效
```

### 取消升级：立即收回新项，再恢复仍承担的旧区

`$ python3 -m museum_update --state-dir <state> protection-cancel PLAN-A-PREAPPROVED`

```text
# 防护配置单 PLAN-A-PREAPPROVED（办法=preapproved）

- 机器: M1；当前班点: 第 1 班
- 法务凭单: LEGAL-2026-1202-A
- 保护测试时窗: {'end': 5, 'start': 0}
- 柜门当前状态: locked

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: in_service；在役 b:6代/field-ops-v6
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: open；实启回查=通过；已回到展厅
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: not_applicable；第 4 班才适用

## 待核
⏳ 区域 C 依赖的旧区尚不可复役（现场尚未重新授予）
⏳ 区域 D 依赖的旧区尚不可复役（现场尚未重新授予）

## 转班回查
- legal_order: ✅ 有效（到第 6 班前有效）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ✅ 有效（柜门当前 locked）

## 跳班点检查
- ✅ legal-order: 法务凭单 LEGAL-2026-1202-A
- ✅ test-window: 时窗 0..5，当前 1
- ✅ presigned-ticket: 预签复役票到第 3 班有效
```

### 跳到第 4 班（旧丁适用）

`$ python3 -m museum_update --state-dir <state> advance-shift --by 3`

```text
🕘 已前进到第 4 班。
馆内终端本地更新控制器
逻辑班点: 第 4 班 / 统一停用点: 第 3 班 / 剩余班数: 0

机器号  名称  当前状态  现役槽/代次  试启槽  最低代次  桥  最近实际开机
------  ----  --------  -----------  ------  --------  --  ------------
M1  甲机  第六代已接班但未烧桥；后续失败仍可回退第五代  b:6代  -  5  未烧  6代/pass@班0
M2  乙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录
M3  丙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录
```

### 法务失联时用现场本次实测重新授予旧丁区；批准前只挂待核

`$ python3 -m museum_update --state-dir <state> protection-restore PLAN-A-PREAPPROVED OLD-DING --auth inputs/onsite-auth-ding.json`

```text
# 防护配置单 PLAN-A-PREAPPROVED（办法=preapproved）

- 机器: M1；当前班点: 第 4 班
- 法务凭单: LEGAL-2026-1202-A
- 保护测试时窗: {'end': 5, 'start': 0}
- 柜门当前状态: locked

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: in_service；在役 b:6代/field-ops-v6
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: open；实启回查=通过；已回到展厅
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: pending_review；已授予但等待接班测试确认

## 待核
⏳ 旧区 OLD-DING 已按本次实测授予，等接班测试确认覆盖指定区域

## 转班回查
- legal_order: ✅ 有效（到第 6 班前有效）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ✅ 有效（柜门当前 locked）

## 跳班点检查
- ✅ legal-order: 法务凭单 LEGAL-2026-1202-A
- ✅ test-window: 时窗 0..5，当前 4
- ⛔ presigned-ticket: 预签复役票到第 3 班有效
```

### 接班测试未通过时，旧丁区继续待核

`$ python3 -m museum_update --state-dir <state> protection-approve PLAN-A-PREAPPROVED PLAN-A-PREAPPROVED-RESTORE-OLD-DING --result fail`

```text
# 防护配置单 PLAN-A-PREAPPROVED（办法=preapproved）

- 机器: M1；当前班点: 第 4 班
- 法务凭单: LEGAL-2026-1202-A
- 保护测试时窗: {'end': 5, 'start': 0}
- 柜门当前状态: locked

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: in_service；在役 b:6代/field-ops-v6
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: open；实启回查=通过；已回到展厅
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: pending_review；已授予但等待接班测试确认

## 待核
⏳ 接班测试未通过（fail），继续挂待核

## 转班回查
- legal_order: ✅ 有效（到第 6 班前有效）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ✅ 有效（柜门当前 locked）

## 跳班点检查
- ✅ legal-order: 法务凭单 LEGAL-2026-1202-A
- ✅ test-window: 时窗 0..5，当前 4
- ⛔ presigned-ticket: 预签复役票到第 3 班有效
```

### 接班测试覆盖指定区域后，旧丁区才真正放开

`$ python3 -m museum_update --state-dir <state> protection-approve PLAN-A-PREAPPROVED PLAN-A-PREAPPROVED-RESTORE-OLD-DING --result pass`

```text
# 防护配置单 PLAN-A-PREAPPROVED（办法=preapproved）

- 机器: M1；当前班点: 第 4 班
- 法务凭单: LEGAL-2026-1202-A
- 保护测试时窗: {'end': 5, 'start': 0}
- 柜门当前状态: locked

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: in_service；在役 b:6代/field-ops-v6
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: open；实启回查=通过；已回到展厅
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: open；实启回查=通过；已回到展厅

## 转班回查
- legal_order: ✅ 有效（到第 6 班前有效）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ✅ 有效（柜门当前 locked）

## 跳班点检查
- ✅ legal-order: 法务凭单 LEGAL-2026-1202-A
- ✅ test-window: 时窗 0..5，当前 4
- ⛔ presigned-ticket: 预签复役票到第 3 班有效
```

### 机器真正回退启动后，按真正上岗位回查

`$ python3 -m museum_update --state-dir <state> protection-reboot PLAN-A-PREAPPROVED`

```text
🔁 真正回退启动回执 R-M1-0002：b 槽第 6 代/pass
# 防护配置单 PLAN-A-PREAPPROVED（办法=preapproved）

- 机器: M1；当前班点: 第 4 班
- 法务凭单: LEGAL-2026-1202-A
- 保护测试时窗: {'end': 5, 'start': 0}
- 柜门当前状态: locked

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: in_service；在役 b:6代/field-ops-v6
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: open；实启回查=通过；已回到展厅
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: open；实启回查=通过；已回到展厅

## 转班回查
- legal_order: ✅ 有效（到第 6 班前有效）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ✅ 有效（柜门当前 locked）

## 跳班点检查
- ✅ legal-order: 法务凭单 LEGAL-2026-1202-A
- ✅ test-window: 时窗 0..5，当前 4
- ⛔ presigned-ticket: 预签复役票到第 3 班有效
```

### 办法二：同一起点

`$ python3 -m museum_update --state-dir <state> init --force`

```text
馆内终端本地更新控制器
逻辑班点: 第 0 班 / 统一停用点: 第 3 班 / 剩余班数: 3

机器号  名称  当前状态  现役槽/代次  试启槽  最低代次  桥  最近实际开机
------  ----  --------  -----------  ------  --------  --  ------------
M1  甲机  第六代已接班但未烧桥；后续失败仍可回退第五代  b:6代  -  5  未烧  6代/pass@班0
M2  乙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录
M3  丙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录

持久状态: /workspace/state/protection-percase/controller-state.json
```

### 载入只沿当前可办区逐件恢复的配置单

`$ python3 -m museum_update --state-dir <state> protection-plan orders/protection-plan.percase.json`

```text
# 防护配置单 PLAN-B-PERCASE（办法=percase）

- 机器: M1；当前班点: 第 0 班
- 法务凭单: LEGAL-2026-1202-B
- 保护测试时窗: {'start': 0, 'end': 5}
- 柜门当前状态: locked

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: in_service；在役 b:6代/field-ops-v6
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: closed；仍关着
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: not_applicable；第 4 班才适用

## 转班回查
- legal_order: ✅ 有效（到第 6 班前有效）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ✅ 有效（柜门当前 locked）

## 跳班点检查
- ✅ legal-order: 法务凭单 LEGAL-2026-1202-B
- ✅ test-window: 时窗 0..5，当前 0
- ✅ onsite-grant: 现场本次接班实测授予
```

### 进入第 1 班

`$ python3 -m museum_update --state-dir <state> advance-shift --by 1`

```text
🕘 已前进到第 1 班。
馆内终端本地更新控制器
逻辑班点: 第 1 班 / 统一停用点: 第 3 班 / 剩余班数: 2

机器号  名称  当前状态  现役槽/代次  试启槽  最低代次  桥  最近实际开机
------  ----  --------  -----------  ------  --------  --  ------------
M1  甲机  第六代已接班但未烧桥；后续失败仍可回退第五代  b:6代  -  5  未烧  6代/pass@班0
M2  乙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录
M3  丙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录
```

### 当班实测后逐区判定（旧甲可开，旧丙被撤权证明拦住）

`$ python3 -m museum_update --state-dir <state> protection-authorize PLAN-B-PERCASE`

```text
# 防护配置单 PLAN-B-PERCASE（办法=percase）

- 机器: M1；当前班点: 第 1 班
- 法务凭单: LEGAL-2026-1202-B
- 保护测试时窗: {'end': 5, 'start': 0}
- 柜门当前状态: locked

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: in_service；在役 b:6代/field-ops-v6
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: open；实启回查=通过；已回到展厅
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: not_applicable；第 4 班才适用

## 转班回查
- legal_order: ✅ 有效（到第 6 班前有效）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ✅ 有效（柜门当前 locked）

## 跳班点检查
- ✅ legal-order: 法务凭单 LEGAL-2026-1202-B
- ✅ test-window: 时窗 0..5，当前 1
- ✅ onsite-grant: 现场本次接班实测授予
```

### 取消升级，立即收回新项

`$ python3 -m museum_update --state-dir <state> protection-cancel PLAN-B-PERCASE`

```text
# 防护配置单 PLAN-B-PERCASE（办法=percase）

- 机器: M1；当前班点: 第 1 班
- 法务凭单: LEGAL-2026-1202-B
- 保护测试时窗: {'end': 5, 'start': 0}
- 柜门当前状态: locked

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: in_service；在役 b:6代/field-ops-v6
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: open；实启回查=通过；已回到展厅
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: not_applicable；第 4 班才适用

## 待核
⏳ 区域 C 依赖的旧区尚不可复役（现场尚未重新授予）
⏳ 区域 D 依赖的旧区尚不可复役（现场尚未重新授予）

## 转班回查
- legal_order: ✅ 有效（到第 6 班前有效）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ✅ 有效（柜门当前 locked）

## 跳班点检查
- ✅ legal-order: 法务凭单 LEGAL-2026-1202-B
- ✅ test-window: 时窗 0..5，当前 1
- ✅ onsite-grant: 现场本次接班实测授予
```

### 跳到第 4 班

`$ python3 -m museum_update --state-dir <state> advance-shift --by 3`

```text
🕘 已前进到第 4 班。
馆内终端本地更新控制器
逻辑班点: 第 4 班 / 统一停用点: 第 3 班 / 剩余班数: 0

机器号  名称  当前状态  现役槽/代次  试启槽  最低代次  桥  最近实际开机
------  ----  --------  -----------  ------  --------  --  ------------
M1  甲机  第六代已接班但未烧桥；后续失败仍可回退第五代  b:6代  -  5  未烧  6代/pass@班0
M2  乙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录
M3  丙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录
```

### 本周现场法务与保全员按本次接班实测重新授予旧丁（上周未核入）

`$ python3 -m museum_update --state-dir <state> protection-restore PLAN-B-PERCASE OLD-DING --auth inputs/onsite-auth-ding.json`

```text
# 防护配置单 PLAN-B-PERCASE（办法=percase）

- 机器: M1；当前班点: 第 4 班
- 法务凭单: LEGAL-2026-1202-B
- 保护测试时窗: {'end': 5, 'start': 0}
- 柜门当前状态: locked

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: in_service；在役 b:6代/field-ops-v6
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: open；实启回查=通过；已回到展厅
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: pending_review；已授予但等待接班测试确认

## 待核
⏳ 旧区 OLD-DING 已按本次实测授予，等接班测试确认覆盖指定区域

## 转班回查
- legal_order: ✅ 有效（到第 6 班前有效）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ✅ 有效（柜门当前 locked）

## 跳班点检查
- ✅ legal-order: 法务凭单 LEGAL-2026-1202-B
- ✅ test-window: 时窗 0..5，当前 4
- ✅ onsite-grant: 现场本次接班实测授予
```

### 接班测试确认旧丁覆盖后放开

`$ python3 -m museum_update --state-dir <state> protection-approve PLAN-B-PERCASE PLAN-B-PERCASE-RESTORE-OLD-DING --result pass`

```text
# 防护配置单 PLAN-B-PERCASE（办法=percase）

- 机器: M1；当前班点: 第 4 班
- 法务凭单: LEGAL-2026-1202-B
- 保护测试时窗: {'end': 5, 'start': 0}
- 柜门当前状态: locked

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: in_service；在役 b:6代/field-ops-v6
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: open；实启回查=通过；已回到展厅
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: open；实启回查=通过；已回到展厅

## 转班回查
- legal_order: ✅ 有效（到第 6 班前有效）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ✅ 有效（柜门当前 locked）

## 跳班点检查
- ✅ legal-order: 法务凭单 LEGAL-2026-1202-B
- ✅ test-window: 时窗 0..5，当前 4
- ✅ onsite-grant: 现场本次接班实测授予
```

### 撤销一笔批准：转班前最后一笔批准已取消

`$ python3 -m museum_update --state-dir <state> protection-reject PLAN-B-PERCASE`

```text
# 防护配置单 PLAN-B-PERCASE（办法=percase）

- 机器: M1；当前班点: 第 4 班
- 法务凭单: LEGAL-2026-1202-B（已撤权）
- 保护测试时窗: {'end': 5, 'start': 0}
- 柜门当前状态: locked

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: in_service；在役 b:6代/field-ops-v6
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: open；实启回查=通过；已回到展厅
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: open；实启回查=通过；已回到展厅

## 待核
⏳ 最后一笔批准已撤销；旧区不得因旧合法镜像而解禁

## 转班回查
- legal_order: ⛔ 已取消/失效（该批准已明确撤销）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ✅ 有效（柜门当前 locked）

## 跳班点检查
- ⛔ legal-order: 法务凭单 LEGAL-2026-1202-B（已撤权）
- ✅ test-window: 时窗 0..5，当前 4
- ⛔ onsite-grant: 现场本次接班实测授予
```

### 按机器号查看：适用项、旧区、待核与转班/跳班回查

`$ python3 -m museum_update --state-dir <state> protection-show PLAN-B-PERCASE`

```text
# 防护配置单 PLAN-B-PERCASE（办法=percase）

- 机器: M1；当前班点: 第 4 班
- 法务凭单: LEGAL-2026-1202-B（已撤权）
- 保护测试时窗: {'end': 5, 'start': 0}
- 柜门当前状态: locked

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: in_service；在役 b:6代/field-ops-v6
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: open；实启回查=通过；已回到展厅
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: open；实启回查=通过；已回到展厅

## 待核
⏳ 最后一笔批准已撤销；旧区不得因旧合法镜像而解禁

## 转班回查
- legal_order: ⛔ 已取消/失效（该批准已明确撤销）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ✅ 有效（柜门当前 locked）

## 跳班点检查
- ⛔ legal-order: 法务凭单 LEGAL-2026-1202-B（已撤权）
- ✅ test-window: 时窗 0..5，当前 4
- ⛔ onsite-grant: 现场本次接班实测授予
```

### 反事实：回退凭单指向不支持甲的在役装置

`$ python3 -m museum_update --state-dir <state> init --force`

```text
馆内终端本地更新控制器
逻辑班点: 第 0 班 / 统一停用点: 第 3 班 / 剩余班数: 3

机器号  名称  当前状态  现役槽/代次  试启槽  最低代次  桥  最近实际开机
------  ----  --------  -----------  ------  --------  --  ------------
M1  甲机  第六代已接班但未烧桥；后续失败仍可回退第五代  b:6代  -  5  未烧  6代/pass@班0
M2  乙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录
M3  丙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录

持久状态: /workspace/state/protection-wrong-device/controller-state.json
```

`$ python3 -m museum_update --state-dir <state> protection-plan orders/protection-plan.wrong-device.json`

```text
# 防护配置单 PLAN-B-WRONG-DEVICE（办法=percase）

- 机器: M1；当前班点: 第 0 班
- 法务凭单: LEGAL-2026-1202-B
- 保护测试时窗: {'start': 0, 'end': 5}
- 柜门当前状态: locked

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: present_not_supporting_active；在役槽代次 6 不在其支持范围 [5]
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: closed；仍关着
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: not_applicable；第 4 班才适用

## 转班回查
- legal_order: ✅ 有效（到第 6 班前有效）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ✅ 有效（柜门当前 locked）

## 跳班点检查
- ✅ legal-order: 法务凭单 LEGAL-2026-1202-B
- ✅ test-window: 时窗 0..5，当前 0
- ✅ onsite-grant: 现场本次接班实测授予
```

`$ python3 -m museum_update --state-dir <state> advance-shift --by 1`

```text
🕘 已前进到第 1 班。
馆内终端本地更新控制器
逻辑班点: 第 1 班 / 统一停用点: 第 3 班 / 剩余班数: 2

机器号  名称  当前状态  现役槽/代次  试启槽  最低代次  桥  最近实际开机
------  ----  --------  -----------  ------  --------  --  ------------
M1  甲机  第六代已接班但未烧桥；后续失败仍可回退第五代  b:6代  -  5  未烧  6代/pass@班0
M2  乙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录
M3  丙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录
```

`$ python3 -m museum_update --state-dir <state> protection-authorize PLAN-B-WRONG-DEVICE`

```text
# 防护配置单 PLAN-B-WRONG-DEVICE（办法=percase）

- 机器: M1；当前班点: 第 1 班
- 法务凭单: LEGAL-2026-1202-B
- 保护测试时窗: {'end': 5, 'start': 0}
- 柜门当前状态: locked

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: present_not_supporting_active；在役槽代次 6 不在其支持范围 [5]
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: closed；仍关着
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: not_applicable；第 4 班才适用

## 待核
⏳ 区域 A 缺少在役装置支撑，挂待核

## 转班回查
- legal_order: ✅ 有效（到第 6 班前有效）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ✅ 有效（柜门当前 locked）

## 跳班点检查
- ✅ legal-order: 法务凭单 LEGAL-2026-1202-B
- ✅ test-window: 时窗 0..5，当前 1
- ✅ onsite-grant: 现场本次接班实测授予
```

### 反事实：启机不变但甲柜现场锁态故障

`$ python3 -m museum_update --state-dir <state> init --force`

```text
馆内终端本地更新控制器
逻辑班点: 第 0 班 / 统一停用点: 第 3 班 / 剩余班数: 3

机器号  名称  当前状态  现役槽/代次  试启槽  最低代次  桥  最近实际开机
------  ----  --------  -----------  ------  --------  --  ------------
M1  甲机  第六代已接班但未烧桥；后续失败仍可回退第五代  b:6代  -  5  未烧  6代/pass@班0
M2  乙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录
M3  丙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录

持久状态: /workspace/state/protection-cabinet-fault/controller-state.json
```

`$ python3 -m museum_update --state-dir <state> protection-plan orders/protection-plan.cabinet-fault.json`

```text
# 防护配置单 PLAN-B-CABINET-FAULT（办法=percase）

- 机器: M1；当前班点: 第 0 班
- 法务凭单: LEGAL-2026-1202-B
- 保护测试时窗: {'start': 0, 'end': 5}
- 柜门当前状态: fault

## 旧区
- OLD-JIA: 可复役；撤权证明 REVOKE-OLD-JIA-1142
- OLD-BING: 禁止复役/仍关着；撤权证明 REVOKE-OLD-BING-2077
- OLD-DING: 可复役；撤权证明 REVOKE-OLD-DING-3051

## 组件（按机上字节/代次认定）
- CORE-GEN6: in_service；在役 b:6代/field-ops-v6
- READER-NEW-B: removed；第 2 班撤展回收
- INDEX-GEN6: in_service；在役 b:6代/field-ops-v6

## 适用区域
- A（旧甲展室）: closed；仍关着
- B（新乙展室）: closed；仍关着
- C（旧丙展室）: closed；仍关着
- D（旧丁展室）: not_applicable；第 4 班才适用

## 转班回查
- legal_order: ✅ 有效（到第 6 班前有效）
- test_window: ✅ 有效（无到期班点，视为长期有效）
- cabinet: ⛔ 已取消/失效（柜门当前 fault）

## 跳班点检查
- ✅ legal-order: 法务凭单 LEGAL-2026-1202-B
- ✅ test-window: 时窗 0..5，当前 0
- ✅ onsite-grant: 现场本次接班实测授予
```

`$ python3 -m museum_update --state-dir <state> advance-shift --by 1`

```text
🕘 已前进到第 1 班。
馆内终端本地更新控制器
逻辑班点: 第 1 班 / 统一停用点: 第 3 班 / 剩余班数: 2

机器号  名称  当前状态  现役槽/代次  试启槽  最低代次  桥  最近实际开机
------  ----  --------  -----------  ------  --------  --  ------------
M1  甲机  第六代已接班但未烧桥；后续失败仍可回退第五代  b:6代  -  5  未烧  6代/pass@班0
M2  乙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录
M3  丙机  第五代运行中（未烧桥，可回退）  a:5代  -  5  未烧  无记录
```

### 柜门非安全锁定状态时拒绝实用配置

`$ python3 -m museum_update --state-dir <state> protection-authorize PLAN-B-CABINET-FAULT`

```text
错误: 柜门当前非安全锁定状态：fault
```
