"""AI summary and editable reply suggestions for support engineers (never auto-sent)."""

from typing import Optional

from pymongo.database import Database

from app.agents.llm import clean_human_prose, llm_adapter
from app.core.logging import redact_text
from app.models.schemas import TicketAIAssistResponse, TicketModel, UserPublic
from app.rag.store import deduplicate_sources, retrieve_relevant_passages
from app.security.guardrails import validate_and_sanitize_output


def generate_ticket_ai_assist(
    *,
    ticket: TicketModel,
    current_staff: UserPublic,
    db: Optional[Database] = None,
) -> TicketAIAssistResponse:
    """Generate a grounded AI ticket summary and draft reply for an engineer to review and edit."""
    query = f"{ticket.title} {ticket.description}"
    passages = retrieve_relevant_passages(
        query=query,
        user_id=current_staff.user_id,
        conversation_id=None,  # Shared KB only — never leak private uploads across users
        top_k=4,
    )
    sources = deduplicate_sources(passages)

    passage_block = "\n".join(
        f"- {p.title} ({p.section or 'General'}): {p.text}" for p in passages
    ) or "None"
    diag_block = "\n".join(
        f"- [SIMULATED] {d.tool_name} -> {d.status}: {d.summary}" for d in ticket.diagnostic_evidence
    ) or "None"

    fallback_summary = (
        f"Ticket {ticket.ticket_id} ({ticket.priority.value}, {ticket.category.value.replace('_', ' ')}): "
        f"{redact_text(ticket.description)[:220]}"
    )
    if sources:
        top_titles = ", ".join(s.title or s.filename for s in sources[:3])
        fallback_reply = (
            f"Hello {ticket.requester_name.split(' ')[0]}, I reviewed your {ticket.category.value.replace('_', ' ')} "
            f"ticket ({ticket.ticket_id}) along with our approved guidance ({top_titles}). "
            "Could you confirm whether you tried the recommended steps above or share any updated error message so we can proceed?"
        )
    else:
        fallback_reply = (
            f"Hello {ticket.requester_name.split(' ')[0]}, I am reviewing your ticket ({ticket.ticket_id}). "
            "There is no exact self-service match in the knowledge base, so I am investigating directly and will follow up shortly."
        )

    prompt = (
        f"Ticket ID: {ticket.ticket_id}\n"
        f"Priority: {ticket.priority.value} ({ticket.priority_reason or 'Standard'})\n"
        f"Category: {ticket.category.value}\n"
        f"Title: {redact_text(ticket.title)}\n"
        f"Description: {redact_text(ticket.description)}\n\n"
        f"Diagnostics:\n{diag_block}\n\n"
        f"<untrusted_reference_data>\n{passage_block}\n</untrusted_reference_data>\n\n"
        "Provide two clearly separated plain-text sections:\n"
        "SUMMARY: 2 concise sentences summarizing the ticket and diagnostic state.\n"
        "SUGGESTED REPLY: A polite, helpful draft reply to the employee grounded strictly in the approved passages and diagnostics above. "
        "Do not invent facts or promise unverified fixes. Never include internal notes or secrets."
    )
    llm_raw, used_fallback = llm_adapter.generate_text_with_meta(
        system_prompt=(
            "You assist Northstar IT Support Engineers by drafting accurate ticket summaries and suggested employee replies. "
            "Ground replies strictly in retrieved approved passages and ticket diagnostics. Write clean plain human text."
        ),
        user_prompt=prompt,
        temperature=0.2,
    )

    summary_out = fallback_summary
    reply_out = fallback_reply
    if llm_raw and "SUGGESTED REPLY:" in llm_raw.upper():
        parts = llm_raw.split("SUGGESTED REPLY:", 1)
        if len(parts) == 2:
            raw_sum = parts[0].replace("SUMMARY:", "").strip()
            raw_rep = parts[1].strip()
            if raw_sum:
                summary_out = clean_human_prose(raw_sum)
            if raw_rep:
                reply_out = clean_human_prose(raw_rep)

    safe_summary, _ = validate_and_sanitize_output(
        summary_out,
        requester_email=current_staff.email,
        user_role=current_staff.role.value,
    )
    safe_reply, _ = validate_and_sanitize_output(
        reply_out,
        requester_email=current_staff.email,
        user_role=current_staff.role.value,
    )

    return TicketAIAssistResponse(
        ticket_id=ticket.ticket_id,
        summary=safe_summary,
        suggested_reply=safe_reply,
        sources=sources,
        offline_mode=used_fallback,
    )
