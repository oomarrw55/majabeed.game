import uuid
import random
from flask import Flask, jsonify, request, render_template
from flask_socketio import SocketIO, emit, join_room

app = Flask(__name__)
app.config['SECRET_KEY'] = 'majabeed_secret_key_2026'

# تفعيل السوكيت والسماح بالاتصال من المتصفح بدون حظر الصلاحيات (CORS)
socketio = SocketIO(app, cors_allowed_origins="*")

# قواعد البيانات المؤقتة لحفظ اللاعبين والغرف
USERS = {}
ROOMS = {}


@app.route('/')
def index():
    return render_template('index.html')


# 1. الرابط المخصص لاستقبال الحساب (الاسم والصورة) للتخلص من خطأ الاتصال
@app.route('/api/register', methods=['POST'])
def register():
    data = request.json or {}
    name = data.get('name', '').strip()
    avatar = data.get('avatar', '')

    if not name:
        return jsonify({'error': 'الاسم مطلوب'}), 400

    user_id = str(uuid.uuid4())[:8]
    USERS[user_id] = {'name': name, 'avatar': avatar}
    return jsonify({'user_id': user_id})


# 2. رابط جلب السيرفرات المتوفرة في القائمة
@app.route('/api/servers', methods=['GET'])
def get_servers():
    server_list = []
    for r_id, r_data in ROOMS.items():
        server_list.append({
            'id': r_id,
            'name': r_data['name'],
            'players': len(r_data['players']),
            'has_password': bool(r_data['password']),
            'status': r_data['status']
        })
    return jsonify(server_list)


# 3. رابط إنشاء خادم (غرفة) جديدة
@app.route('/api/servers/create', methods=['POST'])
def create_server():
    data = request.json or {}
    name = data.get('name', '').strip()
    password = data.get('password', '')
    user_id = data.get('user_id')

    if not name or not user_id:
        return jsonify({'error': 'بيانات ناقصة'}), 400

    room_id = "RM_" + str(random.randint(1000, 9999))
    ROOMS[room_id] = {
        'name': name,
        'password': password,
        'host_id': user_id,
        'players': [],
        'status': 'waiting',
        'game_state': {}
    }
    return jsonify({'server_id': room_id})


# 4. رابط الدخول والتحقق من كلمة مرور السيرفر
@app.route('/api/servers/join', methods=['POST'])
def join_server():
    data = request.json or {}
    server_id = data.get('server_id')
    password = data.get('password', '')

    if server_id not in ROOMS:
        return jsonify({'error': 'السيرفر غير موجود'}), 404

    room = ROOMS[server_id]
    if room['password'] and room['password'] != password:
        return jsonify({'error': '❌ كلمة المرور غير صحيحة'}), 400

    return jsonify({'success': True})


# ===== أحداث الـ WebSockets (الاتصال اللحظي داخل اللعبة) =====
@socketio.on('join_personal_room')
def on_personal(data):
    user_id = data.get('user_id')
    if user_id:
        join_room(user_id)


@socketio.on('join_server_room')
def on_join(data):
    room_id = data.get('server_id')
    user_id = data.get('user_id')

    if room_id in ROOMS and user_id in USERS:
        join_room(room_id)
        room = ROOMS[room_id]

        if user_id not in [p['id'] for p in room['players']]:
            room['players'].append({
                'id': user_id,
                'name': USERS[user_id]['name'],
                'avatar': USERS[user_id]['avatar']
            })

        emit('players_update', {
            'players': room['players'],
            'host_id': room['host_id']
        }, to=room_id)


if __name__ == '__main__':
    # تشغيل السيرفر مع الإذن الأمني المثالي لمنع توقف المحرك التلقائي
    socketio.run(app, debug=True, port=5000, allow_unsafe_werkzeug=True)