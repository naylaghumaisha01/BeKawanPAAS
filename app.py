
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from pathlib import Path
from datetime import datetime
from threading import RLock
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import json
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "bekawan-local-secret-key")

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

LOCK = RLock()

FILES = {
    "mahasiswa": DATA_DIR / "mahasiswa.json",
    "kendaraan": DATA_DIR / "kendaraan.json",
    "area_parkir": DATA_DIR / "area_parkir.json",
    "data_parkir": DATA_DIR / "data_parkir.json",
    "users": DATA_DIR / "users.json"
}

ID_FIELDS = {
    "mahasiswa": "id_mahasiswa",
    "kendaraan": "id_kendaraan",
    "area_parkir": "id_area",
    "data_parkir": "id_data"
}


def read_data(entity):
    path = FILES[entity]

    with LOCK:
        if not path.exists():
            path.write_text("[]", encoding="utf-8")

        try:
            result = json.loads(path.read_text(encoding="utf-8"))
            return result if isinstance(result, list) else []
        except (json.JSONDecodeError, TypeError):
            return []


def write_data(entity, data):
    with LOCK:
        FILES[entity].write_text(
            json.dumps(data, indent=4, ensure_ascii=False),
            encoding="utf-8"
        )


def initialize_files():
    for entity in FILES:
        if not FILES[entity].exists():
            write_data(entity, [])

    # Menyesuaikan ID data lama agar cocok dengan JavaScript.
    for entity, id_field in ID_FIELDS.items():
        data = read_data(entity)
        changed = False

        for index, item in enumerate(data, start=1):
            if id_field not in item:
                item[id_field] = item.get("id", index)
                changed = True

            item[id_field] = int(item[id_field])

            if "id" in item:
                del item["id"]
                changed = True

        if changed:
            write_data(entity, data)


def next_id(data, id_field):
    return max(
        [int(item.get(id_field, 0)) for item in data],
        default=0
    ) + 1


def error(message, status=400):
    return jsonify({
        "success": False,
        "message": message
    }), status


def success(data=None, message="Berhasil", status=200):
    return jsonify({
        "success": True,
        "message": message,
        "data": data
    }), status


def login_required_api(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return error("Silakan login terlebih dahulu.", 401)
        return func(*args, **kwargs)
    return wrapper


def active_parking(item):
    return not item.get("waktu_keluar") and item.get("status") != "keluar"


def get_student(nim):
    return next(
        (m for m in read_data("mahasiswa")
         if str(m.get("nim", "")).strip() == str(nim).strip()),
        None
    )


def get_dashboard():
    students = read_data("mahasiswa")
    vehicles = read_data("kendaraan")
    areas = read_data("area_parkir")
    parking = read_data("data_parkir")

    active = [p for p in parking if active_parking(p)]
    area_result = []

    for area in areas:
        area_id = area.get("id_area")
        capacity = int(area.get("kapasitas", 0) or 0)

        occupied = sum(
            1 for p in active
            if str(p.get("id_area")) == str(area_id)
        )

        available = max(capacity - occupied, 0)
        percentage = round((occupied / capacity) * 100) if capacity else 0

        area_result.append({
            **area,
            "terisi": occupied,
            "tersedia": available,
            "persentase": percentage
        })

    total_capacity = sum(
        int(a.get("kapasitas", 0) or 0) for a in areas
    )

    occupied_total = len(active)

    return {
        "total_kapasitas": total_capacity,
        "terisi": occupied_total,
        "tersedia": max(total_capacity - occupied_total, 0),
        "mahasiswa": len(students),
        "total_kendaraan": len(vehicles),
        "area": area_result
    }


def enriched_history():
    parking = read_data("data_parkir")
    students = read_data("mahasiswa")
    vehicles = read_data("kendaraan")
    areas = read_data("area_parkir")

    result = []

    for item in parking:
        row = dict(item)

        vehicle = next(
            (v for v in vehicles
             if str(v.get("id_kendaraan")) == str(item.get("id_kendaraan"))),
            {}
        )

        student = next(
            (m for m in students
             if str(m.get("id_mahasiswa")) == str(vehicle.get("id_mahasiswa"))),
            {}
        )

        area = next(
            (a for a in areas
             if str(a.get("id_area")) == str(item.get("id_area"))),
            {}
        )

        row["nama_mahasiswa"] = (
            row.get("nama_mahasiswa") or student.get("nama", "-")
        )
        row["nim"] = row.get("nim") or student.get("nim", "-")
        row["nomor_polisi"] = (
            row.get("nomor_polisi") or vehicle.get("nomor_polisi", "-")
        )
        row["nama_area"] = (
            row.get("nama_area") or area.get("nama_area", "-")
        )

        result.append(row)

    return sorted(
        result,
        key=lambda x: x.get("id_data", 0),
        reverse=True
    )


# REGISTER
@app.route("/register", methods=["GET", "POST"])
def register():
    if "user" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not nama or not email or not password:
            return render_template(
                "register.html",
                error="Semua kolom wajib diisi!"
            )

        if len(password) < 6:
            return render_template(
                "register.html",
                error="Password minimal 6 karakter!"
            )

        users = read_data("users")

        if any(u.get("email") == email for u in users):
            return render_template(
                "register.html",
                error="Email sudah terdaftar!"
            )

        users.append({
            "id": next_id(users, "id"),
            "nama": nama,
            "email": email,
            "password": generate_password_hash(password)
        })

        write_data("users", users)
        return redirect(url_for("login"))

    return render_template("register.html")


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():
    if "user" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        for user in read_data("users"):
            if (
                user.get("email") == email
                and check_password_hash(user.get("password", ""), password)
            ):
                session.clear()
                session["user"] = {
                    "id": user["id"],
                    "nama": user["nama"],
                    "email": user["email"]
                }
                return redirect(url_for("index"))

        return render_template(
            "login.html",
            error="Email atau password salah!"
        )

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
def index():
    if "user" not in session:
        return redirect(url_for("login"))

    return render_template("index.html", user=session["user"])


# DASHBOARD
@app.route("/api/dashboard")
@login_required_api
def api_dashboard():
    return success(get_dashboard())


# CRUD DATA
@app.route(
    "/api/<entity>",
    defaults={"item_id": None},
    methods=["GET", "POST"]
)
@app.route(
    "/api/<entity>/<int:item_id>",
    methods=["PUT", "DELETE"]
)
@login_required_api
def api_crud(entity, item_id):
    if entity not in ID_FIELDS:
        return error("Entity tidak ditemukan.", 404)

    id_field = ID_FIELDS[entity]
    data = read_data(entity)

    if request.method == "GET":
        return success(data)

    if request.method == "POST":
        body = request.get_json(silent=True) or {}

        if not body:
            return error("Data tidak boleh kosong.")

        if entity == "mahasiswa":
            if not body.get("nim") or not body.get("nama"):
                return error("NIM dan nama wajib diisi.")

            if any(str(x.get("nim")) == str(body["nim"]) for x in data):
                return error("NIM sudah terdaftar.")

        body[id_field] = next_id(data, id_field)

        for key in ("id_mahasiswa", "id_kendaraan", "id_area", "kapasitas"):
            if key in body and body[key] not in (None, ""):
                body[key] = int(body[key])

        if entity == "data_parkir":
            body.setdefault("waktu_keluar", None)
            body.setdefault("status", "masuk" if not body["waktu_keluar"] else "keluar")

        data.append(body)
        write_data(entity, data)

        return success(body, "Data berhasil ditambahkan.", 201)

    index = next(
        (
            i for i, item in enumerate(data)
            if int(item.get(id_field, -1)) == item_id
        ),
        None
    )

    if index is None:
        return error("Data tidak ditemukan.", 404)

    if request.method == "PUT":
        body = request.get_json(silent=True) or {}
        updated = {**data[index], **body}
        updated[id_field] = item_id

        for key in ("id_mahasiswa", "id_kendaraan", "id_area", "kapasitas"):
            if key in updated and updated[key] not in (None, ""):
                updated[key] = int(updated[key])

        if entity == "data_parkir":
            updated["status"] = (
                "keluar" if updated.get("waktu_keluar") else "masuk"
            )

        data[index] = updated
        write_data(entity, data)

        return success(updated, "Data berhasil diperbarui.")

    data.pop(index)
    write_data(entity, data)
    return success(None, "Data berhasil dihapus.")


# VERIFIKASI MAHASISWA
@app.route("/api/lookup/mahasiswa")
@login_required_api
def lookup_mahasiswa():
    nim = request.args.get("nim", "").strip()

    if not nim:
        return error("Masukkan NIM terlebih dahulu.")

    mahasiswa = get_student(nim)

    if not mahasiswa:
        return error("Mahasiswa tidak ditemukan.", 404)

    kendaraan = [
        v for v in read_data("kendaraan")
        if str(v.get("id_mahasiswa")) == str(mahasiswa.get("id_mahasiswa"))
    ]

    return success({
        "mahasiswa": mahasiswa,
        "kendaraan": kendaraan
    })


# PARKIR MASUK
@app.route("/api/parkir/masuk", methods=["POST"])
@login_required_api
def parkir_masuk():
    body = request.get_json(silent=True) or {}

    nim = str(body.get("nim", "")).strip()

    try:
        vehicle_id = int(body.get("id_kendaraan"))
        area_id = int(body.get("id_area"))
    except (ValueError, TypeError):
        return error("Kendaraan dan area parkir wajib dipilih.")

    mahasiswa = get_student(nim)

    if not mahasiswa:
        return error("Mahasiswa tidak ditemukan.")

    kendaraan = next(
        (v for v in read_data("kendaraan")
         if int(v.get("id_kendaraan", -1)) == vehicle_id),
        None
    )

    if not kendaraan:
        return error("Kendaraan tidak ditemukan.")

    if str(kendaraan.get("id_mahasiswa")) != str(mahasiswa.get("id_mahasiswa")):
        return error("Kendaraan bukan milik mahasiswa tersebut.")

    area = next(
        (a for a in read_data("area_parkir")
         if int(a.get("id_area", -1)) == area_id),
        None
    )

    if not area:
        return error("Area parkir tidak ditemukan.")

    parking = read_data("data_parkir")

    if any(
        str(p.get("id_kendaraan")) == str(vehicle_id)
        and active_parking(p)
        for p in parking
    ):
        return error("Kendaraan ini masih tercatat sedang parkir.")

    occupied = sum(
        1 for p in parking
        if str(p.get("id_area")) == str(area_id) and active_parking(p)
    )

    if occupied >= int(area.get("kapasitas", 0)):
        return error("Area parkir sudah penuh.")

    item = {
        "id_data": next_id(parking, "id_data"),
        "nim": mahasiswa["nim"],
        "nama_mahasiswa": mahasiswa["nama"],
        "id_kendaraan": vehicle_id,
        "nomor_polisi": kendaraan["nomor_polisi"],
        "id_area": area_id,
        "nama_area": area["nama_area"],
        "waktu_masuk": datetime.now().isoformat(timespec="seconds"),
        "waktu_keluar": None,
        "status": "masuk"
    }

    parking.append(item)
    write_data("data_parkir", parking)

    return success(item, "Parkir berhasil masuk.", 201)


# PARKIR KELUAR BERDASARKAN NIM

@app.route("/api/parkir/keluar", methods=["POST"])
@login_required_api
def parkir_keluar():
    body = request.get_json(silent=True) or {}
    nim = str(body.get("nim", "")).strip()

    if not nim:
        return error("Masukkan NIM terlebih dahulu.")

    parking = read_data("data_parkir")
    vehicles = read_data("kendaraan")
    students = read_data("mahasiswa")

    target = None

    for item in parking:
        if not active_parking(item):
            continue

        # Cari NIM langsung dari transaksi jika tersedia
        student_nim = str(item.get("nim", "")).strip()

        # Jika NIM tidak tersimpan, cari melalui kendaraan
        if not student_nim:
            vehicle = next(
                (
                    v for v in vehicles
                    if str(v.get("id_kendaraan")) ==
                    str(item.get("id_kendaraan"))
                ),
                None
            )

            if vehicle:
                student = next(
                    (
                        s for s in students
                        if str(s.get("id_mahasiswa")) ==
                        str(vehicle.get("id_mahasiswa"))
                    ),
                    None
                )

                if student:
                    student_nim = str(student.get("nim", "")).strip()

        if student_nim == nim:
            target = item
            break

    if target is None:
        return error(
            "Parkir aktif untuk NIM tersebut tidak ditemukan. Pastikan mahasiswa sudah melakukan Parkir Masuk.",
            404
        )

    target["nim"] = nim
    target["waktu_keluar"] = datetime.now().isoformat(
        timespec="seconds"
    )
    target["status"] = "keluar"

    write_data("data_parkir", parking)

    return success(target, "Parkir berhasil keluar.")

# RIWAYAT PARKIR
@app.route("/api/riwayat")
@login_required_api
def riwayat():
    return success(enriched_history())


@app.route("/api/health")
def health():
    return jsonify({
        "success": True,
        "status": "ok",
        "message": "ParkirTULT berjalan"
    })


initialize_files()

if __name__ == "__main__":
    app.run(debug=True)
