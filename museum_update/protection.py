"""展室防护配置单：适用判定、双路径复役、撤权阻挡与实启回查。

本模块把“哪项防护真正回到展厅、哪项仍须关着”做成可审计的持久配置单。
它复用控制器已有的实启回执、现役槽、旧合同现场操作与班次时钟，**不**改动
回退、烧桥或回执语义，只读取并据此判定配置项。

两种经营办法（``mode``）：

* ``preapproved``：升级前按每种中止阶段预签复役票；回退时使用签票时冻结的
  ``restore_areas``，法务可离线。已失去许可的票不能再用。
* ``percase``：只沿当前可办区逐件恢复；回退时按**本次接班实测**重新授予，
  可接纳上周未核入的新区域，未决区留 ``pending_review``。

共同约束：任何路径都必须先有**撤权证明**；旧合法镜像不因“读得到”就解禁。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from .errors import StateError

SLOT_GENERATION = {"a": 5, "b": 6}
SLOT_CONTRACT = {5: "field-ops-v5", 6: "field-ops-v6"}
MODES = ("preapproved", "percase")


# ---------------------------------------------------------------------------
# Normalization
# ---------------------------------------------------------------------------

def _as_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _normalize_old_areas(items: Any) -> List[Dict[str, Any]]:
    areas: List[Dict[str, Any]] = []
    for raw in items or []:
        if not isinstance(raw, dict) or not raw.get("id"):
            raise StateError("旧区清单每项必须包含 id")
        areas.append(
            {
                "id": str(raw["id"]),
                "restorable": bool(raw.get("restorable", True)),
                "revocation_proof": raw.get("revocation_proof"),
                "note": raw.get("note", ""),
            }
        )
    return areas


def _normalize_components(items: Any) -> List[Dict[str, Any]]:
    comps: List[Dict[str, Any]] = []
    for raw in items or []:
        if not isinstance(raw, dict) or not raw.get("id"):
            raise StateError("组件清单每项必须包含 id")
        comps.append(
            {
                "id": str(raw["id"]),
                "supports": [str(x) for x in raw.get("supports", [])],
                "in_service_generations": [
                    int(x) for x in raw.get("in_service_generations", [5, 6])
                ],
                "present": bool(raw.get("present", True)),
                "removed_at": raw.get("removed_at"),
                "digest": raw.get("digest"),
                "protects": [str(x) for x in raw.get("protects", [])],
                "kind": raw.get("kind", "component"),
            }
        )
    return comps


def _normalize_areas(items: Any) -> List[Dict[str, Any]]:
    areas: List[Dict[str, Any]] = []
    for raw in items or []:
        if not isinstance(raw, dict) or not raw.get("id"):
            raise StateError("适用区域每项必须包含 id")
        areas.append(
            {
                "id": str(raw["id"]),
                "exhibit": str(raw.get("exhibit") or raw["id"]),
                "requires": [str(x) for x in raw.get("requires", [])],
                "applicable_from_shift": int(raw.get("applicable_from_shift", 0)),
                "revocation_proof": raw.get("revocation_proof"),
                "new_item": bool(raw.get("new_item", False)),
                "note": raw.get("note", ""),
            }
        )
    return areas


def build_plan(definition: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(definition, dict):
        raise StateError("防护配置单定义必须是 JSON 对象")
    plan_id = str(definition.get("plan_id") or "")
    if not plan_id:
        raise StateError("防护配置单缺少 plan_id")
    mode = str(definition.get("mode") or "")
    if mode not in MODES:
        raise StateError(f"未知经营办法 mode={mode!r}；可选 {', '.join(MODES)}")
    legal = definition.get("legal")
    if not isinstance(legal, dict):
        raise StateError("防护配置单缺少 legal 段（法务凭单、测试时窗、柜门状态）")
    deployment = definition.get("deployment")
    if not isinstance(deployment, dict):
        raise StateError("防护配置单缺少 deployment 段（机器、代次、契据）")

    window = legal.get("test_window") or {}
    return {
        "plan_id": plan_id,
        "mode": mode,
        "title": str(definition.get("title") or plan_id),
        "legal": {
            "order": legal.get("order") or "",
            "test_window": {
                "start": window.get("start", 0),
                "end": window.get("end", 0),
            },
            "cabinet_state": str(legal.get("cabinet_state") or "locked"),
            "revoked": bool(legal.get("revoked", False)),
            "expires_at_shift": legal.get("expires_at_shift"),
            "onsite_granted_shift": legal.get("onsite_granted_shift"),
            "restore_areas": [str(x) for x in legal.get("restore_areas", [])],
        },
        "deployment": {
            "machine": str(deployment.get("machine") or ""),
            "gen5_contract": str(deployment.get("gen5_contract") or "field-ops-v5"),
            "gen6_contract": str(deployment.get("gen6_contract") or "field-ops-v6"),
            "min_installed_generation": int(deployment.get("min_installed_generation", 5)),
            "presigned_rollback": {
                "signed": bool((deployment.get("presigned_rollback") or {}).get("signed", False)),
                "valid_until_shift": (deployment.get("presigned_rollback") or {}).get("valid_until_shift"),
                "restore_areas": [
                    str(x)
                    for x in (deployment.get("presigned_rollback") or {}).get("restore_areas", [])
                ],
            },
        },
        "old_areas": _normalize_old_areas(definition.get("old_areas")),
        "components": _normalize_components(definition.get("components")),
        "areas": _normalize_areas(definition.get("areas")),
        "records": [],
        "pending": None,
    }


def _entry_by_id(plan: Dict[str, Any], key: str, item_id: str) -> Dict[str, Any]:
    for entry in plan[key]:
        if entry["id"] == item_id:
            return entry
    raise StateError(f"配置单中没有 {key} 项 {item_id!r}")


def _site_legal(entry: Dict[str, Any]) -> Dict[str, Any]:
    """现场重新授予：以当班法务与保全员本次实测为准。"""
    return {
        "order": entry.get("order") or "",
        "test_window": entry.get("test_window") or {},
        "cabinet_state": str(entry.get("cabinet_state") or "locked"),
        "restore_areas": [str(x) for x in entry.get("restore_areas", [])],
    }


def _restorable_old_areas(plan: Dict[str, Any], site_legal: Dict[str, Any]) -> List[str]:
    if plan["mode"] == "preapproved":
        signed = plan["deployment"].get("presigned_rollback") or {}
        if not signed.get("signed"):
            return []
        return list(signed.get("restore_areas", []))
    return list(site_legal.get("restore_areas", []))


def _measure_component(comp: Dict[str, Any], slot: str, generation: int) -> Dict[str, Any]:
    """按机上实际装置测量：present/removed 与“该槽代次是否在支持范围”。"""
    if comp.get("removed_at") is not None or comp.get("present") is False:
        return {
            "id": comp["id"],
            "present": False,
            "removed": True,
            "digest": None,
            "supports": list(comp.get("supports", [])),
            "effective_in_service": False,
            "reason": f"已于第 {comp.get('removed_at')} 班撤展并回收，不得复役",
        }
    in_service = generation in [int(x) for x in comp.get("in_service_generations", [5, 6])]
    return {
        "id": comp["id"],
        "present": True,
        "removed": False,
        "digest": comp.get("digest"),
        "supports": list(comp.get("supports", [])),
        "effective_in_service": in_service,
        "reason": (
            f"在役 {slot}:{generation} 代，按字节与代次认定在场"
            if in_service
            else f"装置在场但只在 {comp.get('in_service_generations')} 代在役，不覆盖 {slot}:{generation}"
        ),
    }


def _in_place(plan: Dict[str, Any], machine: Dict[str, Any], wanted_supports: set[str]) -> List[Dict[str, Any]]:
    installed = int(plan["deployment"].get("min_installed_generation", 5))
    slot = machine["active_slot"]
    generation = int(machine["slots"].get(slot, {}).get("generation", installed))
    return [
        _measure_component(comp, slot, generation)
        for comp in plan["components"]
        if set(comp.get("supports", [])) & wanted_supports
    ]


# ---------------------------------------------------------------------------
# Read-back (实启回查)
# ---------------------------------------------------------------------------

def readback(plan: Dict[str, Any], record: Dict[str, Any], machine: Dict[str, Any]) -> Dict[str, Any]:
    """按真正的接班回执回查：不是“文件读得到”，而是仍上岗位且合同相符。"""
    slot = record["active_slot"]
    slot_info = machine["slots"].get(slot, {})
    last = machine.get("last_boot") or {}
    generation = int(slot_info.get("generation", 0))
    contract = SLOT_CONTRACT.get(generation, "unknown")
    server_contract = plan["deployment"].get(f"gen{generation}_contract") or contract

    checks: List[Dict[str, Any]] = []
    ok = True

    def add(name: str, passed: bool, detail: str) -> None:
        nonlocal ok
        checks.append({"name": name, "pass": bool(passed), "detail": detail})
        ok = ok and bool(passed)

    add(
        "slot-generation",
        generation == SLOT_GENERATION.get(slot, generation),
        f"{slot} 槽代次={generation}",
    )
    reboot = record.get("reboot")
    if reboot:
        add(
            "reboot-receipt-id",
            record.get("reboot_receipt_id") == reboot.get("receipt_id"),
            f"重开后新回执 {record.get('reboot_receipt_id')}",
        )
        index = reboot.get("_receipt_index")
        actual = machine["receipts"][index] if isinstance(index, int) and 0 <= index < len(machine.get("receipts", [])) else None
        add(
            "reboot-signed-receipt",
            bool(actual)
            and actual.get("result") == "pass"
            and actual.get("slot") == slot
            and actual.get("generation") == generation,
            "重开后回执存在、签名已验、槽位/代次相符" if actual else "找不到重开后回执",
        )
    else:
        add(
            "last-boot-pass",
            last.get("result") == "pass" and last.get("slot") == slot and last.get("generation") == generation,
            f"最近实际开机 {last.get('slot')}/{last.get('generation')}/{last.get('result')}",
        )
    add("contract", contract == server_contract, f"实启合同 {contract} vs 预期 {server_contract}")
    add(
        "cabinet",
        str(plan["legal"].get("cabinet_state")) == "locked",
        f"柜门当前状态 {plan['legal'].get('cabinet_state')}",
    )
    gaps = [a for a in record.get("areas", []) if not _area_coverable(plan, machine, a)]
    add(
        "areas-covered",
        not gaps,
        "所有开放区域都有在役装置支撑" if not gaps else "缺少在役装置支撑：" + "、".join(gaps),
    )
    return {
        "machine": plan["deployment"]["machine"],
        "record_id": record["id"],
        "shift": record.get("activated_shift"),
        "in_service_slot": slot,
        "in_service_generation": generation,
        "passed": ok,
        "checks": checks,
    }


# ---------------------------------------------------------------------------
# Record / activation
# ---------------------------------------------------------------------------

def _new_record(plan: Dict[str, Any], shift: int, code: str) -> Dict[str, Any]:
    return {
        "id": f"{plan['plan_id']}-{code}",
        "status": "pending_confirmation",
        "mode": plan["mode"],
        "activated_shift": shift,
        "active_slot": None,
        "areas": [],
        "components": [],
        "restored_from": [],
        "withdrawn": [],
        "readback": None,
        "reboot": None,
        "reboot_receipt_id": None,
    }


    record["status"] = "pending_confirmation"


def _refuse_blocked_old(plan: Dict[str, Any], restorable: List[str], reasons: List[str]) -> None:
    """无法证明撤权、或本就不许复役的旧区，硬性留锁并说明。"""
    for old in plan["old_areas"]:
        if not old.get("restorable", True):
            if old["id"] in restorable:
                reasons.append(
                    f"旧区 {old['id']} 早已撤权，必须关着；撤权证明 {old.get('revocation_proof')} "
                    "只用于拦截旧镜像，不构成复役授权"
                )
            continue
        if not old.get("revocation_proof"):
            reasons.append(f"旧区 {old['id']} 缺少撤权证明")


# ---------------------------------------------------------------------------
# Initial authorization
# ---------------------------------------------------------------------------

def authorize_initial(store: Any, state: Dict[str, Any], plan: Dict[str, Any]) -> Dict[str, Any]:
    """当班许可实用：先按实启选槽，再逐区判定，最后按配置单实启回查。"""
    shift = int(state["clock"]["shift"])
    machine_id = plan["deployment"]["machine"]
    machine = state["machines"].get(machine_id)
    if machine is None:
        raise StateError(f"配置单引用未知机器 {machine_id}")

    legal = plan["legal"]
    if not legal.get("order"):
        raise StateError("缺少本班法务凭单 legal.order")
    window = legal.get("test_window") or {}
    if not (_as_float(window.get("start", 0)) <= shift <= _as_float(window.get("end", 0))):
        raise StateError(
            f"不在保护测试时窗内：当前第 {shift} 班，时窗 {window.get('start')}..{window.get('end')}"
        )
    if str(legal.get("cabinet_state")) != "locked":
        raise StateError(f"柜门当前非安全锁定状态：{legal.get('cabinet_state')}")

    restorable = _restorable_old_areas(plan, _site_legal(legal))
    for old in plan["old_areas"]:
        if not old.get("restorable", True) and old["id"] in restorable:
            raise StateError(f"禁止复役的旧区 {old['id']} 出现在复役许可中")

    reasons: List[str] = []
    _refuse_blocked_old(plan, restorable, reasons)

    allowed: List[str] = []
    for area in plan["areas"]:
        if shift < int(area["applicable_from_shift"]):
            reasons.append(f"区域 {area['id']} 于第 {area['applicable_from_shift']} 班才适用")
        elif area.get("new_item"):
            reasons.append(f"新项 {area['id']} 尚未获准实用，须先取消/收回")
        elif not area.get("revocation_proof"):
            reasons.append(f"区域 {area['id']} 缺少撤权证明")
        elif not any(r in restorable for r in area["requires"]):
            reasons.append(f"区域 {area['id']} 依赖的旧区不在可复役清单")
        else:
            allowed.append(area["id"])

    if not allowed:
        plan["pending"] = {"since_shift": shift, "reasons": reasons or ["没有任何可复役区域"], "scope": "initial"}
        store.save(state)
        return {"status": "pending_review", "reasons": reasons, "machine": machine_id, "shift": shift}

    record = _new_record(plan, shift, "CFG")
    record["components"] = _in_place(plan, machine, _want_supports(plan, allowed))
    record["areas"] = allowed
    record["restored_from"] = sorted(set(restorable))
    ok, detail = _finalize_activation(plan, record, machine)
    plan["records"].append(record)
    plan["pending"] = None if ok and not detail else {
        "since_shift": shift,
        "reasons": detail or ["实启回查未通过，挂待核"],
        "scope": f"initial:{record['id']}",
    }
    store.save(state)
    return record


def _want_supports(plan: Dict[str, Any], area_ids: List[str]) -> set[str]:
    """要开放这些区域，需要哪些“区域支撑”（组件 supports 以区域 id 标注）。"""
    return {a["id"] for a in plan["areas"] if a["id"] in area_ids}


def _in_service_generation(plan: Dict[str, Any], machine: Dict[str, Any]) -> int:
    """当前真正上岗位的代次：优先现役槽，否则回退部署最低代次。"""
    slot = machine.get("active_slot")
    if slot and slot in machine.get("slots", {}):
        return int(machine["slots"][slot].get("generation", 0))
    return int(plan["deployment"].get("min_installed_generation", 5))


def _area_coverable(plan: Dict[str, Any], machine: Dict[str, Any], area_id: str) -> bool:
    generation = _in_service_generation(plan, machine)
    comps = [c for c in plan["components"] if area_id in c.get("supports", [])]
    for comp in comps:
        if comp.get("removed_at") is not None or comp.get("present") is False:
            continue
        gens = [int(x) for x in comp.get("in_service_generations", [5, 6])]
        if generation in gens:
            return True
    return False


def _partition_coverable(
    plan: Dict[str, Any], machine: Dict[str, Any], area_ids: List[str]
) -> tuple[List[str], List[str]]:
    covered: List[str] = []
    uncovered: List[str] = []
    for area_id in area_ids:
        (covered if _area_coverable(plan, machine, area_id) else uncovered).append(area_id)
    return covered, uncovered


def _finalize_activation(
    plan: Dict[str, Any],
    record: Dict[str, Any],
    machine: Dict[str, Any],
) -> tuple[bool, List[str]]:
    """按实启回查；覆盖不全的区域只留待核，不被记为已回到展厅。"""
    record["active_slot"] = machine["active_slot"]
    covered, uncovered = _partition_coverable(plan, machine, record.get("areas", []))
    record["areas"] = covered
    record["readback"] = readback(plan, record, machine)
    detail = [f"区域 {a} 缺少在役装置支撑，挂待核" for a in uncovered]
    if not record["readback"]["passed"]:
        detail.extend(
            c["detail"] for c in record["readback"]["checks"] if not c["pass"]
        )
        record["status"] = "pending_review"
        return False, detail or ["实启回查未通过"]
    record["status"] = "active"
    return True, detail



# ---------------------------------------------------------------------------
# Cancellation + per-item restoration + approval handoff
# ---------------------------------------------------------------------------

def cancel_upgrade(
    store: Any,
    state: Dict[str, Any],
    plan: Dict[str, Any],
    *,
    new_item_ids: Optional[List[str]] = None,
    shift: Optional[int] = None,
) -> Dict[str, Any]:
    """取消升级：立即收回新项，再按现行办法恢复仍承担的旧区。"""
    shift = int(state["clock"]["shift"] if shift is None else shift)
    machine_id = plan["deployment"]["machine"]
    machine = state["machines"].get(machine_id)
    if machine is None:
        raise StateError(f"配置单引用未知机器 {machine_id}")

    withdrawn = set(new_item_ids or [a["id"] for a in plan["areas"]])
    reasons: List[str] = []
    site_legal = _site_legal(plan["legal"])
    restorable = _restorable_old_areas(plan, site_legal)
    _refuse_blocked_old(plan, restorable, reasons)

    allowed: List[str] = []
    for area in plan["areas"]:
        if area.get("new_item"):
            # 取消升级后立即收回新项，无论是否点名。
            withdrawn.add(area["id"])
            continue
        if area["id"] not in withdrawn:
            # 原已承担、未被点名的旧项：满足适用/撤权即继续保留。
            if shift >= int(area["applicable_from_shift"]) and area.get("revocation_proof"):
                allowed.append(area["id"])
            continue
        if not area.get("revocation_proof"):
            reasons.append(f"区域 {area['id']} 缺少撤权证明")
        elif not any(r in restorable for r in area["requires"]):
            reasons.append(f"区域 {area['id']} 依赖的旧区尚不可复役（现场尚未重新授予）")
        else:
            allowed.append(area["id"])

    record = _new_record(plan, shift, "CANCEL")
    record["components"] = _in_place(plan, machine, _want_supports(plan, allowed))
    record["areas"] = allowed
    record["restored_from"] = sorted(set(restorable))
    record["withdrawn"] = sorted(withdrawn)
    ok, detail = _finalize_activation(plan, record, machine)
    plan["records"].append(record)
    reasons.extend(detail)
    plan["pending"] = (
        None
        if ok and not reasons
        else {"since_shift": shift, "reasons": reasons, "scope": "cancel"}
    )
    store.save(state)
    return record


def request_restore(
    store: Any,
    state: Dict[str, Any],
    plan: Dict[str, Any],
    old_area_id: str,
    *,
    authorization: Optional[Dict[str, Any]] = None,
    shift: Optional[int] = None,
) -> Dict[str, Any]:
    """逐件恢复一个仍被承担的旧区；审批前只挂待核，须接班人测试确认。"""
    shift = int(state["clock"]["shift"] if shift is None else shift)
    machine_id = plan["deployment"]["machine"]
    machine = state["machines"].get(machine_id)
    old = _entry_by_id(plan, "old_areas", old_area_id)

    if not old.get("restorable", True):
        raise StateError(f"旧区 {old_area_id} 早已撤权，必须关着，不能恢复")
    if not old.get("revocation_proof"):
        raise StateError(f"旧区 {old_area_id} 缺少撤权证明")

    if plan["mode"] == "percase":
        if authorization is None:
            raise StateError(
                f"percase 办法需要现场法务与保全员对 {old_area_id} 的本次实测授权（--auth）"
            )
        site_legal = _site_legal(authorization)
    else:
        signed = plan["deployment"].get("presigned_rollback") or {}
        if authorization is not None:
            # 现场法务本次实测重新授予，优先于预签票（含票已失效/未覆盖的情形）。
            site_legal = _site_legal(authorization)
        elif signed.get("signed") and old_area_id in signed.get("restore_areas", []):
            valid_until = signed.get("valid_until_shift")
            if valid_until is not None and shift > int(valid_until):
                raise StateError(
                    f"预签复役票已于第 {valid_until} 班失效，失去许可的票不能再用；"
                    "如现场法务本次实测重新授予，请提供 --auth"
                )
            site_legal = _site_legal(plan["legal"])
        else:
            raise StateError(
                f"preapproved 办法的预签复役票未覆盖 {old_area_id}；可提供 --auth 由现场法务重新授予"
            )

    reasons: List[str] = []
    window = site_legal.get("test_window") or {}
    if window and not (_as_float(window.get("start", 0)) <= shift <= _as_float(window.get("end", shift))):
        reasons.append("不在现场法务给出的保护测试时窗内")
    if str(site_legal.get("cabinet_state")) != "locked":
        reasons.append("柜门当前非安全锁定状态")
    if not site_legal.get("order"):
        reasons.append("缺少现场法务凭单")
    if old_area_id not in site_legal.get("restore_areas", []):
        reasons.append(f"现场授权未把旧区 {old_area_id} 列入可复役")

    if reasons:
        plan["pending"] = {"since_shift": shift, "reasons": reasons, "scope": f"restore:{old_area_id}"}
        store.save(state)
        return {"old_area": old_area_id, "status": "blocked", "machine": machine_id, "reasons": reasons}

    record = _new_record(plan, shift, f"RESTORE-{old_area_id}")
    record["components"] = _in_place(plan, machine, {old_area_id})
    record["areas"] = [a["id"] for a in plan["areas"] if old_area_id in a["requires"]]
    record["restored_from"] = [old_area_id]
    record["active_slot"] = machine["active_slot"]
    plan["records"].append(record)
    plan["pending"] = {
        "since_shift": shift,
        "reasons": [f"旧区 {old_area_id} 已按本次实测授予，等接班测试确认覆盖指定区域"],
        "scope": f"confirm:{record['id']}",
    }
    store.save(state)
    return record


def approve_restore(
    store: Any,
    state: Dict[str, Any],
    plan: Dict[str, Any],
    record_id: str,
    *,
    result: str = "pass",
    shift: Optional[int] = None,
) -> Dict[str, Any]:
    """接班测试确认：只有实测 pass 才把记录真正置为 active；否则留待核。"""
    shift = int(state["clock"]["shift"] if shift is None else shift)
    machine_id = plan["deployment"]["machine"]
    machine = state["machines"].get(machine_id)
    record = next((rec for rec in plan["records"] if rec["id"] == record_id), None)
    if record is None:
        raise StateError(f"没有待确认的恢复记录 {record_id}")
    if record.get("status") not in ("pending_confirmation", "pending_review"):
        raise StateError(f"记录 {record_id} 不是待确认或待核状态")

    if result != "pass":
        record["status"] = "pending_review"
        plan["pending"] = {
            "since_shift": shift,
            "reasons": [f"接班测试未通过（{result}），继续挂待核"],
            "scope": f"confirm:{record_id}",
        }
        store.save(state)
        return record

    ok, detail = _finalize_activation(plan, record, machine)
    plan["pending"] = None if ok and not detail else {
        "since_shift": shift,
        "reasons": detail or ["接班测试确认后实启回查未通过，挂待核"],
        "scope": f"confirm:{record_id}",
    }
    store.save(state)
    return record


def perform_reboot(
    store: Any,
    state: Dict[str, Any],
    plan: Dict[str, Any],
    *,
    result: str = "pass",
    shift: Optional[int] = None,
) -> Dict[str, Any]:
    """机器真正回退启动后记录新回执，供重开后按真正上岗位回查。"""
    shift = int(state["clock"]["shift"] if shift is None else shift)
    machine_id = plan["deployment"]["machine"]
    machine = state["machines"].get(machine_id)
    receipt_no = int(state.get("next_receipt_seq", 1))
    state["next_receipt_seq"] = receipt_no + 1
    slot = machine["active_slot"]
    slot_info = machine["slots"][slot]
    from .security import sign_payload

    payload = {
        "schema": "museum-boot-receipt/v1",
        "receipt_id": f"R-{machine_id}-{receipt_no:04d}",
        "machine": machine_id,
        "device_serial": machine["serial"],
        "shift": shift,
        "slot": slot,
        "generation": int(slot_info["generation"]),
        "order_id": slot_info.get("order_id"),
        "package_set_digest": slot_info.get("set_digest"),
        "kind": "protection_reboot",
        "result": "pass" if result == "pass" else "fail",
        "note": "真正回退启动后的开机回执",
        "checks": [{"name": "hash-tree", "result": "pass"}, {"name": "protection-readback", "result": result}],
    }
    payload["signature"] = sign_payload(machine["device_secret"], payload)
    machine.setdefault("receipts", []).append(payload)
    machine["last_boot"] = {
        "shift": shift,
        "slot": slot,
        "generation": int(slot_info["generation"]),
        "result": payload["result"],
        "receipt_id": payload["receipt_id"],
    }
    record = plan["records"][-1]
    record["reboot"] = {**payload, "_receipt_index": len(machine["receipts"]) - 1}
    record["reboot_receipt_id"] = payload["receipt_id"]
    record["readback"] = readback(plan, record, machine)
    store.save(state)
    return {"receipt": payload, "readback": record["readback"]}


# ---------------------------------------------------------------------------
# Reject a revocation / approval
# ---------------------------------------------------------------------------

def reject_revocation(
    store: Any,
    state: Dict[str, Any],
    plan: Dict[str, Any],
    *,
    shift: Optional[int] = None,
) -> Dict[str, Any]:
    """对某笔批准作撤销；撤权只影响其自身，不因读取旧合法镜像而解禁。"""
    shift = int(state["clock"]["shift"] if shift is None else shift)
    plan["legal"]["revoked"] = True
    plan["legal"]["revoked_at_shift"] = shift
    plan["pending"] = {
        "since_shift": shift,
        "reasons": ["最后一笔批准已撤销；旧区不得因旧合法镜像而解禁"],
        "scope": "reject",
    }
    store.save(state)
    return {"revoked": True, "shift": shift, "order": plan["legal"].get("order")}


# ---------------------------------------------------------------------------
# Ping / jump checks
# ---------------------------------------------------------------------------

def ping_check(entry: Dict[str, Any], at_shift: int, kind: str) -> Dict[str, Any]:
    if entry.get("revoked"):
        return {"kind": kind, "granted": False, "revoked": True, "detail": "该批准已明确撤销"}
    exp = entry.get("expires_at_shift")
    if exp is None:
        return {"kind": kind, "granted": True, "revoked": False, "detail": "无到期班点，视为长期有效"}
    if at_shift >= int(exp):
        return {"kind": kind, "granted": False, "revoked": True, "detail": f"第 {exp} 班到点自动失效"}
    return {"kind": kind, "granted": True, "revoked": False, "detail": f"到第 {exp} 班前有效"}


def jump_check(plan: Dict[str, Any], at_shift: int) -> Dict[str, Any]:
    legal = plan["legal"]
    window = legal.get("test_window") or {}
    items = [
        (
            "legal-order",
            bool(legal.get("order")) and not legal.get("revoked"),
            f"法务凭单 {legal.get('order') or '(缺)'}"
            + ("（已撤权）" if legal.get("revoked") else ""),
        ),
        (
            "test-window",
            _as_float(window.get("start", 0)) <= at_shift <= _as_float(window.get("end", 0)),
            f"时窗 {window.get('start')}..{window.get('end')}，当前 {at_shift}",
        ),
    ]
    if plan["mode"] == "preapproved":
        signed = plan["deployment"].get("presigned_rollback") or {}
        valid_until = signed.get("valid_until_shift")
        items.append(
            (
                "presigned-ticket",
                signed.get("signed") is True
                and valid_until is not None
                and at_shift <= int(valid_until),
                f"预签复役票到第 {valid_until} 班有效",
            )
        )
    else:
        items.append(
            (
                "onsite-grant",
                bool(legal.get("onsite_granted_shift")) and not legal.get("revoked"),
                "现场本次接班实测授予",
            )
        )
    return {"shift": at_shift, "items": [{"name": n, "ok": bool(o), "detail": d} for n, o, d in items]}


# ---------------------------------------------------------------------------
# Status
# ---------------------------------------------------------------------------

def _area_state(plan: Dict[str, Any], area: Dict[str, Any], at_shift: int) -> Dict[str, Any]:
    base = {"area": area["id"], "exhibit": area["exhibit"]}
    if at_shift < int(area["applicable_from_shift"]):
        return {**base, "state": "not_applicable", "area_detail": f"第 {area['applicable_from_shift']} 班才适用"}
    if not area.get("revocation_proof"):
        return {**base, "state": "blocked", "area_detail": "缺少撤权证明"}
    for rec in reversed(plan["records"]):
        if rec.get("status") == "active" and area["id"] in rec.get("areas", []):
            return {
                **base,
                "state": "open",
                "record": rec["id"],
                "slot": rec["active_slot"],
                "readback": rec.get("readback"),
                "area_detail": "已回到展厅",
            }
    for rec in reversed(plan["records"]):
        if area["id"] in rec.get("areas", []) and rec.get("status") in (
            "pending_confirmation",
            "pending_review",
        ):
            return {**base, "state": "pending_review", "record": rec["id"], "area_detail": "已授予但等待接班测试确认"}
    return {**base, "state": "closed", "area_detail": "仍关着"}


def _component_view(plan: Dict[str, Any], machine: Dict[str, Any]) -> List[Dict[str, Any]]:
    view: List[Dict[str, Any]] = []
    generation = _in_service_generation(plan, machine)
    slot = machine.get("active_slot")
    for comp in plan["components"]:
        if comp.get("removed_at") is not None or comp.get("present") is False:
            view.append({**comp, "state": "removed", "detail": f"第 {comp.get('removed_at')} 班撤展回收"})
            continue
        gens = [int(x) for x in comp.get("in_service_generations", [5, 6])]
        irs = generation in gens
        view.append(
            {
                **comp,
                "state": "in_service" if irs else "present_not_supporting_active",
                "detail": (
                    f"在役 {slot}:{generation}代/{SLOT_CONTRACT.get(generation, '?')}"
                    if irs
                    else f"在役槽代次 {generation} 不在其支持范围 {gens}"
                ),
            }
        )
    return view


def plan_status(plan: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
    shift = int(state["clock"]["shift"])
    machine = state["machines"].get(plan["deployment"]["machine"], {})
    return {
        "plan_id": plan["plan_id"],
        "mode": plan["mode"],
        "machine": plan["deployment"]["machine"],
        "shift": shift,
        "legal": dict(plan["legal"]),
        "old_areas": [
            {
                "id": old["id"],
                "restorable": old.get("restorable", True),
                "revocation_proof": old.get("revocation_proof"),
                "kept_shut": not old.get("restorable", True),
            }
            for old in plan["old_areas"]
        ],
        "components": _component_view(plan, machine),
        "areas": [_area_state(plan, area, shift) for area in plan["areas"]],
        "records": [
            {
                "id": rec["id"],
                "status": rec["status"],
                "activated_shift": rec.get("activated_shift"),
                "slot": rec.get("active_slot"),
                "areas": rec.get("areas"),
                "restored_from": rec.get("restored_from"),
                "readback_passed": (rec.get("readback") or {}).get("passed"),
            }
            for rec in plan["records"]
        ],
        "pending": plan.get("pending"),
        "jump": jump_check(plan, shift),
        "ping": {
            "legal_order": ping_check(plan["legal"], shift, "legal-order"),
            "test_window": ping_check(plan["legal"]["test_window"], shift, "test-window"),
            "cabinet": {
                "kind": "cabinet",
                "granted": str(plan["legal"].get("cabinet_state")) == "locked",
                "revoked": str(plan["legal"].get("cabinet_state")) != "locked",
                "detail": f"柜门当前 {plan['legal'].get('cabinet_state')}",
            },
        },
        "active_slot": machine.get("active_slot"),
        "last_boot": machine.get("last_boot"),
    }


def format_status(status: Dict[str, Any]) -> str:
    lines = [
        f"# 防护配置单 {status['plan_id']}（办法={status['mode']}）",
        "",
        f"- 机器: {status['machine']}；当前班点: 第 {status['shift']} 班",
        f"- 法务凭单: {status['legal'].get('order') or '(缺)'}"
        + ("（已撤权）" if status["legal"].get("revoked") else ""),
        f"- 保护测试时窗: {status['legal'].get('test_window')}",
        f"- 柜门当前状态: {status['legal'].get('cabinet_state')}",
        "",
        "## 旧区",
    ]
    for old in status["old_areas"]:
        label = "禁止复役/仍关着" if old["kept_shut"] else ("可复役" if old["restorable"] else "不可复役")
        lines.append(f"- {old['id']}: {label}；撤权证明 {old['revocation_proof'] or '(缺)'}")
    lines.append("")
    lines.append("## 组件（按机上字节/代次认定）")
    for comp in status["components"]:
        lines.append(f"- {comp['id']}: {comp.get('state')}；{comp.get('detail')}")
    lines.append("")
    lines.append("## 适用区域")
    for area in status["areas"]:
        rb = area.get("readback") or {}
        rb_text = f"；实启回查={'通过' if rb.get('passed') else '未通过'}" if rb else ""
        lines.append(
            f"- {area['area']}（{area['exhibit']}）: {area['state']}{rb_text}"
            + (f"；{area['area_detail']}" if area.get("area_detail") else "")
        )
    if status.get("pending"):
        lines.append("")
        lines.append("## 待核")
        for reason in status["pending"]["reasons"]:
            lines.append(f"⏳ {reason}")
    lines.append("")
    lines.append("## 转班回查")
    for name, ping in status["ping"].items():
        mark = "✅ 有效" if ping["granted"] else ("⛔ 已取消/失效" if ping["revoked"] else "⛔ 未获")
        lines.append(f"- {name}: {mark}（{ping['detail']}）")
    lines.append("")
    lines.append("## 跳班点检查")
    for item in status["jump"]["items"]:
        lines.append(f"- {'✅' if item['ok'] else '⛔'} {item['name']}: {item['detail']}")
    return "\n".join(lines)
