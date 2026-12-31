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

st.markdown(
    "<style>"
    "#MainMenu {visibility: hidden;}"
    "footer {visibility: hidden;}"
    "[data-testid='stToolbarActions'] {display: none !important;}"
    "[data-testid='stSidebarCollapsedControl'] {visibility: visible !important; display: block !important;}"
       "[class*='viewerBadge'] {display: none !important;}"
    "[data-testid='manage-app-button'] {display: none !important;}"
    ".stAppDeployButton {display: none !important;}"
    "iframe[title='streamlit_badge'] {display: none !important;}"
   ".library-banner {"
    "  background: linear-gradient(135deg, #3e2723 0%, #5d4037 50%, #795548 100%);"
    "  border: 2px solid #d4af37; padding: 1.8rem 2.2rem; border-radius: 18px;"
    "  color: #fff8e7 !important; margin-bottom: 1.5rem;"
    "  box-shadow: 0 10px 28px rgba(62, 39, 35, 0.35);"
    "  display: flex; align-items: center; justify-content: space-between;"
    "}"
    ".library-banner h1 {color: #ffdf73 !important; margin-bottom: 0.35rem; font-size: 2.1rem; font-family: 'Georgia', serif;}"
    ".library-banner p {color: #f5ebd6 !important; font-size: 1.02rem; margin: 0;}"
    "[data-testid='stVerticalBlockBorderWrapper'] {border-radius: 14px !important; border: 1px solid rgba(212, 175, 55, 0.45) !important;}"
    ".badge {display: inline-block; padding: 0.24rem 0.7rem; font-size: 0.78rem; font-weight: 600; border-radius: 20px; background-color: #5d4037; color: #ffdf73 !important; border: 1px solid #d4af37; margin-right: 6px; margin-bottom: 4px;}"
    ".quote-card {background: linear-gradient(135deg, #4e342e, #3e2723); border-left: 4px solid #ffdf73; padding: 1rem; border-radius: 12px; color: #fff8e7 !important; font-size: 0.88rem; margin-top: 1rem;}"
    ".quote-card b {color: #ffdf73 !important;}"
    "</style>",
    unsafe_allow_html=True
)

LIBRARY_SVG = (
    '<svg width="115" height="115" viewBox="0 0 120 120" xmlns="http://w3.org">'
    '<rect x="12" y="18" width="96" height="86" rx="10" fill="#2c1810" stroke="#d4af37" stroke-width="3"/>'
    '<rect x="18" y="54" width="84" height="5" fill="#8d6e63"/>'
    '<rect x="18" y="92" width="84" height="5" fill="#8d6e63"/>'
    '<rect x="24" y="26" width="10" height="28" rx="2" fill="#e53935"/>'
    '<rect x="36" y="24" width="12" height="30" rx="2" fill="#1e88e5"/>'
    '<rect x="50" y="28" width="9" height="26" rx="2" fill="#fdd835"/>'
    '<polygon points="62,54 71,26 80,29 71,54" fill="#43a047"/>'
    '<rect x="84" y="25" width="12" height="29" rx="2" fill="#8e24aa"/>'
    '<rect x="24" y="64" width="13" height="28" rx="2" fill="#fb8c00"/>'
    '<rect x="39" y="62" width="10" height="30" rx="2" fill="#00acc1"/>'
    '<rect x="51" y="66" width="11" height="26" rx="2" fill="#d81b60"/>'
    '<rect x="66" y="63" width="12" height="29" rx="2" fill="#5e35b1"/>'
    '<rect x="80" y="65" width="14" height="27" rx="2" fill="#00897b"/>'
    '</svg>'
)

UPLOAD_DIR = "uploaded_notes"
os.makedirs(UPLOAD_DIR, exist_ok=True)

DAILY_QUOTES = [
    "Success is the sum of small efforts, repeated day in and day out. — Robert Collier",
    "Code is like humor. When you have to explain it, it is bad. Keep practicing! — Cory House",
    "The secret of getting ahead is getting started. — Mark Twain",
    "Don't watch the clock; do what it does. Keep going. — Sam Levenson",
    "Every expert programmer was once a beginner who refused to quit.",
    "Push yourself, because no one else is going to do it for you.",
    "Great things never come from comfort zones. Master one unit today!"
]
TODAY_QUOTE = DAILY_QUOTES[datetime.now().timetuple().tm_yday % len(DAILY_QUOTES)]
def init_db():
    conn = sqlite3.connect("elibrary.db")
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, semester TEXT NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS resources (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, subject TEXT NOT NULL, semester TEXT NOT NULL, doc_type TEXT NOT NULL, uploaded_by TEXT NOT NULL, file_path TEXT NOT NULL, upload_date TEXT NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS requests (id INTEGER PRIMARY KEY AUTOINCREMENT, student_name TEXT NOT NULL, subject TEXT NOT NULL, semester TEXT NOT NULL, details TEXT NOT NULL, req_date TEXT NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS reading_progress (user_key TEXT PRIMARY KEY, item_type TEXT NOT NULL, item_title TEXT NOT NULL, page_num INTEGER NOT NULL, updated_at TEXT NOT NULL)")
    conn.commit()
    conn.close()

def hash_pw(password):
    return hashlib.sha256(password.encode()).hexdigest()

def register_user(full_name, username, password, semester):
    try:
        conn = sqlite3.connect("elibrary.db")
        c = conn.cursor()
        c.execute("INSERT INTO users (full_name, username, password_hash, semester) VALUES (?, ?, ?, ?)", (full_name, username.lower().strip(), hash_pw(password), semester))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False

def verify_user(username, password):
    conn = sqlite3.connect("elibrary.db")
    c = conn.cursor()
    c.execute("SELECT full_name, semester FROM users WHERE username = ? AND password_hash = ?", (username.lower().strip(), hash_pw(password)))
    user = c.fetchone()
    conn.close()
    return user

def save_reading_progress(user_key, item_type, item_title, page_num):
    conn = sqlite3.connect("elibrary.db")
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO reading_progress (user_key, item_type, item_title, page_num, updated_at) VALUES (?, ?, ?, ?, ?)", (user_key, item_type, item_title, int(page_num), datetime.now().strftime("%d %b, %I:%M %p")))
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
    c.execute("INSERT INTO resources (title, subject, semester, doc_type, uploaded_by, file_path, upload_date) VALUES (?, ?, ?, ?, ?, ?, ?)", (title, subject, semester, doc_type, uploaded_by, file_path, datetime.now().strftime("%Y-%m-%d %H:%M")))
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
    c.execute("INSERT INTO requests (student_name, subject, semester, details, req_date) VALUES (?, ?, ?, ?, ?)", (student_name, subject, semester, details, datetime.now().strftime("%Y-%m-%d %H:%M")))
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

import fitz

def display_pdf_inline(file_path, start_page=1):
    try:
        doc = fitz.open(file_path)
        total_pages = len(doc)
        safe_page = max(1, min(int(start_page), total_pages))
        st.caption(f"📄 Showing Page **{safe_page}** of **{total_pages}**")
        page = doc.load_page(safe_page - 1)
        pix = page.get_pixmap(dpi=150)
        st.image(pix.tobytes("png"), use_container_width=True)
        doc.close()
    except Exception as e:
        st.error(f"Could not render PDF preview: {e}")

init_db()
DM_BOOK_TEXT = (
    "### Unit 1: Data Warehousing Fundamentals, ETL & Three-Tier Architecture\n\n"
    "#### 1.1 Definition & Core Characteristics (Bill Inmon)\n"
    "A **Data Warehouse (DW)** is a centralized, integrated repository of historical data collected from multiple heterogeneous sources to support strategic decision-making, reporting, and Business Intelligence (BI).\n"
    "- **Subject-Oriented:** Organized around major enterprise subjects (Customers, Products, Sales, Inventory) rather than day-to-day operational processes.\n"
    "- **Integrated:** Merges multiple disparate sources (relational databases, ERP logs, flat files) into consistent naming conventions, encoding standards, and measurement units.\n"
    "- **Time-Variant:** Stores historical data over a 5 to 10 year horizon for trend analysis, comparisons, and forecasting.\n"
    "- **Non-Volatile:** Once loaded into the warehouse, data is physically separate from operational databases and is read-only (no real-time updates or deletes).\n\n"
    "#### 1.2 Operational Database (OLTP) vs. Data Warehouse (OLAP)\n"
    "- **OLTP (Online Transaction Processing):** Manages day-to-day business operations (banking ATMs, retail POS). Uses normalized 3NF tables, handles thousands of short read/write queries, and stores current detailed data.\n"
    "- **OLAP (Online Analytical Processing):** Supports complex analytical queries for managers and analysts. Uses denormalized Star/Snowflake schemas, handles read-heavy aggregations, and stores historical summarized data.\n\n"
    "#### 1.3 ETL Process (Extract, Transform, Load) & Three-Tier Architecture\n"
    "- **Extract:** Gathers raw data from heterogeneous operational sources (MySQL, Oracle, CSVs, APIs).\n"
    "- **Transform:** Cleans missing values, standardizes formats/currencies, and calculates derived summary metrics.\n"
    "- **Load:** Writes transformed data into warehouse tables via Initial Load, Incremental Load, or Full Refresh.\n"
    "- **Three-Tier Architecture:**\n"
    "  1. **Bottom Tier (DW Server):** Relational database engine fed by ETL utilities plus a **Metadata Repository** (storing table schemas, lineage, and refresh schedules).\n"
    "  2. **Middle Tier (OLAP Server):** Implemented via **ROLAP** (Relational OLAP translating queries to SQL), **MOLAP** (Multidimensional OLAP using optimized array cubes), or **HOLAP** (Hybrid OLAP).\n"
    "  3. **Top Tier (Front-End Client):** Executive dashboards, ad-hoc query builders, and data mining tools.\n\n"
    "---\n\n"
    "### Unit 2: Multidimensional Data Modeling & OLAP Operations\n\n"
    "#### 2.1 Fact Tables, Dimension Tables & Warehouse Schemas\n"
    "- **Fact Table:** Central table in a dimensional model storing quantitative numeric measures (`sales_amount`, `units_sold`, `profit`) along with Foreign Keys to every connected dimension.\n"
    "- **Dimension Table:** Surrounding tables storing descriptive textual context (`Dim_Time`, `Dim_Product`, `Dim_Branch`, `Dim_Location`).\n"
    "- **Star Schema:** One large central Fact Table connected directly to denormalized Dimension Tables. Offers simple queries, fewer joins, and fast execution.\n"
    "- **Snowflake Schema:** A variant of the Star Schema where dimension tables are normalized into sub-dimension tables to save storage space (requires more SQL joins).\n"
    "- **Fact Constellation (Galaxy Schema):** Multiple Fact Tables sharing common Dimension Tables (e.g., `Fact_Sales` and `Fact_Shipping` sharing `Dim_Time` and `Dim_Item`).\n\n"
    "#### 2.2 Core OLAP Cube Operations\n"
    "1. **Roll-Up (Drill-Up):** Aggregates data by climbing up a concept hierarchy (`Street -> City -> State -> Country`) or eliminating a dimension.\n"
    "2. **Drill-Down (Roll-Down):** Reverse of Roll-Up; navigates from summarized high-level data down to granular details (`Year -> Quarter -> Month -> Day`).\n"
    "3. **Slice:** Selects a single fixed value for one dimension, creating a lower-dimensional sub-cube (e.g., `Quarter = 'Q1'`).\n"
    "4. **Dice:** Creates a sub-cube by applying filters across two or more dimensions simultaneously.\n"
    "5. **Pivot (Rotate):** Rotates the visual axes of the data cube to view metrics from an alternative cross-tab perspective.\n\n"
    "---\n\n"
    "### Unit 3: Knowledge Discovery in Databases (KDD) & Data Preprocessing\n\n"
    "#### 3.1 The 7 Sequential Steps of KDD\n"
    "1. **Data Cleaning:** Removes noise, detects outliers, fills missing values, and resolves inconsistencies.\n"
    "2. **Data Integration:** Combines data from multiple heterogeneous stores and resolves entity identification conflicts.\n"
    "3. **Data Selection:** Retrieves only task-relevant attributes and records needed for analysis.\n"
    "4. **Data Transformation:** Consolidates and converts data via smoothing, aggregation, generalization, and normalization.\n"
    "5. **Data Mining:** Applies intelligent statistical and machine learning algorithms to extract hidden patterns.\n"
    "6. **Pattern Evaluation:** Filters truly interesting patterns using objective measures (Support, Confidence, Lift).\n"
    "7. **Knowledge Presentation:** Visualizes discovered rules via charts, decision trees, and reports.\n\n"
    "#### 3.2 Data Cleaning, Smoothing & Normalization Formulas\n"
    "- **Missing Values:** Handled by ignoring tuples, filling global constants (`'Unknown'`), attribute mean/median, class-conditional mean, or regression prediction.\n"
    "- **Noisy Data Smoothing:** Uses **Binning** (equal-width or equal-frequency buckets smoothed by **Bin Means**, **Bin Medians**, or **Bin Boundaries**), **Regression**, and **Clustering**.\n"
    "- **Min-Max Normalization:** Linearly scales value `v` into `[new_min, new_max]` (usually `[0, 1]`): `v' = [(v - min) / (max - min)] * (new_max - new_min) + new_min`.\n"
    "- **Z-Score Normalization:** Scales values using mean and standard deviation: `v' = (v - mean) / std_dev`.\n"
    "- **Decimal Scaling:** Moves the decimal point by dividing by `10^j` so `max(|v'|) < 1`.\n"
    "- **Data Reduction:** Dimensionality reduction (**PCA**, Stepwise Attribute Subset Selection) and Numerosity reduction (Histograms, Clustering, Sampling).\n\n"
    "---\n\n"
)
DM_BOOK_TEXT += (
    "### Unit 4: Association Rule Mining & Classification Algorithms\n\n"
    "#### 4.1 Association Rule Mining (Market Basket Analysis)\n"
    "Discovers frequent itemsets and causal relationships (`X -> Y`) in large transaction logs:\n"
    "- **Support(X -> Y):** Probability `P(X U Y)` that a transaction contains both X and Y: `Count(X U Y) / Total Transactions`.\n"
    "- **Confidence(X -> Y):** Conditional probability `P(Y|X)` that a transaction containing X also contains Y: `Support(X U Y) / Support(X)`.\n"
    "- **Lift(X -> Y):** Measures correlation strength: `P(X U Y) / [P(X) * P(Y)]` (`Lift > 1` = positive correlation, `Lift = 1` = independent, `Lift < 1` = negative correlation).\n\n"
    "#### 4.2 Apriori Algorithm vs. FP-Growth Algorithm\n"
    "- **Apriori Algorithm:** Relies on the **Apriori Property (Anti-Monotonicity)**: *all non-empty subsets of a frequent itemset must also be frequent*. Uses iterative level-wise search:\n"
    "  1. **Join Step:** Generates candidate `k`-itemsets `C_k` by self-joining frequent `(k-1)`-itemsets `L_{k-1}`.\n"
    "  2. **Prune Step:** Removes any candidate having an infrequent `(k-1)`-subset before scanning the database.\n"
    "  - *Limitation:* Requires multiple full database scans and generates huge candidate sets when `min_support` is low.\n"
    "- **FP-Growth (Frequent Pattern Growth):** Compresses the transaction database into a compact prefix-tree (**FP-Tree**) in just 2 scans and mines frequent itemsets via recursive pattern-fragment growth without candidate generation.\n\n"
    "#### 4.3 Classification (Supervised Learning)\n"
    "Predicts discrete class labels for unseen records using a model trained on labeled data:\n"
    "- **Decision Tree Induction (ID3, C4.5, CART):** Builds a tree where internal nodes test attributes, branches represent outcomes, and leaf nodes assign class labels.\n"
    "  - **Information Gain (ID3):** Selects the attribute maximizing entropy reduction: `Info(D) = -sum(p_i * log2(p_i))`.\n"
    "  - **Gain Ratio (C4.5):** Normalizes Information Gain by `SplitInfo(A)` to remove bias toward multi-valued attributes.\n"
    "  - **Gini Index (CART):** Measures node impurity `1 - sum(p_i^2)` for binary splits.\n"
    "  - **Tree Pruning:** Pre-pruning and Post-pruning prevent **Overfitting** by removing noisy branches.\n"
    "- **Naive Bayes Classifier:** Statistical classifier based on **Bayes' Theorem**: `P(C_i | X) = [P(X | C_i) * P(C_i)] / P(X)`, assuming class-conditional independence.\n"
    "- **Evaluation Metrics:** Confusion Matrix (TP, TN, FP, FN), **Accuracy** `(TP+TN)/(TP+TN+FP+FN)`, **Precision** `TP/(TP+FP)`, **Recall** `TP/(TP+FN)`, and **F1-Score** `2*(P*R)/(P+R)`.\n\n"
    "---\n\n"
    "### Unit 5: Cluster Analysis, Outlier Detection & Real-World Applications\n\n"
    "#### 5.1 Cluster Analysis (Unsupervised Learning)\n"
    "Partitions unlabeled objects into groups (**clusters**) with **high intra-cluster similarity** and **low inter-cluster similarity** using **Euclidean Distance**, **Manhattan Distance**, or **Minkowski Distance**.\n\n"
    "#### 5.2 Partitioning, Hierarchical & Density-Based Clustering\n"
    "- **K-Means Algorithm:**\n"
    "  1. Randomly select `k` objects as initial cluster centroids.\n"
    "  2. Assign every point to its nearest centroid using Euclidean distance.\n"
    "  3. Recalculate the new mean (centroid) of each cluster.\n"
    "  4. Repeat Steps 2 & 3 until centroids converge.\n"
    "  - *Pros/Cons:* Fast `O(n*k*t)` complexity, but sensitive to initial centroids, outliers, and non-spherical shapes.\n"
    "- **K-Medoids (PAM):** Uses actual central objects (*medoids*) instead of means, making it resistant to extreme outliers.\n"
    "- **Hierarchical Clustering:** Builds a tree of clusters (**Dendrogram**) using **Agglomerative (AGNES — bottom-up merging)** or **Divisive (DIANA — top-down splitting)** with Single, Complete, or Average linkage.\n"
    "- **DBSCAN:** Density-based clustering using `Eps` radius and `MinPts` to classify **Core Points**, **Border Points**, and **Noise**—discovering arbitrary-shaped clusters.\n\n"
    "#### 5.3 Outlier Detection & Applications\n"
    "- **Outlier Types:** Global Outliers (point anomalies), Contextual Outliers (abnormal in a specific context), and Collective Outliers (abnormal sequences like DDoS packets).\n"
    "- **Applications:** Banking fraud detection, Retail market basket cross-selling, Healthcare diagnostics, **Web Mining** (Content, Structure, Usage), and Privacy-Preserving Data Mining."
)


CG_BOOK_TEXT = (
    "### Unit 1: Display Devices, Color Models & Scan Conversion\n\n"
    "#### 1.1 Introduction & Display Technologies\n"
    "Computer Graphics involves creating, storing, and manipulating visual images and models using computers.\n"
    "- **CRT (Cathode Ray Tube):** Focuses a high-velocity electron beam onto a phosphor-coated screen. Refresh rate (typically 60–120 Hz) prevents screen flicker.\n"
    "- **Raster Scan Display:** Electron beam sweeps across the screen horizontally row by row from top to bottom. Image definition is stored in a memory area called the **Frame Buffer (Refresh Buffer)**.\n"
    "  - *Bitmap:* 1 bit per pixel (black & white) | *Pixmap:* Multiple bits per pixel (e.g., 24-bit True Color RGB).\n"
    "- **Random Scan (Vector) Display:** Electron beam is directed only to the parts of the screen where a line is to be drawn; ideal for CAD and line drawings, but cannot render realistic shaded scenes.\n"
    "- **Flat Panel Displays:** **LCD** (Liquid Crystal Display—non-emissive, modulates polarized light) and **LED / OLED** (emissive, high contrast, low power).\n\n"
    "#### 1.2 Color Models\n"
    "- **RGB Model:** Additive color model (Red, Green, Blue) used in monitors and digital screens (`(0,0,0)` = Black, `(255,255,255)` = White).\n"
    "- **CMYK Model:** Subtractive color model (Cyan, Magenta, Yellow, Key/Black) used in color printing.\n"
    "- **HSV Model:** Hue (color type), Saturation (purity), and Value (brightness)—intuitive for artists and UI designers.\n\n"
    "---\n\n"
    "### Unit 2: Output Primitives — Line, Circle & Ellipse Algorithms\n\n"
    "#### 2.1 Line Drawing Algorithms\n"
    "1. **DDA (Digital Differential Analyzer) Algorithm:**\n"
    "   - Samples the line at unit intervals in one coordinate and calculates the corresponding integer values for the other coordinate.\n"
    "   - Calculates `dx = x2 - x1`, `dy = y2 - y1`, and `steps = max(|dx|, |dy|)`.\n"
    "   - `x_inc = dx / steps` and `y_inc = dy / steps`. At each step, plots `(round(x), round(y))`.\n"
    "   - *Limitation:* Relies on floating-point addition and `round()` operations, which are computationally slower and accumulate rounding drift on long lines.\n"
    "2. **Bresenham's Line Algorithm:**\n"
    "   - Accurate, efficient raster algorithm using **only incremental integer calculations** (no floating-point math or rounding).\n"
    "   - For slope `0 < m < 1`: Initial decision parameter `P_0 = 2*dy - dx`.\n"
    "   - At step `k`: If `P_k < 0`, plot `(x_k + 1, y_k)` and `P_{k+1} = P_k + 2*dy`. Otherwise plot `(x_k + 1, y_k + 1)` and `P_{k+1} = P_k + 2*dy - 2*dx`.\n\n"
    "#### 2.2 Circle & Ellipse Generation\n"
    "- **Midpoint Circle Algorithm:**\n"
    "  - Exploits **8-way symmetry** of a circle centered at `(0,0)`: calculating `(x, y)` automatically gives `(-x, y), (x, -y), (-x, -y), (y, x), (-y, x), (y, -x), (-y, -x)`.\n"
    "  - Starts at `(0, r)` with initial decision parameter `P_0 = 1 - r` (for integer radius).\n"
    "  - If `P_k < 0`, next pixel is `(x_k + 1, y_k)` and `P_{k+1} = P_k + 2*x_{k+1} + 1`. Otherwise next pixel is `(x_k + 1, y_k - 1)` and `P_{k+1} = P_k + 2*x_{k+1} + 1 - 2*y_{k+1}`.\n"
    "- **Midpoint Ellipse Algorithm:** Uses **4-way symmetry** and divides the first quadrant into two regions (Region 1 where slope `|m| < 1`, Region 2 where `|m| > 1`).\n"
    "- **Polygon Filling:** Scan-Line Polygon Fill (using Active Edge Table), **Boundary Fill**, and **Flood Fill** (4-connected and 8-connected approaches).\n\n"
    "---\n\n"
    "### Unit 3: 2D Geometric Transformations & Homogeneous Coordinates\n\n"
    "#### 3.1 Basic 2D Transformations\n"
    "- **Translation:** Rigid-body displacement moving point `(x, y)` by translation vector `(tx, ty)`:\n"
    "  `x' = x + tx`, `y' = y + ty`\n"
    "- **Scaling:** Alters object size relative to origin using scaling factors `(sx, sy)` (`sx = sy` = uniform scaling):\n"
    "  `x' = x * sx`, `y' = y * sy`\n"
    "- **Rotation:** Repositions an object along a circular path by counter-clockwise angle `theta`:\n"
    "  `x' = x * cos(theta) - y * sin(theta)`, `y' = x * sin(theta) + y * cos(theta)`\n"
    "- **Reflection & Shear:** Reflection mirrors across X-axis (`y' = -y`), Y-axis (`x' = -x`), or origin; Shear distorts shape along X (`x' = x + sh_x * y`) or Y axis.\n\n"
    "#### 3.2 Homogeneous Coordinates & Matrix Representation\n"
    "Representing 2D coordinates `(x, y)` as 3-element vectors `(x_h, y_h, h)` (`x = x_h/h, y = y_h/h`) allows **all transformations (including Translation) to be expressed as `3x3` matrix multiplications**, enabling fast composite transformation concatenation.\n\n"
    "---\n\n"
)
CG_BOOK_TEXT += (
    "### Unit 4: 2D Viewing Pipeline & Clipping Algorithms\n\n"
    "#### 4.1 Window-to-Viewport Transformation\n"
    "- **Window:** World-coordinate area selected for display (what is to be viewed).\n"
    "- **Viewport:** Area on a display device to which a window is mapped (where it is to be displayed).\n"
    "- **Viewing Transformation:** Maps world coordinates `(xw, yw)` to viewport device coordinates `(xv, yv)` while maintaining relative proportions.\n\n"
    "#### 4.2 Line Clipping Algorithms\n"
    "1. **Cohen-Sutherland Line Clipping:**\n"
    "   - Divides 2D space into 9 regions using a **4-bit Region Outcode (`TBRL` — Top, Bottom, Right, Left)**.\n"
    "   - Bit 1 (Left): `x < x_min` | Bit 2 (Right): `x > x_max` | Bit 3 (Bottom): `y < y_min` | Bit 4 (Top): `y > y_max`.\n"
    "   - **Trivial Accept:** Both endpoints have outcode `0000` (`Code1 OR Code2 == 0000`).\n"
    "   - **Trivial Reject:** Bitwise logical AND of both endpoint outcodes is non-zero (`Code1 AND Code2 != 0000`).\n"
    "   - **Partial Clipping:** Calculate intersection with clip boundary (`y = y_min + m*(x - x1)`) and repeat.\n"
    "2. **Liang-Barsky Line Clipping:**\n"
    "   - Uses parametric line equations (`x = x1 + u*dx`, `y = y1 + u*dy` for `0 <= u <= 1`) and inequality parameters `p_k, q_k`—faster than Cohen-Sutherland because it reduces intersection calculations.\n\n"
    "#### 4.3 Polygon Clipping (Sutherland-Hodgman)\n"
    "- Clips a polygon against all four window edges sequentially (**Left -> Right -> Bottom -> Top**), evaluating vertex pairs `(S, P)` under 4 cases (Inside-Inside, Inside-Outside, Outside-Outside, Outside-Inside) to emit clipped output vertices.\n\n"
    "---\n\n"
    "### Unit 5: 3D Graphics, Projections, Hidden Surfaces & Multimedia\n\n"
    "#### 5.1 3D Transformations & Projections\n"
    "- **3D Homogeneous Coordinates:** Uses `4x4` transformation matrices for 3D Translation, Scaling, and Rotation around X, Y, and Z axes.\n"
    "- **Parallel Projection:** Preserves relative proportions and parallel lines (used in engineering/CAD drawings); includes **Orthographic** and **Oblique** projections.\n"
    "- **Perspective Projection:** Converges parallel lines at a **Center of Projection (Vanishing Point)**, producing realistic depth foreshortening where distant objects appear smaller.\n\n"
    "#### 5.2 Visible Surface Detection & Illumination\n"
    "- **Back-Face Detection:** Object-space method checking surface normal vector `N` against viewing direction `V` (`V . N > 0` = back face, hidden).\n"
    "- **Z-Buffer (Depth-Buffer) Algorithm:** Image-space method storing both **Refresh Buffer** (color) and **Depth Buffer** (`z`-value) for every pixel `(x, y)`—rendering whichever polygon has the smallest depth `z` closest to the camera.\n"
    "- **Shading Models:** **Flat Shading** (single intensity per polygon), **Gouraud Shading** (interpolates vertex intensities), and **Phong Shading** (interpolates surface normals for realistic specular highlights).\n\n"
    "#### 5.3 Multimedia Fundamentals\n"
    "- **Multimedia Elements:** Integration of Text, Audio, Image, Animation, and Video.\n"
    "- **Compression Standards:** **Lossless** (Huffman Coding, LZW, PNG) vs. **Lossy** (JPEG using DCT for images, MPEG/H.264 for video, MP3 for audio)."
)


PY_BOOK_TEXT = (
    "### Unit 1: Python Fundamentals, Control Flow & Functions\n\n"
    "#### 1.1 Introduction & Core Features\n"
    "Python is a high-level, interpreted, dynamically typed, and multi-paradigm programming language created by Guido van Rossum.\n"
    "- **Key Features:** Simple English-like syntax, automatic memory management (garbage collection), extensive standard library, and cross-platform portability.\n"
    "- **Indentation Rule:** Python uses whitespace indentation (typically 4 spaces) instead of curly braces `{}` to define code blocks.\n"
    "- **Operators:** Arithmetic (`+`, `-`, `*`, `/`, `//` floor division, `%` modulus, `**` exponent), Comparison (`==`, `!=`, `<`, `>`), Logical (`and`, `or`, `not`), Membership (`in`, `not in`), and Identity (`is`, `is not`).\n\n"
    "#### 1.2 Control Flow & Functions\n"
    "- **Conditional Statements:** `if`, `elif`, `else` for multi-branch decision making.\n"
    "- **Loops:** `for item in sequence:` (iterates over ranges/collections) and `while condition:` (entry-controlled loop), supported by `break`, `continue`, and `pass`.\n"
    "- **Functions:** Defined using `def func_name(params):`. Supports positional arguments, default arguments, variable-length arguments (`*args`, `**kwargs`), and single-line anonymous **`lambda`** functions.\n\n"
    "---\n\n"
    "### Unit 2: Built-In Data Structures & String Manipulation\n\n"
    "#### 2.1 Core Data Structures Comparison\n"
    "1. **List (`[]`):** Ordered, mutable, allows duplicate elements (`marks = [85, 90, 78]`). Supports indexing, slicing (`marks[0:2]`), `.append()`, `.insert()`, `.pop()`, and **List Comprehensions** (`[x*x for x in range(5)]`).\n"
    "2. **Tuple (`()`):** Ordered, **immutable**, allows duplicates (`point = (10, 20)`). Faster than lists and safe for constant records or dictionary keys.\n"
    "3. **Dictionary (`{}`):** Unordered (insertion-ordered in Python 3.7+) **key-value pairs** (`student = {'name': 'Yachika', 'sem': 5}`). Uses hash tables for `O(1)` average lookup time.\n"
    "4. **Set (`set()`):** Unordered collection of **unique** elements; supports mathematical set operations: Union (`|`), Intersection (`&`), Difference (`-`), and Symmetric Difference (`^`).\n\n"
    "#### 2.2 Strings & Slicing\n"
    "- Strings in Python are immutable Unicode sequences supporting negative indexing (`s[-1]` = last character), slicing (`s[::-1]` reverses a string), f-strings (`f'Hello {name}'`), and methods like `.split()`, `.join()`, `.strip()`, and `.replace()`.\n\n"
    "---\n\n"
    "### Unit 3: Object-Oriented Programming (OOP) & Exception Handling\n\n"
    "#### 3.1 Classes, Objects & Inheritance\n"
    "- **Class & `__init__`:** A class is a blueprint (`class Student:`), and `__init__(self, ...)` is the constructor method automatically invoked when instantiating an object.\n"
    "- **4 Pillars of OOP in Python:**\n"
    "  1. **Encapsulation:** Bundling data and methods inside a class using private/protected naming conventions (`_protected`, `__private`).\n"
    "  2. **Inheritance:** Deriving a child class from a parent class (`class GradStudent(Student):`) supporting single, multiple, and multilevel inheritance.\n"
    "  3. **Polymorphism:** Method overriding in subclasses and operator overloading via magic methods (`__str__`, `__add__`).\n"
    "  4. **Abstraction:** Defining abstract base classes using the `abc` module (`@abstractmethod`).\n\n"
    "#### 3.2 Exception Handling\n"
    "- Prevents runtime crashes using `try` (risky code), `except ExceptionType:` (error handler), `else` (runs if no error occurred), and `finally` (always executes cleanup code).\n\n"
    "---\n\n"
    "### Unit 4: File Handling, SQLite Database & Web Frameworks\n\n"
    "#### 4.1 File I/O Operations\n"
    "- Opening files with modes `'r'` (read), `'w'` (write/overwrite), `'a'` (append), and `'rb'`/`'wb'` (binary PDFs/images).\n"
    "- Always use the **`with` context manager** (`with open('notes.txt', 'r') as f:`) so file descriptors close automatically even if an exception occurs.\n\n"
    "#### 4.2 SQLite Database Connectivity (`sqlite3`)\n"
    "- Python includes `sqlite3` natively for serverless relational storage:\n"
    "  1. `conn = sqlite3.connect('elibrary.db')` — Opens/creates database.\n"
    "  2. `cursor = conn.cursor()` — Creates execution cursor.\n"
    "  3. `cursor.execute('SELECT * FROM resources WHERE id = ?', (res_id,))` — Uses `?` parameterized queries to prevent **SQL Injection**.\n"
    "  4. `conn.commit()` and `conn.close()` — Saves transactions permanently.\n"
    "- **Streamlit Web Framework:** Turns pure Python scripts into reactive web applications using `st.session_state` for user login persistence and SQLite for backend storage."
)

DBMS_BOOK_TEXT = (
    "### Unit 1: Database Architecture, Data Models & ER Modeling\n\n"
    "#### 1.1 DBMS vs. Traditional File Systems\n"
    "A **Database Management System (DBMS)** is software used to store, retrieve, and manage structured data efficiently while overcoming file-system drawbacks:\n"
    "- Eliminates **Data Redundancy & Inconsistency**, prevents **Data Isolation**, enforces **Integrity Constraints**, guarantees **Atomicity of Updates**, supports **Concurrent Access**, and provides role-based **Security**.\n\n"
    "#### 1.2 Three-Schema Architecture & Data Independence\n"
    "1. **External Level (View Level):** Customizes how individual users/students see relevant subsets of data.\n"
    "2. **Conceptual Level (Logical Level):** Describes what data is stored in the entire database and the relationships among entities.\n"
    "3. **Internal Level (Physical Level):** Describes low-level physical storage structures, B+ tree indexes, and byte offsets on disk.\n"
    "- **Logical Data Independence:** Ability to change the conceptual schema without rewriting external user views.\n"
    "- **Physical Data Independence:** Ability to change internal storage/indexing without altering the conceptual schema.\n\n"
    "#### 1.3 Entity-Relationship (ER) Model\n"
    "- **Entity & Entity Set:** Real-world object (Rectangle); **Weak Entity** (Double Rectangle) depends on a strong owner entity.\n"
    "- **Attributes:** Simple vs. Composite, Single-Valued vs. Multi-Valued (Double Oval), Derived (Dashed Oval), and **Key Attribute** (Underlined).\n"
    "- **Relationships & Cardinality:** One-to-One (`1:1`), One-to-Many (`1:N`), Many-to-One (`N:1`), and Many-to-Many (`M:N`).\n\n"
    "---\n\n"
    "### Unit 2: Relational Model, Keys & Relational Algebra\n\n"
    "#### 2.1 Relational Keys & Integrity Constraints\n"
    "- **Super Key:** Any set of attributes that uniquely identifies a tuple.\n"
    "- **Candidate Key:** Minimal super key with no redundant attributes.\n"
    "- **Primary Key:** Chosen candidate key that cannot contain `NULL` values (**Entity Integrity Constraint**).\n"
    "- **Foreign Key:** Attribute referencing the Primary Key of another table (**Referential Integrity Constraint**).\n\n"
    "#### 2.2 Relational Algebra Operations\n"
    "- **Unary Operations:** **Selection ($\sigma$)** filters rows matching a predicate; **Projection ($\pi$)** selects specific columns and removes duplicates; **Rename ($\rho$)**.\n"
    "- **Set Operations:** Union ($\cup$), Intersection ($\cap$), Set Difference ($-$), and Cartesian Product ($\times$).\n"
    "- **Join Operations:** **Natural Join ($\bowtie$)**, **Theta Join**, and **Outer Joins** (Left, Right, Full Outer Join) to preserve unmatched tuples.\n\n"
    "---\n\n"
    "### Unit 3: Functional Dependencies & Normalization (1NF to BCNF)\n\n"
    "#### 3.1 Purpose of Normalization\n"
    "Normalization decomposes poorly structured tables into well-structured relations to eliminate **Insertion, Update, and Deletion Anomalies**:\n"
    "1. **1NF (First Normal Form):** Every attribute contains only atomic (indivisible) values; no repeating groups or multi-valued cells.\n"
    "2. **2NF (Second Normal Form):** Must be in 1NF and every non-prime attribute must be **fully functionally dependent** on the entire primary key (eliminates **Partial Dependency** on composite keys).\n"
    "3. **3NF (Third Normal Form):** Must be in 2NF and has **no Transitive Dependency** (`A -> B` and `B -> C`, so `A -> C` through a non-prime attribute).\n"
    "4. **BCNF (Boyce-Codd Normal Form):** Stricter version of 3NF—for every non-trivial functional dependency `X -> Y`, `X` **must be a Super Key**.\n\n"
    "---\n\n"
    "### Unit 4: SQL Queries, Joins & ACID Transaction Management\n\n"
    "#### 4.1 SQL Sub-Languages\n"
    "- **DDL (Data Definition Language):** `CREATE`, `ALTER`, `DROP`, `TRUNCATE` (auto-committed schema commands).\n"
    "- **DML (Data Manipulation Language):** `SELECT`, `INSERT`, `UPDATE`, `DELETE`.\n"
    "- **DCL (Data Control Language):** `GRANT`, `REVOKE` for user permissions.\n"
    "- **TCL (Transaction Control Language):** `COMMIT`, `ROLLBACK`, `SAVEPOINT`.\n"
    "- **Aggregate Functions & Grouping:** `COUNT()`, `SUM()`, `AVG()`, `MIN()`, `MAX()` used with `GROUP BY` and `HAVING`.\n\n"
    "#### 4.2 ACID Properties & Concurrency Control\n"
    "Every reliable database transaction guarantees **ACID**:\n"
    "1. **Atomicity:** All-or-nothing execution (if a transaction crashes midway, changes are rolled back).\n"
    "2. **Consistency:** Transforms the database from one valid state to another preserving all integrity rules.\n"
    "3. **Isolation:** Concurrent transactions execute independently without interfering with each other.\n"
    "4. **Durability:** Once committed, changes persist permanently even after power failure.\n"
    "- **Concurrency & Locking:** **Two-Phase Locking (2PL)** (Growing Phase + Shrinking Phase) and **Timestamp Ordering** ensure serializability and prevent dirty reads or deadlocks."
)

CURATED_EBOOKS = [
    {"title": "Data Mining & Data Warehousing — Complete Course Book (Units 1–5)", "author": "BCA 5th Semester Core", "category": "5th Sem Subjects", "pages": "Units 1 to 5", "emoji": "📊", "summary": "Ultra-deep 5-Unit textbook covering DW Architecture, ETL, Star/Snowflake Schemas, OLAP, KDD, Preprocessing, Apriori, Decision Trees, K-Means & Outliers.", "chapters": DM_BOOK_TEXT},
    {"title": "Computer Graphics & Multimedia — Complete Course Book (Units 1–5)", "author": "BCA 5th Semester Core", "category": "5th Sem Subjects", "pages": "Units 1 to 5", "emoji": "🎨", "summary": "Complete 5-Unit textbook covering Display Systems, DDA & Bresenham Line/Circle Algorithms, 2D/3D Transformations, Clipping & Illumination.", "chapters": CG_BOOK_TEXT},
    {"title": "Python Programming & SQLite — Complete Handbook (Units 1–4)", "author": "BCA Programming Series", "category": "Programming", "pages": "Units 1 to 4", "emoji": "🐍", "summary": "In-depth 4-Unit handbook covering Python syntax, Data Structures, OOP, Exception Handling, File I/O & SQLite Connectivity.", "chapters": PY_BOOK_TEXT},
    {"title": "Database Management Systems (DBMS & SQL) — Complete Guide (Units 1–4)", "author": "BCA Core Systems Series", "category": "Database & OS", "pages": "Units 1 to 4", "emoji": "🗄️", "summary": "Complete 4-Unit textbook covering Three-Schema Architecture, ER Modeling, Relational Algebra, Normalization (1NF–BCNF) & ACID Transactions.", "chapters": DBMS_BOOK_TEXT}
]

if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = st.query_params.get("user", None)
if "logged_in_sem" not in st.session_state:
    st.session_state.logged_in_sem = st.query_params.get("sem", "5th Sem")
if "nav_menu" not in st.session_state:
    st.session_state.nav_menu = "🏠 Reading Hall & Notes"
if "active_resume" not in st.session_state:
    st.session_state.active_resume = None
if "reading_book_title" not in st.session_state:
    st.session_state.reading_book_title = None

is_authenticated = st.session_state.logged_in_user is not None
current_reader_key = st.session_state.logged_in_user if is_authenticated else "guest_reader"

with st.sidebar:
    st.markdown(f"<div style='text-align:center;'>{LIBRARY_SVG}</div>", unsafe_allow_html=True)
    st.markdown("<h2 style='text-align:center;'>🏛️ Grand BCA Library</h2>", unsafe_allow_html=True)

    if is_authenticated:
        st.success(f"👤 Logged in: **{st.session_state.logged_in_user}** ({st.session_state.logged_in_sem})")
               if st.button("🚪 Logout", use_container_width=True):
            st.session_state.logged_in_user = None
            st.query_params.clear()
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

    st.markdown(f"<div class='quote-card'><b>✨ Daily Library Quote ({datetime.now().strftime('%d %b')}):</b><br>\"{TODAY_QUOTE}\"</div>", unsafe_allow_html=True)

if menu != "🛠️ Librarian Admin Panel":
    st.markdown(f"<div class='library-banner'><div><h1>🏛️ BCA Central Digital Library</h1><p>A quiet, organized sanctuary for semester notes, past papers, live PDF reading & CS textbooks.</p></div><div>{LIBRARY_SVG}</div></div>", unsafe_allow_html=True)

    if is_authenticated:
        saved_prog = get_reading_progress(current_reader_key)
        if saved_prog:
            p_type, p_title, p_page, p_time = saved_prog
            with st.container(border=True):
                rc1, rc2 = st.columns([4, 1])
                rc1.markdown(f"🔖 **Continue Reading Where You Left Off:** `{p_title}` — **Unit/Page {p_page}** *(Saved: {p_time})*")
                if rc2.button("▶️ Resume Now", key="resume_top_btn", use_container_width=True):
                    st.session_state.active_resume = (p_type, p_title, p_page)
                    if p_type == "ebook":
                        st.session_state.reading_book_title = p_title
                        if menu != "📕 Free E-Books Shelf":
                            st.session_state.nav_menu = "📕 Free E-Books Shelf"
                            st.rerun()
                    elif p_type == "note" and menu != "🏠 Reading Hall & Notes":
                        st.session_state.nav_menu = "🏠 Reading Hall & Notes"
                        st.rerun()
    else:
        st.info("🔐 **Member Access Notice:** You are browsing as a Guest. Please **Login or Register** your Student Library Card to unlock PDF reading and E-Books.")

if menu == "🏠 Reading Hall & Notes":
    all_docs = get_resources()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("📄 Library Notes", len(all_docs))
    m2.metric("📕 Course Textbooks", len(CURATED_EBOOKS))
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
            is_resumed_item = bool(st.session_state.active_resume and st.session_state.active_resume[0] == "note" and st.session_state.active_resume[1] == title)
            default_pg = st.session_state.active_resume[2] if is_resumed_item else 1
            with st.container(border=True):
                c1, c2 = st.columns([4, 1])
                with c1:
                    st.markdown(f"### 📘 {title}")
                    st.markdown(f"<span class='badge'>{subject}</span><span class='badge'>{semester}</span><span class='badge'>{doc_type}</span>", unsafe_allow_html=True)
                    st.caption(f"✍️ Contributed by **{uploaded_by}** • 🕒 {upload_date}")
                with c2:
                    if not is_authenticated:
                        if st.button("🔒 Login to Download", key=f"lock_dl_{res_id}", use_container_width=True):
                            st.session_state.nav_menu = "🔐 Student Login / Register"
                            st.rerun()
                    elif os.path.exists(file_path):
                        with open(file_path, "rb") as f:
                            st.download_button("⬇️ Download File", data=f, file_name=os.path.basename(file_path), mime="application/octet-stream", key=f"dl_{res_id}", use_container_width=True)
                if os.path.exists(file_path) and file_path.lower().endswith(".pdf"):
                    if not is_authenticated:
                        st.caption("🔒 *In-App PDF Reader is locked for guests. Sign in with your Student ID to read online.*")
                    else:
                        with st.expander(f"👁️ Read PDF Inside Library (Starts at Page {default_pg})", expanded=is_resumed_item):
                            bc1, bc2 = st.columns([2, 1])
                            pg_num = bc1.number_input("Page Number to Bookmark", min_value=1, value=default_pg, key=f"pg_note_{res_id}")
                            if bc2.button("🔖 Save My Place", key=f"save_note_{res_id}", use_container_width=True):
                                save_reading_progress(current_reader_key, "note", title, pg_num)
                                st.success(f"Saved at Page {pg_num}!")
                            display_pdf_inline(file_path, start_page=pg_num)
elif menu == "📕 Free E-Books Shelf":
    st.subheader("📚 BCA Digital Reading Room (Read Full Books Inside App)")
    st.write("Select any textbook or uploaded PDF book below to read unit-by-unit right here without leaving the library.")

    uploaded_ebooks = get_resources(type_filter="E-Book")
    if uploaded_ebooks:
        st.markdown("### 📕 Uploaded PDF E-Books")
        for row in uploaded_ebooks:
            res_id, title, subject, semester, doc_type, uploaded_by, file_path, upload_date = row
            with st.container(border=True):
                st.markdown(f"### 📘 {title} ({subject} • {semester})")
                if not is_authenticated:
                    st.warning("🔒 Login or Register to open this PDF E-Book.")
                elif os.path.exists(file_path) and file_path.lower().endswith(".pdf"):
                    with st.expander("📖 Open & Scroll Full PDF Book Inside App", expanded=False):
                        display_pdf_inline(file_path, start_page=1)

    st.markdown("### 📖 Built-In BCA Course Textbooks")
    cat_filter = st.selectbox("Filter by Subject Shelf", ["All", "5th Sem Subjects", "Programming", "Database & OS"])
    filtered_books = [b for b in CURATED_EBOOKS if cat_filter == "All" or b["category"] == cat_filter]

    for idx, book in enumerate(filtered_books):
        with st.container(border=True):
            c1, c2 = st.columns([4, 1])
            with c1:
                st.markdown(f"### {book['emoji']} {book['title']}")
                st.markdown(f"<span class='badge'>{book['category']}</span><span class='badge'>{book['pages']}</span>", unsafe_allow_html=True)
                st.write(book['summary'])
            with c2:
                st.write("")
                if not is_authenticated:
                    if st.button("🔒 Login to Read", key=f"lock_bk_{idx}", use_container_width=True):
                        st.session_state.nav_menu = "🔐 Student Login / Register"
                        st.rerun()
                else:
                    if st.button("📖 Read Book Here", key=f"open_bk_{idx}", use_container_width=True):
                        st.session_state.reading_book_title = book["title"]

            if is_authenticated and st.session_state.reading_book_title == book["title"]:
                st.divider()
                st.markdown(book["chapters"])
                b_c1, b_c2 = st.columns([2, 1])
                ch_num = b_c1.number_input("Unit # to Bookmark", min_value=1, max_value=10, value=1, key=f"ch_bk_{idx}")
                if b_c2.button("🔖 Save My Place", key=f"save_bk_{idx}", use_container_width=True):
                    save_reading_progress(current_reader_key, "ebook", book["title"], ch_num)
                    st.success(f"Bookmarked at Unit {ch_num}!")
                if st.button("📕 Close Book", key=f"close_bk_{idx}"):
                    st.session_state.reading_book_title = None
                    st.rerun()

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
        if st.form_submit_button("📥 Add to Library Catalog", use_container_width=True):
            if not title or not subject or not uploaded_by or not uploaded_file:
                st.warning("⚠️ Please complete all fields and attach a file.")
            else:
                safe_filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{uploaded_file.name}"
                file_path = os.path.join(UPLOAD_DIR, safe_filename)
                with open(file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                add_resource(title, subject, semester, doc_type, uploaded_by, file_path)
                st.balloons()
                st.success(f"✅ '{title}' has been cataloged in the library!")

elif menu == "📝 Request Missing Notes":
    st.subheader("📝 Student Book & Notes Request Desk")
    with st.form("req_form", clear_on_submit=True):
        r_name = st.text_input("Your Name *", value=st.session_state.logged_in_user or "")
        c1, c2 = st.columns(2)
        r_sub = c1.text_input("Subject Needed *", placeholder="e.g., Computer Graphics")
        r_sem = c2.selectbox("Semester", ["1st Sem", "2nd Sem", "3rd Sem", "4th Sem", "5th Sem", "6th Sem"], index=4)
        r_det = st.text_area("Topic / Paper Details *", placeholder="e.g., Need 2024 solved question paper")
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
                    st.query_params["user"] = user_data[0]
                    st.query_params["sem"] = user_data[1]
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



