from datetime import datetime, timedelta
import math

MAX_HOURS_PER_DAY = 8.0  # 労働基準法に基づく1日の上限稼働時間（残業なし）
BUFFER_DAYS = 2  # 現場ルール：納期の2営業日前を完成目標とする予備日


def calculate_progress(stages):
    """工程ごとの配分と完了状況から進捗率（％）を計算する"""
    if not stages:
        return 0.0

    total_weight = 0
    completed_weight = 0

    for stage in stages:
        if len(stage) != 3:
            raise ValueError("工程データの形式が正しくありません")
        name, weight, completed = stage
        if not isinstance(name, str) or not name.strip():
            raise ValueError("工程名を入力してください")
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or weight <= 0:
            raise ValueError("工程の配分は0より大きい数値で入力してください")
        if not isinstance(completed, bool):
            raise ValueError("完了状況はTrueまたはFalseにしてください")

        total_weight += weight
        if completed:
            completed_weight += weight

    if total_weight != 100:
        raise ValueError("工程の配分合計は100％にしてください")

    validate_progress(completed_weight)
    return float(completed_weight)


def validate_progress(progress_rate):
    """進捗率が正しい範囲か確認する"""
    if isinstance(progress_rate, bool) or not isinstance(progress_rate, (int, float)):
        raise ValueError("進捗率は数値で入力してください")
    if not 0 <= progress_rate <= 100:
        raise ValueError("進捗率は0〜100％で入力してください")
    return True


def calculate_consumption_rate(used_hours, plan_hours):
    """① 工数消化率（％）を計算する：実績時間 ÷ 予定時間 × 100"""
    if plan_hours <= 0:
        return 0.0
    return round((used_hours / plan_hours) * 100, 1)


def evaluate_staffing_action(progress_rate, consumption_rate):
    """② 工数消化率と進捗率を比較し、3段階の信号機ステータスを返す"""
    gap = round(progress_rate - consumption_rate, 1)

    if consumption_rate > 100.0 and progress_rate < 100.0:
        status = "危険（予算超過）"
        action = "【緊急応援】予定工数を超過中。増員して早期完了が必要"
        bonus_score = 30
    elif gap <= -20.0:
        status = "危険（要応援）"
        action = f"【最優先で増員】進捗が消化率より{abs(gap):.1f}%遅れ。応援人員を投入"
        bonus_score = 25
    elif gap < 0.0:
        status = "注意（やや遅れ）"
        action = f"【増員検討】進捗が消化率より{abs(gap):.1f}%遅れ。優先的に人員配置"
        bonus_score = 10
    elif gap >= 10.0 and progress_rate > 0:
        status = "順調（余裕あり）"
        action = f"【応援派遣可】消化率より進捗が+{gap:.1f}%先行。他現場へ人員移動可"
        bonus_score = -10
    else:
        status = "順調（適正ペース）"
        action = "【現状維持】工数消化と進捗のバランスは良好です"
        bonus_score = 0

    return gap, status, action, bonus_score


def count_workdays(start_dt, end_dt):
    """今日から納期までの『平日（月〜金）』の日数だけを数える関数"""
    if end_dt <= start_dt:
        return 0
    workdays = 0
    curr = start_dt
    while curr < end_dt:
        if curr.weekday() < 5:
            workdays += 1
        curr += timedelta(days=1)
    return workdays
def analyze_projects(projects, records, target_date_str, stages_map=None):
    """全工事の危険度・工数消化率・進捗比較・人員配置指標を計算する"""
    if stages_map is None:
        stages_map = {}

    summary = {}

    for p_row in projects:
        name, deadline, plan_h, min_w, prio = p_row
        dl_str = deadline.isoformat() if hasattr(deadline, "isoformat") else str(deadline)
        summary[name] = {
            "deadline": dl_str,
            "plan_hours": float(plan_h),
            "used_hours": 0.0,
            "today_hours": 0.0,
            "today_workers": set(),
            "base_min_workers": int(min_w),
            "priority": prio,
        }

    for r_row in records:
        _, w_date, worker, proj, hours = r_row
        w_date_str = w_date.isoformat() if hasattr(w_date, "isoformat") else str(w_date)
        if proj not in summary:
            summary[proj] = {
                "deadline": "未設定",
                "plan_hours": 0.0,
                "used_hours": 0.0,
                "today_hours": 0.0,
                "today_workers": set(),
                "base_min_workers": 1,
                "priority": "中",
            }
        h_val = float(hours)
        summary[proj]["used_hours"] += h_val
        if w_date_str == target_date_str:
            summary[proj]["today_hours"] += h_val
            summary[proj]["today_workers"].add(worker)

    ranked_list = []
    try:
        today_dt = datetime.strptime(target_date_str, "%Y-%m-%d").date()
    except ValueError:
        today_dt = datetime.today().date()

    for proj, d in summary.items():
        plan_h = d["plan_hours"]
        used_h = round(d["used_hours"], 1)
        remain = round(plan_h - used_h, 1)
        today_h = d["today_hours"]
        base_min_w = d["base_min_workers"]
        base_min_h = base_min_w * MAX_HOURS_PER_DAY
        prio = d["priority"]

        required_today_h = base_min_h
        required_workers = base_min_w
        if d["deadline"] not in ("未設定", "None") and remain > 0:
            dl_dt = datetime.strptime(d["deadline"], "%Y-%m-%d").date()
            workdays = count_workdays(today_dt, dl_dt)
            days_left = max(workdays - BUFFER_DAYS, 1)
            pace_h = remain / days_left
            required_today_h = max(base_min_h, pace_h)
            required_workers = max(
                base_min_w, math.ceil(required_today_h / MAX_HOURS_PER_DAY)
            )

        diff_h = required_today_h - today_h

        if plan_h > 0 and remain < 0:
            pace = "超過"
            risk = "高"
            score = 90
            message = f"総予定を{abs(remain):.1f}人時オーバーしています。原因確認が必要です。"
        elif diff_h > 0:
            pace = "遅延"
            if prio == "高":
                risk = "高"
                score = 80
                message = f"あと{diff_h:.1f}人時不足しています（最低{required_workers}人必要・要応援）。"
            else:
                risk = "中"
                score = 50
                message = f"あと{diff_h:.1f}人時不足しています（優先度{prio}のため翌日繰越可）。"
        elif diff_h < 0 and remain > 0:
            pace = "余裕あり"
            risk = "低"
            score = 10
            message = f"{abs(diff_h):.1f}人時分の余力があります。他現場へ応援可能です。"
        else:
            pace = "順調"
            risk = "低"
            score = 20
            message = "現在の作業ペースは順調です。"

        consumption_rate = calculate_consumption_rate(used_h, plan_h)
        proj_stages = stages_map.get(proj, [])
        progress_rate = calculate_progress(proj_stages) if proj_stages else 0.0

        gap, efficiency_status, staffing_action, bonus_score = evaluate_staffing_action(
            progress_rate, consumption_rate
        )

        if bonus_score >= 30 or (bonus_score >= 25 and risk in ("低", "中")):
            risk = "高"
        elif bonus_score >= 10 and risk == "低":
            risk = "中"

        total_score = score + bonus_score

        result_dict = {
            "project_name": proj,
            "deadline": d["deadline"],
            "priority": prio,
            "plan_hours": plan_h,
            "used_hours": used_h,
            "remaining_hours": remain,
            "consumption_rate": consumption_rate,
            "progress_rate": progress_rate,
            "progress_gap": gap,
            "efficiency_status": efficiency_status,
            "staffing_action": staffing_action,
            "pace": pace,
            "required_workers": required_workers,
            "risk": risk,
            "message": message,
        }
        ranked_list.append((total_score, result_dict))

    ranked_list.sort(key=lambda x: x[0], reverse=True)
    return [item[1] for item in ranked_list]


def build_dashboard_data(projects, logs, stages_map, target_date_str=None):
    """③ 全体ダッシュボード用の集計データを作成する関数"""
    if target_date_str is None:
        target_date_str = datetime.today().date().isoformat()

    proj_tuples = [
        (p["project_name"], p["deadline"], p["plan_hours"], p["min_workers"], p["priority"])
        for p in projects
    ]
    log_tuples = [
        (log["id"], log["work_date"], log["worker"], log["project_name"], log["hours"])
        for log in logs
    ]

    project_list = analyze_projects(proj_tuples, log_tuples, target_date_str, stages_map)

    total_plan = round(sum(p["plan_hours"] for p in project_list), 1)
    total_used = round(sum(p["used_hours"] for p in project_list), 1)
    overall_consumption = calculate_consumption_rate(total_used, total_plan)
    avg_progress = round(
        sum(p["progress_rate"] for p in project_list) / len(project_list), 1
    ) if project_list else 0.0
    high_risk_count = sum(1 for p in project_list if p["risk"] == "高")

    return {
        "total_projects": len(project_list),
        "total_plan_hours": total_plan,
        "total_used_hours": total_used,
        "overall_consumption_rate": overall_consumption,
        "average_progress_rate": avg_progress,
        "high_risk_count": high_risk_count,
        "projects": project_list,
    }


def evaluate_work(project_name, worker, work_date, hours, projects, logs, stages=None, stages_map=None):
    """Cさんの画面から呼ばれる個別判定用の統合関数"""
    if stages_map is None:
        stages_map = {}
    if stages is not None:
        stages_map[project_name] = stages

    proj_tuples = [
        (p["project_name"], p["deadline"], p["plan_hours"], p["min_workers"], p["priority"])
        for p in projects
    ]
    log_tuples = [
        (log["id"], log["work_date"], log["worker"], log["project_name"], log["hours"])
        for log in logs
    ]

    log_tuples.append((0, work_date, worker, project_name, hours))
    all_results = analyze_projects(proj_tuples, log_tuples, work_date, stages_map)

    for res in all_results:
        if res["project_name"] == project_name:
            return res

    return {
        "project_name": project_name,
        "progress_rate": 0.0,
        "consumption_rate": 0.0,
        "progress_gap": 0.0,
        "efficiency_status": "---",
        "staffing_action": "---",
        "remaining_hours": "---",
        "pace": "---",
        "required_workers": "---",
        "risk": "---",
        "message": "判定データが見つかりませんでした。",
    }
