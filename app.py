from flask import Flask, jsonify, render_template, request
import sqlite3
import os
import pandas as pd

app = Flask(__name__)

# ================= DATABASE =================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "keluarga.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ================= INIT =================
def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
    CREATE TABLE IF NOT EXISTS keluarga (
        id INTEGER PRIMARY KEY,
        nama TEXT,
        generasi TEXT,
        parent_id INTEGER,
        nama_panggilan TEXT,
        tanggal_lahir TEXT,
        keterangan TEXT
    )
    """)
    conn.commit()
    conn.close()


init_db()


# ================= BUILD TREE =================
def build_tree(parent_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, nama, generasi
        FROM keluarga 
        WHERE parent_id = ? AND generasi != 'pasangan'
    """, (parent_id,))
    rows = cursor.fetchall()

    tree = []
    for row in rows:

        # pasangan
        cursor.execute("""
            SELECT nama FROM keluarga 
            WHERE parent_id = ? AND generasi = 'pasangan'
        """, (row["id"],))
        pasangan = cursor.fetchone()

        nama = row["nama"]
        if pasangan:
            nama = f"{nama} ❤️ {pasangan['nama']}"

        node = {
            "id": row["id"],
            "name": nama,
            "generasi": row["generasi"],
            "children": build_tree(row["id"])
        }

        tree.append(node)

    conn.close()
    return tree


# ================= TREE =================
@app.route('/tree')
def tree():
    data = {
        "name": "ROESTAMAR❤️NASRI FATEMAH",
        "children": build_tree(1)
    }
    return jsonify(data)


# ================= HALAMAN =================
@app.route('/')
def index():
    return render_template('tree.html')


# ================= DETAIL =================
@app.route('/detail/<int:id>')
def detail(id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, nama, generasi,
               nama_panggilan, tanggal_lahir, keterangan
        FROM keluarga
        WHERE id = ?
    """, (id,))

    data = cursor.fetchone()
    conn.close()

    if data:
        return jsonify(dict(data))
    return jsonify({"error": "tidak ditemukan"})


# ================= TAMBAH =================
@app.route('/tambah', methods=['POST'])
def tambah():
    nama = request.form['nama']
    generasi = request.form['generasi']
    parent_id = request.form['parent_id']

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO keluarga (nama, generasi, parent_id)
        VALUES (?, ?, ?)
    """, (nama, generasi, parent_id))

    conn.commit()
    conn.close()

    return jsonify({"status": "sukses"})


# ================= LIST =================
@app.route('/list')
def list_data():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT id, nama FROM keluarga")
    rows = cursor.fetchall()

    conn.close()

    return jsonify([dict(row) for row in rows])


# ================= IMPORT =================
@app.route('/import', methods=['POST'])
def import_excel():
    file = request.files['file']
    df = pd.read_excel(file)

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM keluarga")

    # fungsi clean (biar tidak ada "nan")
    def clean(val):
        if pd.isna(val):
            return ""
        return str(val).strip()

    for i, row in df.iterrows():

        id_val = int(row['id'])
        nama = str(row['nama']).strip()
        generasi = str(row['generasi']).strip()

        parent_id = row['parent_id']
        if pd.isna(parent_id):
            parent_id = None
        else:
            parent_id = int(parent_id)

        nama_panggilan = clean(row.get('NAMA PANGGILAN'))
        tanggal_lahir = clean(row.get('TANGGAL LAHIR'))
        keterangan = clean(row.get('KETERANGAN'))

        cursor.execute("""
            INSERT INTO keluarga 
            (id, nama, generasi, parent_id, nama_panggilan, tanggal_lahir, keterangan)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            id_val,
            nama,
            generasi,
            parent_id,
            nama_panggilan,
            tanggal_lahir,
            keterangan
        ))

    conn.commit()
    conn.close()

    return jsonify({"status": "import sukses"})


# ================= RUN =================
if __name__ == '__main__':
    app.run(debug=True)