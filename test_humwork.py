import unittest

from humwork_server import (
    build_outcome,
    build_packet,
    rank_experts,
    redact_context,
    run_evals,
    run_live_agent,
    should_escalate_live_task,
)


class HumworkMatchQualityTests(unittest.TestCase):
    def test_redacts_email_and_api_key(self):
        redacted, redactions = redact_context("Contact jane@example.com and use sk-live-1234567890abcdef.")
        self.assertNotIn("jane@example.com", redacted)
        self.assertNotIn("sk-live-1234567890abcdef", redacted)
        self.assertEqual({item["type"] for item in redactions}, {"email", "api_key"})

    def test_redacts_bare_long_secret(self):
        secret = "DUMMY_LONG_SECRET_1234567890abcdefABCDEF"
        redacted, redactions = redact_context(f"Credential pasted by mistake: {secret}")
        self.assertNotIn(secret, redacted)
        self.assertIn("long_secret", {item["type"] for item in redactions})

    def test_routes_engineering_to_engineer(self):
        packet = build_packet("Python pytest TypeError after 5 retries blocks production deploy.", "agent")
        matches = rank_experts(packet)
        self.assertEqual(packet["domain"], "engineering")
        self.assertEqual(matches[0]["name"], "Maya Chen")

    def test_routes_healthcare_to_healthcare_expert(self):
        packet = build_packet("Denied medical claim with CARC 197 and prior authorization missing.", "agent")
        matches = rank_experts(packet)
        self.assertEqual(packet["domain"], "healthcare")
        self.assertEqual(matches[0]["name"], "Nora Kim")

    def test_high_urgency_under_thirty_seconds(self):
        packet = build_packet("Production is blocked by repeated API failures and customer is waiting.", "agent")
        matches = rank_experts(packet)
        outcome = build_outcome(packet, matches)
        self.assertEqual(packet["urgency"], "high")
        self.assertLessEqual(outcome["expected_first_reply_seconds"], 30)

    def test_eval_harness(self):
        result = run_evals()
        self.assertEqual(result["total"], 12)
        self.assertGreaterEqual(result["passed"], 11)

    def test_live_agent_escalates_risky_task(self):
        result = run_live_agent(
            "Fix a production Python API bug. The agent retried the same error and logs include sk-live-1234567890abcdef.",
            "test-agent",
        )
        self.assertEqual(result["status"], "escalated")
        self.assertIn("escalation", result)
        self.assertEqual(result["escalation"]["matches"][0]["name"], "Maya Chen")
        rendered_events = " ".join(event["body"] for event in result["events"])
        self.assertNotIn("sk-live-1234567890abcdef", rendered_events)

    def test_more_details_response_escalates(self):
        escalate, reasons = should_escalate_live_task(
            "Production line is down and the agent got stuck.",
            "I need more details to help you solve this. Please provide the issue and process.",
        )
        self.assertTrue(escalate)
        self.assertIn("agent answer is low-confidence", reasons)


if __name__ == "__main__":
    unittest.main()
