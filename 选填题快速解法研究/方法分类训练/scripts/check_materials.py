#!/usr/bin/env python3
"""核对真实输入与交付覆盖；不把结构检查当作数学正确性证明。"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path

WORK = Path(__file__).resolve().parents[1]
RESEARCH = WORK.parent
REPO = RESEARCH.parent
SOURCE_REF = "33952c95cfc5cd725ddfddd06c62acb89fde4978"
RESEARCH_REF = "e8b377ded9db3ed24f381278a9077f8b935d9ae8"
METHOD_IDS = {f"S{i:02d}" for i in range(1, 13)}
DISPOSITIONS = {"core", "supplement", "routine", "unresolved"}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def key(row):
    return row["source_path"], int(row["question_number"])


def load_inputs():
    allocation = read_json(RESEARCH / "批次分配.json")
    batches, errors, warnings = {}, [], []
    baseline = []
    with (RESEARCH / "题目索引.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["批次"] != "001":
                continue
            source_path = row["源文件"].split(f"/blob/{SOURCE_REF}/", 1)[1]
            baseline.append({"source_path": source_path, "question_number": int(row["题号"]),
                             "status": row["筛查状态"], "answer": row["答案或状态"],
                             "reason": row["简要依据"], "primary_technique": row["主技巧ID"]})
    batches["001"] = baseline
    for item in allocation["batches"]:
        batch_id = item["id"]
        doc = read_json(RESEARCH / "并行批次" / batch_id / "result.json")
        rows = doc["rows"]
        batches[batch_id] = rows
        expected_paths = {p["path"] for p in item["papers"]}
        expected_keys = {(p, q) for p in expected_paths for q in range(1, 17)}
        if doc.get("batch_id") != batch_id or doc.get("worker_id") != item["worker"]:
            errors.append(f"{batch_id}: 批次或任务身份不符")
        if doc.get("source_ref") != SOURCE_REF or doc.get("status") != "complete":
            errors.append(f"{batch_id}: 输入版本或状态不符")
        if set(doc.get("source_paths", [])) != expected_paths or {key(r) for r in rows} != expected_keys:
            errors.append(f"{batch_id}: 路径或题号覆盖不符")
        actual_counts = dict(collections.Counter(r["status"] for r in rows))
        if actual_counts != doc.get("counts"):
            errors.append(f"{batch_id}: H/R/Q 计数不符")
        for row in rows:
            if row["status"] == "H" and (len(row.get("reason", "")) < 8 or len(row.get("boundary", "")) < 2):
                warnings.append({"batch_id": batch_id, "source_path": row["source_path"],
                                 "question_number": row["question_number"],
                                 "kind": "short_text", "note": "原分析依据或提醒过短，可能被截断，须回读原题。"})
    seen = set()
    for batch_id, rows in batches.items():
        for row in rows:
            row_key = key(row)
            if row_key in seen:
                errors.append(f"{batch_id}: 重复题键 {row_key}")
            seen.add(row_key)
            if not (REPO / row["source_path"]).is_file():
                errors.append(f"{batch_id}: 缺少本地原卷 {row['source_path']}")
    baseline_paths = {r["source_path"] for r in baseline}
    if len(baseline_paths) != 8 or {key(r) for r in baseline} != {(p, q) for p in baseline_paths for q in range(1, 17)}:
        errors.append("001: 基线覆盖不符")
    return allocation, batches, errors, warnings


def audit_inputs(write=False):
    allocation, batches, errors, warnings = load_inputs()
    all_rows = [r for rows in batches.values() for r in rows]
    report = {"source_ref": SOURCE_REF, "research_ref": RESEARCH_REF,
              "paper_count": len({r["source_path"] for r in all_rows}),
              "question_count": len(all_rows),
              "original_status_counts": dict(collections.Counter(r["status"] for r in all_rows)),
              "batch_counts": {b: len(rows) for b, rows in batches.items()},
              "structural_errors": errors, "reread_flags": warnings,
              "scope": "只核对输入范围、唯一键和计数；未在此步骤逐题重算或对照官方答案。"}
    if write:
        if errors:
            raise ValueError("输入有结构错误，停止生成分配。")
        dump_json(WORK / "输入核验.json", report)
        dump_json(WORK / "任务分配.json", {
            "schema_version": 1, "source_ref": SOURCE_REF, "research_ref": RESEARCH_REF,
            "coordinator": "W01", "baseline": {"batch_id": "001", "owner": "current_session", "questions": 128},
            "workers": [{"worker_id": w["id"], "batches": w["batches"], "papers": w["papers"],
                         "questions": sum(len(batches[b]) for b in w["batches"]),
                         "write_paths": [f"抽取结果/{b}.json" for b in w["batches"]]} for w in allocation["workers"]]
        })
    return report, batches


def check_extractions(batches):
    allocation = read_json(WORK / "任务分配.json")
    owners = {b: w["worker_id"] for w in allocation["workers"] for b in w["batches"]}
    owners["001"] = "current_session"
    errors, missing, complete, counts = [], [], [], collections.Counter()
    for batch_id, original_rows in batches.items():
        path = WORK / "抽取结果" / f"{batch_id}.json"
        if not path.is_file():
            missing.append(batch_id)
            continue
        doc = read_json(path)
        rows = doc.get("rows", [])
        before = len(errors)
        for field, expected in (("batch_id", batch_id), ("worker_id", owners[batch_id]),
                                ("source_ref", SOURCE_REF), ("research_ref", RESEARCH_REF)):
            if doc.get(field) != expected:
                errors.append(f"{batch_id}: {field} 不符")
        actual_keys = [key(r) for r in rows]
        originals = {key(r): r for r in original_rows}
        if len(actual_keys) != len(set(actual_keys)) or set(actual_keys) != set(originals):
            errors.append(f"{batch_id}: 题键缺失、超范围或重复")
        for row in rows:
            label = f"{batch_id} {key(row)}"
            disposition = row.get("disposition")
            if disposition not in DISPOSITIONS:
                errors.append(f"{label}: 未知处理意见")
            if row.get("original_status") != originals.get(key(row), {}).get("status"):
                errors.append(f"{label}: 原筛查状态不符")
            if disposition in {"core", "supplement"}:
                for field in ("model_key", "action", "saving", "answer", "solution"):
                    if not str(row.get(field, "")).strip():
                        errors.append(f"{label}: 缺少 {field}")
                if row.get("primary_method") not in METHOD_IDS:
                    errors.append(f"{label}: 未知候选方法；新方法先在 note 提议")
                if row.get("source_checked") is not True or row.get("verification") != "independent_derivation":
                    errors.append(f"{label}: 没有原题核读及独立推导记录")
            elif not row.get("note"):
                errors.append(f"{label}: 未交代不入选或待核实理由")
        if doc.get("status") == "complete" and len(errors) == before:
            complete.append(batch_id)
            counts.update(r["disposition"] for r in rows)
        elif doc.get("status") != "complete":
            missing.append(batch_id + " (partial)")
    return {"complete_batches": complete, "missing_or_partial": missing, "errors": errors,
            "disposition_counts": dict(counts), "ready_to_consolidate": not missing and not errors,
            "scope": "结构与覆盖校验；数学正确性仍需人工核算和交叉复核。"}


def check_modules():
    assignment_path = WORK / "第二轮分配.json"
    if not assignment_path.exists():
        return {"status": "not_started"}
    assignment = read_json(assignment_path)
    missing, errors = [], []
    reviews = {}
    review_assignment = WORK / "复核分配.json"
    if review_assignment.exists():
        reviews = {m["method_id"]: m["reviewer_id"] for m in read_json(review_assignment)["reviews"]}
    seen = set()
    for item in assignment["methods"]:
        mid, owner = item["method_id"], item["worker_id"]
        if mid in seen:
            errors.append(f"{mid}: 重复方法分配")
        seen.add(mid)
        md_path, json_path = WORK / "方法" / f"{mid}.md", WORK / "方法" / f"{mid}.json"
        if not md_path.is_file() or not json_path.is_file():
            missing.append(mid)
            continue
        doc = read_json(json_path)
        ids = [r["id"] for r in doc.get("exercises", [])]
        if doc.get("method_id") != mid or doc.get("worker_id") != owner:
            errors.append(f"{mid}: 模块身份不符")
        if doc.get("exercise_count") != len(ids) or not ids or len(set(ids)) != len(ids):
            errors.append(f"{mid}: 练习数量或题号有误")
        if doc.get("status") != "ready":
            missing.append(mid + " (draft)")
        if reviews:
            reviewer = reviews.get(mid)
            if not reviewer or reviewer == owner:
                errors.append(f"{mid}: 未分配独立复核者")
                continue
            review_path = WORK / "复核" / f"{mid}.json"
            if not review_path.exists():
                missing.append(mid + " (review)")
                continue
            review = read_json(review_path)
            if review.get("reviewer_id") != reviewer or review.get("method_id") != mid:
                errors.append(f"{mid}: 复核身份不符")
            if review.get("status") != "pass":
                missing.append(mid + " (changes_requested)")
            if set(review.get("checked_exercise_ids", [])) != set(ids):
                errors.append(f"{mid}: 复核未覆盖全部练习")
            if review.get("module_sha256") != hashlib.sha256(md_path.read_bytes()).hexdigest():
                errors.append(f"{mid}: 复核未绑定当前正文版本")
            if review.get("metadata_sha256") != hashlib.sha256(json_path.read_bytes()).hexdigest():
                errors.append(f"{mid}: 复核未绑定当前元数据版本")
    return {"missing_or_unready": missing, "errors": errors,
            "all_modules_ready": not missing and not errors,
            "all_reviews_passed": bool(reviews) and not missing and not errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh-input-audit", action="store_true")
    args = parser.parse_args()
    inputs, batches = audit_inputs(write=args.refresh_input_audit)
    extraction = check_extractions(batches)
    modules = check_modules()
    result = {"input_question_count": inputs["question_count"], "input_errors": inputs["structural_errors"],
              "input_reread_flags": len(inputs["reread_flags"]), "extraction": extraction, "modules": modules}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if inputs["structural_errors"] or extraction["errors"] or modules.get("errors"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
