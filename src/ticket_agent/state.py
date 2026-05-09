from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Route:
    category: str
    priority: str  # low/medium/high/urgent
    needs_escalation: bool
    suggested_team: str
    missing_info_questions: List[str] = field(default_factory=list)


@dataclass
class Citation:
    kb_id: str
    title: str
    score: float
    snippet: str


@dataclass
class AgentStep:
    agent: str
    input: Dict[str, Any]
    output: Dict[str, Any]


@dataclass
class TicketState:
    ticket_text: str
    route: Optional[Route] = None
    citations: List[Citation] = field(default_factory=list)
    draft_reply: Optional[str] = None
    final_reply: Optional[str] = None
    critic_score: Optional[float] = None
    trace: List[AgentStep] = field(default_factory=list)

    def add_trace(self, agent: str, input_: Dict[str, Any], output: Dict[str, Any]) -> None:
        self.trace.append(AgentStep(agent=agent, input=input_, output=output))

