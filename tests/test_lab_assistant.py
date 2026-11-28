from datetime import date

from lab_assistant import (
    KnowledgeBase,
    answer_question,
    calibration_status,
    equipment_by_status,
    find_asset,
    load_inventory,
)


def test_inventory_has_expected_counts():
    inventory = load_inventory()
    out_of_service = equipment_by_status(inventory, ("Out of service",))
    maintenance = equipment_by_status(inventory, ("Maintenance",))

    assert len(inventory) == 40
    assert len(out_of_service) == 4
    assert len(maintenance) == 2


def test_empty_calibration_is_unknown():
    row = {"last_calibration_date": "", "notes": ""}
    assert calibration_status(row, date(2026, 11, 28)) == "unknown"


def test_esd_tester_is_calibration_exception():
    row = {
        "last_calibration_date": "",
        "notes": "no calibration required",
    }
    assert calibration_status(row, date(2026, 11, 28)) == "not_required"


def test_asset_lookup():
    inventory = load_inventory()
    asset = find_asset(inventory, "LAB-104")

    assert asset is not None
    assert asset["status"] == "Out of service"
    assert "Display blank" in asset["notes"]


def test_status_question_is_grounded_in_csv():
    answer, evidence = answer_question(
        "Which test instruments are out of service or in maintenance?",
    )

    assert "LAB-104" in answer
    assert "LAB-122" in answer
    assert "LAB-149" in answer
    assert evidence == []


def test_missing_fact_is_refused():
    answer, evidence = answer_question(
        "What is the torque for the PLC trainer terminals?",
        knowledge=KnowledgeBase(),
    )

    assert "cannot answer" in answer.lower()
