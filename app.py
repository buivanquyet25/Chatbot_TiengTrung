# app.py
import os
import sys
import io
import time
import json
from gtts import gTTS

os.environ["ANONYMIZED_TELEMETRY"] = "False"
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

import streamlit as st
import streamlit.components.v1 as components
from langchain_core.messages import AIMessage, HumanMessage

from vectorstore import get_vector_store
from chain import create_rag_stream, extract_lesson_number, is_lesson_start_request, translate_query
from data_loader import (
    get_phonetics_content,
    get_radicals_content,
    get_lesson_content,
    get_lesson_file_path,
    get_available_lesson_numbers,
    
)
from auth import require_login, render_sidebar_user
from chat_db import (
    init_chat_db, create_conversation, add_message, list_conversations,
    get_messages, rename_conversation, delete_conversation, search_messages,
    mark_lesson_opened, get_progress, log_response_time,
)

st.set_page_config(
    page_title="Lão Sư AI",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="expanded",
)


def load_css(file_name="style.css"):
    candidates = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "style.css"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), file_name),
        file_name,
    ]
    for p in candidates:
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
            break


load_css("style.css")
require_login()
init_chat_db()
CURRENT_USER_ID = st.session_state["auth_user"]["id"]

def inject_3d_scene(reduce_motion: bool = False, has_messages: bool = False):
    
    scene_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "scene.js")
    if not os.path.exists(scene_path):
        return
    with open(scene_path, "r", encoding="utf-8") as f:
        js_code = f.read()

    cfg_json = json.dumps({"reduceMotion": reduce_motion, "hasMessages": has_messages})
    injection_html = f"""
    <script>
        (function() {{
            var cfg = {cfg_json};
            window.__LAOSU_CONFIG__ = cfg;
            if (window.parent) {{
                window.parent.__LAOSU_CONFIG__ = cfg;
            }}
            {js_code}
        }})();
    </script>
    """
    components.html(injection_html, height=0, width=0)


@st.cache_resource(show_spinner="Đang khởi động dữ liệu bài học...")
def load_db():
    return get_vector_store()


load_db() 


def to_lc_history(messages):
    out = []
    for m in messages[-12:]:
        if m["role"] == "user":
            out.append(HumanMessage(content=m["content"]))
        elif m["role"] == "assistant":
            out.append(AIMessage(content=m["content"]))
    return out


def _fmt_time(iso):
    try:
        from datetime import datetime
        return datetime.fromisoformat(iso).astimezone().strftime("%d/%m/%Y %H:%M")
    except Exception:
        return str(iso)[:16]


def _open_conversation(conv_id):
    msgs = get_messages(conv_id, CURRENT_USER_ID)
    if msgs is None:
        st.error("Không mở được cuộc trò chuyện này.")
        return
    st.session_state["messages"] = msgs
    st.session_state["conversation_id"] = conv_id
    st.session_state["active_lesson_num"] = None
    st.session_state["active_view"] = "chat"
    st.rerun()


def _save_message(role, content, sources=""):
    try:
        if st.session_state.get("conversation_id") is None:
            st.session_state["conversation_id"] = create_conversation(CURRENT_USER_ID, content)
        add_message(st.session_state["conversation_id"], CURRENT_USER_ID, role, content, sources)
    except Exception as exc:
        st.warning(f"Không lưu được lịch sử trò chuyện: {exc}")

def make_audio(text, language):
    
    try:
        audio_buffer = io.BytesIO()
        gTTS(text=text, lang=language).write_to_fp(audio_buffer)
        audio_buffer.seek(0)
        return audio_buffer
    except Exception as exc:
        st.warning(f"Không thể tạo âm thanh: {exc}")
        return None


LOADING_HTML = (
    '<div class="typing"><span></span><span></span><span></span>'
    '<em>Đang tra cứu dữ liệu bài học…</em></div>'
)


def stream_with_loading(stream, placeholder):
    """Bọc stream: xoá hiệu ứng loading ngay khi có chữ đầu tiên."""
    first = True
    for chunk in stream:
        if first:
            placeholder.empty()
            first = False
        yield chunk
    if first:
        placeholder.empty()


# ----------------------------------------------------------------------
# 2. SIDEBAR ĐIỀU HƯỚNG
# ----------------------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state["messages"] = []
if "active_view" not in st.session_state:
    st.session_state["active_view"] = "chat"
if "active_lesson_num" not in st.session_state:
    st.session_state["active_lesson_num"] = None
if "conversation_id" not in st.session_state:
    st.session_state["conversation_id"] = None

with st.sidebar:
    st.markdown("""
        <div class="brand">
            <div class="brand-logo">师</div>
            <div class="brand-text">
                <div class="brand-name">Lão Sư AI</div>
                <div class="brand-sub">Gia sư tiếng Trung</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    with st.container(key="new_chat"):
        if st.button("＋  Cuộc trò chuyện mới", use_container_width=True):
            st.session_state["messages"] = []
            st.session_state["active_view"] = "chat"
            st.session_state["active_lesson_num"] = None
            st.session_state["conversation_id"] = None
            st.rerun()

    st.markdown('<div class="side-label">HỌC TẬP</div>', unsafe_allow_html=True)

    def nav_button(label, view):
        is_active = st.session_state["active_view"] == view
        if st.button(
            label,
            key=f"nav_{view}",
            use_container_width=True,
            type="primary" if is_active else "secondary",
        ):
            st.session_state["active_view"] = view
            st.rerun()

    nav_button("📘  Bài học (HSK 1-2)", "lessons")
    nav_button("🌐  Buồng Dịch Thuật Hai Chiều", "translate")

    st.markdown('<div class="side-label">LỊCH SỬ</div>', unsafe_allow_html=True)
    nav_button("🗂️  Lịch sử trò chuyện", "history")
    nav_button("🔍  Tìm kiếm trong các cuộc trò chuyện", "search")
    nav_button("📊  Tiến độ học", "progress")

    st.markdown('<div class="side-label">CÀI ĐẶT</div>', unsafe_allow_html=True)
    reduce_motion = st.toggle(
        "⚡ Giảm hiệu ứng 3D",
        value=False,
        key="reduce_motion",
        help="Tắt con trỏ tùy biến và giảm mật độ hạt 3D để tiết kiệm tài nguyên",
    )
render_sidebar_user()
# Kích hoạt Three.js WebGL Canvas nền và hiệu ứng tương tác
has_chat_messages = len(st.session_state.get("messages", [])) > 0
inject_3d_scene(
    reduce_motion=st.session_state.get("reduce_motion", False),
    has_messages=has_chat_messages,
)

# ----------------------------------------------------------------------
# 3. ĐIỀU PHỐI GIAO DIỆN CHÍNH
# ----------------------------------------------------------------------

# ======================================================================
# VIEW 1: BUỒNG DỊCH THUẬT HAI CHIỀU
# ======================================================================
if st.session_state["active_view"] == "translate":
    if st.button("⬅️ Quay lại Cuộc trò chuyện"):
        st.session_state["active_view"] = "chat"
        st.rerun()

    st.subheader("🌐 Buồng Dịch Thuật Hai Chiều")
    if "trans_dir" not in st.session_state:
        st.session_state["trans_dir"] = "vi_zh"

    col_l1, col_sw, col_l2 = st.columns([4, 1.2, 4])
    with col_l1:
        st.markdown(f"**{'Tiếng Việt' if st.session_state['trans_dir'] == 'vi_zh' else 'Tiếng Trung (Giản thể)'}**")
    with col_sw:
        if st.button("⇄", help="Đổi chiều dịch", use_container_width=True):
            st.session_state["trans_dir"] = "zh_vi" if st.session_state["trans_dir"] == "vi_zh" else "vi_zh"
            st.rerun()
    with col_l2:
        st.markdown(f"**{'Tiếng Trung (Giản thể)' if st.session_state['trans_dir'] == 'vi_zh' else 'Tiếng Việt'}**")

    col_in, col_out = st.columns(2)
    with col_in:
        src_text = st.text_area("Văn bản gốc:", height=180, label_visibility="collapsed", key="translation_input")
        translate_clicked = st.button("Dịch", type="primary", use_container_width=True)
        if src_text.strip() and st.button("🔊 Nghe văn bản gốc", use_container_width=True):
            src_lang = "vi" if st.session_state["trans_dir"] == "vi_zh" else "zh"
            source_audio = make_audio(src_text, src_lang)
            if source_audio:
                st.audio(source_audio, format="audio/mp3")

    with col_out:
        if translate_clicked and src_text.strip():
            with st.spinner("Đang dịch..."):
                try:
                    st.session_state["translation_result"] = translate_query(src_text, st.session_state["trans_dir"])
                    st.session_state["translation_source"] = src_text
                    st.session_state["translation_result_direction"] = st.session_state["trans_dir"]
                except Exception as e:
                    st.error(f"Lỗi dịch: {e}")

        result_is_current = (
            st.session_state.get("translation_source") == src_text
            and st.session_state.get("translation_result_direction") == st.session_state["trans_dir"]
        )
        res_text = st.session_state.get("translation_result", "") if result_is_current else ""
        st.text_area("Kết quả:", value=res_text, height=180, label_visibility="collapsed", disabled=True)
        if res_text.strip():
            st.code(res_text, language=None)
            if st.button("🔊 Nghe bản dịch", use_container_width=True):
                tgt_lang = "zh" if st.session_state["trans_dir"] == "vi_zh" else "vi"
                target_audio = make_audio(res_text.split("\n")[0], tgt_lang)
                if target_audio:
                    st.audio(target_audio, format="audio/mp3")

# ======================================================================
# VIEW 2: BÀI HỌC (HSK 1-2) - TRUY XUẤT TỪNG FILE data/lessons/bai_X.txt
# ======================================================================
elif st.session_state["active_view"] == "lessons":
    if st.button("⬅️ Quay lại Cuộc trò chuyện"):
        st.session_state["active_view"] = "chat"
        st.rerun()

    st.subheader("📘 Kho Bài Học Tiếng Trung HSK 1-2")

    tab1, tab2, tab3 = st.tabs([
        "📚 Bài học",
        "🔤 Ngữ âm",
        "✍️ Chữ Hán & Bộ thủ"
    ])

    with tab1:
        available_lessons = get_available_lesson_numbers()
        if not available_lessons:
            st.info("Chưa có bài học nào có nội dung.")
            st.stop()
        col_sel, col_info = st.columns([3, 7])
        with col_sel:
            selected_num = st.selectbox(
                "Chọn bài học:",
                options=available_lessons,
                format_func=lambda x: f"Bài {x}"
            )

        with col_info:
            content = get_lesson_content(selected_num)
            mark_lesson_opened(CURRENT_USER_ID, selected_num)
            st.markdown(f"### 📖 Nội dung Bài {selected_num}")
            st.markdown(content)

            st.markdown("<br>", unsafe_allow_html=True)
            if st.button(f"💬 Hỏi AI giảng giải chi tiết về Bài {selected_num}"):
                st.session_state["pending"] = f"Hãy đóng vai giảng viên giải thích chi tiết ngữ pháp, mẫu câu và từ vựng của Bài {selected_num} dựa vào tài liệu bài học cho tôi."
                st.session_state["active_view"] = "chat"
                st.rerun()

    with tab2:
        st.markdown(get_phonetics_content())

    with tab3:
        st.markdown(get_radicals_content())

# ======================================================================
# VIEW 3: TÌM KIẾM TRONG LỊCH SỬ CHAT
# ======================================================================
elif st.session_state["active_view"] == "search":
    if st.button("⬅️ Quay lại Cuộc trò chuyện"):
        st.session_state["active_view"] = "chat"
        st.rerun()
        st.subheader("🔍 Tìm kiếm trong lịch sử trò chuyện")
    search_text = st.text_input("Nhập từ khóa", placeholder="Ví dụ: ngữ pháp, 你好, Bài 1")
    if search_text.strip():
        matches = search_messages(CURRENT_USER_ID, search_text)
        if matches:
            st.caption(f"Tìm thấy {len(matches)} tin nhắn (hiển thị tối đa 50).")
            for i, hit in enumerate(matches):
                with st.container(border=True):
                    who = "Bạn" if hit["role"] == "user" else "Lão Sư AI"
                    st.markdown(f"**{hit['conversation_title']}** · {who}")
                    st.text(hit["snippet"])
                    if st.button("Mở cuộc trò chuyện này", key=f"open_hit_{i}_{hit['conversation_id']}"):
                        _open_conversation(hit["conversation_id"])
        else:
            st.info("Không tìm thấy nội dung phù hợp trong lịch sử trò chuyện của bạn.")
    else:
        st.caption("Tìm kiếm áp dụng cho toàn bộ lịch sử trò chuyện của tài khoản đang đăng nhập.")

# ======================================================================
# VIEW: LỊCH SỬ TRÒ CHUYỆN (MỞ / ĐỔI TÊN / XÓA)
# ======================================================================
elif st.session_state["active_view"] == "history":
    if st.button("⬅️ Quay lại Cuộc trò chuyện"):
        st.session_state["active_view"] = "chat"
        st.rerun()
    st.subheader("🗂️ Lịch sử trò chuyện")
    conversations = list_conversations(CURRENT_USER_ID)
    if not conversations:
        st.info("Bạn chưa có cuộc trò chuyện nào được lưu.")
    for conv in conversations:
        with st.container(border=True):
            st.markdown(f"**{conv['title']}**")
            st.caption(f"{conv['msg_count']} tin nhắn · cập nhật {_fmt_time(conv['updated_at'])}")
            col_open, col_rename, col_delete = st.columns(3)
            with col_open:
                if st.button("Mở", key=f"open_{conv['id']}", use_container_width=True):
                    _open_conversation(conv["id"])
            with col_rename:
                if st.button("Đổi tên", key=f"rename_btn_{conv['id']}", use_container_width=True):
                    st.session_state["history_rename_id"] = conv["id"]
            with col_delete:
                if st.button("Xóa", key=f"del_{conv['id']}", use_container_width=True):
                    st.session_state["history_confirm_delete"] = conv["id"]
            if st.session_state.get("history_rename_id") == conv["id"]:
                new_title = st.text_input("Tên mới", value=conv["title"], key=f"rename_input_{conv['id']}")
                if st.button("Lưu tên", key=f"rename_save_{conv['id']}"):
                    if rename_conversation(conv["id"], CURRENT_USER_ID, new_title):
                        st.session_state.pop("history_rename_id", None)
                        st.rerun()
                    else:
                        st.error("Tên không hợp lệ.")
            if st.session_state.get("history_confirm_delete") == conv["id"]:
                st.warning("Xóa vĩnh viễn cuộc trò chuyện này?")
                col_yes, col_no = st.columns(2)
                with col_yes:
                    if st.button("Xác nhận xóa", key=f"del_yes_{conv['id']}", type="primary", use_container_width=True):
                        delete_conversation(conv["id"], CURRENT_USER_ID)
                        if st.session_state.get("conversation_id") == conv["id"]:
                            st.session_state["conversation_id"] = None
                            st.session_state["messages"] = []
                        st.session_state.pop("history_confirm_delete", None)
                        st.rerun()
                with col_no:
                    if st.button("Hủy", key=f"del_no_{conv['id']}", use_container_width=True):
                        st.session_state.pop("history_confirm_delete", None)
                        st.rerun()

# ======================================================================
# VIEW: TIẾN ĐỘ HỌC
# ======================================================================
elif st.session_state["active_view"] == "progress":
    if st.button("⬅️ Quay lại Cuộc trò chuyện"):
        st.session_state["active_view"] = "chat"
        st.rerun()
    st.subheader("📊 Tiến độ học")
    prog = get_progress(CURRENT_USER_ID, get_available_lesson_numbers())
    st.progress(
        prog["percent"] / 100,
        text=f"Đã mở {len(prog['opened'])}/{prog['total_lessons']} bài ({prog['percent']}%)",
    )
    st.caption(
        "Tiến độ tính theo số bài bạn đã mở xem hoặc bắt đầu học. "
        "Hệ thống chưa chấm bài nên chưa đo được mức độ hiểu bài."
    )
    col_a, col_b = st.columns(2)
    col_a.metric("Cuộc trò chuyện", prog["conversations"])
    col_b.metric("Câu hỏi đã gửi", prog["user_messages"])
    if prog["opened"]:
        st.markdown("**Bài đã mở**")
        for o in prog["opened"]:
            st.write(
                f"- Bài {o['lesson_no']} · mở lần đầu {_fmt_time(o['first_opened_at'])}"
                f" · gần nhất {_fmt_time(o['last_opened_at'])}"
            )
    if prog["not_opened"]:
        st.markdown("**Bài chưa mở:** " + ", ".join(f"Bài {n}" for n in prog["not_opened"]))

# ======================================================================
# VIEW 4: PHÒNG CHAT CHÍNH (TỰ ĐỘNG LẤY ĐÚNG FILE BÀI ĐỂ TRẢ LỜI)
# ======================================================================
else:
    # --- Màn hình chào + thẻ gợi ý (chỉ hiện khi chưa có tin nhắn) ---
    hero_slot = st.empty()
    if len(st.session_state["messages"]) == 0:
      with hero_slot.container():
        st.markdown("""
            <div class="hero">
                <p class="hero-kicker">GIA SƯ TIẾNG TRUNG</p>
                <div class="hero-title">你好！有任何问题都可以问我。</div>
                <p class="hero-pinyin">Nǐ hǎo! Yǒu rènhé wèntí dōu kěyǐ wèn wǒ.</p>
                <p class="hero-sub">Cùng học tiếng Trung từng bước: rõ ràng, nhẹ nhàng và có ví dụ thực tế.</p>
            </div>
        """, unsafe_allow_html=True)

        quick_prompts = [
            
            ("🈶  Học bộ thủ · Các bộ thường gặp", "Tôi muốn học bộ thủ"),
            
        ]
        with st.container(key="quick_cards"):
            row1 = st.columns(2)
            row2 = st.columns(2)
            for col, (label, prompt) in zip(row1 + row2, quick_prompts):
                with col:
                    if st.button(label, key=f"quick_{label}", use_container_width=True):
                        st.session_state["pending"] = prompt
                        st.rerun()

    # --- Hiển thị lịch sử chat ---
    for m in st.session_state["messages"]:
        icon = "✨" if m["role"] == "assistant" else "👤"
        with st.chat_message(m["role"], avatar=icon):
            st.markdown(m["content"])
            if m.get("sources"):
                with st.expander("📚 Nguồn tài liệu tham chiếu"):
                    st.markdown(m["sources"])

    user_input = st.chat_input("Hỏi Lão Sư AI… (Ví dụ: 'Giải thích ngữ pháp bài 1')")
    question = st.session_state.pop("pending", None) or user_input

    if question:
        hero_slot.empty()  # ẩn màn hình chào + thẻ gợi ý khi bắt đầu trả lời
        history = to_lc_history(st.session_state["messages"])
        requested_lesson = extract_lesson_number(question)
        if requested_lesson and is_lesson_start_request(question):
            mark_lesson_opened(CURRENT_USER_ID, requested_lesson)
            st.session_state["active_lesson_num"] = requested_lesson
        st.session_state["messages"].append({"role": "user", "content": question})
        _save_message("user", question)
        with st.chat_message("user", avatar="👤"):
            st.markdown(question)

        with st.chat_message("assistant", avatar="✨"):
            loading = st.empty()
            loading.markdown(LOADING_HTML, unsafe_allow_html=True)
            try:
                t0 = time.perf_counter()
                db = load_db()
                t1 = time.perf_counter()
                stream, sources_md = create_rag_stream(
                    question,
                    history,
                    db,
                    active_lesson_num=st.session_state["active_lesson_num"],
                )
                t2 = time.perf_counter()
                if sources_md:
                    st.caption(f"📚 {sources_md.replace('> ', '')}")
                answer = st.write_stream(stream_with_loading(stream, loading))
                t3 = time.perf_counter()
                print(f"[TIMING] load_db={t1-t0:.1f}s | retrieval={t2-t1:.1f}s | LLM stream={t3-t2:.1f}s", flush=True)
                try:
                    mode = ("lesson_intro" if (requested_lesson and is_lesson_start_request(question))
                            else "lesson" if (requested_lesson or st.session_state["active_lesson_num"])
                            else "retrieval")
                    log_response_time(CURRENT_USER_ID, mode, t2 - t1, t3 - t0)
                except Exception:
                    pass

                if sources_md:
                    with st.expander("📚 Nguồn tài liệu tham chiếu"):
                        st.markdown(sources_md)

                st.session_state["messages"].append({"role": "assistant", "content": answer, "sources": sources_md})
                _save_message("assistant", answer or "", sources_md or "")
            except Exception as e:
                loading.empty()
                st.error(f"Lỗi kết nối API: {e}")
