#!/usr/bin/env python3
"""
批量病历处理性能测试脚本
生成100份模拟病历（混合类型），测试规则引擎处理性能
"""
import time
import yaml
import random
import sys
from pathlib import Path
from datetime import datetime, timedelta

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.rule_engine import RuleEngine
from src.cli import load_mr_data

DEFAULT_RULES_PATH = Path(__file__).parent.parent / "rules" / "clinical_note_rules.yaml"
OUTPUT_DIR = Path(__file__).parent.parent / "data" / "batch_test_output"
BATCH_FILE = OUTPUT_DIR / "batch_100.yaml"


def generate_patient_id(index: int) -> str:
    """生成患者ID"""
    return f"P20260428{index:04d}"


def generate_timestamp(base_date: datetime, offset_hours: int = 0) -> str:
    """生成时间戳字符串"""
    dt = base_date + timedelta(hours=offset_hours)
    return dt.strftime("%Y-%m-%d %H:%M")


def generate_complete_mr(index: int, base_time: datetime) -> dict:
    """生成完整病历（无违规）"""
    discharge_time = base_time + timedelta(days=7)
    surgery_time = base_time + timedelta(days=1)

    return {
        "patient_id": generate_patient_id(index),
        "patient_name": f"患者{index}",
        "gender": random.choice(["男", "女"]),
        "age": random.randint(18, 80),
        "department": random.choice(["心内科", "消化内科", "神经内科", "骨科"]),
        "ward": f"{random.randint(1,20)}楼",
        "bed_number": f"{random.randint(1,20)}-{random.randint(1,50):02d}",
        "admission_time": generate_timestamp(base_time),
        "discharge_time": generate_timestamp(discharge_time),
        "admission_record": "患者因反复胸闷腹痛" + str(random.randint(1,10)) + "天入院。入院后完善相关检查，给予相应治疗。",
        "admitting_diagnosis": "冠心病",
        "discharge_record": "患者经治疗后症状明显缓解，好转出院。",
        "discharge_diagnosis": "冠心病",
        "discharge_summary": "患者因冠心病入院，经治疗后好转出院。",
        "chief_complaint": f"反复胸闷腹痛{random.randint(1,10)}天",
        "present_illness": f"患者{random.randint(1,10)}天前无明显诱因出现症状，呈阵发性，影响日常生活，就诊于我院门诊。",
        "physical_examination": f"T:36.{random.randint(5,8)}℃, P:{random.randint(60,100)}次/分, R:18次/分, BP:{random.randint(90,160)}/{random.randint(60,100)}mmHg。",
        "diagnosis": "冠心病",
        "treatment_plan": "1. 完善检查 2. 抗血小板聚集治疗 3. 改善心肌供血 4. 定期复查",
        "surgery_record": f"{generate_timestamp(surgery_time)} 冠脉造影+支架植入术。局麻成功后，穿刺右桡动脉，置入6F动脉鞘管。",
        "surgery_time": generate_timestamp(surgery_time),
        "surgery_informed_consent": "已签署介入治疗知情同意书",
        "nursing_record": f"{generate_timestamp(base_time)} 入科，测量生命体征。\n{generate_timestamp(base_time + timedelta(hours=12))} 患者诉症状较前缓解。",
        "progress_note_time": generate_timestamp(base_time + timedelta(hours=8)),
        "vital_signs_temperature": f"36.{random.randint(5,8)}",
        "vital_signs_temperature_time": generate_timestamp(datetime.now()),
        "informed_consent_blood_transfusion": "已签署输血知情同意书",
        "informed_consent_surgery": "已签署手术知情同意书",
    }


def generate_missing_mr(index: int, base_time: datetime) -> dict:
    """生成缺项病历（缺必填项）"""
    mr = generate_complete_mr(index, base_time)
    # 随机缺失某些必填项
    missing_fields = random.sample([
        "chief_complaint",
        "present_illness",
        "physical_examination",
        "diagnosis",
        "treatment_plan",
        "discharge_summary",
    ], k=random.randint(3, 5))

    for field in missing_fields:
        mr[field] = ""

    # 缺失出院时间
    mr.pop("discharge_time", None)
    mr["patient_id"] = generate_patient_id(index) + "M"

    return mr


def generate_exclusion_mr(index: int, base_time: datetime) -> dict:
    """生成互斥违规病历"""
    mr = generate_complete_mr(index, base_time)
    # 入院记录和出院记录同时为空
    mr["admission_record"] = ""
    mr["admitting_diagnosis"] = ""
    mr["discharge_record"] = ""
    mr["discharge_diagnosis"] = ""
    mr["discharge_summary"] = ""
    mr["patient_id"] = generate_patient_id(index) + "E"

    return mr


def generate_temporal_mr(index: int, base_time: datetime) -> dict:
    """生成时间序违规病历"""
    mr = generate_complete_mr(index, base_time)
    # 手术时间早于入院时间
    surgery_time = base_time - timedelta(hours=6)
    mr["surgery_time"] = generate_timestamp(surgery_time)
    mr["surgery_record"] = f"{generate_timestamp(surgery_time)} 腰椎间盘突出髓核摘除术。"

    # 病程记录时间在入院时间之前
    mr["progress_note_time"] = generate_timestamp(base_time - timedelta(hours=2))

    # 体温记录时间为未来
    future_time = datetime.now() + timedelta(days=1)
    mr["vital_signs_temperature_time"] = generate_timestamp(future_time)

    mr["patient_id"] = generate_patient_id(index) + "T"

    return mr


def generate_batch_records(count: int = 100) -> list:
    """生成批量病历记录"""
    records = []
    base_time = datetime(2026, 4, 20, 9, 0)

    # 分配比例：正常10份，缺项30份，互斥30份，时间序30份
    normal_count = 10
    missing_count = 30
    exclusion_count = 30
    temporal_count = count - normal_count - missing_count - exclusion_count

    # 生成正常病历
    for i in range(normal_count):
        records.append(generate_complete_mr(i, base_time + timedelta(hours=i*0.5)))

    # 生成缺项病历
    for i in range(normal_count, normal_count + missing_count):
        records.append(generate_missing_mr(i, base_time + timedelta(hours=i*0.5)))

    # 生成互斥违规病历
    for i in range(normal_count + missing_count, normal_count + missing_count + exclusion_count):
        records.append(generate_exclusion_mr(i, base_time + timedelta(hours=i*0.5)))

    # 生成时间序违规病历
    for i in range(normal_count + missing_count + exclusion_count, count):
        records.append(generate_temporal_mr(i, base_time + timedelta(hours=i*0.5)))

    return records


def run_batch_analysis(records: list, engine: RuleEngine) -> dict:
    """运行批量分析"""
    results = {
        "total": len(records),
        "total_violations": 0,
        "missing_count": 0,
        "exclusion_count": 0,
        "temporal_count": 0,
        "scores": [],
        "times": [],
    }

    for i, record in enumerate(records):
        start_time = time.time()
        result = engine.analyze(record)
        elapsed = time.time() - start_time

        results["total_violations"] += result.violation_count
        results["missing_count"] += len(result.missing_fields)
        results["exclusion_count"] += len(result.exclusion_violations)
        results["temporal_count"] += len(result.temporal_violations)
        results["scores"].append(result.score_result.total_score)
        results["times"].append(elapsed)

        if (i + 1) % 20 == 0:
            print(f"  已处理 {i+1}/{len(records)} 份病历...")

    return results


def main():
    print("=" * 60)
    print("批量病历处理性能测试")
    print("=" * 60)

    # 创建输出目录
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 生成批量病历
    print("\n[1/4] 生成100份模拟病历...")
    records = generate_batch_records(100)
    print(f"  生成完成：{len(records)} 份")
    print(f"  - 正常病历: 10 份")
    print(f"  - 缺项病历: 30 份")
    print(f"  - 互斥违规病历: 30 份")
    print(f"  - 时间序违规病历: 30 份")

    # 保存批量病历文件
    print(f"\n[2/4] 保存批量病历到 {BATCH_FILE}...")
    with open(BATCH_FILE, 'w', encoding='utf-8') as f:
        yaml.dump_all(records, f, allow_unicode=True, default_flow_style=False)
    print(f"  保存完成")

    # 创建规则引擎
    print(f"\n[3/4] 初始化规则引擎...")
    engine = RuleEngine.from_yaml(str(DEFAULT_RULES_PATH))
    print(f"  规则引擎初始化完成")

    # 运行批量分析
    print(f"\n[4/4] 运行批量分析...")
    start_total = time.time()
    results = run_batch_analysis(records, engine)
    total_time = time.time() - start_total

    # 计算统计信息
    avg_score = sum(results["scores"]) / len(results["scores"])
    min_score = min(results["scores"])
    max_score = max(results["scores"])
    avg_time = sum(results["times"]) / len(results["times"])
    max_time = max(results["times"])

    # 输出性能报告
    print("\n" + "=" * 60)
    print("性能测试报告")
    print("=" * 60)
    print(f"总病历数: {results['total']}")
    print(f"总处理时间: {total_time:.2f} 秒")
    print(f"平均单份处理时间: {avg_time*1000:.2f} ms")
    print(f"最大单份处理时间: {max_time*1000:.2f} ms")
    print(f"是否满足 <1秒/份: {'是' if max_time < 1.0 else '否'}")
    print()
    print("-" * 60)
    print("分析结果统计")
    print("-" * 60)
    print(f"总违规数: {results['total_violations']}")
    print(f"缺失项总数: {results['missing_count']}")
    print(f"互斥违规总数: {results['exclusion_count']}")
    print(f"时间序违规总数: {results['temporal_count']}")
    print()
    print("-" * 60)
    print("评分统计")
    print("-" * 60)
    print(f"平均分: {avg_score:.1f}")
    print(f"最低分: {min_score:.1f}")
    print(f"最高分: {max_score:.1f}")

    # 保存性能报告
    report_path = OUTPUT_DIR / "performance_report.txt"
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("=" * 60 + "\n")
        f.write("批量病历处理性能测试报告\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"总病历数: {results['total']}\n")
        f.write(f"总处理时间: {total_time:.2f} 秒\n")
        f.write(f"平均单份处理时间: {avg_time*1000:.2f} ms\n")
        f.write(f"最大单份处理时间: {max_time*1000:.2f} ms\n")
        f.write(f"是否满足 <1秒/份: {'是' if max_time < 1.0 else '否'}\n\n")
        f.write("-" * 60 + "\n")
        f.write("分析结果统计\n")
        f.write("-" * 60 + "\n")
        f.write(f"总违规数: {results['total_violations']}\n")
        f.write(f"缺失项总数: {results['missing_count']}\n")
        f.write(f"互斥违规总数: {results['exclusion_count']}\n")
        f.write(f"时间序违规总数: {results['temporal_count']}\n\n")
        f.write("-" * 60 + "\n")
        f.write("评分统计\n")
        f.write("-" * 60 + "\n")
        f.write(f"平均分: {avg_score:.1f}\n")
        f.write(f"最低分: {min_score:.1f}\n")
        f.write(f"最高分: {max_score:.1f}\n")

    print(f"\n性能报告已保存到: {report_path}")

    # 验证是否满足性能要求
    if max_time < 1.0:
        print("\n[PASS] 性能测试通过：单份病历处理时间 < 1秒")
        return 0
    else:
        print("\n[FAIL] 性能测试未通过：部分病历处理时间 >= 1秒")
        return 1


if __name__ == "__main__":
    sys.exit(main())