"""M4: Policies and private belief updates."""
from contracts import Action, AgentState, Draws, Policy

def choose(state: AgentState, policy: Policy, b: float, k: float, draws: Draws) -> Action:
    raise NotImplementedError("M4: implement robot policies")

def update(state: AgentState, own: Action, other: Action) -> AgentState:
    raise NotImplementedError("M4: implement belief update")
