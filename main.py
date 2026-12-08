# 工事作業管理システム（元のCustomTkinterデザイン再現・Web公開版）
import streamlit as st
from datetime import date, timedelta
import data_manager
import calculator

st.set_page_config(page_title="工事作業管理システム", page_icon="🏗", layout="wide")

if "db_initialized" not in st.session_state:
    data_manager.init_db("")
    data_manager.init_projects("")
    st.session_state.db_initialized = True

if "current_page" not in st.session_state:
    st.session_state.current_page = "dashboard"

# 元のアプリ（CustomTkinter）の配色・ボタンデザインを再現するCSS
st.markdown("""
<style>
    /* 全体の背景色 */
    .stApp { background-color: #F3F6FB; }
    /* 左サイドバーの背景色（NAVY） */
    [data-testid="stSidebar"] { background-color: #172554; }
    [data-testid="stSidebar"] h2, [data-testid="stSidebar"] p, [data-testid="stSidebar"] span {
        color: #FFFFFF !important;
    }
    /* サイドバー内のボタン共通設定（白浮き防止・左揃え・太字） */
    [data-testid="stSidebar"] div.stButton > button {
        width: 100%;
        justify-content: flex-start !important;
        text-align: left !important;
        padding: 10px 14px !important;
        font-weight: bold !important;
        font-size: 14px !important;
        color: #FFFFFF !important;
        border-radius: 8px !important;
        margin-bottom: 2px !important;
        transition: 0.15s;
    }
    /* 1番目：ダッシュボード（青） */
    [data-testid="stSidebar"] div[data-testid="stVerticalBlock"] > div:nth-of-type(3) button {
        background-color: #1E3A8A !important;
        border: 1px solid #3B82F6 !important;
    }
    /* 2番目：作業を入力（緑） */
    [data-testid="stSidebar"] div[data-testid="stVerticalBlock"] > div:nth-of-type(4) button {
        background-color: #0F766E !important;
        border: 1px solid #14B8A6 !important;
    }
    /* 3番目：登録・管理（紫） */
    [data-testid="stSidebar"] div[data-testid="stVerticalBlock"] > div:nth-of-type(5) button {
        background-color: #7C3AED !important;
        border: 1px solid #A78BFA !important;
    }
    /* 4番目：作業履歴・担当者集計（オレンジ） */
    [data-testid="stSidebar"] div[data-testid="stVerticalBlock"] > div:nth-of-type(6) button {
        background-color: #B45309 !important;
        border: 1px solid #F59E0B !important;
    }
    /* 5番目：データ更新（透明背景＋白文字＋グレー枠線） */
    [data-testid="stSidebar"] div[data-testid="stVerticalBlock"] > div:nth-of-type(7) button {
        background-color: transparent !important;
        border: 1px solid #64748B !important;
        font-weight: normal !important;
        margin-top: 10px !important;
    }
    [data-testid="stSidebar"] div[data-testid="stVerticalBlock"] > div:nth-of-type(7) button:hover {
        background-color: #243B66 !important;
        border-color: #94A3B8 !important;
    }
    /* 上部KPIカードのデザイン */
    .kpi-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 14px 18px;
        box-shadow: 0 1px 2px rgba(0,0,0,0.03);
    }
    .kpi-label { font-size: 12px; color: #64748B; margin-bottom: 4px; }
    .kpi-val { font-size: 26px; font-weight: bold; }
    /* 工事カードの3行デザイン */
    .proj-card {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 12px 14px;
        margin-bottom: 10px;
    }
    .bar-bg {
        background-color: #E2E8F0;
        border-radius: 6px;
        height: 10px;
        width: 100%;
        overflow: hidden;
    }
</style>
""", unsafe_allow_html=True)

# 左サイドバー（元のCustomTkinterの4色ボタン＋データ更新ボタンを再現）
with st.sidebar:
    st.markdown("## 🏗 工事管理")
    st.markdown("<div style='color:#93C5FD; font-size:11px; font-weight:bold; margin-top:-10px; margin-bottom:16px;'>WORK MANAGEMENT</div>", unsafe_allow_html=True)

    if st.button("▦ ダッシュボード", use_container_width=True):
        st.session_state.current_page = "dashboard"
    if st.button("＋ 作業を入力", use_container_width=True):
        st.session_state.current_page = "input"
    if st.button("⚙ 登録・管理", use_container_width=True):
        st.session_state.current_page = "manage"
    if st.button("▤ 作業履歴・担当者集計", use_container_width=True):
        st.session_state.current_page = "history"
    if st.button("↻ データ更新", use_container_width=True):
        st.rerun()

    st.markdown("<div style='margin-top:60px; color:#CBD5E1; font-size:12px; line-height:1.6;'>工事・作業の状況を<br>まとめて管理</div>", unsafe_allow_html=True)

menu = st.session_state.current_page
projects = data_manager.get_projects("")
logs = data_manager.get_work_logs("")
workers = data_manager.get_workers("")
stages_map = {p["project_name"]: data_manager.get_project_stages("", p["project_name"]) for p in projects}

# ==========================================
# 1. ダッシュボード
# ==========================================
if menu == "dashboard":
    st.markdown("## ダッシュボード")
    st.caption("工事全体の進捗・工数消化・乖離を確認")

    dashboard = calculator.build_dashboard_data(projects, logs, stages_map)
    results = dashboard.get("projects", [])
    total_hours = dashboard.get("total_used_hours", 0)
    good = sum(1 for r in results if str(r.get("efficiency_status", "")).startswith("順調"))
    alerts = len(results) - good

    # 上部4つのKPIカード
    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(f"<div class='kpi-card'><div class='kpi-label'>管理中の工事</div><div class='kpi-val' style='color:#2563EB;'>{len(projects)} 件</div></div>", unsafe_allow_html=True)
    c2.markdown(f"<div class='kpi-card'><div class='kpi-label'>作業実績</div><div class='kpi-val' style='color:#16A34A;'>{total_hours:.1f} h</div></div>", unsafe_allow_html=True)
    c3.markdown(f"<div class='kpi-card'><div class='kpi-label'>順調（適正・余裕）</div><div class='kpi-val' style='color:#16A34A;'>{good} 件</div></div>", unsafe_allow_html=True)
    c4.markdown(f"<div class='kpi-card'><div class='kpi-label'>注意・危険（遅れ）</div><div class='kpi-val' style='color:#CA8A04;'>{alerts} 件</div></div>", unsafe_allow_html=True)

    st.write("")
    col_main, col_side = st.columns([2.3, 1])

    with col_main:
        with st.container(border=True):
            st.markdown("#### 工事別進捗・予定との乖離")
            if not results:
                st.info("工事データがありません。")
            for r in results:
                gap = float(r.get("progress_gap", 0) or 0)
                status = r.get("efficiency_status", "-")
                p = float(r.get("progress_rate", 0) or 0)
                c = float(r.get("consumption_rate", 0) or 0)
                plan_h = float(r.get("plan_hours", 0) or 0)
                used_h = float(r.get("used_hours", 0) or 0)
                rem_h = float(r.get("remaining_hours", 0) or 0)

                color = "#DC2626" if (gap <= -20 or c > 100) else ("#CA8A04" if gap < 0 else "#16A34A")
                bar_w = max(0, min(100, int(p)))
                msg = f"【{status} / 必要 {r.get('required_workers', '-')}人】 {r.get('message', '')}"

                st.markdown(f"""
                <div class='proj-card'>
                    <div style='display:flex; justify-content:space-between; margin-bottom:6px;'>
                        <span style='font-weight:bold; color:#1F2937; font-size:14px;'>{r.get('project_name', '名称未設定')}（納期: {r.get('deadline', '-')}）</span>
                        <span style='font-weight:bold; color:#172554; font-size:13px;'>予定 {plan_h:.0f}h / 実績 {used_h:.0f}h / 残 {rem_h:.0f}h</span>
                    </div>
                    <div style='display:flex; align-items:center; gap:12px; margin-bottom:6px;'>
                        <div class='bar-bg'><div style='background-color:{color}; width:{bar_w}%; height:10px;'></div></div>
                        <span style='color:#64748B; font-size:12px; white-space:nowrap;'>進捗 {p:.0f}% / 消化 {c:.0f}%（乖離 {gap:+.1f}pt）</span>
                    </div>
                    <div style='color:{color}; font-weight:bold; font-size:13px;'>{msg}</div>
                </div>
                """, unsafe_allow_html=True)

    with col_side:
        with st.container(border=True):
            st.markdown("#### 全体のまとめ")
            st.markdown(f"""
            <div style='background-color:#F8FAFC; padding:14px; border-radius:8px; font-size:13px; line-height:1.8; color:#1F2937;'>
                工事数：{len(results)} 件<br><br>
                順調（適正・余裕）：{good} 件<br>
                注意・危険（遅れ）：{alerts} 件<br><br>
                全体工数消化率：{dashboard.get('overall_consumption_rate', 0):.1f}%<br>
                平均工程進捗：{dashboard.get('average_progress_rate', 0):.1f}%<br><br>
                乖離＝工程進捗－工数消化率<br>
                マイナスは工数が先行、<br>
                プラスは進捗が先行です。
            </div>
            """, unsafe_allow_html=True)

# ==========================================
# 2. 作業実績の入力
# ==========================================
elif menu == "input":
    st.markdown("## 作業実績の入力")
    st.caption("登録済み工事・担当者・日付・時間を選択してください。")

    with st.container(border=True):
        with st.form("work_input_form"):
            st.markdown("#### 作業内容")
            proj_names = [p["project_name"] for p in projects]
            sel_project = st.selectbox("工事名", ["以下から選択"] + proj_names)
            sel_worker = st.selectbox("担当者", ["以下から選択"] + workers)

            c1, c2 = st.columns(2)
            sel_date = c1.date_input("作業日", value=date.today())
            hour_options = ["以下から選択"] + [f"{i / 2:g}" for i in range(1, 25)]
            sel_hours = c2.selectbox("作業時間（時間）", hour_options)

            submitted = st.form_submit_button("判定して保存", type="primary")

    if submitted:
        if sel_project == "以下から選択":
            st.warning("工事名を選択してください。")
        elif sel_worker == "以下から選択":
            st.warning("担当者を選択してください。")
        elif sel_hours == "以下から選択":
            st.warning("作業時間を選択してください。")
        else:
            hours_val = float(sel_hours)
            stages = data_manager.get_project_stages("", sel_project)
            res = calculator.evaluate_work(
                project_name=sel_project,
                worker=sel_worker,
                work_date=sel_date.isoformat(),
                hours=hours_val,
                projects=projects,
                logs=logs,
                stages=stages,
            )
            data_manager.save_work_log("", sel_date.isoformat(), sel_worker, sel_project, hours_val)
            st.success(f"作業実績を保存しました！（{sel_project} / {sel_worker} / {hours_val}h）")

            with st.container(border=True):
                st.markdown("#### 判定結果")
                st.write(f"**ステータス**：{res.get('efficiency_status')}（必要人数：{res.get('required_workers')}人）")
                st.write(f"**工程進捗**：{res.get('progress_rate', 0):.1f}% ／ **工数消化率**：{res.get('consumption_rate', 0):.1f}%（乖離：{res.get('progress_gap', 0):+.1f}pt）")
                st.info(f"**コメント**：{res.get('message', '')}")

# ==========================================
# 3. 登録・管理
# ==========================================
elif menu == "manage":
    st.markdown("## 登録・管理")
    st.caption("新規工事と担当者の登録、工程完了状況の更新を行います。")
    tab1, tab2, tab3, tab4 = st.tabs(["工程完了管理", "新規工事登録", "担当者登録", "作業実績の削除"])

    with tab1:
        st.markdown("#### 工事ごとの工程完了状況")
        proj_names = [p["project_name"] for p in projects]
        target_proj = st.selectbox("工事名", ["以下から選択"] + proj_names, key="stage_proj")
        if target_proj != "以下から選択":
            current_stages = data_manager.get_project_stages("", target_proj)
            with st.form("stage_update_form"):
                updated_stages = []
                for st_name, weight, done in current_stages:
                    checked = st.checkbox(f"{st_name}（{weight}%）", value=done, key=f"{target_proj}_{st_name}")
                    updated_stages.append((st_name, weight, checked))
                if st.form_submit_button("工程完了状況を保存", type="primary"):
                    data_manager.update_project_stages("", target_proj, updated_stages)
                    st.success(f"工事「{target_proj}」の工程完了状況を保存しました。")

    with tab2:
        st.markdown("#### 新規工事登録（工程配分合計 100%）")
        with st.form("new_project_form"):
            new_name = st.text_input("工事名", placeholder="例：〇〇邸 内装工事")
            c1, c2, c3 = st.columns(3)
            new_dl = c1.date_input("納期", value=date.today() + timedelta(days=7))
            new_plan = c2.number_input("予定工数（時間）", min_value=1, max_value=1000, value=40)
            new_min_w = c3.number_input("最低必要人数", min_value=1, max_value=20, value=1)
            new_prio = st.selectbox("優先度", ["高", "中", "低"], index=1)

            st.write("**工程設定（配分合計を100%にしてください）**")
            defaults = [("準備・養生", 10), ("資材搬入・段取り", 20), ("本体施工", 40), ("動作確認・検査", 20), ("片付け・清掃", 10)]
            stage_inputs = []
            for i, (d_name, d_w) in enumerate(defaults):
                sc1, sc2 = st.columns([3, 1])
                s_name = sc1.text_input(f"工程名 {i+1}", value=d_name, key=f"sname_{i}")
                s_w = sc2.number_input("配分(%)", min_value=0, max_value=100, value=d_w, key=f"sw_{i}")
                if s_name.strip():
                    stage_inputs.append((s_name.strip(), int(s_w)))

            if st.form_submit_button("工事を登録", type="primary"):
                if not new_name.strip():
                    st.warning("工事名を入力してください。")
                elif sum(w for _, w in stage_inputs) != 100:
                    st.warning("工程配分の合計を100%にしてください。")
                else:
                    try:
                        data_manager.add_projects("", new_name.strip(), new_dl.isoformat(), int(new_plan), int(new_min_w), new_prio)
                        for s_name, s_w in stage_inputs:
                            data_manager.add_stage("", new_name.strip(), s_name, s_w)
                        st.success(f"工事「{new_name.strip()}」を登録しました。")
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))

    with tab3:
        st.markdown("#### 新しい担当者を登録")
        with st.form("new_worker_form"):
            w_name = st.text_input("担当者名", placeholder="例：中村 健一")
            if st.form_submit_button("担当者を登録", type="primary"):
                if not w_name.strip():
                    st.warning("担当者名を入力してください。")
                elif w_name.strip() in workers:
                    st.warning("この担当者は登録済みです。")
                else:
                    data_manager.add_worker("", w_name.strip())
                    st.success(f"担当者「{w_name.strip()}」を登録しました。")
                    st.rerun()

        st.markdown("#### 登録済み担当者")
        for w in workers:
            wc1, wc2 = st.columns([4, 1])
            wc1.write(w)
            if wc2.button("削除", key=f"del_w_{w}"):
                data_manager.delete_worker("", w)
                st.rerun()

    with tab4:
        st.markdown("#### 登録済み作業実績の削除")
        if not logs:
            st.info("作業実績がありません。")
        else:
            log_options = {
                f"ID:{l['id']} | {l['work_date']} | {l['worker']} | {l['project_name']} ({l['hours']}h)": l["id"]
                for l in logs
            }
            del_label = st.selectbox("削除する実績を選択", list(log_options.keys()))
            if st.button("選択した実績を削除", type="primary"):
                data_manager.delete_work_log("", log_options[del_label])
                st.success("作業実績を削除しました。")
                st.rerun()

# ==========================================
# 4. 作業履歴・担当者集計
# ==========================================
elif menu == "history":
    st.markdown("## 作業履歴・担当者別集計")
    st.caption("登録されている作業履歴と担当者ごとの累計作業時間を確認できます。")
    t1, t2, t3 = st.tabs(["担当者別作業時間", "工事別作業時間", "作業履歴一覧"])

    with t1:
        staff_totals = {}
        staff_counts = {}
        for l in logs:
            w = str(l.get("worker", "未登録"))
            staff_totals[w] = staff_totals.get(w, 0.0) + float(l.get("hours", 0) or 0)
            staff_counts[w] = staff_counts.get(w, 0) + 1
        rows = [
            {"担当者": w, "累計作業時間 (h)": round(h, 1), "作業記録数": staff_counts[w]}
            for w, h in sorted(staff_totals.items(), key=lambda x: x[1], reverse=True)
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)

    with t2:
        proj_totals = {}
        proj_counts = {}
        for l in logs:
            p = str(l.get("project_name", "未登録"))
            proj_totals[p] = proj_totals.get(p, 0.0) + float(l.get("hours", 0) or 0)
            proj_counts[p] = proj_counts.get(p, 0) + 1
        rows = [
            {"工事名": p, "累計作業時間 (h)": round(h, 1), "作業記録数": proj_counts[p]}
            for p, h in sorted(proj_totals.items(), key=lambda x: x[1], reverse=True)
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)

    with t3:
        rows = [
            {
                "作業日": l["work_date"],
                "担当者": l["worker"],
                "工事名": l["project_name"],
                "作業時間 (h)": l["hours"],
            }
            for l in logs
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)

