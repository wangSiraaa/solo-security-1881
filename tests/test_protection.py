from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from museum_update import controller, protection
from museum_update.store import Store

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "packages" / "gen6"
ORDER_DIR = ROOT / "orders"


class ProtectionPlanTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.tmp.name) / "state")
        self.state = controller.initialize_state(self.store, force=True, package_dir=PACKAGE)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def load_plan(self, name: str) -> dict:
        raw = json.loads((ORDER_DIR / name).read_text(encoding="utf-8"))
        return protection.build_plan(raw)

    def reload(self) -> dict:
        self.state = self.store.load()
        return self.state

    def advance(self, n: int) -> None:
        controller.advance_shift(self.store, self.state, n)
        self.reload()

    def area(self, plan: dict, area_id: str) -> dict:
        status = protection.plan_status(plan, self.reload())
        return next(a for a in status["areas"] if a["area"] == area_id)

    # -- both methods open 甲 ----------------------------------------------

    def test_both_methods_open_jia_and_keep_c_shut(self):
        for name in ("protection-plan.preapproved.json", "protection-plan.percase.json"):
            with self.subTest(method=name):
                self.setUp()
                plan = self.load_plan(name)
                self.advance(1)
                record = protection.authorize_initial(self.store, self.state, plan)
                self.assertEqual(record["status"], "active")
                self.assertEqual(self.area(plan, "A")["state"], "open")
                # withdrawn new item B is never opened by initial authorize
                self.assertEqual(self.area(plan, "B")["state"], "closed")
                # revoked C stays shut even though its old image is readable
                self.assertEqual(self.area(plan, "C")["state"], "closed")
                self.assertEqual(self.area(plan, "D")["state"], "not_applicable")

    def test_revoked_old_area_cannot_be_restored_even_with_valid_proof(self):
        plan = self.load_plan("protection-plan.percase.json")
        self.advance(1)
        with self.assertRaises(Exception):
            protection.request_restore(self.store, self.state, plan, "OLD-BING")
        self.assertEqual(self.area(plan, "C")["state"], "closed")

    # -- cancel: withdraw new items, restore old ---------------------------

    def test_cancel_withdraws_new_items_and_keeps_old(self):
        plan = self.load_plan("protection-plan.preapproved.json")
        self.advance(1)
        protection.authorize_initial(self.store, self.state, plan)
        record = protection.cancel_upgrade(self.store, self.state, plan)
        self.assertIn("B", record["withdrawn"])
        self.assertNotIn("B", record["areas"])
        self.assertEqual(self.area(plan, "B")["state"], "closed")
        self.assertEqual(self.area(plan, "A")["state"], "open")

    # -- onsite grant for 丁, approval gate --------------------------------

    def test_ding_onsite_grant_requires_confirmation(self):
        plan = self.load_plan("protection-plan.percase.json")
        self.advance(4)
        auth = json.loads((ROOT / "inputs" / "onsite-auth-ding.json").read_text(encoding="utf-8"))
        record = protection.request_restore(
            self.store, self.state, plan, "OLD-DING", authorization=auth
        )
        self.assertEqual(record["status"], "pending_confirmation")
        self.assertEqual(self.area(plan, "D")["state"], "pending_review")

        # failing handover test keeps it pending
        protection.approve_restore(self.store, self.state, plan, record["id"], result="fail")
        self.assertEqual(self.area(plan, "D")["state"], "pending_review")

        # passing handover test opens it
        protection.approve_restore(self.store, self.state, plan, record["id"], result="pass")
        self.assertEqual(self.area(plan, "D")["state"], "open")

    def test_percase_restore_requires_onsite_auth(self):
        plan = self.load_plan("protection-plan.percase.json")
        self.advance(4)
        with self.assertRaises(Exception):
            protection.request_restore(self.store, self.state, plan, "OLD-DING")

    def test_preapproved_offline_uses_frozen_ticket(self):
        # preapproved: legal need not be online for 甲; frozen ticket suffices within window
        plan = self.load_plan("protection-plan.preapproved.json")
        self.advance(2)
        record = protection.request_restore(self.store, self.state, plan, "OLD-JIA")
        self.assertEqual(record["status"], "pending_confirmation")
        protection.approve_restore(self.store, self.state, plan, record["id"], result="pass")
        self.assertEqual(self.area(plan, "A")["state"], "open")

    def test_expired_presigned_ticket_cannot_be_reused(self):
        plan = self.load_plan("protection-plan.preapproved.json")
        self.advance(4)
        with self.assertRaises(Exception):
            protection.request_restore(self.store, self.state, plan, "OLD-JIA")

    # -- wrong device / cabinet fault --------------------------------------

    def test_wrong_device_does_not_open_jia(self):
        plan = self.load_plan("protection-plan.wrong-device.json")
        self.advance(1)
        protection.authorize_initial(self.store, self.state, plan)
        self.assertEqual(self.area(plan, "A")["state"], "closed")

    def test_cabinet_fault_blocks_authorization(self):
        plan = self.load_plan("protection-plan.cabinet-fault.json")
        self.advance(1)
        with self.assertRaises(Exception):
            protection.authorize_initial(self.store, self.state, plan)

    # -- readback after a real reboot --------------------------------------

    def test_reboot_readback_rechecks_in_service_position(self):
        plan = self.load_plan("protection-plan.percase.json")
        self.advance(1)
        protection.authorize_initial(self.store, self.state, plan)
        outcome = protection.perform_reboot(self.store, self.state, plan)
        self.assertTrue(outcome["readback"]["passed"])
        self.assertEqual(outcome["receipt"]["result"], "pass")
        self.assertEqual(self.area(plan, "A")["state"], "open")

    # -- work-shift checks -------------------------------------------------

    def test_reject_marks_last_approval_cancelled(self):
        plan = self.load_plan("protection-plan.preapproved.json")
        protection.reject_revocation(self.store, self.state, plan)
        status = protection.plan_status(plan, self.state)
        ping = status["ping"]["legal_order"]
        self.assertTrue(ping["revoked"])
        self.assertFalse(ping["granted"])
        # cabinet remains a separate live safety state
        self.assertTrue(status["ping"]["cabinet"]["granted"])

    def test_jump_check_expires_ticket_at_shift_boundary(self):
        plan = self.load_plan("protection-plan.preapproved.json")
        before = protection.jump_check(plan, 2)
        after = protection.jump_check(plan, 4)
        val_before = {i["name"]: i["ok"] for i in before["items"]}
        val_after = {i["name"]: i["ok"] for i in after["items"]}
        self.assertTrue(val_before["presigned-ticket"])
        self.assertFalse(val_after["presigned-ticket"])


if __name__ == "__main__":
    unittest.main()
