import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import httpx
from fastapi.testclient import TestClient
from pydantic import SecretStr
from PIL import Image

from api.core.auth import optional_account
from api.core.config import settings
from api.core.database import SupabaseStore
from api.index import app
from api.models.schemas import Account
from api.services import agent_service
from api.services.avatars import BUCKET, avatar_handle, avatar_url


class BracketmakerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.account = Account(id=uuid4(), username="organizer")
        app.dependency_overrides[optional_account] = lambda: self.account
        self.addCleanup(app.dependency_overrides.pop, optional_account, None)
        config = settings().model_copy(update={
            "storage_mode": "local",
            "local_db": str(Path(temporary.name) / "test.sqlite3"),
            "jira_url": "https://jira.invalid",
            "jira_email": "test@example.org",
            "jira_project_key": "DEMO",
            "jira_api_token": SecretStr("test-token"),
            "jira_write_key": SecretStr("test-key"),
            "jira_auto_sync": False,
        })
        self.config = config
        for module in ("api.core.database", "api.services.jira_service"):
            mocked = patch(f"{module}.settings", return_value=config)
            mocked.start()
            self.addCleanup(mocked.stop)

    def create(self, count):
        response = self.client.post("/api/tournaments", json={
            "name": "Copa", "participants": [f"Jugador {index + 1}" for index in range(count)],
        })
        self.assertEqual(response.status_code, 201)
        return response.json()

    def run_agent(self, bracket, action="preview", key=None):
        return self.client.post("/api/agent/process", headers={"X-Jira-Write-Key": key} if key else {},
                                json={"tournament_id": bracket["id"], "action": action})

    def test_seeding_and_byes(self):
        cases = ((3, 1), (4, 0), (5, 3), (6, 2), (7, 1), (8, 0), (10, 6), (16, 0), (128, 0), (1025, 1023))
        for count, expected in cases:
            with self.subTest(participants=count):
                bracket = self.create(count)
                byes = [match for match in bracket["matches"] if match["status"] == "bye"]
                self.assertEqual(bracket["byes"], expected)
                self.assertEqual(len(bracket["matches"]), bracket["size"] - 1)
                self.assertEqual({match["winner"] for match in byes}, set(bracket["participants"][:expected]))
                self.assertCountEqual(
                    [player for match in bracket["matches"] if match["round"] == 1 for player in match["players"] if player],
                    [f"Jugador {index + 1}" for index in range(count)],
                )
                tournament_url = f"/api/tournaments/{bracket['id']}"
                self.assertEqual(self.client.get(tournament_url).json(), bracket)
        self.assertEqual(len(self.client.get("/api/tournaments").json()), len(cases))

    def test_random_draw_is_saved_and_two_players_are_rejected(self):
        payload = {"name": "Copa", "participants": ["Ana", "Beto", "Cris"]}
        with patch("api.services.bracket_engine.SystemRandom") as random:
            random.return_value.sample.return_value = ["Cris", "Ana", "Beto"]
            bracket = self.client.post("/api/tournaments", json=payload).json()
            self.assertEqual(bracket["participants"], ["Cris", "Ana", "Beto"])
            audit = self.run_agent(bracket, "inspect").json()["agent_trace"][0]["outcome"]
            self.assertTrue(audit["opening_round_matches_current_seeding"])
            random.return_value.sample.assert_called_once_with(payload["participants"], 3)
        payload["participants"] = ["Ana", "Beto"]
        self.assertEqual(self.client.post("/api/tournaments", json=payload).status_code, 422)

    def test_supabase_reads_large_brackets_in_pages(self):
        bracket = self.create(513)
        records = [{"data": match} for match in bracket["matches"]]
        partial = {**bracket, "matches": records[:1000], "revision": 7}
        store = SupabaseStore("https://supabase.invalid", "sb_secret_test")
        with patch.object(store, "request", side_effect=[
            [partial], records[:500], records[500:1000], records[1000:], [{"revision": 7}],
        ]) as request:
            restored, revision = store.get(bracket["id"])
        self.assertEqual(restored.model_dump(mode="json", exclude={"owner_id", "registrations", "can_manage"}),
                         {key: value for key, value in bracket.items() if key != "can_manage"})
        self.assertEqual(revision, 7)
        self.assertEqual([call.kwargs["params"]["offset"] for call in request.call_args_list[1:4]], [0, 500, 1000])

    def test_winner_advances_and_retries(self):
        bracket = self.create(6)
        base = f"/api/tournaments/{bracket['id']}/matches/r1-m2/winner"
        winner, loser = bracket["matches"][1]["players"]
        bye_winner = bracket["matches"][0]["winner"]
        result = self.client.patch(base, json={"winner": winner})
        self.assertEqual(result.status_code, 200)
        semifinal = result.json()["matches"][4]
        self.assertEqual(semifinal["players"], [bye_winner, winner])
        self.assertEqual(semifinal["status"], "ready")
        self.assertEqual(self.client.patch(base, json={"winner": winner}).json(), result.json())
        corrected = self.client.patch(base, json={"winner": loser})
        self.assertEqual(corrected.status_code, 200)
        self.assertEqual(corrected.json()["matches"][4]["players"], [bye_winner, loser])
        self.assertEqual(self.client.patch(base, json={"winner": "Ajeno"}).status_code, 409)

    def test_correction_reopens_only_dependent_results(self):
        bracket = self.create(8)
        url = f"/api/tournaments/{bracket['id']}/matches"
        for _ in range(7):
            ready = next(match for match in bracket["matches"] if match["status"] == "ready")
            bracket = self.client.patch(f"{url}/{ready['id']}/winner", json={"winner": ready["players"][0]}).json()
        alternate = bracket["matches"][0]["players"][1]
        response = self.client.patch(f"{url}/r1-m1/winner", json={"winner": alternate})
        self.assertEqual(response.status_code, 200)
        matches = {match["id"]: match for match in response.json()["matches"]}
        self.assertEqual(matches["r2-m1"]["players"][0], alternate)
        self.assertEqual(matches["r2-m1"]["status"], "ready")
        self.assertIsNone(matches["r2-m1"]["winner"])
        self.assertEqual(matches["r2-m2"]["status"], "completed")
        self.assertEqual(matches["r3-m1"]["status"], "pending")
        self.assertIsNone(matches["r3-m1"]["winner"])

    def test_public_registration_starts_below_capacity_and_requires_owner(self):
        owner = self.account
        response = self.client.post("/api/tournaments/publish", json={"name": "Copa pública", "capacity": 8})
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.json()["can_manage"])
        url = f"/api/tournaments/{response.json()['id']}"
        self.assertEqual(self.client.post(url + "/start").status_code, 409)

        self.account = None
        self.assertEqual(self.client.post(url + "/registrations").status_code, 401)
        self.assertEqual(self.client.get(url).json()["status"], "open")
        for name in ["ana", "beto", "cris"]:
            self.account = Account(id=uuid4(), username=name)
            result = self.client.post(url + "/registrations", json={"name": "Ignorado"})
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.json()["registered_name"], name)
            self.assertNotIn("registrations", result.json())
            self.assertNotIn("owner_id", result.json())
            self.assertEqual(result.json()["avatars"][name], avatar_url(self.account.id))
            self.assertEqual(self.client.post(url + "/registrations").json(), result.json())

        self.assertEqual(self.client.post(url + "/start").status_code, 403)
        self.account = owner
        started = self.client.post(url + "/start").json()
        self.assertEqual(started["status"], "started")
        self.assertEqual(started["capacity"], 8)
        self.assertEqual(started["size"], 4)
        self.assertEqual(started["byes"], 1)
        self.assertCountEqual(started["participants"], ["ana", "beto", "cris"])
        self.account = Account(id=uuid4(), username="late")
        self.assertEqual(self.client.post(url + "/registrations").status_code, 409)
        self.assertEqual(self.client.delete(url + "/registrations").status_code, 409)
        match = next(item for item in started["matches"] if item["status"] == "ready")
        self.assertEqual(self.client.patch(f"{url}/matches/{match['id']}/winner",
                                          json={"winner": match["players"][0]}).status_code, 403)

    def test_capacity_and_name_deduplication(self):
        response = self.client.post("/api/tournaments/publish", json={"name": "Copa corta", "capacity": 3})
        url = f"/api/tournaments/{response.json()['id']}/registrations"
        accounts = [Account(id=uuid4(), username=name) for name in ["ana", "ana", "beto", "cris", "dani"]]
        for index, self.account in enumerate(accounts):
            result = self.client.post(url)
            self.assertEqual(result.status_code, 409 if index in {1, 4} else 200)
        self.account = accounts[0]
        self.assertEqual(self.client.delete(url).json()["participants"], ["beto", "cris"])
        self.assertIsNone(self.client.delete(url).json()["registered_name"])
        self.account = accounts[-1]
        self.assertEqual(self.client.post(url).json()["participants"], ["beto", "cris", "dani"])

    def test_login_sets_http_only_cookies_and_password_errors_do_not_echo_input(self):
        provider = {"access_token": "fake-access", "refresh_token": "fake-refresh", "expires_in": 3600,
                    "user": {"id": str(self.account.id), "email": "organizer@bracketmaker.invalid"}}
        valid = httpx.Response(200, json=provider)
        with patch("api.services.account_service.auth_request", return_value=valid) as request:
            response = self.client.post("/api/auth/login", json={"username": "Organizer", "password": "demo-password"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["account"]["username"], "organizer")
        self.assertEqual(request.call_args.kwargs["json"]["email"], "organizer@bracketmaker.invalid")
        self.assertNotIn("email", response.json()["account"])
        self.assertNotIn("access_token", response.json())
        cookies = response.headers.get_list("set-cookie")
        self.assertEqual(len(cookies), 2)
        self.assertTrue(all("HttpOnly" in cookie for cookie in cookies))
        response = self.client.post("/api/auth/login", json={
            "username": self.account.username, "password": {"marker": "must-not-echo"},
        })
        self.assertEqual(response.status_code, 422)
        self.assertNotIn("must-not-echo", response.text)

    def test_username_signup_starts_session_and_rejects_duplicates(self):
        request_data = {"username": "  Player_11  ", "password": "demo-password"}
        provider_user = {"id": str(self.account.id), "email": "player_11@bracketmaker.invalid"}
        replies = [
            httpx.Response(200, json=provider_user),
            httpx.Response(200, json={"user": provider_user, "access_token": "fake-access",
                                      "refresh_token": "fake-refresh", "expires_in": 3600}),
            httpx.Response(422, json={"error_code": "email_exists"}),
        ]
        with patch("api.services.account_service.auth_request", side_effect=replies) as provider:
            response = self.client.post("/api/auth/signup", json=request_data)
            self.assertEqual(response.status_code, 201)
            self.assertEqual(response.json()["account"], {
                "id": str(self.account.id), "username": "player_11", "avatar_url": avatar_url(self.account.id),
            })
            creation, login = provider.call_args_list
            self.assertEqual(creation.args, ("POST", "admin/users"))
            self.assertTrue(creation.kwargs["admin"])
            self.assertTrue(creation.kwargs["json"]["email_confirm"])
            self.assertEqual(login.kwargs["json"]["email"], provider_user["email"])
            self.assertEqual(self.client.post("/api/auth/signup", json=request_data).status_code, 409)
            self.assertEqual(self.client.post("/api/auth/signup", json={
                **request_data, "username": "not-a-username@example.org",
            }).status_code, 422)
            self.assertEqual(provider.call_count, 3)

    def test_profile_renames_current_account_and_accepts_only_valid_images(self):
        account = self.account
        route = "/api/auth/profile"
        url = avatar_url(account.id)
        provider_user = {"id": str(account.id), "email": "nuevo@bracketmaker.invalid"}
        upstream = [httpx.Response(200, json=provider_user), httpx.Response(422, json={"error_code": "email_exists"})]
        with patch("api.services.account_service.auth_request", side_effect=upstream) as provider:
            result = self.client.patch(route, json={"username": "Nuevo"})
            self.assertEqual(result.json()["account"]["username"], "nuevo")
            self.assertEqual(result.json()["account"]["avatar_url"], url)
            self.assertEqual(provider.call_args.args, ("PUT", f"admin/users/{account.id}"))
            self.assertEqual(self.client.patch(route, json={"username": "Ocupado"}).status_code, 409)
        self.assertEqual(self.client.put(route + "/avatar", content=b"invalid").status_code, 422)
        photo = BytesIO()
        Image.new("RGB", (64, 48), color="purple").save(photo, format="PNG")
        with patch("api.services.avatars.storage_request", return_value=httpx.Response(200)) as storage:
            self.assertEqual(self.client.put(route + "/avatar", content=photo.getvalue()).status_code, 200)
            self.assertEqual(storage.call_args.args, ("POST", f"object/{BUCKET}/{avatar_handle(account.id)}.webp"))
            encoded = storage.call_args.kwargs["content"]
            with Image.open(BytesIO(encoded)) as thumbnail:
                self.assertEqual((thumbnail.format, thumbnail.size), ("WEBP", (256, 256)))
            storage.return_value = httpx.Response(200, content=encoded)
            response = self.client.get(url)
            self.assertEqual(response.headers["content-type"], "image/webp")
            self.assertEqual(response.content, encoded)
        self.account = None
        self.assertEqual(self.client.patch(route, json={"username": "Ajeno"}).status_code, 401)
        self.assertEqual(self.client.put(route + "/avatar", content=photo.getvalue()).status_code, 401)

    def test_automatic_jira_creates_and_updates_existing_issues(self):
        self.config.jira_auto_sync = True
        jira = "api.services.jira_service.httpx"
        replies = [httpx.Response(201, json={"key": f"DEMO-{index}"}, request=httpx.Request("POST", "https://jira.invalid"))
                   for index in (1, 2)]
        edited = httpx.Response(204, request=httpx.Request("PUT", "https://jira.invalid"))
        with patch(f"{jira}.post", side_effect=replies) as post, patch(f"{jira}.put", return_value=edited) as put:
            bracket = self.create(3)
            url = f"/api/tournaments/{bracket['id']}"
            initial = self.client.get(url).json()
            ready = next(match for match in initial["matches"] if match["status"] == "ready")
            self.assertEqual(ready["jira_key"], "DEMO-1")
            match_url = f"{url}/matches/{ready['id']}/winner"
            response = self.client.patch(match_url, json={"winner": ready["players"][0]})
            self.assertEqual(response.status_code, 200)
            final = self.client.get(url).json()["matches"][-1]
            self.assertEqual(final["jira_key"], "DEMO-2")
            response = self.client.patch(f"{url}/matches/{final['id']}/winner", json={"winner": final["players"][0]})
            self.assertEqual(response.status_code, 200)
            response = self.client.patch(match_url, json={"winner": ready["players"][1]})
            self.assertEqual(response.status_code, 200)
            final = self.client.get(url).json()["matches"][-1]
            self.assertEqual(final["jira_key"], "DEMO-2")
            self.assertEqual(final["status"], "ready")
            self.assertEqual(final["jira_state"], "created")
            self.assertIn(ready["players"][1], put.call_args.kwargs["json"]["fields"]["summary"])
            self.assertTrue(put.call_args.args[0].endswith("/DEMO-2"))
            self.assertEqual(post.call_count, 2)

    def test_hosted_jira_auto_sync_only_accepts_configured_organizers(self):
        self.config.vercel = True
        self.config.jira_auto_sync = True
        permitted = self.account
        with patch("api.services.jira_service.send_issue", return_value=("created", "KAN-101", None)) as jira:
            self.assertFalse(self.create(3)["jira_auto_sync"])
            self.config.jira_auto_sync_owner_ids = [permitted.id]
            self.account = Account(id=uuid4(), username="visitor")
            self.assertFalse(self.create(3)["jira_auto_sync"])
            jira.assert_not_called()
            self.account = permitted
            self.assertTrue(self.create(3)["jira_auto_sync"])
            jira.assert_called_once()

    def test_mcp_lists_tools_and_uses_the_same_rules_as_rest(self):
        stored = self.create(6)
        rest = self.run_agent(stored).json()
        with TestClient(app, base_url="http://127.0.0.1:8000") as mcp_client:
            headers = {"Accept": "application/json, text/event-stream"}

            def rpc(method, params=None):
                response = mcp_client.post("/api/mcp", headers=headers, json={
                    "jsonrpc": "2.0", "id": 1, "method": method, "params": params or {},
                })
                self.assertEqual(response.status_code, 200, response.text)
                return response.json()["result"]

            handshake = rpc("initialize", {
                "protocolVersion": "2025-11-25", "capabilities": {},
                "clientInfo": {"name": "rubric-test", "version": "1.0"},
            })
            self.assertEqual(handshake["serverInfo"]["name"], "Bracketmaker")
            headers["Mcp-Protocol-Version"] = handshake["protocolVersion"]
            tools = rpc("tools/list")["tools"]
            self.assertEqual({tool["name"] for tool in tools}, {
                "auditar_llave", "previsualizar_jira", "simular_llave",
            })
            self.assertTrue(all(tool["annotations"]["readOnlyHint"] for tool in tools))
            preview = rpc("tools/call", {
                "name": "previsualizar_jira", "arguments": {"tournament_id": stored["id"]},
            })
            self.assertEqual(preview["structuredContent"], rest)
            simulated = rpc("tools/call", {
                "name": "simular_llave", "arguments": {"name": "Demo", "participants": ["A", "B", "C", "D", "E", "F"]},
            })["structuredContent"]
            self.assertEqual(simulated["agent_trace"][0]["outcome"]["byes"], 2)
            self.assertEqual(len(simulated["issues"]), 2)
        self.assertEqual(len(self.client.get("/api/tournaments").json()), 1)

    def test_rules_apply_on_each_request(self):
        bracket = self.create(6)
        first = self.run_agent(bracket).json()
        self.assertEqual(first["applied_skills"], [agent_service.BRACKET, agent_service.JIRA])
        self.assertEqual(len(first["issues"]), 2)
        with tempfile.TemporaryDirectory() as temp:
            original = agent_service.SKILLS
            for name in (agent_service.BRACKET, agent_service.JIRA):
                modified = Path(temp) / name
                modified.mkdir()
                text = (original / name / "SKILL.md").read_text(encoding="utf-8")
                text = text.replace("early-priority: Medium", "early-priority: Low")
                text = text.replace('deduplicate: "true"', 'deduplicate: "false"')
                (modified / "SKILL.md").write_text(text, encoding="utf-8")
            with patch.object(agent_service, "SKILLS", Path(temp)):
                new = self.run_agent(bracket).json()
                self.assertEqual(new["issues"][0]["priority"], "Low")
                payload = {"name": "Copa", "participants": ["Ana", "ana", "Luis"]}
                self.assertEqual(self.client.post("/api/tournaments", json=payload).status_code, 422)

    def test_jira_mock_records_results_and_avoids_duplicate_posts(self):
        bracket = self.create(6)
        self.assertEqual(self.run_agent(bracket, "sync", "incorrecta").status_code, 403)
        replies = [httpx.Response(201, json={"key": "DEMO-17"}, request=httpx.Request("POST", "https://jira.invalid")),
                   httpx.ReadTimeout("timeout")]
        with patch("api.services.jira_service.httpx.post", side_effect=replies) as post:
            issues = self.run_agent(bracket, "sync", "test-key").json()["issues"]
            self.assertEqual([issue["state"] for issue in issues], ["created", "review"])
            self.assertEqual(issues[0]["jira_key"], "DEMO-17")
            fields = post.call_args_list[0].kwargs["json"]["fields"]
            self.assertEqual(fields["priority"], {"name": "Medium"})
            self.assertEqual(fields["description"]["type"], "doc")
            self.assertEqual(self.run_agent(bracket, "sync", "test-key").json()["issues"], issues)
            self.assertEqual(post.call_count, 2)


if __name__ == "__main__":
    unittest.main()
