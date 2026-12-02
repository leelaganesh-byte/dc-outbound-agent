import pytest
from app.agent.state_machine import CallStateMachine, CallState


def test_happy_path():
    sm = CallStateMachine()
    assert sm.state == CallState.idle
    sm.transition(CallState.disclosing)
    sm.transition(CallState.qualifying)
    sm.transition(CallState.pitching)
    sm.transition(CallState.booking)
    sm.transition(CallState.closing)
    sm.transition(CallState.wrap_up)
    sm.transition(CallState.ended)
    assert sm.state == CallState.ended


def test_invalid_transition():
    sm = CallStateMachine()
    with pytest.raises(ValueError):
        sm.transition(CallState.qualifying)  # must go through disclosing first


def test_end_call_idempotent():
    sm = CallStateMachine()
    sm.transition(CallState.disclosing)
    sm.end_call()
    sm.end_call()  # should not raise
    assert sm.state == CallState.ended


def test_history_recorded():
    sm = CallStateMachine()
    sm.transition(CallState.disclosing)
    sm.transition(CallState.qualifying)
    assert CallState.disclosing in sm.history
    assert CallState.qualifying in sm.history
