import json
import uuid
from datetime import datetime
from html import escape
from pathlib import Path

import streamlit as st

# ---------- 기본 설정 ----------
DATA_FILE = Path(__file__).parent / "todos.json"
CATEGORIES = ["업무", "개인", "공부"]
CATEGORY_COLORS = {
    "업무": ("#e6edfe", "#3f5fd6"),
    "개인": ("#e5f6ec", "#2f9e5c"),
    "공부": ("#f4ecfb", "#8a4fd1"),
}

st.set_page_config(page_title="할 일 관리", page_icon="✅", layout="centered")

# ---------- 화면 스타일 ----------
st.markdown(
    """
    <style>
        .block-container { max-width: 640px; padding-top: 2rem; }
        .todo-title { font-size: 15px; }
        .todo-title.completed { text-decoration: line-through; color: #b3b7c2; }
        .category-badge {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 700;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- 데이터 저장/불러오기 (localStorage 대신 로컬 JSON 파일 사용) ----------
def load_todos():
    """todos.json에서 할 일 목록을 불러온다. 없거나 손상된 경우 빈 목록을 반환한다."""
    if not DATA_FILE.exists():
        return []
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    if not isinstance(data, list):
        return []
    # 배열이 아니거나 id/title이 없는 손상된 항목은 걸러낸다
    return [
        t for t in data
        if isinstance(t, dict) and "id" in t and isinstance(t.get("title"), str)
    ]


def save_todos():
    """현재 할 일 목록을 todos.json 파일에 저장한다."""
    DATA_FILE.write_text(
        json.dumps(st.session_state.todos, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


# ---------- 세션 상태 초기화 ----------
if "todos" not in st.session_state:
    st.session_state.todos = load_todos()
if "filter" not in st.session_state:
    st.session_state.filter = "전체"
if "editing_id" not in st.session_state:
    st.session_state.editing_id = None
if "confirm_delete_id" not in st.session_state:
    st.session_state.confirm_delete_id = None


# ---------- 기능 함수 ----------
def add_todo(title, category):
    """할 일 추가. 제목이 비어있으면 추가하지 않고 False를 반환한다."""
    title = title.strip()
    if not title:
        return False
    st.session_state.todos.append({
        "id": uuid.uuid4().hex,
        "title": title,
        "category": category,
        "completed": False,
        "createdAt": datetime.now().isoformat(),
    })
    save_todos()
    return True


def toggle_complete(todo_id):
    """완료 상태 토글."""
    for todo in st.session_state.todos:
        if todo["id"] == todo_id:
            todo["completed"] = not todo["completed"]
            break
    save_todos()


def delete_todo(todo_id):
    """할 일 삭제."""
    st.session_state.todos = [t for t in st.session_state.todos if t["id"] != todo_id]
    if st.session_state.editing_id == todo_id:
        st.session_state.editing_id = None
    st.session_state.confirm_delete_id = None
    save_todos()


def save_edit(todo_id, new_title, new_category):
    """수정 내용 저장. 제목이 비어있으면 저장하지 않고 False를 반환한다."""
    new_title = new_title.strip()
    if not new_title:
        return False
    for todo in st.session_state.todos:
        if todo["id"] == todo_id:
            todo["title"] = new_title
            todo["category"] = new_category
            break
    save_todos()
    st.session_state.editing_id = None
    return True


# ---------- 1. 상단 영역 ----------
st.title("✅ 할 일 관리")
st.caption("오늘 해야 할 일을 가볍게 정리해보세요.")

# ---------- 2. 진행률 영역 ----------
todos = st.session_state.todos
total = len(todos)
completed_count = sum(1 for t in todos if t["completed"])
percent = round(completed_count / total * 100) if total else 0

col1, col2, col3 = st.columns(3)
col1.metric("전체 할 일", f"{total}개")
col2.metric("완료", f"{completed_count}개")
col3.metric("진행률", f"{percent}%")
st.progress(percent / 100)

st.divider()

# ---------- 3. 입력 영역 ----------
with st.form("add_todo_form", clear_on_submit=True):
    c1, c2, c3 = st.columns([3, 1, 1])
    with c1:
        new_title = st.text_input(
            "할 일 제목", placeholder="할 일을 입력하세요", label_visibility="collapsed"
        )
    with c2:
        new_category = st.selectbox("카테고리", CATEGORIES, label_visibility="collapsed")
    with c3:
        submitted = st.form_submit_button("+ 추가", use_container_width=True, type="primary")

    # 예외 처리: 제목이 비어있거나 공백만 있으면 추가하지 않음
    if submitted and not add_todo(new_title, new_category):
        st.warning("할 일 제목을 입력해주세요.")

# ---------- 4. 필터 영역 ----------
filter_cols = st.columns(4)
for col, option in zip(filter_cols, ["전체"] + CATEGORIES):
    with col:
        is_active = st.session_state.filter == option
        if st.button(
            option, key=f"filter_{option}", use_container_width=True,
            type="primary" if is_active else "secondary",
        ):
            st.session_state.filter = option
            st.session_state.editing_id = None
            st.session_state.confirm_delete_id = None
            st.rerun()

st.divider()

# ---------- 5. 할 일 목록 영역 ----------
current_filter = st.session_state.filter
filtered_todos = (
    todos if current_filter == "전체"
    else [t for t in todos if t["category"] == current_filter]
)

if total == 0:
    st.info("등록된 할 일이 없습니다.")
elif not filtered_todos:
    st.info("해당 카테고리에 등록된 할 일이 없습니다.")
else:
    for todo in filtered_todos:
        todo_id = todo["id"]

        with st.container(border=True):
            if st.session_state.editing_id == todo_id:
                # ---- 수정 모드 ----
                edit_title = st.text_input(
                    "제목 수정", value=todo["title"], key=f"edit_title_{todo_id}",
                    label_visibility="collapsed",
                )
                ec1, ec2, ec3 = st.columns([2, 1, 1])
                with ec1:
                    edit_category = st.selectbox(
                        "카테고리 수정", CATEGORIES,
                        index=CATEGORIES.index(todo["category"]),
                        key=f"edit_cat_{todo_id}", label_visibility="collapsed",
                    )
                with ec2:
                    if st.button("저장", key=f"save_{todo_id}", use_container_width=True, type="primary"):
                        if save_edit(todo_id, edit_title, edit_category):
                            st.rerun()
                        else:
                            st.warning("할 일 제목을 입력해주세요.")
                with ec3:
                    if st.button("취소", key=f"cancel_{todo_id}", use_container_width=True):
                        st.session_state.editing_id = None
                        st.rerun()

            elif st.session_state.confirm_delete_id == todo_id:
                # ---- 삭제 확인 모드 ----
                st.markdown(f"**'{escape(todo['title'])}'** 항목을 삭제하시겠습니까?")
                dc1, dc2 = st.columns(2)
                with dc1:
                    if st.button(
                        "삭제 확정", key=f"confirm_del_{todo_id}",
                        use_container_width=True, type="primary",
                    ):
                        delete_todo(todo_id)
                        st.rerun()
                with dc2:
                    if st.button("취소", key=f"cancel_del_{todo_id}", use_container_width=True):
                        st.session_state.confirm_delete_id = None
                        st.rerun()

            else:
                # ---- 일반 표시 모드 ----
                bg, fg = CATEGORY_COLORS.get(todo["category"], ("#eee", "#333"))
                rc1, rc2, rc3, rc4 = st.columns([0.6, 3, 1, 1])

                with rc1:
                    checked = st.checkbox(
                        "완료 여부", value=todo["completed"], key=f"chk_{todo_id}",
                        label_visibility="collapsed",
                    )
                    if checked != todo["completed"]:
                        toggle_complete(todo_id)
                        st.rerun()

                with rc2:
                    title_class = "todo-title completed" if todo["completed"] else "todo-title"
                    st.markdown(
                        f'<span class="{title_class}">{escape(todo["title"])}</span> '
                        f'<span class="category-badge" style="background:{bg};color:{fg};">'
                        f'{escape(todo["category"])}</span>',
                        unsafe_allow_html=True,
                    )

                with rc3:
                    if st.button("수정", key=f"edit_{todo_id}", use_container_width=True):
                        st.session_state.editing_id = todo_id
                        st.rerun()

                with rc4:
                    if st.button("삭제", key=f"del_{todo_id}", use_container_width=True):
                        st.session_state.confirm_delete_id = todo_id
                        st.rerun()
