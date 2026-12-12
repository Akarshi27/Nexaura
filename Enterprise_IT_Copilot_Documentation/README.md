# Enterprise IT Support Copilot — Project Documentation

**Project type:** Agentic AI / Enterprise IT Support  
**Implementation scope:** Balanced  
**Architecture:** Multi-agent system coordinated by a central orchestrator  
**Status:** Planning baseline — UI/UX direction established from user-provided references

## Project direction

Build an employee-facing Enterprise IT Support Copilot that combines the category-based specialist model of a multi-agent helpdesk with the knowledge-grounded troubleshooting and resolution workflow of an Agentic RAG Copilot.

Employees can describe IT problems in natural language. The system classifies the issue, retrieves relevant approved knowledge, routes the request to a suitable specialist agent, runs safe simulated diagnostics where appropriate, recommends or performs permitted actions, verifies the result, and creates or updates a support ticket when required.

The first implementation must use simulated enterprise IT APIs and a controlled local environment. It must not claim to connect to or modify real enterprise infrastructure.

## Documentation index

| File | Purpose |
|---|---|
| `PROJECT_PROMPT.md` | Master prompt for Claude / Antigravity |
| `PRD.md` | Product requirements and acceptance criteria |
| `TECH_STACK.md` | Technologies, responsibilities and architecture decisions |
| `UI_UX.md` | Placeholder pending the user's UI references |
| `APP_FLOW.md` | User journeys and agent workflow |
| `IMPLEMENTATION_PLAN.md` | Phased build plan and milestones |
| `AGENT_RULES.md` | Mandatory coding-agent rules |
| `CHANGELOG.md` | Actual implementation history and current status |

## Reading order

1. Read this README and `PRD.md`.
2. Read `APP_FLOW.md`, `TECH_STACK.md` and `AGENT_RULES.md`.
3. Follow `IMPLEMENTATION_PLAN.md`.
4. Follow `UI_UX.md` for the approved desktop visual direction and mandatory anti-pattern list.
5. Use `PROJECT_PROMPT.md` to start the coding agent.
6. Update `CHANGELOG.md` after every meaningful implementation phase.

## Important scope boundary

The balanced scope means a complete demonstrable application with a working frontend, backend, document-grounded RAG, specialist agent routing, simulated IT diagnostic/action tools, ticket lifecycle, role checks, approvals for sensitive actions, verification, tests and setup documentation. It does **not** mean production integration with a real company's directory, endpoint management, network, cloud, SIEM or ticketing platform.

The UI design will be supplied separately. Until then, implement only a clean, usable functional scaffold and keep styling decisions easy to replace.

## Sample knowledge base and employee uploads
`sample_knowledge_base/` contains fictional synthetic IT documents for the shared demo corpus. Separately, employees must be able to attach their own supported document in a chat, ask a specific question about it, and request troubleshooting grounded in its instructions. Employee uploads remain private to their owner and conversation by default.
