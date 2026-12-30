import os
import base64
import hashlib
import sqlite3
from datetime import datetime
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Grand BCA Digital Library & Study Hub",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style> 
        #MainMenu {visibility: hidden;}
    header {visibility: hidden;}
    footer {visibility: hidden;}
    [data-testid="stToolbar"] {display: none !important;}
    .viewerBadge_container__1QSob {display: none !important;}
     .library-banner {
        background: linear-gradient(135deg, #3e2723 0%, #5d4037 50%, #795548 100%);
        border: 2px solid #d4af37;
        padding: 1.8rem 2.2rem;
        border-radius: 18px;
        color: #fff8e7 !important;
        margin-bottom: 1.5rem;
        box-shadow: 0 10px 28px rgba(62, 39, 35, 0.35);
        display: flex;
        align-items: center;
        justify-content: space-between;
    }
    .library-banner h1 {
        color: #ffdf73 !important;
        margin-bottom: 0.35rem;
        font-size: 2.1rem;
        font-family: 'Georgia', serif;
    }
    .library-banner p {
        color: #f5ebd6 !important;
        font-size: 1.02rem;
        margin: 0;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 14px !important;
        border: 1px solid rgba(212, 175, 55, 0.45) !important;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.08);
    }
    .badge {
        display: inline-block;
        padding: 0.24rem 0.7rem;
        font-size: 0.78rem;
        font-weight: 600;
        border-radius: 20px;
        background-color: #5d4037;
        color: #ffdf73 !important;
        border: 1px solid #d4af37;
        margin-right: 6px;
        margin-bottom: 4px;
    }
    .quote-card {
        background: linear-gradient(135deg, #4e342e, #3e2723);
        border-left: 4px solid #ffdf73;
        padding: 1rem;
        border-radius: 12px;
        color: #fff8e7 !important;
        font-size: 0.88rem;
        margin-top: 1rem;
    }
    .quote-card b {
        color: #ffdf73 !important;
    }
    </style>
""", unsafe_allow_html=True)

LIBRARY_SVG = """
<svg width="115" height="115" viewBox="0 0 120 120" xmlns="http://w3.org">
  <rect x="12" y="18" width="96" height="86" rx="10" fill="#2c1810" stroke="#d4af37" stroke-width="3"/>
  <rect x="18" y="54" width="84" height="5" fill="#8d6e63"/>
  <rect x="18" y="92" width="84" height="5" fill="#8d6e63"/>
  <rect x="24" y="26" width="10" height="28" rx="2" fill="#e53935"/>
  <rect x="36" y="24" width="12" height="30" rx="2" fill="#1e88e5"/>
  <rect x="50" y="28" width="9" height="26" rx="2" fill="#fdd835"/>
  <polygon points="62,54 71,26 80,29 71,54" fill="#43a047"/>
  <rect x="84" y="25" width="12" height="29" rx="2" fill="#8e24aa"/>
  <rect x="24" y="64" width="13" height="28" rx="2" fill="#fb8c00"/>
  <rect x="39" y="62" width="10" height="30" rx="2" fill="#00acc1"/>
  <rect x="51" y="66" width="11" height="26" rx="2" fill="#d81b60"/>
  <rect x="66" y="63" width="12" height="29" rx="2" fill="#5e35b1"/>
  <rect x="80" y="65" width="14" height="27" rx="2" fill="#00897b"/>
</svg>
"""

UPLOAD_DIR = "uploaded_notes"
os.makedirs(UPLOAD_DIR, exist_ok=True)

DAILY_QUOTES = [
    "Success is the sum of small efforts, repeated day in and day out. — Robert Collier",
    "Code is like humor. When you have to explain it, it’s bad. Keep practicing! — Cory House",
    "The secret of getting ahead is getting started. — Mark Twain",
    "Don’t watch the clock; do what it does. Keep going. — Sam Levenson",
    "Every expert programmer was once a beginner who refused to quit.",
    "Push yourself, because no one else is going to do it for you.",
    "Great things never come from comfort zones. Master one unit today!"
]
TODAY_QUOTE = DAILY_QUOTES[datetime.now().timetuple().tm_yday % len(DAILY_QUOTES)]
def init_db():
    conn = sqlite3.connect("elibrary.db")
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            semester TEXT NOT NULL
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS resources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            subject TEXT NOT NULL,
            semester TEXT NOT NULL,
            doc_type TEXT NOT NULL,
            uploaded_by TEXT NOT NULL,
            file_path TEXT NOT NULL,
            upload_date TEXT NOT NULL
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            subject TEXT NOT NULL,
            semester TEXT NOT NULL,
            details TEXT NOT NULL,
            req_date TEXT NOT NULL
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS reading_progress (
            user_key TEXT PRIMARY KEY,
            item_type TEXT NOT NULL,
            item_title TEXT NOT NULL,
            page_num INTEGER NOT NULL,
            updated_at TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def hash_pw(password):
    return hashlib.sha256(password.encode()).hexdigest()

def register_user(full_name, username, password, semester):
    try:
        conn = sqlite3.connect("elibrary.db")
        c = conn.cursor()
        c.execute("INSERT INTO users (full_name, username, password_hash, semester) VALUES (?, ?, ?, ?)",
                  (full_name, username.lower().strip(), hash_pw(password), semester))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False

def verify_user(username, password):
    conn = sqlite3.connect("elibrary.db")
    c = conn.cursor()
    c.execute("SELECT full_name, semester FROM users WHERE username = ? AND password_hash = ?",
              (username.lower().strip(), hash_pw(password)))
    user = c.fetchone()
    conn.close()
    return user

def save_reading_progress(user_key, item_type, item_title, page_num):
    conn = sqlite3.connect("elibrary.db")
    c = conn.cursor()
    c.execute('''
        INSERT OR REPLACE INTO reading_progress (user_key, item_type, item_title, page_num, updated_at)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_key, item_type, item_title, int(page_num), datetime.now().strftime("%d %b, %I:%M %p")))
    conn.commit()
    conn.close()

def get_reading_progress(user_key):
    conn = sqlite3.connect("elibrary.db")
    c = conn.cursor()
    c.execute("SELECT item_type, item_title, page_num, updated_at FROM reading_progress WHERE user_key = ?", (user_key,))
    row = c.fetchone()
    conn.close()
    return row
def add_resource(title, subject, semester, doc_type, uploaded_by, file_path):
    conn = sqlite3.connect("elibrary.db")
    c = conn.cursor()
    c.execute('''
        INSERT INTO resources (title, subject, semester, doc_type, uploaded_by, file_path, upload_date)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (title, subject, semester, doc_type, uploaded_by, file_path, datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit()
    conn.close()

def get_resources(search_query="", sem_filter="All", type_filter="All"):
    conn = sqlite3.connect("elibrary.db")
    c = conn.cursor()
    query = "SELECT * FROM resources WHERE 1=1"
    params = []
    if search_query:
        query += " AND (title LIKE ? OR subject LIKE ?)"
        params.extend([f"%{search_query}%", f"%{search_query}%"])
    if sem_filter != "All":
        query += " AND semester = ?"
        params.append(sem_filter)
    if type_filter != "All":
        query += " AND doc_type = ?"
        params.append(type_filter)
    query += " ORDER BY id DESC"
    c.execute(query, params)
    rows = c.fetchall()
    conn.close()
    return rows

def delete_resource(res_id, file_path):
    conn = sqlite3.connect("elibrary.db")
    c = conn.cursor()
    c.execute("DELETE FROM resources WHERE id = ?", (res_id,))
    conn.commit()
    conn.close()
    if os.path.exists(file_path):
        os.remove(file_path)

def add_request(student_name, subject, semester, details):
    conn = sqlite3.connect("elibrary.db")
    c = conn.cursor()
    c.execute("INSERT INTO requests (student_name, subject, semester, details, req_date) VALUES (?, ?, ?, ?, ?)",
              (student_name, subject, semester, details, datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit()
    conn.close()

def get_requests():
    conn = sqlite3.connect("elibrary.db")
    c = conn.cursor()
    c.execute("SELECT * FROM requests ORDER BY id DESC")
    rows = c.fetchall()
    conn.close()
    return rows

def delete_request(req_id):
    conn = sqlite3.connect("elibrary.db")
    c = conn.cursor()
    c.execute("DELETE FROM requests WHERE id = ?", (req_id,))
    conn.commit()
    conn.close()

def display_pdf_inline(file_path, start_page=1):
    with open(file_path, "rb") as f:
        base64_pdf = base64.b64encode(f.read()).decode("utf-8")
    pdf_display = f'<iframe src="data:application/pdf;base64,{base64_pdf}#page={start_page}" width="100%" height="520" type="application/pdf"></iframe>'
    st.markdown(pdf_display, unsafe_allow_html=True)

init_db()

CURATED_EBOOKS = [
    {
        "title": "Foundations of Data Science & Data Mining",
        "author": "A. Blum, J. Hopcroft & R. Kannan",
        "category": "5th Sem Subjects",
        "pages": "414 Pages",
        "emoji": "📊",
        "summary": "Complete textbook on KDD, Apriori association rules, K-Means clustering, SVD, and data warehousing.",
        "pdf_link": "https://cornell.edu",
        "notes": "- **KDD Steps:** Cleaning → Integration → Selection → Transformation → Mining → Evaluation.\n- **Apriori:** Uses Support & Confidence thresholds to find frequent itemsets."
    },
    {
        "title": "Introduction to Computer Graphics",
        "author": "David J. Eck (HWS Colleges)",
        "category": "5th Sem Subjects",
        "pages": "460 Pages",
        "emoji": "🎨",
        "summary": "Covers DDA & Bresenham algorithms, 2D/3D matrix transformations, clipping, OpenGL, and ray tracing.",
        "pdf_link": "https://hws.edu",
        "notes": "- **DDA vs Bresenham:** Bresenham uses pure integer arithmetic, avoiding slow floating-point rounding.\n- **Cohen-Sutherland:** Uses 4-bit region codes (TBRL)."
    },
    {
        "title": "Think Python: How to Think Like a Computer Scientist",
        "author": "Allen B. Downey",
        "category": "Programming",
        "pages": "292 Pages",
        "emoji": "🐍",
        "summary": "Master Python functions, recursion, lists, dictionaries, tuples, file handling, and object-oriented design.",
        "pdf_link": "https://greenteapress.com",
        "notes": "- **Lists vs Tuples:** Lists `[]` are mutable; Tuples `()` are immutable and faster.\n- **Dictionaries:** Key-value hash tables with O(1) average lookup."
    },
    {
        "title": "The C Programming Language & Systems Guide",
        "author": "Mike Banahan & Declan Brady",
        "category": "Programming",
        "pages": "265 Pages",
        "emoji": "💻",
        "summary": "Deep dive into C pointers, memory allocation (malloc/calloc), structures, unions, and file streams.",
        "pdf_link": "https://gbdirect.co.uk",
        "notes": "- **Pointers:** Store memory addresses (`int *p = &a;`).\n- **Dynamic Memory:** `malloc()` allocates raw bytes; `calloc()` initializes to zero."
    },
    {
        "title": "Think Java & Object-Oriented Programming",
        "author": "Allen B. Downey & Chris Mayfield",
        "category": "Programming",
        "pages": "318 Pages",
        "emoji": "☕",
        "summary": "Covers Java classes, inheritance, polymorphism, interfaces, exception handling, and data structures.",
        "pdf_link": "https://greenteapress.com",
        "notes": "- **4 Pillars of OOP:** Encapsulation, Abstraction, Inheritance, Polymorphism.\n- **JVM:** Compiles bytecode into platform-independent execution."
    },
    {
        "title": "Database Design & SQL Complete Textbook",
        "author": "Adrienne Watt (BCcampus)",
        "category": "Database & OS",
        "pages": "345 Pages",
        "emoji": "🗄️",
        "summary": "Covers ER diagrams, relational algebra, functional dependencies, 1NF–BCNF normalization, SQL joins, and transactions.",
        "pdf_link": "https://opentextbc.ca",
        "notes": "- **3NF Rule:** Must be in 2NF with no transitive dependency (`A -> B -> C`).\n- **ACID:** Atomicity, Consistency, Isolation, Durability."
    },
    {
        "title": "Operating Systems: Three Easy Pieces",
        "author": "Remzi & Andrea Arpaci-Dusseau",
        "category": "Database & OS",
        "pages": "712 Pages",
        "emoji": "⚙️",
        "summary": "Industry-standard OS book covering CPU scheduling, deadlocks, virtual memory, paging, and concurrency.",
        "pdf_link": "https://wisc.edu",
        "notes": "- **Deadlock Conditions:** Mutual Exclusion, Hold & Wait, No Preemption, Circular Wait.\n- **Scheduling:** FCFS, SJF, Round Robin."
    },
    {
        "title": "Eloquent JavaScript & Modern Web Dev",
        "author": "Marijn Haverbeke",
        "category": "Web Development",
        "pages": "472 Pages",
        "emoji": "🌐",
        "summary": "Complete guide to HTML5, CSS3, DOM manipulation, events, asynchronous JavaScript, and Node.js.",
        "pdf_link": "https://eloquentjavascript.net",
        "notes": "- **DOM:** Document Object Model lets JS dynamically update HTML/CSS.\n- **Async/Await:** Simplifies handling Promises and API calls."
    }
]
if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None
if "logged_in_sem" not in st.session_state:
    st.session_state.logged_in_sem = "5th Sem"
if "nav_menu" not in st.session_state:
    st.session_state.nav_menu = "🏠 Reading Hall & Notes"
if "active_resume" not in st.session_state:
    st.session_state.active_resume = None

is_authenticated = st.session_state.logged_in_user is not None
current_reader_key = st.session_state.logged_in_user if is_authenticated else "guest_reader"

with st.sidebar:
    st.markdown(f"<div style='text-align:center;'>{LIBRARY_SVG}</div>", unsafe_allow_html=True)
    st.markdown("<h2 style='text-align:center;'>🏛️ Grand BCA Library</h2>", unsafe_allow_html=True)

    if is_authenticated:
        st.success(f"👤 Logged in: **{st.session_state.logged_in_user}** ({st.session_state.logged_in_sem})")
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.logged_in_user = None
            st.rerun()
    else:
        st.warning("🔒 **Guest Mode** (Login to unlock PDFs & E-Books)")

    st.divider()
    nav_options = [
        "🏠 Reading Hall & Notes",
        "📕 Free E-Books Shelf",
        "⬆️ Upload Notes / Papers",
        "📝 Request Missing Notes",
        "🔐 Student Login / Register",
        "🛠️ Librarian Admin Panel"
    ]
    menu = st.radio("📚 Library Sections", nav_options, key="nav_menu")

    st.markdown(f"""
        <div class="quote-card">
            <b>✨ Daily Library Quote ({datetime.now().strftime('%d %b')}):</b><br>
            "{TODAY_QUOTE}"
        </div>
    """, unsafe_allow_html=True)

if menu != "🛠️ Librarian Admin Panel":
    st.markdown(f"""
        <div class="library-banner">
            <div>
                <h1>🏛️ BCA Central Digital Library</h1>
                <p>A quiet, organized sanctuary for semester notes, past papers, live PDF reading & CS textbooks.</p>
            </div>
            <div>{LIBRARY_SVG}</div>
        </div>
    """, unsafe_allow_html=True)

    if is_authenticated:
        saved_prog = get_reading_progress(current_reader_key)
        if saved_prog:
            p_type, p_title, p_page, p_time = saved_prog
            with st.container(border=True):
                rc1, rc2 = st.columns([4, 1])
                rc1.markdown(f"🔖 **Continue Reading Where You Left Off:** `{p_title}` — **Page {p_page}** *(Saved: {p_time})*")
                if rc2.button("▶️ Resume Now", key="resume_top_btn", use_container_width=True):
                    st.session_state.active_resume = (p_type, p_title, p_page)
                    if p_type == "ebook" and menu != "📕 Free E-Books Shelf":
                        st.session_state.nav_menu = "📕 Free E-Books Shelf"
                        st.rerun()
                    elif p_type == "note" and menu != "🏠 Reading Hall & Notes":
                        st.session_state.nav_menu = "🏠 Reading Hall & Notes"
                        st.rerun()
    else:
        st.info("🔐 **Member Access Notice:** You are browsing as a Guest. Please **Login or Register** your Student Library Card to unlock PDF reading and E-Book downloads.")

if menu == "🏠 Reading Hall & Notes":
    all_docs = get_resources()

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("📄 Library Notes", len(all_docs))
    m2.metric("📕 Reference Books", len(CURATED_EBOOKS))
    m3.metric("🎯 Subjects Covered", len(set(row[2] for row in all_docs)) if all_docs else 4)
    m4.metric("📝 Pending Requests", len(get_requests()))

    if all_docs:
        with st.expander("📊 View Semester-Wise Library Analytics Chart", expanded=False):
            df = pd.DataFrame(all_docs, columns=["ID", "Title", "Subject", "Semester", "Type", "UploadedBy", "Path", "Date"])
            st.bar_chart(df["Semester"].value_counts())

    st.subheader("🔍 Search Catalog (Notes, Lab Files & Past Papers)")
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        search_query = st.text_input("Search by Title or Subject", placeholder="e.g., Data Mining, Computer Graphics...")
    with col2:
        sem_filter = st.selectbox("Semester", ["All", "1st Sem", "2nd Sem", "3rd Sem", "4th Sem", "5th Sem", "6th Sem"])
    with col3:
        type_filter = st.selectbox("Material Type", ["All", "Lecture Notes", "Previous Year Paper", "Practical File", "E-Book"])

    results = get_resources(search_query, sem_filter, type_filter)

    if not results:
        st.info("📖 No uploaded notes match this filter yet. Use **'⬆️ Upload Notes / Papers'** to add your PDFs, or visit **'📕 Free E-Books Shelf'**!")
    else:
        for row in results:
            res_id, title, subject, semester, doc_type, uploaded_by, file_path, upload_date = row
            is_resumed_item = bool(
                st.session_state.active_resume
                and st.session_state.active_resume[0] == "note"
                and st.session_state.active_resume[1] == title
            )
            default_pg = st.session_state.active_resume[2] if is_resumed_item else 1

            with st.container(border=True):
                c1, c2 = st.columns([4, 1])
                with c1:
                    st.markdown(f"### 📘 {title}")
                    st.markdown(
                        f"<span class='badge'>{subject}</span>"
                        f"<span class='badge'>{semester}</span>"
                        f"<span class='badge'>{doc_type}</span>",
                        unsafe_allow_html=True
                    )
                    st.caption(f"✍️ Contributed by **{uploaded_by}** • 🕒 {upload_date}")
                with c2:
                    if not is_authenticated:
                        if st.button("🔒 Login to Download", key=f"lock_dl_{res_id}", use_container_width=True):
                            st.session_state.nav_menu = "🔐 Student Login / Register"
                            st.rerun()
                    elif os.path.exists(file_path):
                        with open(file_path, "rb") as f:
                            st.download_button(
                                label="⬇️ Download File",
                                data=f,
                                file_name=os.path.basename(file_path),
                                mime="application/octet-stream",
                                key=f"dl_{res_id}",
                                use_container_width=True
                            )
                    else:
                        st.error("File missing")

                if os.path.exists(file_path) and file_path.lower().endswith(".pdf"):
                    if not is_authenticated:
                        st.caption("🔒 *In-App PDF Reader is locked for guests. Sign in with your Student ID to read online.*")
                    else:
                        with st.expander(f"👁️ Read PDF Inside Library (Starts at Page {default_pg})", expanded=bool(is_resumed_item)):
                            bc1, bc2 = st.columns([2, 1])
                            pg_num = bc1.number_input("Page Number to Bookmark", min_value=1, value=default_pg, key=f"pg_note_{res_id}")
                            if bc2.button("🔖 Save My Place", key=f"save_note_{res_id}", use_container_width=True):
                                save_reading_progress(current_reader_key, "note", title, pg_num)
                                st.success(f"Saved at Page {pg_num}!")
                            display_pdf_inline(file_path, start_page=pg_num)
elif menu == "📕 Free E-Books Shelf":
    st.subheader("📚 Academic Reference Books Shelf (Members-Only Access)")
    st.write("Registered students can open complete textbooks at their bookmarked page and review quick exam notes.")

    cat_filter = st.selectbox(
        "Filter by Subject Shelf",
        ["All", "5th Sem Subjects", "Programming", "Database & OS", "Web Development"]
    )
    filtered_books = [b for b in CURATED_EBOOKS if cat_filter == "All" or b["category"] == cat_filter]

    for i in range(0, len(filtered_books), 2):
        cols = st.columns(2)
        for j in range(2):
            if i + j < len(filtered_books):
                book = filtered_books[i + j]
                is_resumed_book = bool(
                    st.session_state.active_resume
                    and st.session_state.active_resume[0] == "ebook"
                    and st.session_state.active_resume[1] == book["title"]
                )
                book_pg = st.session_state.active_resume[2] if is_resumed_book else 1

                with cols[j]:
                    with st.container(border=True):
                        if is_resumed_book and is_authenticated:
                            st.success(f"📍 Resumed here at Page {book_pg}")
                        st.markdown(f"### {book['emoji']} {book['title']}")
                        st.markdown(
                            f"<span class='badge'>{book['category']}</span>"
                            f"<span class='badge'>📄 {book['pages']}</span>",
                            unsafe_allow_html=True
                        )
                        st.write(f"**Author:** {book['author']}")
                        st.write(book['summary'])

                        if not is_authenticated:
                            st.warning("🔒 Locked for Guests — Register or Login to read this E-Book.")
                            if st.button("🔑 Login / Register to Unlock", key=f"eb_lock_{i}_{j}", use_container_width=True):
                                st.session_state.nav_menu = "🔐 Student Login / Register"
                                st.rerun()
                        else:
                            b_c1, b_c2 = st.columns([1, 1])
                            saved_pg_input = b_c1.number_input("Bookmark Page #", min_value=1, value=book_pg, key=f"eb_pg_{i}_{j}")
                            if b_c2.button("🔖 Save Page", key=f"eb_save_{i}_{j}", use_container_width=True):
                                save_reading_progress(current_reader_key, "ebook", book["title"], saved_pg_input)
                                st.toast(f"Bookmarked '{book['title']}' at Page {saved_pg_input}!")

                            target_url = f"{book['pdf_link']}#page={saved_pg_input}" if book["pdf_link"].endswith(".pdf") else book["pdf_link"]
                            st.link_button(f"📕 Open Full PDF (Page {saved_pg_input})", target_url, use_container_width=True)
                            with st.expander("📖 Quick Exam Revision Notes", expanded=bool(is_resumed_book)):
                                st.markdown(book["notes"])
elif menu == "⬆️ Upload Notes / Papers":
    st.subheader("⬆️ Deposit Notes or Past Papers into Library")
    default_name = st.session_state.logged_in_user if st.session_state.logged_in_user else ""
    default_sem_idx = ["1st Sem", "2nd Sem", "3rd Sem", "4th Sem", "5th Sem", "6th Sem"].index(st.session_state.logged_in_sem)

    with st.form("upload_form", clear_on_submit=True):
        title = st.text_input("Document Title *", placeholder="e.g., Unit 1 - Data Mining & Apriori Notes")
        col1, col2 = st.columns(2)
        with col1:
            subject = st.text_input("Subject Name *", placeholder="e.g., Data Mining & Warehousing")
            semester = st.selectbox("Semester *", ["1st Sem", "2nd Sem", "3rd Sem", "4th Sem", "5th Sem", "6th Sem"], index=default_sem_idx)
        with col2:
            doc_type = st.selectbox("Material Type *", ["Lecture Notes", "Previous Year Paper", "Practical File", "E-Book"])
            uploaded_by = st.text_input("Contributor Name *", value=default_name, placeholder="Enter your name")

        uploaded_file = st.file_uploader("Select File (PDF, DOCX, TXT, PPTX) *", type=["pdf", "docx", "txt", "pptx"])
        submitted = st.form_submit_button("📥 Add to Library Catalog", use_container_width=True)

        if submitted:
            if not title or not subject or not uploaded_by or not uploaded_file:
                st.warning("⚠️ Please complete all fields and attach a file.")
            else:
                timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                safe_filename = f"{timestamp}_{uploaded_file.name}"
                file_path = os.path.join(UPLOAD_DIR, safe_filename)
                with open(file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                add_resource(title, subject, semester, doc_type, uploaded_by, file_path)
                st.balloons()
                st.success(f"✅ '{title}' has been cataloged in the library!")

elif menu == "📝 Request Missing Notes":
    st.subheader("📝 Student Book & Notes Request Desk")
    st.write("Can't find notes or a previous year paper for a topic? Submit a request to the librarian.")

    with st.form("req_form", clear_on_submit=True):
        r_name = st.text_input("Your Name *", value=st.session_state.logged_in_user or "")
        c1, c2 = st.columns(2)
        with c1:
            r_sub = st.text_input("Subject Needed *", placeholder="e.g., Computer Graphics")
        with c2:
            r_sem = st.selectbox("Semester", ["1st Sem", "2nd Sem", "3rd Sem", "4th Sem", "5th Sem", "6th Sem"], index=4)
        r_det = st.text_area("Topic / Paper Details *", placeholder="e.g., Need 2024 solved question paper or Midpoint Circle lab code")
        if st.form_submit_button("📨 Submit Request", use_container_width=True):
            if r_name and r_sub and r_det:
                add_request(r_name, r_sub, r_sem, r_det)
                st.success("✅ Your request has been logged on the Librarian's desk!")
            else:
                st.warning("⚠️ Please fill in all required fields.")

    st.divider()
    st.subheader("📋 Recent Student Requests")
    reqs = get_requests()
    if not reqs:
        st.info("No pending requests right now.")
    else:
        for rq in reqs:
            with st.container(border=True):
                st.write(f"**{rq[2]} ({rq[3]})** — Requested by *{rq[1]}* on {rq[5]}")
                st.caption(rq[4])

elif menu == "🔐 Student Login / Register":
    st.subheader("🔐 Student Library Card (Login & Registration)")
    tab1, tab2 = st.tabs(["🔑 Student Login", "🆕 Create Library Account"])

    with tab1:
        with st.form("login_form"):
            l_user = st.text_input("Username")
            l_pass = st.text_input("Password", type="password")
            if st.form_submit_button("Login to Library", use_container_width=True):
                user_data = verify_user(l_user, l_pass)
                if user_data:
                    st.session_state.logged_in_user = user_data[0]
                    st.session_state.logged_in_sem = user_data[1]
                    st.success(f"🎉 Welcome back, {user_data[0]}!")
                    st.rerun()
                else:
                    st.error("❌ Invalid username or password.")

    with tab2:
        with st.form("reg_form", clear_on_submit=True):
            reg_name = st.text_input("Full Name *", placeholder="e.g., Ananya Sharma")
            reg_user = st.text_input("Choose Username *", placeholder="e.g., ananya_bca")
            reg_sem = st.selectbox("Current Semester", ["1st Sem", "2nd Sem", "3rd Sem", "4th Sem", "5th Sem", "6th Sem"], index=4)
            reg_pass = st.text_input("Create Password *", type="password")
            if st.form_submit_button("Register Student Card", use_container_width=True):
                if reg_name and reg_user and reg_pass:
                    if register_user(reg_name, reg_user, reg_pass, reg_sem):
                        st.success("✅ Account created! Switch to the 'Student Login' tab to sign in.")
                    else:
                        st.error("⚠️ Username already exists. Please choose another.")
                else:
                    st.warning("⚠️ Please fill in all fields.")

elif menu == "🛠️ Librarian Admin Panel":
    st.subheader("🛠️ Chief Librarian Moderation Desk")
    admin_pass = st.text_input("Enter Librarian Password", type="password")

    if admin_pass == "aditya@2003":
        st.success("🔓 Librarian Access Granted")
        st.markdown("### 📂 Manage Uploaded Files")
        all_docs = get_resources()
        if not all_docs:
            st.info("No uploaded documents.")
        else:
            for row in all_docs:
                res_id, title, subject, semester, doc_type, uploaded_by, file_path, upload_date = row
                with st.container(border=True):
                    c1, c2 = st.columns([4, 1])
                    c1.write(f"**#{res_id} — {title}** ({subject} • {semester}) | By {uploaded_by}")
                    if c2.button("🗑️ Remove", key=f"del_{res_id}", use_container_width=True):
                        delete_resource(res_id, file_path)
                        st.rerun()

        st.markdown("### 📝 Manage Student Requests")
        all_reqs = get_requests()
        if not all_reqs:
            st.info("No pending requests.")
        else:
            for rq in all_reqs:
                with st.container(border=True):
                    c1, c2 = st.columns([4, 1])
                    c1.write(f"**#{rq[0]} — {rq[2]} ({rq[3]})**: {rq[4]} *(by {rq[1]})*")
                    if c2.button("✅ Mark Resolved", key=f"req_{rq[0]}", use_container_width=True):
                        delete_request(rq[0])
                        st.rerun()
    elif admin_pass:
        st.error("❌ Incorrect Librarian password.")
