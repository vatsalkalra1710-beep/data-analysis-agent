from types import SimpleNamespace

import pandas as pd

from data_agent.agent import answer_question
from data_agent.persistence import initialize_database, load_messages, save_message


class FakeMessage:
    def __init__(self, content=None, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls or []

    def model_dump(self, exclude_none=True):
        return {"role": "assistant", "content": self.content, "tool_calls": []}


class FakeClient:
    def __init__(self):
        self.calls = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.calls += 1
        if self.calls == 1:
            call = SimpleNamespace(
                id="call-1",
                function=SimpleNamespace(name="describe_data", arguments='{"column":"revenue"}'),
            )
            message = FakeMessage(tool_calls=[call])
        else:
            tool_reply = next(item["content"] for item in kwargs["messages"] if item.get("role") == "tool")
            assert '"mean": 15200' in tool_reply
            message = FakeMessage(content="Average revenue is 15,200.")
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def test_agent_executes_registered_tool_and_uses_result():
    result = answer_question(
        "What is the average revenue?",
        pd.DataFrame({"revenue": [12000, 15000, 19000, 21000, 9000]}),
        client=FakeClient(),
    )
    assert "15,200" in result["answer"]
    assert result["tools"] == [{"name": "describe_data", "status": "ok"}]


def test_sqlite_chat_history(tmp_path):
    db = tmp_path / "chat.db"
    initialize_database(db)
    save_message(db, "session-a", "user", "hello")
    save_message(db, "session-a", "assistant", "hi")
    assert load_messages(db, "session-a") == [
        {"role": "user", "content": "hello"},
        {"role": "assistant", "content": "hi"},
    ]
