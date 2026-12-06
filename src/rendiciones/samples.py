import csv
import io
from datetime import timedelta

EMPLOYEES = (
    "Ana Quispe",
    "Bruno Cárdenas",
    "Carla Ríos",
    "Diego Paz",
    "Elena Soto",
    "Fabián Rojas",
    "Gina Torres",
    "Hugo Vera",
    "Inés Luna",
    "Joel Campos",
)
BASE = {
    "transporte": (24, 35, 42, 56, 63, 71, 48, 77),
    "alimentacion": (38, 46, 52, 64, 78, 95, 110, 88),
    "hospedaje": (180, 220, 260, 295, 310, 340, 240, 275),
}
CATEGORIES = ("transporte", "alimentacion", "hospedaje")
HEADER = ("id", "empleado", "fecha", "categoria", "monto", "comprobante", "autorizacion")


def sample_rows(today, count=40):
    rows = []
    for i in range(count):
        category = CATEGORIES[i % 3]
        days_ago = 33 - (8 + (i * 7) % 22)
        rows.append(
            {
                "id": f"R-{i + 1:03d}",
                "empleado": EMPLOYEES[i % len(EMPLOYEES)],
                "fecha": (today - timedelta(days=days_ago)).isoformat(),
                "categoria": category,
                "monto": BASE[category][(i * 5) % 8] + (i % 4) * 0.5,
                "comprobante": f"F001-{200 + i:06d}",
                "autorizacion": "",
            }
        )

    def put(number, **values):
        rows[number - 1].update(values)

    put(2, categoria="alimentacion", monto=146.8)
    put(6, categoria="hospedaje", monto=1850)
    put(9, categoria="transporte", monto=112)
    put(11, categoria="hospedaje", monto=420)
    put(14, categoria="alimentacion", monto=133)
    put(17, categoria="capacitacion", monto=90)
    put(20, comprobante="BOLETA 77")
    put(23, categoria="hospedaje", monto=1620)
    put(27, categoria="transporte", monto=96)
    put(31, categoria="hospedaje", monto=388)
    put(35, comprobante="F1-22")
    put(8, comprobante=rows[3]["comprobante"])
    put(12, fecha=(today - timedelta(days=45)).isoformat())
    put(18, empleado="")
    put(29, fecha=(today + timedelta(days=6)).isoformat())
    put(38, comprobante=rows[24]["comprobante"])
    return rows


def sample_csv(today):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=HEADER, lineterminator="\n")
    writer.writeheader()
    writer.writerows(sample_rows(today))
    return buffer.getvalue().encode("utf-8")
