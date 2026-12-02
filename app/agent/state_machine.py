from __future__ import annotations
from enum import Enum, auto


class CallState(str, Enum):
    idle            = "idle"
    disclosing      = "disclosing"           # playing AI disclosure
    qualifying      = "qualifying"           # asking qual questions
    pitching        = "pitching"             # presenting offer
    booking         = "booking"              # booking appointment
    objection       = "objection_handling"
    closing         = "closing"
    wrap_up         = "wrap_up"
    ended           = "ended"


# Valid state transitions
TRANSITIONS: dict[CallState, list[CallState]] = {
    CallState.idle:        [CallState.disclosing],
    CallState.disclosing:  [CallState.qualifying, CallState.ended],
    CallState.qualifying:  [CallState.pitching, CallState.ended],
    CallState.pitching:    [CallState.booking, CallState.objection, CallState.ended],
    CallState.objection:   [CallState.pitching, CallState.booking, CallState.ended],
    CallState.booking:     [CallState.closing, CallState.ended],
    CallState.closing:     [CallState.wrap_up, CallState.ended],
    CallState.wrap_up:     [CallState.ended],
    CallState.ended:       [],
}


class CallStateMachine:
    def __init__(self):
        self.state = CallState.idle
        self.history: list[CallState] = [CallState.idle]

    def transition(self, to: CallState) -> None:
        allowed = TRANSITIONS.get(self.state, [])
        if to not in allowed:
            raise ValueError(
                f"Invalid transition: {self.state} → {to}. Allowed: {allowed}"
            )
        self.history.append(to)
        self.state = to

    def can_transition(self, to: CallState) -> bool:
        return to in TRANSITIONS.get(self.state, [])

    def end_call(self) -> None:
        if self.state != CallState.ended:
            self.history.append(CallState.ended)
            self.state = CallState.ended
