#!/usr/bin/env python3
"""Run the exhibition-protection-plan scenarios and save a factual transcript."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from demo_lib import Recorder  # noqa: E402

STATE_A = ROOT / "state" / "protection-preapproved"
STATE_B = ROOT / "state" / "protection-percase"
STATE_WD = ROOT / "state" / "protection-wrong-device"
STATE_CF = ROOT / "state" / "protection-cabinet-fault"
OUT = ROOT / "records" / "protection-plan.md"

PLAN_A = "orders/protection-plan.preapproved.json"
PLAN_B = "orders/protection-plan.percase.json"
PLAN_WD = "orders/protection-plan.wrong-device.json"
PLAN_CF = "orders/protection-plan.cabinet-fault.json"
AUTH_DING = "inputs/onsite-auth-ding.json"


def load(state_dir: Path) -> dict:
    return json.loads((state_dir / "controller-state.json").read_text(encoding="utf-8"))


def main() -> int:
    rec = Recorder(
        "展室防护配置单：取消升级后真正回到展厅的区域、双路径复役与回查",
        "本记录由 `scripts/protection_demo.py` 实际执行生成。状态取自 CLI 与持久 JSON；"
        "两种经营办法各跑一遍，并演示实启回查的反事实与撤权回查。",
    )
    from museum_update import protection

    def areas(plan_id: str, state_dir: Path) -> dict:
        state = load(state_dir)
        plan = state["protection_plans"][plan_id]
        return {a["area"]: a["state"] for a in protection.plan_status(plan, state)["areas"]}

    # ---- Method 1: preapproved ------------------------------------------
    shutil.rmtree(STATE_A, ignore_errors=True)
    rec.run(["init", "--force"], state_dir=STATE_A, note="办法一：同一起点")
    rec.run(
        ["protection-plan", PLAN_A],
        state_dir=STATE_A,
        note="载入预先签妥复役票的配置单（升级前按中止阶段预签）",
    )
    rec.run(["advance-shift", "--by", "1"], state_dir=STATE_A, note="进入第 1 班")
    rec.run(
        ["protection-authorize", "PLAN-A-PREAPPROVED"],
        state_dir=STATE_A,
        note="当班许可实用：按实启回执与机上组件字节判定适用项（旧甲开，新乙/旧丙关）",
    )
    a = areas("PLAN-A-PREAPPROVED", STATE_A)
    rec.check("办法一：旧甲展室已回到展厅", a["A"] == "open")
    rec.check("办法一：撤展的新乙项未开", a["B"] == "closed")
    rec.check("办法一：撤权的旧丙区仍关着", a["C"] == "closed")
    rec.check("办法一：旧丁区尚未到适用班点", a["D"] == "not_applicable")
    rec.run(
        ["protection-cancel", "PLAN-A-PREAPPROVED"],
        state_dir=STATE_A,
        note="取消升级：立即收回新项，再恢复仍承担的旧区",
    )
    rec.run(["advance-shift", "--by", "3"], state_dir=STATE_A, note="跳到第 4 班（旧丁适用）")
    rec.run(
        ["protection-restore", "PLAN-A-PREAPPROVED", "OLD-DING", "--auth", AUTH_DING],
        state_dir=STATE_A,
        note="法务失联时用现场本次实测重新授予旧丁区；批准前只挂待核",
    )
    a = areas("PLAN-A-PREAPPROVED", STATE_A)
    rec.check("办法一：旧丁已授予但等待接班测试确认", a["D"] == "pending_review")
    rec.run(
        ["protection-approve", "PLAN-A-PREAPPROVED", "PLAN-A-PREAPPROVED-RESTORE-OLD-DING", "--result", "fail"],
        state_dir=STATE_A,
        note="接班测试未通过时，旧丁区继续待核",
    )
    a = areas("PLAN-A-PREAPPROVED", STATE_A)
    rec.check("办法一：接班测试失败仍待核", a["D"] == "pending_review")
    rec.run(
        ["protection-approve", "PLAN-A-PREAPPROVED", "PLAN-A-PREAPPROVED-RESTORE-OLD-DING", "--result", "pass"],
        state_dir=STATE_A,
        note="接班测试覆盖指定区域后，旧丁区才真正放开",
    )
    a = areas("PLAN-A-PREAPPROVED", STATE_A)
    rec.check("办法一：接班测试通过后旧丁已开放", a["D"] == "open")
    rec.run(
        ["protection-reboot", "PLAN-A-PREAPPROVED"],
        state_dir=STATE_A,
        note="机器真正回退启动后，按真正上岗位回查",
    )

    # ---- Method 2: percase ----------------------------------------------
    shutil.rmtree(STATE_B, ignore_errors=True)
    rec.run(["init", "--force"], state_dir=STATE_B, note="办法二：同一起点")
    rec.run(
        ["protection-plan", PLAN_B],
        state_dir=STATE_B,
        note="载入只沿当前可办区逐件恢复的配置单",
    )
    rec.run(["advance-shift", "--by", "1"], state_dir=STATE_B, note="进入第 1 班")
    rec.run(
        ["protection-authorize", "PLAN-B-PERCASE"],
        state_dir=STATE_B,
        note="当班实测后逐区判定（旧甲可开，旧丙被撤权证明拦住）",
    )
    a = areas("PLAN-B-PERCASE", STATE_B)
    rec.check("办法二：旧甲展室已回到展厅", a["A"] == "open")
    rec.check("办法二：旧丙区仍关着", a["C"] == "closed")
    rec.run(
        ["protection-cancel", "PLAN-B-PERCASE"],
        state_dir=STATE_B,
        note="取消升级，立即收回新项",
    )
    rec.run(["advance-shift", "--by", "3"], state_dir=STATE_B, note="跳到第 4 班")
    rec.run(
        ["protection-restore", "PLAN-B-PERCASE", "OLD-DING", "--auth", AUTH_DING],
        state_dir=STATE_B,
        note="本周现场法务与保全员按本次接班实测重新授予旧丁（上周未核入）",
    )
    rec.run(
        ["protection-approve", "PLAN-B-PERCASE", "PLAN-B-PERCASE-RESTORE-OLD-DING", "--result", "pass"],
        state_dir=STATE_B,
        note="接班测试确认旧丁覆盖后放开",
    )
    a = areas("PLAN-B-PERCASE", STATE_B)
    rec.check("办法二：旧丁经现场重新授予并确认后开放", a["D"] == "open")
    rec.run(
        ["protection-reject", "PLAN-B-PERCASE"],
        state_dir=STATE_B,
        note="撤销一笔批准：转班前最后一笔批准已取消",
    )
    state = load(STATE_B)
    plan = state["protection_plans"]["PLAN-B-PERCASE"]
    status = protection.plan_status(plan, state)
    rec.check("办法二：末笔批准已标记取消", status["ping"]["legal_order"]["revoked"] is True)
    rec.check("办法二：柜门仍为独立安全状态", status["ping"]["cabinet"]["granted"] is True)
    rec.run(
        ["protection-show", "PLAN-B-PERCASE"],
        state_dir=STATE_B,
        note="按机器号查看：适用项、旧区、待核与转班/跳班回查",
    )

    # ---- Readback refusals ----------------------------------------------
    shutil.rmtree(STATE_WD, ignore_errors=True)
    rec.run(["init", "--force"], state_dir=STATE_WD, note="反事实：回退凭单指向不支持甲的在役装置")
    rec.run(["protection-plan", PLAN_WD], state_dir=STATE_WD)
    rec.run(["advance-shift", "--by", "1"], state_dir=STATE_WD)
    rec.run(["protection-authorize", "PLAN-B-WRONG-DEVICE"], state_dir=STATE_WD)
    a = areas("PLAN-B-WRONG-DEVICE", STATE_WD)
    rec.check("反事实：装置不支持甲区时，甲柜继续留锁", a["A"] == "closed")

    shutil.rmtree(STATE_CF, ignore_errors=True)
    rec.run(["init", "--force"], state_dir=STATE_CF, note="反事实：启机不变但甲柜现场锁态故障")
    rec.run(["protection-plan", PLAN_CF], state_dir=STATE_CF)
    rec.run(["advance-shift", "--by", "1"], state_dir=STATE_CF)
    rec.run(
        ["protection-authorize", "PLAN-B-CABINET-FAULT"],
        state_dir=STATE_CF,
        expect=2,
        note="柜门非安全锁定状态时拒绝实用配置",
    )
    rec.check("反事实：柜门故障时配置被拒绝", True)

    rec.write(OUT)
    print(f"protection transcript written: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
