"""
Inspect the latest WhatsApp automation conversation(s) in EtexHistory.
Handy during manual testing:  python peek_wa.py           (latest conversation)
                              python peek_wa.py 919xxxxxxxxx   (by number)
"""
import sys
from app.db.mysql_database import MySQLSessionLocal
import app.models.wa_automation as M


def main():
    s = MySQLSessionLocal()
    q = s.query(M.WAConversation)
    if len(sys.argv) > 1:
        q = q.filter(M.WAConversation.wa_number == "".join(c for c in sys.argv[1] if c.isdigit()))
    conv = q.order_by(M.WAConversation.id.desc()).first()
    if not conv:
        print("No conversations found yet. Send 'Hi' to the business number first.")
        return

    print(f"Conversation #{conv.id}  number={conv.wa_number}  name={conv.display_name}")
    print(f"  state={conv.state}  current_question={conv.current_question_key}  "
          f"retry={conv.retry_count}")
    print(f"  erp_buyer_id={conv.erp_buyer_id}  category={conv.selected_category}  "
          f"proposal={conv.selected_erp_proposal_id}")
    print(f"  lead_status={conv.lead_status}  human_handover={conv.is_human_handover}")

    ans = s.query(M.WAAnswer).filter_by(conversation_id=conv.id).all()
    if ans:
        print("  answers:")
        for a in ans:
            print(f"    {a.question_key} = {a.normalized_value!r} (raw {a.raw_value!r})")

    req = s.query(M.WARequirement).filter_by(conversation_id=conv.id).first()
    if req:
        print(f"  requirement: type={req.machine_type} model={req.model} "
              f"width={req.width} year={req.year_from}-{req.year_to} qty={req.quantity} "
              f"budget<={req.budget_max}")

    lead = s.query(M.WALead).filter_by(conversation_id=conv.id).first()
    if lead:
        print(f"  LEAD: status={lead.status} proposal={lead.selected_erp_proposal_id} "
              f"summary={lead.requirement_summary!r}")

    msgs = s.query(M.WAMessage).filter_by(conversation_id=conv.id).order_by(M.WAMessage.id).all()
    print(f"  messages ({len(msgs)}):")
    for msg in msgs[-16:]:
        arrow = "IN " if msg.direction == "in" else "OUT"
        body = (msg.content or "")[:70].replace("\n", " ")
        st = f" [{msg.status}]" if msg.status else ""
        print(f"    {arrow} {msg.msg_type:11} {body}{st}")
    s.close()


if __name__ == "__main__":
    main()
