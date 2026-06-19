"""AI 客服模块 API 测试"""
import json
import pytest


@pytest.fixture
async def token(client):
    await client.post("/api/auth/register", json={
        "username": "chatuser", "email": "chat@test.com",
        "password": "Abc@123456", "confirm_password": "Abc@123456",
    })
    r = await client.post("/api/auth/login", json={
        "username": "chatuser", "password": "Abc@123456",
    })
    return r.json()["data"]["access_token"]


class TestChatSessions:
    @pytest.mark.anyio
    async def test_create_session(self, client, token):
        res = await client.post("/api/chat/sessions?context_product_id=1",
                                headers={"Authorization": f"Bearer {token}"})
        body = res.json()
        assert body["code"] == 0
        assert "session_id" in body["data"]

    @pytest.mark.anyio
    async def test_list_sessions(self, client, token):
        await client.post("/api/chat/sessions", headers={"Authorization": f"Bearer {token}"})
        res = await client.get("/api/chat/sessions",
                               headers={"Authorization": f"Bearer {token}"})
        body = res.json()
        assert body["code"] == 0
        assert isinstance(body["data"], list)

    @pytest.mark.anyio
    async def test_get_session(self, client, token):
        r = await client.post("/api/chat/sessions", headers={"Authorization": f"Bearer {token}"})
        sid = r.json()["data"]["session_id"]

        res = await client.get(f"/api/chat/sessions/{sid}",
                               headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 0

    @pytest.mark.anyio
    async def test_delete_session(self, client, token):
        r = await client.post("/api/chat/sessions", headers={"Authorization": f"Bearer {token}"})
        sid = r.json()["data"]["session_id"]

        res = await client.delete(f"/api/chat/sessions/{sid}",
                                  headers={"Authorization": f"Bearer {token}"})
        assert res.json()["code"] == 0


class TestChatMessage:
    @pytest.mark.anyio
    async def test_send_message_sse(self, client, token):
        """发送消息 → 验证 SSE 流式返回"""
        # 先创建会话
        r = await client.post("/api/chat/sessions", headers={"Authorization": f"Bearer {token}"})
        sid = r.json()["data"]["session_id"]

        # 发送消息
        res = await client.post(
            f"/api/chat/sessions/{sid}/messages?content=你好",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert res.status_code == 200
        assert "text/event-stream" in res.headers.get("content-type", "")

        # 解析 SSE 事件
        body = res.text
        events = []
        for line in body.strip().split("\n\n"):
            if line.startswith("event:"):
                # 提取事件类型和数据
                parts = line.split("\n")
                event_type = parts[0].replace("event:", "").strip()
                data_str = parts[1].replace("data:", "").strip() if len(parts) > 1 else "{}"
                try:
                    data = json.loads(data_str)
                except Exception:
                    data = {}
                events.append((event_type, data))

        assert len(events) >= 2, f"SSE events: {events}"

        # 验证有 done 事件
        done_events = [e for e in events if e[0] == "done"]
        assert len(done_events) >= 1

    @pytest.mark.anyio
    async def test_send_message_stores_history(self, client, token):
        """发送消息后，会话包含历史记录"""
        r = await client.post("/api/chat/sessions", headers={"Authorization": f"Bearer {token}"})
        sid = r.json()["data"]["session_id"]

        await client.post(f"/api/chat/sessions/{sid}/messages?content=测试消息",
                          headers={"Authorization": f"Bearer {token}"})

        # 获取会话详情
        res = await client.get(f"/api/chat/sessions/{sid}",
                               headers={"Authorization": f"Bearer {token}"})
        body = res.json()
        assert body["code"] == 0
        # 应有 user + assistant 两条消息
        assert len(body["data"]["messages"]) >= 2

    @pytest.mark.anyio
    async def test_need_auth(self, client):
        res = await client.post("/api/chat/sessions")
        assert res.json()["code"] == 40104
