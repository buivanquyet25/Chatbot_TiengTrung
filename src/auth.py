# src/auth.py
"""Xác thực người dùng cho Lão Sư AI: SQLite + PBKDF2 + cookie ghi nhớ đăng nhập."""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Iterator, Optional, Tuple

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

try:
    import extra_streamlit_components as stx
    HAS_COOKIE_MANAGER = True
except ImportError:
    HAS_COOKIE_MANAGER = False

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "app.db")
AUTH_SECRET = os.getenv("AUTH_SECRET", "laosu-ai-default-secret-key-change-me")
COOKIE_NAME = "laosu_ai_session"
COOKIE_DAYS = 30

# CHỈ dùng DUY NHẤT một key cho CookieManager trong toàn app.
COOKIE_MANAGER_KEY = "laosu_cookie_manager"

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
SESSION_KEYS = ("messages", "active_view", "active_lesson_num", "pending", "conversation_id", "history_confirm_delete", "history_rename_id")


# ----------------------------------------------------------------------
# DATABASE
# ----------------------------------------------------------------------
@contextmanager
def _db() -> Iterator[sqlite3.Connection]:
    """Mở connection, commit khi thành công, rollback khi lỗi, LUÔN đóng."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_auth_db() -> None:
    """Tạo bảng users và sessions nếu chưa có."""
    with _db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                is_admin INTEGER DEFAULT 0,
                created_at TEXT,
                last_login TEXT
            );
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TEXT,
                expires_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);")


# ----------------------------------------------------------------------
# MẬT KHẨU
# ----------------------------------------------------------------------
def _hash_password(password: str, salt_hex: Optional[str] = None) -> Tuple[str, str]:
    """PBKDF2-HMAC-SHA256, 260.000 vòng, salt 16 byte."""
    if salt_hex is None:
        salt_hex = os.urandom(16).hex()
    salt_bytes = bytes.fromhex(salt_hex)
    keyed_salt = hashlib.sha256(salt_bytes + AUTH_SECRET.encode("utf-8")).digest()
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), keyed_salt, 260_000)
    return dk.hex(), salt_hex


def _verify_password(password: str, stored_hash: str, salt_hex: str) -> bool:
    computed, _ = _hash_password(password, salt_hex)
    return hmac.compare_digest(computed, stored_hash)


def _validate_registration(
    full_name: str, email: str, password: str, confirm_password: str
) -> Optional[str]:
    if not full_name.strip():
        return "Vui lòng nhập họ và tên."
    if not EMAIL_REGEX.match(email.strip().lower()):
        return "Email không đúng định dạng (ví dụ: ten@gmail.com)."
    if len(password) < 8:
        return "Mật khẩu phải có tối thiểu 8 ký tự."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Mật khẩu phải có ít nhất 1 chữ cái và 1 chữ số."
    if password != confirm_password:
        return "Mật khẩu nhập lại không khớp."
    return None


def register_user(
    full_name: str, email: str, password: str, confirm_password: str
) -> Tuple[bool, str]:
    err = _validate_registration(full_name, email, password, confirm_password)
    if err:
        return False, err

    clean_email = email.strip().lower()
    pw_hash, salt_hex = _hash_password(password)
    now_iso = datetime.now(timezone.utc).isoformat()

    try:
        with _db() as conn:
            conn.execute(
                """
                INSERT INTO users (full_name, email, password_hash, salt, is_admin, created_at)
                VALUES (?, ?, ?, ?, 0, ?)
                """,
                (full_name.strip(), clean_email, pw_hash, salt_hex, now_iso),
            )
        return True, "Đăng ký thành công! Bạn có thể chuyển sang tab Đăng nhập."
    except sqlite3.IntegrityError:
        return False, "Email này đã tồn tại trên hệ thống. Vui lòng chọn email khác."


def authenticate_user(email: str, password: str) -> Optional[Dict[str, Any]]:
    """Trả về dict user (không chứa hash/salt) nếu đúng email + mật khẩu."""
    clean_email = email.strip().lower()
    with _db() as conn:
        row = conn.execute(
            "SELECT id, full_name, email, password_hash, salt, is_admin "
            "FROM users WHERE email = ?",
            (clean_email,),
        ).fetchone()

        if not row or not _verify_password(password, row["password_hash"], row["salt"]):
            return None

        conn.execute(
            "UPDATE users SET last_login = ? WHERE id = ?",
            (datetime.now(timezone.utc).isoformat(), row["id"]),
        )
        return {
            "id": row["id"],
            "full_name": row["full_name"],
            "email": row["email"],
            "is_admin": row["is_admin"],
        }


# ----------------------------------------------------------------------
# SESSION TOKEN
# ----------------------------------------------------------------------
def create_session_token(user_id: int, days: int = COOKIE_DAYS) -> str:
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    with _db() as conn:
        conn.execute(
            "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token, user_id, now.isoformat(), (now + timedelta(days=days)).isoformat()),
        )
    return token


def get_user_by_token(token: str) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    with _db() as conn:
        row = conn.execute(
            """
            SELECT u.id, u.full_name, u.email, u.is_admin, s.expires_at
            FROM sessions s JOIN users u ON s.user_id = u.id
            WHERE s.token = ?
            """,
            (token,),
        ).fetchone()

        if not row:
            return None

        expires = datetime.fromisoformat(row["expires_at"])
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) > expires:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            return None

        return {
            "id": row["id"],
            "full_name": row["full_name"],
            "email": row["email"],
            "is_admin": row["is_admin"],
        }


def delete_session_token(token: str) -> None:
    if not token:
        return
    with _db() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


def reset_user_workspace() -> None:
    for key in SESSION_KEYS:
        st.session_state.pop(key, None)


# ----------------------------------------------------------------------
# COOKIE: MỘT INSTANCE DUY NHẤT CHO CẢ SESSION
# ----------------------------------------------------------------------
def get_cookie_manager():
    """Trả về CookieManager dùng chung. Chỉ tạo 1 lần/session, 1 key duy nhất."""
    if not HAS_COOKIE_MANAGER:
        return None
    if "cookie_manager" not in st.session_state:
        st.session_state["cookie_manager"] = stx.CookieManager(key=COOKIE_MANAGER_KEY)
    return st.session_state["cookie_manager"]


def _read_cookie_token(cm) -> Optional[str]:
    """Đọc token: ưu tiên st.context.cookies (có ngay, không cần chờ component)."""
    try:
        token = st.context.cookies.get(COOKIE_NAME)
        if token:
            return token
    except Exception:
        pass

    if cm is not None:
        try:
            return (cm.get_all() or {}).get(COOKIE_NAME)
        except Exception:
            return None
    return None


def _flush_pending_cookies(cm) -> None:
    """
    Ghi/xoá cookie đã được xếp hàng ở lượt chạy TRƯỚC.
    Không gọi set() ngay trước st.rerun() vì delta của component có thể bị mất.
    """
    pending_set = st.session_state.pop("pending_auth_cookie", None)
    pending_delete = st.session_state.pop("pending_cookie_delete", None)

    if cm is None:
        return

    if pending_set:
        token, expires_at = pending_set
        try:
            cm.set(
                COOKIE_NAME,
                token,
                key="laosu_cookie_set",
                expires_at=expires_at,
                max_age=COOKIE_DAYS * 86400,
                same_site="lax",
            )
        except Exception:
            pass

    if pending_delete:
        try:
            cm.delete(COOKIE_NAME, key="laosu_cookie_delete")
        except Exception:
            pass


# ----------------------------------------------------------------------
# GIAO DIỆN ĐĂNG NHẬP / ĐĂNG KÝ
# ----------------------------------------------------------------------
def _render_auth_screen() -> None:
    _, col_mid, _ = st.columns([1, 1.35, 1])

    with col_mid:
        st.markdown("<br>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown(
                """
                <div class="brand" style="justify-content: center; margin-bottom: 8px;">
                    <div class="brand-logo">师</div>
                    <div class="brand-text">
                        <div class="brand-name">Lão Sư AI</div>
                        <div class="brand-sub">Gia sư tiếng Trung HSK 1-2</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            tab_login, tab_register = st.tabs(["Đăng nhập", "Đăng ký"])

            with tab_login:
                st.session_state.setdefault("login_fail_count", 0)
                st.session_state.setdefault("login_locked_until", 0.0)

                now = time.time()
                is_locked = now < st.session_state["login_locked_until"]
                wait_sec = max(0, int(st.session_state["login_locked_until"] - now))

                with st.form("login_form"):
                    email_val = st.text_input("Email", placeholder="hocvien@example.com")
                    pass_val = st.text_input("Mật khẩu", type="password")
                    remember = st.checkbox("Ghi nhớ đăng nhập", value=True)
                    btn_login = st.form_submit_button(
                        "Đăng nhập", width="stretch", type="primary"
                    )

                if btn_login:
                    if is_locked:
                        st.error(
                            f"Tài khoản tạm khoá do nhập sai quá 5 lần. "
                            f"Vui lòng thử lại sau {wait_sec} giây."
                        )
                    else:
                        user = authenticate_user(email_val, pass_val)
                        if user:
                            st.session_state["login_fail_count"] = 0
                            st.session_state["login_locked_until"] = 0.0
                            reset_user_workspace()
                            st.session_state["auth_user"] = user

                            if remember:
                                token = create_session_token(user["id"], days=COOKIE_DAYS)
                                st.session_state["auth_token"] = token
                                st.session_state["pending_auth_cookie"] = (
                                    token,
                                    datetime.now() + timedelta(days=COOKIE_DAYS),
                                )
                            else:
                                st.session_state["pending_cookie_delete"] = True

                            st.rerun()
                        else:
                            st.session_state["login_fail_count"] += 1
                            if st.session_state["login_fail_count"] >= 5:
                                st.session_state["login_locked_until"] = time.time() + 60
                                st.session_state["login_fail_count"] = 0
                                st.error(
                                    "Bạn đã nhập sai mật khẩu 5 lần. "
                                    "Hệ thống tạm khoá 60 giây."
                                )
                            else:
                                remain = 5 - st.session_state["login_fail_count"]
                                st.error(
                                    f"Email hoặc mật khẩu không đúng. "
                                    f"Bạn còn {remain} lần thử."
                                )

            with tab_register:
                with st.form("register_form"):
                    reg_name = st.text_input("Họ và tên", placeholder="Nguyễn Văn A")
                    reg_email = st.text_input("Email", placeholder="hocvien@example.com")
                    reg_pass = st.text_input(
                        "Mật khẩu (tối thiểu 8 ký tự, gồm chữ và số)", type="password"
                    )
                    reg_pass2 = st.text_input("Nhập lại mật khẩu", type="password")
                    btn_reg = st.form_submit_button(
                        "Đăng ký tài khoản", width="stretch"
                    )

                if btn_reg:
                    ok, msg = register_user(reg_name, reg_email, reg_pass, reg_pass2)
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)


# ----------------------------------------------------------------------
# API CHÍNH
# ----------------------------------------------------------------------
def require_login() -> Dict[str, Any]:
    """Chặn toàn bộ app nếu chưa đăng nhập. Gọi ngay sau load_css()."""
    init_auth_db()
    cm = get_cookie_manager()

    # 1. Ghi cookie còn treo từ lượt trước
    _flush_pending_cookies(cm)

    # 2. Đã đăng nhập trong session này
    user = st.session_state.get("auth_user")
    if user:
        return user

    # 3. Thử khôi phục từ cookie
    token = _read_cookie_token(cm)
    if token:
        user = get_user_by_token(token)
        if user:
            reset_user_workspace()
            st.session_state["auth_user"] = user
            st.session_state["auth_token"] = token
            return user

    # 4. Chưa đăng nhập
    _render_auth_screen()
    st.stop()


def render_sidebar_user() -> None:
    """Avatar + tên + email + nút Đăng xuất. Tự render vào sidebar."""
    user = st.session_state.get("auth_user")
    if not user:
        return

    cm = get_cookie_manager()
    name = (user.get("full_name") or "").strip()
    first_char = name[0].upper() if name else "U"

    with st.sidebar:
        st.divider()
        col_avt, col_meta = st.columns([1, 3.6])
        with col_avt:
            st.markdown(
                f"""
                <div style="
                    width: 36px; height: 36px; border-radius: 50%;
                    background: #1f6f63; color: #ffffff;
                    display: flex; align-items: center; justify-content: center;
                    font-weight: 700; font-size: 15px; margin-top: 4px;
                ">{first_char}</div>
                """,
                unsafe_allow_html=True,
            )
        with col_meta:
            st.markdown(f"**{user['full_name']}**")
            st.caption(user["email"])

        if st.button("🚪 Đăng xuất", key="sidebar_logout_btn", width="stretch"):
            token = st.session_state.pop("auth_token", None)
            if token:
                delete_session_token(token)

            if cm is not None:
                try:
                    cm.delete(COOKIE_NAME, key="laosu_cookie_delete")
                except Exception:
                    pass

            st.session_state.pop("auth_user", None)
            st.session_state.pop("pending_auth_cookie", None)
            reset_user_workspace()
            st.rerun()