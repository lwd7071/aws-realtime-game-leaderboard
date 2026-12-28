"""Local Chrome test. No requests or writes to the Learner Lab."""
from pathlib import Path
import unittest

from playwright.sync_api import sync_playwright

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"


class WebsiteTest(unittest.TestCase):
    def test_recovers_and_refreshes_without_reloading(self):
        calls = []
        players = [
            dict(rank=i, playerId=f"id-{i}", playerName=f"Player {i}",
                 score=100-i, updateId=f"initial-{i}")
            for i in range(1, 12)
        ]

        def respond(route):
            calls.append(route.request.method)
            headers = {"Access-Control-Allow-Origin": "*"}
            if len(calls) == 1:
                route.fulfill(status=500, headers=headers, json={"message": "Error"})
                return
            if len(calls) >= 3:
                players[0].update(score=120, updateId="new-score")
            route.fulfill(headers=headers, json={"topPlayers": players, "generatedAt": 1798452000000})

        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome")
            page = browser.new_page()
            page.set_default_timeout(8000)
            page.route("https://**/leaderboard", respond)
            page.goto((FRONTEND / "index.html").as_uri())
            page.wait_for_selector('#connection[data-state="error"]')
            page.wait_for_selector('#players [data-update-id="initial-1"]')
            self.assertEqual(page.locator("#players tr").count(), 10)
            page.wait_for_selector('#update-notice[data-update-ids="new-score"]', state="attached")
            self.assertEqual(page.locator("#players tr").first.locator("td").last.inner_text(), "120")
            self.assertEqual(page.locator("#connection").get_attribute("data-state"), "online")
            self.assertEqual(calls[:3], ["GET"] * 3)
            browser.close()


if __name__ == "__main__":
    unittest.main()
