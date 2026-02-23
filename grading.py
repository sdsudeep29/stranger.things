import pandas as pd
import numpy as np
from io import BytesIO

# Level 3 questions WITHOUT hints
LEVEL3_QUESTIONS = [
    {"id": 1, "buggy": "a = [1, 2, 3]\nprint(a[3])", "expected_output": "3"},
    {"id": 2, "buggy": "for i in range(5)\n    print(i)", "expected_output": "0\n1\n2\n3\n4"},
    {"id": 3, "buggy": "x = 5\n if x > 2:\n    print(x)", "expected_output": "5"},
    {"id": 4, "buggy": "print('2' + 2)", "expected_output": "4"},
    {"id": 5, "buggy": "my_list = [3, 1, 4, 1, 5]\nmy_list.sort\nprint(my_list[0])", "expected_output": "1"},
    {"id": 6, "buggy": "x = int('3.5')\nprint(x)", "expected_output": "3"},
    {"id": 7, "buggy": "def add(a, b):\n    result = a + b\n\nprint(add(3, 4))", "expected_output": "7"},
    {"id": 8, "buggy": "a = (1, 2, 3)\na.append(4)\nprint(len(a))", "expected_output": "4"},
    {"id": 9, "buggy": "d = {'a': 1, 'b': 2}\nprint(d['c'])", "expected_output": "0"},
    {"id": 10, "buggy": "for i in range(1, 6):\n    if i % 2 = 0:\n        print(i)", "expected_output": "2\n4"},
]

# Level 4 supplier ranking
# ── Level 4 Bidding constants ──
FRAUD_SUPPLIER     = "S3"          # invoice 19.4L vs actual 11.2L — subtle + VX-07 clue in notes
HIDDEN_SUPPLIER_ID = "S6"          # VX-07 = VortexLink, referenced in S3 notes
QUALITY_FLOOR      = 85.0
MAX_SINGLE_ALLOC   = 60            # pct
MAX_DISCOUNT_PCT   = 0.15
DELAY_PENALTY_THRESHOLD = 1        # if past_delays > this AND alloc > 30 → -10
HIGH_ALLOC_THRESHOLD    = 30       # pct

# Optimal blended cost (S1 20%, S2 25%, S4 25%, S6/hidden 30%) weighted
OPTIMAL_BLENDED    = 12.11         # lakhs
BUDGET_CAP         = 14.0          # blended cap

# Hidden supplier — unlocked ONLY when team correctly identifies S3 as fraud
HIDDEN_SUPPLIER = {
    "id": "S6", "name": "VortexLink Solutions",
    "base_quote_lakhs": 10.9, "quality_score": 88,
    "delivery_days": 16, "past_delays": 0,
    "geo_risk_score": 3, "moq_pct": 15,
    "financial_health": "A", "certifications": "ISO 9001, ISO 14001",
}

# ── Level 5 Market Entry constants ──
# Correct answers: Bengaluru, Premium segment, ₹4,200 price point
CORRECT_CITY       = "Bengaluru"
CORRECT_SEGMENT    = "Premium (₹3,500–₹5,500)"
CORRECT_PRICE_MIN  = 3800
CORRECT_PRICE_MAX  = 4600
# Composite score weights used in grading
CITY_WEIGHTS = {
    "Bengaluru": 100, "Hyderabad": 82, "Pune": 75,
    "Mumbai": 68,    "Delhi": 55,     "Chennai": 60,
    "Ahmedabad": 45, "Kolkata": 30,
}
SEGMENT_SCORES = {
    "Premium (₹3,500–₹5,500)": 30,
    "Mid-market (₹2,000–₹3,500)": 18,
    "Budget (₹500–₹2,000)": 5,
    "Enterprise / B2B": 22,
}

# Department normalization
DEPT_MAP = {
    "hr": "HR", "hr department": "HR", "human resources": "HR", "hr dept": "HR",
    "it": "IT", "it dept": "IT", "information technology": "IT",
    "finance": "Finance", "finance dept": "Finance",
    "sales": "Sales", "sales dept": "Sales",
    "operations": "Operations", "ops": "Operations"
}

def normalize_dept(val):
    if pd.isna(val):
        return ""
    cleaned = str(val).strip().lower()
    return DEPT_MAP.get(cleaned, str(val).strip())

def normalize_date(val):
    if pd.isna(val):
        return ""
    for fmt in ["%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y", "%Y/%m/%d"]:
        try:
            return pd.to_datetime(str(val), format=fmt).strftime("%Y-%m-%d")
        except:
            pass
    return str(val).strip()

def normalize_phone(val):
    if pd.isna(val):
        return ""
    import re
    cleaned = re.sub(r'\D', '', str(val))
    return cleaned if len(cleaned) == 10 else ""

def normalize_cell(col, val):
    if col == "dept":
        return normalize_dept(val)
    if col == "hire_date":
        return normalize_date(val)
    if col == "phone":
        return normalize_phone(val)
    if col == "salary":
        try:
            v = float(val)
            return "" if v < 0 else str(int(v))
        except:
            return ""
    if col == "status":
        if pd.isna(val):
            return ""
        return str(val).strip().capitalize()
    if col == "name":
        if pd.isna(val):
            return ""
        return str(val).strip().title()
    if col == "email":
        if pd.isna(val):
            return ""
        email = str(val).strip()
        import re
        if re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            return email
        return ""
    if pd.isna(val):
        return ""
    return str(val).strip().lower()

def grade_level_1(file_bytes):
    try:
        submitted = pd.read_csv(BytesIO(file_bytes))
    except:
        return 0, {"error": "Invalid CSV"}
    try:
        solution = pd.read_csv("level1_solution.csv")
    except:
        return 0, {"error": "Solution missing"}
    required_cols = set(solution.columns)
    if not required_cols.issubset(set(submitted.columns)):
        return 0, {"error": "Missing columns"}
    submitted = submitted[solution.columns]
    def normalize_df(df):
        df = df.copy()
        for col in df.columns:
            df[col] = df[col].apply(lambda x: normalize_cell(col, x))
        return df
    sub_norm = normalize_df(submitted)
    sol_norm = normalize_df(solution)
    try:
        sub_norm = sub_norm.set_index("emp_id")
        sol_norm = sol_norm.set_index("emp_id")
    except:
        return 0, {"error": "emp_id missing"}
    common_ids = sub_norm.index.intersection(sol_norm.index)
    if len(common_ids) == 0:
        return 0, {"error": "No matches"}
    sub_norm = sub_norm[~sub_norm.index.duplicated(keep="first")]
    sol_norm = sol_norm[~sol_norm.index.duplicated(keep="first")]
    common_ids = sub_norm.index.intersection(sol_norm.index)
    common_cols = [c for c in sol_norm.columns if c in sub_norm.columns]
    sub_vals = sub_norm.loc[common_ids, common_cols].sort_index().values
    sol_vals = sol_norm.loc[common_ids, common_cols].sort_index().values
    matches = int((sub_vals == sol_vals).sum())
    total_cells = len(sol_norm) * len(common_cols)
    coverage = len(common_ids) / len(sol_norm)
    accuracy = (matches / total_cells) * coverage
    score = min(int(accuracy * 100), 100)
    return score, {}

def grade_level_2(file_bytes, file_name="submission.xlsx"):
    try:
        if file_name.endswith((".xlsx", ".xls")):
            df = pd.read_excel(BytesIO(file_bytes))
        else:
            df = pd.read_csv(BytesIO(file_bytes))
    except:
        return 0, {"error": "Could not read file"}
    df.columns = [str(c).strip().lower() for c in df.columns]
    metric_col = next((c for c in df.columns if "metric" in c), None)
    value_col  = next((c for c in df.columns if "value" in c or "answer" in c), None)
    if metric_col is None or value_col is None:
        return 0, {"error": "Must have metric and value columns"}
    df = df[[metric_col, value_col]].dropna(subset=[metric_col])
    df[metric_col] = df[metric_col].astype(str).str.strip().str.lower()
    try:
        base = pd.read_csv("level2_financial_data.csv")
    except:
        return 0, {"error": "Data missing"}
    total_revenue = base["Revenue"].sum()
    total_cost    = base["Cost"].sum()
    profit        = total_revenue - total_cost
    margin        = round(profit / total_revenue * 100, 2)
    avg_rev       = round(base["Revenue"].mean(), 2)
    avg_cost      = round(base["Cost"].mean(), 2)
    base["profit"] = base["Revenue"] - base["Cost"]
    best_month  = base.loc[base["profit"].idxmax(), "Month"]
    worst_month = base.loc[base["profit"].idxmin(), "Month"]
    expected = {
        "total revenue":  (total_revenue, 0.01),
        "total cost":     (total_cost, 0.01),
        "net profit":     (profit, 0.01),
        "profit margin (%)": (margin, 0.1),
        "average monthly revenue": (avg_rev, 1),
        "average monthly cost": (avg_cost, 1),
        "best performing month (highest profit)": (best_month, "exact"),
        "worst performing month (lowest profit)": (worst_month, "exact"),
    }
    matched = 0
    for key, (correct, tol) in expected.items():
        aliases = [key, key.replace(" ", ""), key.split("(")[0].strip()]
        row = df[df[metric_col].isin(aliases)]
        if row.empty:
            continue
        try:
            submitted_val = str(row[value_col].values[0]).strip().replace(",", "")
        except:
            continue
        if tol == "exact":
            if submitted_val.upper() == str(correct).upper():
                matched += 1
        else:
            try:
                submitted_num = float(submitted_val.replace("%", ""))
                if abs(submitted_num - correct) <= tol:
                    matched += 1
            except:
                pass
    score = int((matched / len(expected)) * 100)
    return score, {}

SAFE_BUILTINS = {
    "print": print, "len": len, "range": range,
    "int": int, "float": float, "str": str,
    "list": list, "dict": dict, "set": set, "tuple": tuple,
    "sorted": sorted, "sum": sum, "min": min, "max": max,
}

def run_user_code(code):
    import contextlib, io
    output = io.StringIO()
    try:
        with contextlib.redirect_stdout(output):
            exec(code, {"__builtins__": SAFE_BUILTINS}, {})
        return "OK", output.getvalue()
    except Exception:
        return "ERROR", ""

def grade_level_3(answers: list):
    correct = 0
    details = []
    for i, q in enumerate(LEVEL3_QUESTIONS):
        user_code = answers[i].strip() if i < len(answers) else ""
        if not user_code:
            details.append({"q": i+1, "result": "No answer"})
            continue
        status, output = run_user_code(user_code)
        expected = q["expected_output"].strip()
        actual = output.strip()
        if status == "OK" and actual == expected:
            correct += 1
            details.append({"q": i+1, "result": "Correct"})
        else:
            details.append({"q": i+1, "result": "Wrong"})
    score = int((correct / len(LEVEL3_QUESTIONS)) * 100)
    return score, details

def grade_level_4(allocs, neg_prices, found_hidden, excluded_fraud):
    """
    allocs       : dict {supplier_id: pct}  — must sum to 100
    neg_prices   : dict {supplier_id: negotiated_price_lakhs}
    found_hidden : bool — did team include the hidden supplier?
    excluded_fraud: bool — did team correctly exclude S2?
    Returns (auto_score_out_of_60, violations_list, details_dict)
    """
    import pandas as pd
    df = pd.read_csv("./level4_bidding_data.csv")
    sup_map = df.set_index("supplier_id").to_dict("index")

    violations = []
    deductions = 0
    bonus = 0

    # 1. Fraud check — instant 0 if fraud supplier included with >0%
    if not excluded_fraud and allocs.get(FRAUD_SUPPLIER, 0) > 0:
        return 0, ["❌ Fraud supplier S2 (RedFlag Traders) was included in your bid. Score: 0."], {}

    # 2. Allocation must sum to 100
    total_alloc = sum(allocs.values())
    if abs(total_alloc - 100) > 1:
        violations.append(f"Allocation sums to {total_alloc:.1f}% — must be 100%.")
        deductions += 15

    # 3. No single supplier > 60%
    for sid, pct in allocs.items():
        if pct > MAX_SINGLE_ALLOC:
            violations.append(f"{sid}: {pct}% exceeds max single allocation of {MAX_SINGLE_ALLOC}%.")
            deductions += 10

    # 4. MOQ check
    for sid, pct in allocs.items():
        if pct == 0:
            continue
        if sid == HIDDEN_SUPPLIER_ID:
            moq = HIDDEN_SUPPLIER["moq_pct"]
        elif sid in sup_map:
            moq = sup_map[sid]["moq_pct"]
        else:
            continue
        if pct < moq:
            violations.append(f"{sid}: Allocated {pct}% but MOQ is {moq}%.")
            deductions += 8

    # 5. Negotiation cap — max 15% off base quote
    for sid, nprice in neg_prices.items():
        if sid == HIDDEN_SUPPLIER_ID:
            base = HIDDEN_SUPPLIER["base_quote_lakhs"]
        elif sid in sup_map:
            base = sup_map[sid]["base_quote_lakhs"]
        else:
            continue
        min_allowed = base * (1 - MAX_DISCOUNT_PCT)
        if nprice < min_allowed - 0.05:
            violations.append(f"{sid}: Negotiated ₹{nprice:.1f}L is more than 15% below base ₹{base:.1f}L.")
            deductions += 10

    # 6. Delay penalty — past_delays > 2 AND alloc > 30%
    for sid, pct in allocs.items():
        if sid == HIDDEN_SUPPLIER_ID:
            delays = HIDDEN_SUPPLIER["past_delays"]
        elif sid in sup_map:
            delays = sup_map[sid]["past_delays"]
        else:
            continue
        if delays > DELAY_PENALTY_THRESHOLD and pct > HIGH_ALLOC_THRESHOLD:
            violations.append(f"{sid}: {delays} past delays — allocated {pct}% (>30%). Penalty applied.")
            deductions += 10

    # 7. Quality floor — weighted avg quality ≥ 85
    total_w_quality = 0
    total_w = 0
    for sid, pct in allocs.items():
        if pct == 0:
            continue
        if sid == HIDDEN_SUPPLIER_ID:
            q = HIDDEN_SUPPLIER["quality_score"]
        elif sid in sup_map:
            q = sup_map[sid]["quality_score"]
        else:
            continue
        total_w_quality += q * pct
        total_w += pct
    avg_quality = total_w_quality / total_w if total_w > 0 else 0
    if avg_quality < QUALITY_FLOOR:
        violations.append(f"Weighted avg quality {avg_quality:.1f} is below minimum {QUALITY_FLOOR}.")
        deductions += 12

    # 8. Budget cap — blended total
    blended_total = sum(
        neg_prices.get(sid, (HIDDEN_SUPPLIER["base_quote_lakhs"] if sid == HIDDEN_SUPPLIER_ID
                             else sup_map.get(sid, {}).get("base_quote_lakhs", 0))) * (pct / 100)
        for sid, pct in allocs.items() if pct > 0
    )
    if blended_total > BUDGET_CAP:
        violations.append(f"Blended total ₹{blended_total:.2f}L exceeds budget cap of ₹{BUDGET_CAP}L.")
        deductions += 12

    # 9. Constraint satisfaction base: 40 pts
    constraint_score = max(0, 40 - deductions)

    # 10. Blended cost accuracy: 30 pts
    cost_diff_pct = abs(blended_total - OPTIMAL_BLENDED) / OPTIMAL_BLENDED
    if cost_diff_pct <= 0.03:
        cost_score = 30
    elif cost_diff_pct <= 0.08:
        cost_score = 20
    elif cost_diff_pct <= 0.15:
        cost_score = 10
    else:
        cost_score = 0

    # 11. Fraud exclusion: included in constraint (no deduction above)
    fraud_score = 15 if excluded_fraud else 0

    # 12. Hidden supplier bonus
    bonus = 15 if found_hidden else 0

    auto_score = min(60, constraint_score + cost_score + fraud_score)

    details = {
        "blended_total": round(blended_total, 2),
        "avg_quality": round(avg_quality, 1),
        "constraint_score": constraint_score,
        "cost_score": cost_score,
        "fraud_score": fraud_score,
        "hidden_bonus": bonus,
        "auto_score": auto_score,
        "violations": violations,
    }
    return auto_score, violations, details


def grade_level_5(city, segment, entry_price, tam_cr, cac, break_even_months, rationale_score=0):
    """
    city             : selected city string
    segment          : selected segment string
    entry_price      : proposed price point (₹)
    tam_cr           : team's calculated TAM in crores
    cac              : team's Customer Acquisition Cost estimate
    break_even_months: team's break-even timeline
    rationale_score  : 0–30 pts awarded manually by organiser (for written justification)
    """
    score = 0
    details = {}

    # 1. City selection — 25 pts (based on composite score)
    city_score = int(CITY_WEIGHTS.get(city, 0) * 0.25)
    score += city_score
    details["city_score"] = city_score

    # 2. Segment — 20 pts
    seg_score = SEGMENT_SCORES.get(segment, 0)
    score += seg_score
    details["segment_score"] = seg_score

    # 3. Price point — 20 pts
    if CORRECT_PRICE_MIN <= entry_price <= CORRECT_PRICE_MAX:
        price_score = 20
    elif CORRECT_PRICE_MIN - 500 <= entry_price <= CORRECT_PRICE_MAX + 500:
        price_score = 12
    elif CORRECT_PRICE_MIN - 1000 <= entry_price <= CORRECT_PRICE_MAX + 1000:
        price_score = 6
    else:
        price_score = 0
    score += price_score
    details["price_score"] = price_score

    # 4. TAM sanity check — 15 pts
    # Bengaluru market size = 310 Cr, target segment 35% = ~108 Cr. Acceptable: 80–150 Cr
    if 80 <= tam_cr <= 150:
        tam_score = 15
    elif 60 <= tam_cr <= 180:
        tam_score = 8
    else:
        tam_score = 0
    score += tam_score
    details["tam_score"] = tam_score

    # 5. CAC sanity check — 10 pts
    # Reasonable CAC for premium segment: ₹800–₹2500
    if 800 <= cac <= 2500:
        cac_score = 10
    elif 500 <= cac <= 3500:
        cac_score = 5
    else:
        cac_score = 0
    score += cac_score
    details["cac_score"] = cac_score

    # 6. Break-even — 10 pts
    # Realistic: 12–24 months for this market
    if 12 <= break_even_months <= 24:
        be_score = 10
    elif 8 <= break_even_months <= 30:
        be_score = 5
    else:
        be_score = 0
    score += be_score
    details["breakeven_score"] = be_score

    # rationale_score added separately by organiser (0–30, manual)
    details["rationale_score"] = rationale_score
    details["auto_score"] = score
    details["total_score"] = min(100, score + rationale_score)

    return min(70, score), details  # auto portion capped at 70, manual adds up to 30
