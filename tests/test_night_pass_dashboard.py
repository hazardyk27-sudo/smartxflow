import os
import time
import unittest
import tempfile
from pathlib import Path
import sxf_night_pass_device as device
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
from flask import Flask
from werkzeug.security import generate_password_hash
from sxf_night_pass_admin import blueprint, build_report, _all, _site_emails, PLAN
from sxf_admin_password_auth import AUTH_MODE, admin_login_csrf, authenticate_password_login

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
    def test_identity_from_linked_payment(self):
        m=member("mem_a",user=None,member=None)
        p=payment("p1",user={"username":"synthetic_whop_user","name":None},customer_email=None)
        report=build_report(V,[m],[p],NOW)
        self.assertEqual(report["members"][0]["name"],"synthetic_whop_user")
        self.assertIsNone(report["members"][0]["email"])
        p["customer_email"]="synthetic@example.invalid"
        report=build_report(V,[m],[p],NOW)
        self.assertEqual(report["members"][0]["email"],"synthetic@example.invalid")
        p["membership_id"]="mem_other"
        self.assertIsNone(build_report(V,[m],[p],NOW)["members"][0]["name"])
    def test_payer_email_uses_only_successful_linked_payment(self):
        m=member("mem_a")
        p=payment("p1",customer_email="payer@example.invalid")
        p2=payment("p2",status="open",customer_email="failed@example.invalid")
        p3=payment("p3",membership_id="mem_other",customer_email="other@example.invalid")
        row=build_report(V,[m],[p,p2,p3],NOW)["members"][0]
        self.assertEqual(row["payer_email"],"payer@example.invalid")
        self.assertIsNone(build_report(V,[m],[p2,p3],NOW)["members"][0]["payer_email"])
    def test_exact_site_email_link(self):
        admin=MagicMock()
        uid="11111111-1111-4111-8111-111111111111"
        other="22222222-2222-4222-8222-222222222222"
        admin.table.side_effect=lambda name: links if name=="sxf_whop_memberships" else users
        links=MagicMock();users=MagicMock()
        links.select.return_value.in_.return_value.execute.return_value.data=[
            {"membership_id":"mem_a","user_id":uid,"whop_user_id":"user_a"},
            {"membership_id":"mem_b","user_id":other,"whop_user_id":"user_wrong"},
            {"membership_id":"mem_c","user_id":other,"whop_user_id":"user_c"}]
        users.select.return_value.in_.return_value.execute.return_value.data=[
            {"id":uid,"email":"site@example.invalid","deleted_at":None},
            {"id":other,"email":"deleted@example.invalid","deleted_at":"2026-12-31"}]
        members=[{"id":"mem_a","user_id":"user_a"},{"id":"mem_b","user_id":"user_b"},{"id":"mem_c","user_id":"user_c"}]
        self.assertEqual(_site_emails(admin,members),{"mem_a":"site@example.invalid"})
        self.assertEqual(_site_emails(None,members),{})
        self.assertEqual(_site_emails(admin,[]),{})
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
            self.assertEqual(c.get("/admin/night-pass").status_code,200)
            snapshot=build_report(V,[member("mem_a")],[],NOW)
            snapshot["members"][0]["site_email"]="site@example.invalid"
            with patch("sxf_night_pass_admin.fetch_snapshot",return_value=snapshot), patch("sxf_night_pass_admin._cache",None):
                r=c.get("/api/admin/night-pass/report")
                self.assertEqual(r.status_code,200)
                self.assertFalse(r.json["identity_visible"])
                self.assertNotIn(b"demo@example.invalid",r.data)
                self.assertNotIn(b"mem_a",r.data)
                self.assertIsNone(r.json["members"][0]["payer_email"])
                self.assertIsNone(r.json["members"][0]["site_email"])
                self.assertNotIn(b"site@example.invalid",r.data)
                self.assertEqual(r.json["members"][0]["name"],"Üye 1")
                self.assertEqual(snapshot["members"][0]["email"],"demo@example.invalid")
            with c.session_transaction() as s:
                csrf=admin_login_csrf(s)
                self.assertFalse(authenticate_password_login(s,"synthetic-test-password","wrong"))
                self.assertTrue(authenticate_password_login(s,"synthetic-test-password",csrf))
                self.assertEqual(s["sxf_admin_auth_mode"],AUTH_MODE)
            page=c.get("/admin/night-pass")
            self.assertEqual(page.status_code,200)
            self.assertNotIn(b'type="password"',page.data)
            with patch("sxf_night_pass_admin.fetch_snapshot",return_value=build_report(V,[],[],NOW)):
                r=c.get("/api/admin/night-pass/report")
                self.assertEqual(r.status_code,200)
                self.assertIn("no-store",r.headers["Cache-Control"])
            with c.session_transaction() as s: s["sxf_admin_login_at"]=time.time()-28801
            with patch("sxf_night_pass_admin.fetch_snapshot",return_value=snapshot), patch("sxf_night_pass_admin._cache",None):
                r=c.get("/api/admin/night-pass/report")
                self.assertEqual(r.status_code,200)
                self.assertFalse(r.json["identity_visible"])
            with c.session_transaction() as s: s.clear()
            self.assertEqual(c.get("/api/admin/night-pass/report").status_code,403)
            self.assertEqual(c.get("/admin/night-pass").location,"/admin/login")
    def test_one_time_device_enrollment(self):
        app=Flask(__name__,template_folder="../templates");app.secret_key="synthetic-test-only";app.register_blueprint(blueprint)
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ,{"SESSION_SECRET":"synthetic-test-only","SXF_NIGHT_DEVICE_DB":str(Path(directory)/"devices.db")}):
            c=app.test_client()
            token=device.issue_activation()
            origin={"Origin":"https://smartxflow.com"}
            route="/admin/night-pass/activate"
            self.assertEqual(c.post(route,json={"token":"A"*43},headers=origin).status_code,400)
            self.assertNotIn(b'type="password"',c.get(route).data)
            self.assertEqual(c.get("/api/admin/night-pass/report").status_code,403)
            self.assertEqual(c.post(route,json={"token":token}).status_code,403)
            r=c.post(route,json={"token":token},headers=origin)
            self.assertEqual(r.status_code,200)
            self.assertIn("Secure",r.headers["Set-Cookie"])
            self.assertIn("HttpOnly",r.headers["Set-Cookie"])
            self.assertIn("SameSite=Lax",r.headers["Set-Cookie"])
            self.assertEqual(c.post(route,json={"token":token},headers=origin).status_code,400)
            secret=c.get_cookie(device.COOKIE).value
            self.assertTrue(device.trusted(secret))
            with c.session_transaction() as s: s.clear()
            self.assertEqual(c.get("/admin/night-pass").status_code,200)
            with patch("sxf_night_pass_admin.fetch_snapshot",return_value=build_report(V,[],[],NOW)):
                self.assertEqual(c.get("/api/admin/night-pass/report").status_code,200)
                self.assertTrue(c.get("/api/admin/night-pass/report").json["identity_visible"])
            self.assertFalse(device.trusted("wrong"))
            device.revoke(secret)
            self.assertEqual(c.get("/api/admin/night-pass/report").status_code,403)
    def test_activation_expiration(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ,{"SXF_NIGHT_DEVICE_DB":str(Path(directory)/"devices.db")}):
            with patch("sxf_night_pass_device.time.time",return_value=1000):
                token=device.issue_activation()
            with patch("sxf_night_pass_device.time.time",return_value=1000+device.ACTIVATION_SECONDS+1):
                self.assertIsNone(device.activate(token))
if __name__=="__main__":unittest.main()
