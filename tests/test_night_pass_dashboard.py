import os
import time
import unittest
from datetime import datetime, timezone
from unittest.mock import patch
from flask import Flask
from werkzeug.security import generate_password_hash
from sxf_night_pass_admin import blueprint, build_report, _all, PLAN

NOW=datetime(2026,12,30,12,tzinfo=timezone.utc)
V={"billing_type":"renewal","billing_period":3,"currency":"eur","renewal_price":3.99}
def member(id,**kwargs):
    return dict({"id":id,"variant_id":PLAN,"status":"active","cancel_at_period_end":False,
        "current_period_end":"2026-12-31T12:00:00Z","collection_method":"charge_automatically",
        "user":{"name":"Demo","email":"demo@example.invalid"}},**kwargs)
def payment(id,**kwargs):
    d={"id":id,"variant_id":PLAN,"membership_id":"mem_a","status":"paid","billing_reason":"subscription_cycle",
       "paid_at":"2026-12-30T10:00:00Z","currency":"eur","total":{"currency":"eur","amount":"3.99"},
       "refunded_amount":{"currency":"eur","amount":"0.00"},"amount_after_fees":{"currency":"eur","amount":"3.52"}}
    return dict(d,**kwargs)
class NightPass(unittest.TestCase):
    def test_empty(self):
        d=build_report(V,[],[],NOW)
        self.assertEqual(d["expected"]["30"],0)
        self.assertEqual(d["actual"]["1"],0)
    def test_renewals_and_forecast(self):
        d=build_report(V,[member("mem_a"),member("mem_b",cancel_at_period_end=True)],
          [payment("p1"),payment("p2",billing_reason="subscription_create"),payment("p3",status="open",substatus="failed")],NOW)
        self.assertEqual(d["active"],2)
        self.assertEqual(d["renewing"],1)
        self.assertEqual(d["canceling"],1)
        self.assertEqual(d["members"][0]["renewals"],1)
        self.assertEqual(d["actual"]["1"],7.98)
        self.assertEqual(d["net"]["1"],7.04)
        self.assertEqual(d["expected"]["7"],7.98)
        self.assertEqual(d["expected"]["30"],39.9)
        self.assertEqual(d["failed"],1)
    def test_refund_and_unknown(self):
        p=payment("p1",refunded_amount={"currency":"eur","amount":"3.99"})
        d=build_report(V,[member("mem_a",cancel_at_period_end=None)], [p],NOW)
        self.assertEqual(d["actual"]["1"],0)
        self.assertIsNone(d["net"])
        self.assertEqual(d["unknown"],1)
        self.assertEqual(d["expected"]["30"],0)
    def test_cancel_date_and_override(self):
        d=build_report(V,[member("mem_a",cancels_at="2027-01-03T00:00:00Z",renewal_price=5,billing_period_days=3)],[],NOW)
        self.assertEqual(d["expected"]["30"],5)
    def test_wrong_variant_fails_closed(self):
        with patch("sxf_night_pass_admin._get",return_value={"data":[{"id":"x","variant_id":"wrong"}],"page_info":{}}):
            with self.assertRaises(ValueError): _all(None,"/payments")
    def test_access(self):
        app=Flask(__name__,template_folder="../templates");app.secret_key="synthetic-test-session-only";app.register_blueprint(blueprint)
        with patch.dict(os.environ,{"SESSION_SECRET":"synthetic-test-session-only","SXF_ADMIN_PASSWORD_HASH":generate_password_hash("synthetic-test-password")}):
            c=app.test_client()
            self.assertEqual(c.get("/api/admin/night-pass/report").status_code,403)
            with c.session_transaction() as s: s["admin_authenticated"]=True
            self.assertEqual(c.get("/api/admin/night-pass/report").status_code,403)
            with c.session_transaction() as s: s["night_pass_auth_at"]=time.time()
            with patch("sxf_night_pass_admin.fetch_snapshot",return_value=build_report(V,[],[],NOW)):
                r=c.get("/api/admin/night-pass/report")
                self.assertEqual(r.status_code,200)
                self.assertIn("no-store",r.headers["Cache-Control"])
            with c.session_transaction() as s: s["night_pass_auth_at"]=time.time()-3601
            self.assertEqual(c.get("/api/admin/night-pass/report").status_code,403)
if __name__=="__main__":unittest.main()
