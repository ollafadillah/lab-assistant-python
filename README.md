# Pack 01 - Training Lab Equipment Assistant

Scenario: a campus electronics laboratory (Room B-204) where students ask about
safety rules, instrument operation, calibration, faults and equipment status.

## PDF documents (knowledge base, 6 pages each)

| File | Code | Pages 1-3 | Pages 4-6 |
|------|------|-----------|-----------|
| `Lab_Safety_Manual__LAB-SAFE-001.pdf` | LAB-SAFE-001 | 1 purpose and general rules, 2 electrical / ESD / chemical safety, 3 emergency procedures and prohibited actions | 4 chemical inventory and handling, 5 opening, closing and inspection routine, 6 emergencies, drills and records |
| `Instrument_Operation_Guide__LAB-OP-002.pdf` | LAB-OP-002 | 1 multimeter, 2 bench power supply, 3 soldering station, PLC trainer and calibration table | 4 oscilloscope and function generator, 5 consumables, probes and spare parts, 6 shutdown, storage and transport |
| `Fault_Reporting_Procedure__LAB-FRP-003.pdf` | LAB-FRP-003 | 1 severity classes S1-S4, 2 reporting steps and escalation, 3 follow-up and monthly review | 4 fault report form fields, 5 common faults and first checks, 6 loaner equipment and follow-up metrics |

## CSV data (`equipment_inventory.csv`, 40 assets)

| Column | Meaning | Example |
|--------|---------|---------|
| `asset_id` | Asset identifier printed on the equipment | `LAB-104` |
| `equipment_name` | Equipment group | `Digital multimeter` |
| `model` | Commercial model name | `Fluke 117` |
| `location` | Bench or area in the laboratory | `Bench A4` |
| `status` | `In service`, `Out of service`, `Maintenance` | `Out of service` |
| `last_calibration_date` | Last calibration, ISO date, may be empty | `2025-03-14` |
| `responsible_technician` | Technician responsible for the asset | `M. Trabelsi` |
| `notes` | Free-text remarks, fault references | `Display blank; FR-2025-041` |

## Data quality issues (useful for module A input validation)

- Ten assets have an empty `last_calibration_date` (LAB-105, LAB-125, LAB-130,
  LAB-131, LAB-132, LAB-134, LAB-140, LAB-145, LAB-153, LAB-156), so a
  "calibration overdue" tool must not treat an empty value as overdue.
- Four assets are out of service (LAB-104, LAB-113, LAB-132, LAB-140) and two
  are in maintenance (LAB-122, LAB-149).
- `notes` mixes English text with fault codes, so a tool that filters by status
  must not rely on `notes`.
- One row (LAB-153) is an ESD tester with an empty calibration date and the note
  "no calibration required", which is a genuine exception, not missing data.

## Example questions

1. "What is the maximum bench voltage allowed for student work?" (page 2)
2. "How much isopropyl alcohol may be stored in the cabinet?" (page 4)
3. "Which test instruments are out of service or in maintenance?" (CSV query)
4. "What is the torque for the PLC trainer terminals?" (no evidence: must refuse)

## Run the project

```powershell
.\\.venv\\Scripts\\python.exe -m streamlit run app.py
```

Open the local URL shown by Streamlit. The application reads the PDFs and CSV
from `data/` on startup. It does not require an API key.

## Run tests

```powershell
.\\.venv\\Scripts\\python.exe -m pytest -q
```
