from datetime import date, timedelta
import copy

# メモリ上でデータを保持するダミーデータベース
_DB = {
    "projects": [],
    "work_logs": [],
    "stages": [],
    "workers": [],
    "work_logs_backup": [],
    "next_log_id": 1,
    "next_backup_id": 1,
    "initialized": False,
}

def init_db(password=None):
    """ダミーデータ用：DB初期化（何もしない）"""
    pass

def init_projects(password=None):
    """人事提出用の初期ダミーデータをセットアップする"""
    if _DB["initialized"]:
        return

    today = date.today()

    # 担当者ダミーデータ
    _DB["workers"] = ["田中 太郎", "鈴木 一郎", "佐藤 花子", "高橋 健太"]

    # 工事ダミーデータ（緑・黄・赤の3パターンがダッシュボードに出るように設定）
    samples = [
        ("第一ビル 電気設備改修工事", (today + timedelta(days=5)).isoformat(), 40, 2, "高"),
        ("青空マンション 内装リフォーム", (today + timedelta(days=2)).isoformat(), 24, 2, "高"),
        ("中央公園 遊具安全点検・補修", (today + timedelta(days=10)).isoformat(), 20, 1, "中"),
        ("自社第2倉庫 資材棚レイアウト変更", (today + timedelta(days=14)).isoformat(), 16, 1, "低"),
    ]

    for name, dl, plan, workers, prio in samples:
        _DB["projects"].append({
            "project_name": name,
            "deadline": dl,
            "plan_hours": plan,
            "min_workers": workers,
            "priority": prio,
        })

    # 各工事の工程と完了状況（進捗率に差をつけて表示）
    stage_templates = {
        "第一ビル 電気設備改修工事": [
            ("準備・養生", 10, True),
            ("資材搬入・段取り", 20, True),
            ("本体施工", 40, True),      # 進捗70%（順調）
            ("動作確認・検査", 20, False),
            ("片付け・清掃", 10, False),
        ],
        "青空マンション 内装リフォーム": [
            ("準備・養生", 10, True),
            ("資材搬入・段取り", 20, True), # 進捗30%（工数先行で危険）
            ("本体施工", 40, False),
            ("動作確認・検査", 20, False),
            ("片付け・清掃", 10, False),
        ],
        "中央公園 遊具安全点検・補修": [
            ("準備・養生", 10, True),
            ("資材搬入・段取り", 20, True),
            ("本体施工", 40, False),     # 進捗30%（やや遅れ気味）
            ("動作確認・検査", 20, False),
            ("片付け・清掃", 10, False),
        ],
        "自社第2倉庫 資材棚レイアウト変更": [
            ("準備・養生", 10, True),
            ("資材搬入・段取り", 20, True),
            ("本体施工", 40, True),
            ("動作確認・検査", 20, True),  # 進捗90%（高効率・余裕）
            ("片付け・清掃", 10, False),
        ],
    }

    for proj_name, st_list in stage_templates.items():
        for st_name, weight, done in st_list:
            _DB["stages"].append({
                "project_name": proj_name,
                "stage_name": st_name,
                "weight": weight,
                "completed": done,
            })

    # 作業実績のダミーデータ
    sample_logs = [
        ((today - timedelta(days=4)).isoformat(), "田中 太郎", "第一ビル 電気設備改修工事", 8.0),
        ((today - timedelta(days=3)).isoformat(), "鈴木 一郎", "第一ビル 電気設備改修工事", 8.0),
        ((today - timedelta(days=2)).isoformat(), "田中 太郎", "第一ビル 電気設備改修工事", 8.0),
        ((today - timedelta(days=3)).isoformat(), "佐藤 花子", "青空マンション 内装リフォーム", 8.0),
        ((today - timedelta(days=2)).isoformat(), "高橋 健太", "青空マンション 内装リフォーム", 8.0),
        ((today - timedelta(days=1)).isoformat(), "佐藤 花子", "青空マンション 内装リフォーム", 6.0),
        ((today - timedelta(days=2)).isoformat(), "鈴木 一郎", "中央公園 遊具安全点検・補修", 8.0),
        ((today - timedelta(days=1)).isoformat(), "高橋 健太", "自社第2倉庫 資材棚レイアウト変更", 6.0),
        (today.isoformat(), "田中 太郎", "自社第2倉庫 資材棚レイアウト変更", 4.0),
    ]

    for w_date, worker, proj_name, hours in sample_logs:
        save_work_log(password, w_date, worker, proj_name, hours)

    _DB["initialized"] = True

def add_projects(password, project_name, deadline, plan_hours, min_workers, priority):
    if any(p["project_name"] == project_name for p in _DB["projects"]):
        raise ValueError("この工事名は既に登録されています。別の工事名を入力してください。")

    dl_str = deadline.isoformat() if hasattr(deadline, "isoformat") else str(deadline)
    _DB["projects"].append({
        "project_name": project_name,
        "deadline": dl_str,
        "plan_hours": int(plan_hours),
        "min_workers": int(min_workers),
        "priority": priority,
    })

def get_projects(password):
    return sorted(copy.deepcopy(_DB["projects"]), key=lambda x: str(x["deadline"]))

def add_worker(password, worker_name):
    if worker_name not in _DB["workers"]:
        _DB["workers"].append(worker_name)

def get_workers(password):
    return sorted(_DB["workers"])

def save_work_log(password, work_date, worker, project_name, hours):
    w_str = work_date.isoformat() if hasattr(work_date, "isoformat") else str(work_date)
    _DB["work_logs"].append({
        "id": _DB["next_log_id"],
        "work_date": w_str,
        "worker": worker,
        "project_name": project_name,
        "hours": float(hours),
    })
    _DB["next_log_id"] += 1

def get_work_logs(password):
    return sorted(
        copy.deepcopy(_DB["work_logs"]),
        key=lambda x: (str(x["work_date"]), x["id"]),
        reverse=True,
    )

def update_work_log(password, log_id, work_date, worker, project_name, hours):
    w_str = work_date.isoformat() if hasattr(work_date, "isoformat") else str(work_date)
    for log in _DB["work_logs"]:
        if log["id"] == log_id:
            _DB["work_logs_backup"].append({
                "backup_id": _DB["next_backup_id"],
                "log_id": log["id"],
                "work_date": log["work_date"],
                "worker": log["worker"],
                "project_name": log["project_name"],
                "hours": log["hours"],
                "operation": "update",
            })
            _DB["next_backup_id"] += 1
            log["work_date"] = w_str
            log["worker"] = worker
            log["project_name"] = project_name
            log["hours"] = float(hours)
            break

def delete_work_log(password, log_id):
    for i, log in enumerate(_DB["work_logs"]):
        if log["id"] == log_id:
            _DB["work_logs_backup"].append({
                "backup_id": _DB["next_backup_id"],
                "log_id": log["id"],
                "work_date": log["work_date"],
                "worker": log["worker"],
                "project_name": log["project_name"],
                "hours": log["hours"],
                "operation": "delete",
            })
            _DB["next_backup_id"] += 1
            _DB["work_logs"].pop(i)
            break

def add_stage(password, project_name, stage_name, weight):
    _DB["stages"].append({
        "project_name": project_name,
        "stage_name": stage_name,
        "weight": int(weight),
        "completed": False,
    })

def get_stages(password, project_name):
    return [
        (s["stage_name"], s["weight"], bool(s["completed"]))
        for s in _DB["stages"]
        if s["project_name"] == project_name
    ]

def get_project_stages(password, project_name):
    return get_stages(password, project_name)

def update_stage(password, project_name, stage_name, completed):
    for s in _DB["stages"]:
        if s["project_name"] == project_name and s["stage_name"] == stage_name:
            s["completed"] = bool(completed)

def update_project_stages(password, project_name, stages):
    for stage_name, weight, completed in stages:
        update_stage(password, project_name, stage_name, completed)

def delete_stage(password, project_name, stage_name):
    _DB["stages"] = [
        s for s in _DB["stages"]
        if not (s["project_name"] == project_name and s["stage_name"] == stage_name)
    ]

def update_project(password, old_name, project_name, deadline, plan_hours, min_workers, priority, stages):
    dl_str = deadline.isoformat() if hasattr(deadline, "isoformat") else str(deadline)
    completed_map = {
        s["stage_name"]: bool(s["completed"])
        for s in _DB["stages"]
        if s["project_name"] == old_name
    }

    for p in _DB["projects"]:
        if p["project_name"] == old_name:
            p["project_name"] = project_name
            p["deadline"] = dl_str
            p["plan_hours"] = int(plan_hours)
            p["min_workers"] = int(min_workers)
            p["priority"] = priority
            break

    if old_name != project_name:
        for log in _DB["work_logs"]:
            if log["project_name"] == old_name:
                log["project_name"] = project_name

    _DB["stages"] = [s for s in _DB["stages"] if s["project_name"] != old_name]
    for stage_name, weight in stages:
        _DB["stages"].append({
            "project_name": project_name,
            "stage_name": stage_name,
            "weight": int(weight),
            "completed": completed_map.get(stage_name, False),
        })

def delete_project(password, project_name):
    _DB["work_logs"] = [l for l in _DB["work_logs"] if l["project_name"] != project_name]
    _DB["stages"] = [s for s in _DB["stages"] if s["project_name"] != project_name]
    _DB["projects"] = [p for p in _DB["projects"] if p["project_name"] != project_name]

def update_worker(password, old_name, new_name):
    _DB["workers"] = [new_name if w == old_name else w for w in _DB["workers"]]
    for log in _DB["work_logs"]:
        if log["worker"] == old_name:
            log["worker"] = new_name

def delete_worker(password, worker_name):
    _DB["workers"] = [w for w in _DB["workers"] if w != worker_name]

def reset_db(password=None):
    _DB["projects"].clear()
    _DB["work_logs"].clear()
    _DB["stages"].clear()
    _DB["workers"].clear()
    _DB["work_logs_backup"].clear()
    _DB["next_log_id"] = 1
    _DB["next_backup_id"] = 1
    _DB["initialized"] = False
    init_projects()
