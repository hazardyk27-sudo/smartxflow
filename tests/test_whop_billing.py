import base64
import hashlib
import hmac
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch
from jinja2 import Environment, FileSystemLoader
from services import whop_billing as w

USER = "46b7bfbc-b63c-4991-a8f1-e398a0001921"
KEY = ("ws_"+"0123456789abcdef"*4).encode()
ENV = {"SXF_WHOP_API_KEY":"test-only","SXF_WHOP_WEBHOOK_SECRET":KEY.decode(),
       "SXF_WHOP_BINDING_SECRET":"test-only-binding-key-32-bytes-long","SXF_WHOP_CHECKOUT_ENABLED":"1"}

class BillingTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ, ENV)
        self.env.start()
        self.addCleanup(self.env.stop)
    def event(self, **changes):
        now=datetime.now(timezone.utc)
        data=dict(id="mem_test",account={"id":w.ACCOUNT},user_id="user_test",
                  product_id=w.PLANS["pro-monthly"][1],variant_id=w.PLANS["pro-monthly"][0],
                  status="active",collection_method="charge_automatically",current_period_end=(now+timedelta(days=30)).isoformat(),
                  updated_at=now.isoformat(),metadata={"customer_id":USER,"sxf_binding":w._binding(USER)})
        data.update(changes)
        return dict(id="msg_test",account_id=w.ACCOUNT,api_version_date=w.VERSION,type="membership.updated",data=data)
    def signed(self,event,stamp=1000):
        raw=json.dumps(event).encode()
        sig=base64.b64encode(hmac.new(KEY,b"msg_test."+str(stamp).encode()+b"."+raw,hashlib.sha256).digest()).decode()
        return raw,{"webhook-id":"msg_test","webhook-timestamp":str(stamp),"webhook-signature":"v1,"+sig}
    def test_signature_and_replay(self):
        raw,h=self.signed(self.event())
        self.assertEqual(w.verify_event(raw,h,1000)["id"],"msg_test")
        for content,now in [(raw+b" ",1000),(raw,1301)]:
            with self.assertRaises(ValueError): w.verify_event(content,h,now)
        raw,h=self.signed(dict(self.event(),account_id="biz_other"))
        with self.assertRaises(ValueError): w.verify_event(raw,h,1000)
    def test_tier_and_revocation(self):
        self.assertTrue(w.membership_record(self.event())["p_active"])
        for status in ["past_due","canceled","expired","trialing"]:
            self.assertFalse(w.membership_record(self.event(status=status))["p_active"])
        self.assertFalse(w.membership_record(self.event(variant_id="plan_other"))["p_active"])
        with self.assertRaises(ValueError): w.membership_record(self.event(metadata={"customer_id":USER,"sxf_binding":"wrong"}))
    def test_night(self):
        for hour,minute,expected in [(23,59,False),(0,0,True),(4,59,True),(5,0,False)]:
            self.assertEqual(w.night_window(datetime(2026,12,28,hour,minute,tzinfo=timezone.utc)),expected)
        with patch.object(w.httpx, "post") as post, patch.object(w,"night_window",return_value=False):
            with self.assertRaises(ValueError): w.create_checkout(USER,w.NIGHT)
            post.assert_not_called()
        self.assertEqual(w.membership_record(self.event(variant_id=w.PLANS[w.NIGHT][0],product_id=w.PLANS[w.NIGHT][1]))["p_plan"],"core")

    @patch.dict(os.environ, {"SXF_WHOP_NIGHT_ENABLED":"1"})
    @patch.object(w, "night_window",return_value=True)
    def test_checkout(self, window):
        with patch.object(w.httpx,"post") as post:
            post.return_value.json.return_value={"purchase_url":"https://whop.com/checkout/test"}
            for selection in w.PLANS:
                self.assertEqual(w.create_checkout(USER,selection),"https://whop.com/checkout/test")
                self.assertEqual(post.call_args.kwargs["json"]["variant_id"],w.PLANS[selection][0])
                self.assertEqual(post.call_args.kwargs["json"]["metadata"]["customer_id"],USER)
            post.return_value.json.return_value={"purchase_url":"https://example.com/checkout/test"}
            with self.assertRaises(ValueError): w.create_checkout(USER,"core-monthly")
    def test_preserve_legacy(self):
        admin=MagicMock()
        end=(datetime.now(timezone.utc)+timedelta(days=5)).isoformat()
        admin.table.return_value.select.return_value.eq.return_value.eq.return_value.execute.return_value.data=[{"plan":"core","active":True,"expires_at":end}]
        original={"plan":"pro","subscription_status":"active","subscription_expires_at":end}
        self.assertEqual(w.effective_profile(admin,original,USER),original)
        inactive={"plan":"core","subscription_status":"inactive"}
        self.assertEqual(w.effective_profile(admin,inactive,USER)["subscription_status"],"active")
        self.assertEqual(inactive["subscription_status"],"inactive")
    def test_pricing_gate(self):
        e=Environment(loader=FileSystemLoader("templates"))
        e.globals["asset_v"]=lambda _: "test"
        t=e.get_template("pricing.html")
        for enabled in [False,True]:
            s=t.render(whop_enabled=enabled,night_enabled=enabled,whop_csrf="test")
            self.assertIn("€3.99",s)
            self.assertNotIn('value="core-night"', t.render(whop_enabled=True,night_enabled=False))
            self.assertEqual('data-whop-checkout="1"' in s,enabled)
            self.assertEqual(s.count('action="/billing/whop/checkout"'),3 if enabled else 0)
            for price in ("€19.90", "€199", "€29.90", "€299"):
                self.assertIn(price, s)
            for old in ("₺599,90", "₺799,90", "openPaymentModal(this)", "pricing.faq.a2"):
                self.assertNotIn(old, s)
            self.assertEqual(s.count('data-i18n="app.lic.contact"'), 0 if enabled else 2)
            for selection in w.PLANS:
                self.assertEqual(('value="'+selection+'"') in s,enabled)

if __name__ == "__main__":
    unittest.main()
