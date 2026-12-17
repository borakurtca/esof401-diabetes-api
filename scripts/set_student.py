"""Put your name and student ID into the Grafana dashboard title.

    python scripts/set_student.py "Bora Soyad" 20XXXXXXX

(The assignment asks for your name / ID to be visible in the screenshots.)
"""
import sys
from pathlib import Path

if len(sys.argv) != 3:
    sys.exit('usage: python scripts/set_student.py "Name Surname" STUDENT_ID')

name, sid = sys.argv[1], sys.argv[2]
path = Path(__file__).resolve().parent.parent / "grafana" / "dashboards" / "diabetes-api.json"
text = path.read_text(encoding="utf-8")
if "AD SOYAD (OGRENCI_NO)" not in text:
    sys.exit("placeholder not found - title was probably already changed")
path.write_text(text.replace("AD SOYAD (OGRENCI_NO)", f"{name} ({sid})"), encoding="utf-8")
print("dashboard title updated ->", f"{name} ({sid})")
