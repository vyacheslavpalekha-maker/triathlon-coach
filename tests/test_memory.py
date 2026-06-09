"""Session memory tests."""

from utils.memory import SessionManager


def test_session_history():
    mgr = SessionManager()
    session = mgr.get(123)
    session.add_message("user", "Привет")
    session.add_message("assistant", "Здравствуйте!")
    assert len(session.history) == 2
    assert session.get_messages(10)[0]["role"] == "user"


def test_reset_clears_history():
    mgr = SessionManager()
    session = mgr.get(1)
    session.add_message("user", "test")
    mgr.reset(1)
    assert len(session.history) == 0
