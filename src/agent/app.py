import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
from agent import graph
import db

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(page_title="TravelBuddy", page_icon="✈️", layout="wide")

# ── DB + Session state init ───────────────────────────────────────────────────
# This block runs once per browser session (cleared on page refresh).
# On every refresh we restore state from SQLite so nothing is lost.
if "db_initialized" not in st.session_state:
    db.init_db()

    # Restore (or create) the active session
    active = db.get_or_create_active_session()
    turns = db.load_turns(active["id"])

    # Rebuild Streamlit message list from persisted turns
    messages: list[dict] = []
    for t in turns:
        messages.append({"role": "user",      "content": t["user"]})
        messages.append({"role": "assistant", "content": t["assistant"]})

    st.session_state.db_initialized      = True
    st.session_state.messages            = messages
    st.session_state.turns               = turns
    st.session_state.session_id          = active["id"]
    st.session_state.session_started_at  = active["started_at"]
    st.session_state.pending_prompt      = None
    st.session_state.expense_items       = [{"id": 0}]
    st.session_state.expense_id_seq      = 1


# ── Helpers ───────────────────────────────────────────────────────────────────
def invoke_agent(prompt: str) -> str:
    """Run the agent and return assistant reply only."""
    result = graph.invoke({"messages": [("human", prompt)]})
    return result["messages"][-1].content


def clear_session() -> None:
    """Archive the current session in the DB and start a fresh one."""
    new = db.create_new_session()  # deactivates old session, creates new
    st.session_state.session_id         = new["id"]
    st.session_state.session_started_at = new["started_at"]
    st.session_state.messages           = []
    st.session_state.turns              = []
    st.session_state.pending_prompt     = None


# ── Sidebar navigation ───────────────────────────────────────────────────────
st.sidebar.title("✈️ TravelBuddy")
view = st.sidebar.radio(
    "Menu",
    ["💬 Chat", "📜 Session History"],
    index=0,
)

st.sidebar.divider()

# Show active session info
st.sidebar.caption(
    f"Session #{st.session_state.session_id}  \n"
    f"Started: {st.session_state.session_started_at}  \n"
    f"Turns: {len(st.session_state.turns)}"
)

if st.sidebar.button("🗑️ Clear & New Session", use_container_width=True):
    clear_session()
    st.rerun()

# ════════════════════════════════════════════════════════════════════════════
# CHAT VIEW
# ════════════════════════════════════════════════════════════════════════════
if view == "💬 Chat":
    st.markdown("## ✈️ TravelBuddy — Trợ lý Du lịch Thông minh")
    st.caption("Hỏi về chuyến bay, khách sạn, hay lên kế hoạch ngân sách cho chuyến đi!")

    # ── Quick Templates ───────────────────────────────────────────────────────
    with st.expander("⚡ Quick Templates", expanded=True):
        t1, t2, t3 = st.columns(3)

        # ── Template 1: search_flights ────────────────────────────────────────
        with t1:
            st.markdown("##### ✈️ Tìm chuyến bay")
            with st.form("form_flights", border=True):
                origin = st.text_input("Từ", placeholder="Hà Nội")
                destination = st.text_input("Đến", placeholder="Đà Nẵng")
                if st.form_submit_button("Tìm ngay →", use_container_width=True):
                    if origin.strip() and destination.strip():
                        st.session_state.pending_prompt = (
                            f"Tìm chuyến bay từ {origin.strip()} đến {destination.strip()}"
                        )
                    else:
                        st.warning("Vui lòng nhập cả điểm đi và điểm đến.")

        # ── Template 2: search_hotels ─────────────────────────────────────────
        with t2:
            st.markdown("##### 🏨 Tìm khách sạn")
            with st.form("form_hotels", border=True):
                city = st.text_input("Thành phố", placeholder="Đà Nẵng")
                max_price = st.number_input(
                    "Ngân sách tối đa / đêm (đ)",
                    min_value=0, value=0, step=100_000,
                    help="Để 0 nếu không giới hạn",
                )
                if st.form_submit_button("Tìm ngay →", use_container_width=True):
                    if city.strip():
                        budget_clause = (
                            f" với giá dưới {int(max_price):,}đ mỗi đêm".replace(",", ".")
                            if max_price > 0 else ""
                        )
                        st.session_state.pending_prompt = (
                            f"Tìm khách sạn tại {city.strip()}{budget_clause}"
                        )
                    else:
                        st.warning("Vui lòng nhập tên thành phố.")

        # ── Template 3: calculate_budget — dynamic item list ──────────────────
        with t3:
            st.markdown("##### 💰 Tính ngân sách")
            with st.container(border=True):
                total = st.number_input(
                    "Tổng ngân sách (đ)",
                    min_value=0, value=5_000_000, step=500_000,
                    key="budget_total",
                )

                # Column headers
                h1, h2, h3 = st.columns([5, 4, 2])
                h1.caption("Tên khoản chi")
                h2.caption("Số tiền (đ)")
                h3.caption("")

                # Render each expense item row
                remove_id: int | None = None
                for item in st.session_state.expense_items:
                    iid = item["id"]
                    c1, c2, c3 = st.columns([5, 4, 2])
                    c1.text_input(
                        "name", label_visibility="collapsed",
                        placeholder="vé máy bay",
                        key=f"exp_name_{iid}",
                    )
                    c2.number_input(
                        "amount", label_visibility="collapsed",
                        min_value=0, step=50_000,
                        key=f"exp_amt_{iid}",
                    )
                    if c3.button("×", key=f"exp_rm_{iid}", help="Xoá khoản này"):
                        remove_id = iid

                # Handle remove (outside the loop to avoid mid-render mutation)
                if remove_id is not None:
                    st.session_state.expense_items = [
                        i for i in st.session_state.expense_items if i["id"] != remove_id
                    ]
                    st.session_state.pop(f"exp_name_{remove_id}", None)
                    st.session_state.pop(f"exp_amt_{remove_id}", None)
                    st.rerun()

                # Add item button
                if st.button("＋ Thêm khoản", use_container_width=True):
                    new_id = st.session_state.expense_id_seq
                    st.session_state.expense_id_seq += 1
                    st.session_state.expense_items.append({"id": new_id})
                    st.rerun()

                # Submit
                if st.button("Tính ngay →", use_container_width=True, type="primary"):
                    expenses = []
                    for item in st.session_state.expense_items:
                        iid = item["id"]
                        name = st.session_state.get(f"exp_name_{iid}", "").strip()
                        amount = st.session_state.get(f"exp_amt_{iid}", 0)
                        if name and amount > 0:
                            expenses.append(f"{name.lower()}:{int(amount)}")
                    if expenses:
                        st.session_state.pending_prompt = (
                            f"Tính ngân sách chuyến đi: tổng ngân sách {int(total)}đ, "
                            f"chi phí gồm {','.join(expenses)}"
                        )
                    else:
                        st.warning("Vui lòng nhập ít nhất một khoản chi phí hợp lệ.")

    st.divider()

    # ── Chat history ──────────────────────────────────────────────────────────
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # ── Consume pending_prompt (template) OR free-form input ─────────────────
    typed = st.chat_input("Hoặc nhập câu hỏi tự do...")
    user_input = st.session_state.pending_prompt or typed

    if user_input:
        st.session_state.pending_prompt = None

        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            with st.spinner("Đang xử lý..."):
                response = invoke_agent(user_input)
            st.markdown(response)

        st.session_state.messages.append({"role": "assistant", "content": response})

        # Build structured turn and persist to DB immediately
        turn = {
            "user":      user_input,
            "assistant": response,
        }
        st.session_state.turns.append(turn)
        db.save_turn(
            session_id=st.session_state.session_id,
            user=turn["user"],
            assistant=turn["assistant"],
        )
        st.rerun()

# ════════════════════════════════════════════════════════════════════════════
# SESSION HISTORY VIEW — loads archived sessions from SQLite
# ════════════════════════════════════════════════════════════════════════════
else:
    st.markdown("## 📜 Session History")
    st.caption("Hiển thị cả phiên hiện tại và các phiên đã kết thúc. Dữ liệu được đọc trực tiếp từ SQLite.")

    # Always query DB so the list is fresh (no stale cache)
    history_meta = db.load_sessions_metadata()

    active_item = {
        "id": st.session_state.session_id,
        "started_at": st.session_state.session_started_at,
        "ended_at": None,
        "turn_count": len(st.session_state.turns),
        "is_active": True,
    }
    ended_items = [{**s, "is_active": False} for s in history_meta]
    all_items = [active_item, *ended_items]

    # ── Session selector (active first) ───────────────────────────────────────
    session_labels = []
    for s in all_items:
        status = "ACTIVE" if s["is_active"] else "ENDED"
        suffix = " · Active Session" if s["is_active"] else ""
        session_labels.append(
            f"[{status}] Session #{s['id']}{suffix} — {s['started_at']} ({s['turn_count']} turns)"
        )

    selected_label = st.selectbox("Chọn phiên", session_labels)
    selected_meta = all_items[session_labels.index(selected_label)]

    status_text = "Active Session" if selected_meta["is_active"] else "Ended"
    st.markdown(
        f"**Session #{selected_meta['id']}** · "
        f"Status: {status_text} · "
        f"Started: {selected_meta['started_at']} · "
        f"Ended: {selected_meta['ended_at'] or '—'} · "
        f"{selected_meta['turn_count']} turn(s)"
    )
    st.divider()

    # Active session uses current in-memory turns; ended sessions load from DB.
    if selected_meta["is_active"]:
        session_turns = st.session_state.turns
    else:
        session_turns = db.load_turns(selected_meta["id"])

    if not session_turns:
        st.info("Phiên này chưa có hội thoại nào.")
    else:
        for i, turn in enumerate(session_turns, 1):
            user_preview = (turn["user"] or "")[:60]
            with st.expander(f"Turn {i} — {user_preview}", expanded=(i == 1)):
                st.markdown(f"**🧑 User:** {turn['user']}")
                st.divider()
                st.markdown(f"**🤖 Assistant:** {turn['assistant']}")
