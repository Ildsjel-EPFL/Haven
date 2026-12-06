import unittest
from uuid import uuid4

from fastapi.testclient import TestClient
from langchain_core.messages import HumanMessage

import main


class SessionCleanupTests(unittest.TestCase):
    def setUp(self):
        self.session_id = str(uuid4())
        self.config = {"configurable": {"thread_id": self.session_id}}
        main.graph.update_state(
            self.config,
            {"messages": [HumanMessage(content="Sensitive test message.")]},
        )

    def tearDown(self):
        main._delete_session_thread(self.session_id)
        with main._session_activity_guard:
            main._session_last_activity.pop(self.session_id, None)

    def test_cleanup_endpoint_deletes_thread_state(self):
        with TestClient(main.app) as client:
            response = client.post(
                "/chat/cleanup",
                content=self.session_id,
                headers={"Content-Type": "text/plain"},
            )

        self.assertEqual(response.status_code, 204)
        self.assertEqual(main.graph.get_state(self.config).values, {})

    def test_inactive_thread_is_deleted_after_idle_ttl(self):
        last_activity = 100.0
        with main._session_activity_guard:
            main._session_last_activity[self.session_id] = last_activity

        before_expiry = last_activity + main.SESSION_IDLE_TTL_SECONDS - 1
        self.assertEqual(main._expire_inactive_sessions(now=before_expiry), 0)
        self.assertTrue(main.graph.get_state(self.config).values)

        after_expiry = last_activity + main.SESSION_IDLE_TTL_SECONDS
        self.assertEqual(main._expire_inactive_sessions(now=after_expiry), 1)
        self.assertEqual(main.graph.get_state(self.config).values, {})


if __name__ == "__main__":
    unittest.main()
