from flask import Flask, request, jsonify
import sqlite3
import time
import os

app = Flask(__name__)

# Render pakai folder root, jadi DB aman
DB_FILE = 'license.db'

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS keys
                 (key TEXT PRIMARY KEY, hwid TEXT, expires_at INTEGER, is_active INTEGER)''')
    conn.commit()
    conn.close()

init_db()

@app.route('/api/v1/auth', methods=['GET'])
def auth():
    key = request.args.get('key')
    hwid = request.args.get('hwid') 
    
    if not key:
        return jsonify({"status": "error", "msg": "Key required"}), 400

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT hwid, expires_at, is_active FROM keys WHERE key = ?", (key,))
    row = c.fetchone()
    
    if not row:
        conn.close(); return jsonify({"status": "error", "msg": "Key not found"}), 404
    
    db_hwid, expires_at, is_active = row
    
    if not is_active: 
        conn.close(); return jsonify({"status": "error", "msg": "Banned"}), 403
        
    if int(time.time()) > expires_at:
        c.execute("UPDATE keys SET is_active = 0 WHERE key = ?", (key,))
        conn.commit(); conn.close()
        return jsonify({"status": "error", "msg": "Expired"}), 403

    if db_hwid is None:
        c.execute("UPDATE keys SET hwid = ? WHERE key = ?", (hwid, key))
        conn.commit()
    elif db_hwid != hwid:
        conn.close()
        return jsonify({"status": "error", "msg": "HWID Mismatch"}), 403

    conn.close()
    return jsonify({"status": "success", "msg": "Welcome GM MODS"})

# Endpoint rahasia buat lu bikin key baru
@app.route('/api/v1/genkey', methods=['GET'])
def genkey():
    admin_pass = request.args.get('pass')
    if admin_pass != "RAHASIA_NEGARA": # GANTI PASSWORD INI
        return jsonify({"status": "error", "msg": "Unauthorized"}), 401
    
    import uuid
    new_key = f"GM-{str(uuid.uuid4())[:8].upper()}"
    expires = int(time.time()) + (1 * 86400) # 24 JAM
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO keys VALUES (?, NULL, ?, 1)", (new_key, expires))
    conn.commit(); conn.close()
    
    return jsonify({"status": "success", "key": new_key, "expires_in": "24 Hours"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8000)))
