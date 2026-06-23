import os
import datetime
from dotenv import load_dotenv
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy

load_dotenv()

app = Flask(__name__)

# ── DATABASE CONFIG ──────────────────────────────────────────
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
    'DATABASE_URL',
    'sqlite:///project2.db'   # Default SQLite
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)


# ── USER SCHEMA (Blueprint) ──────────────────────────────────
class User(db.Model):
    __tablename__ = 'users'

    id         = db.Column(db.Integer, primary_key=True)
    email      = db.Column(db.String(255), unique=True, nullable=False)  # UNIQUE - no duplicates
    password   = db.Column(db.String(255), nullable=False)
    age        = db.Column(db.Integer, db.CheckConstraint('age >= 0'))   # CHECK age >= 0
    is_active  = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

    def to_dict(self):
        return {
            'id':         self.id,
            'email':      self.email,
            'age':        self.age,
            'is_active':  self.is_active,
            'created_at': self.created_at.isoformat() + 'Z'
        }


with app.app_context():
    db.create_all()   


# ── CREATE ── POST /users ────────────────────────────────────
@app.route('/users', methods=['POST'])
def create_user():
    data = request.get_json()

    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'email or password are required!'}), 400

    if data.get('age') is not None and data['age'] < 0:
        return jsonify({'error': 'Age cannot be less then 0'}), 400

    try:
        new_user = User(
            email    = data['email'],
            password = data['password'], 
            age      = data.get('age')
        )
        db.session.add(new_user)
        db.session.commit()
        return jsonify({'message': 'User created!', 'user': new_user.to_dict()}), 201

    except Exception as e:
        db.session.rollback()
        if 'UNIQUE' in str(e).upper() or 'unique' in str(e).lower():
            return jsonify({'error': f'{data["email"]} already exist'}), 409  # Conflict
        return jsonify({'error': str(e)}), 500


# ── READ ALL ── GET /users ───────────────────────────────────
@app.route('/users', methods=['GET'])
def get_all_users():
    users = User.query.all()
    return jsonify({'count': len(users), 'users': [u.to_dict() for u in users]}), 200


# ── READ ONE ── GET /users/<id> ──────────────────────────────
@app.route('/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': f'User ID {user_id} not found!'}), 404
    return jsonify({'user': user.to_dict()}), 200


# ── UPDATE ── PUT /users/<id> ────────────────────────────────
@app.route('/users/<int:user_id>', methods=['PUT'])
def update_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': f'User ID {user_id} not found!'}), 404

    data = request.get_json()
    if 'age' in data:
        if data['age'] < 0:
            return jsonify({'error': 'Age cant be a negative'}), 400
        user.age = data['age']
    if 'is_active' in data:
        user.is_active = data['is_active']
    if 'email' in data:
        user.email = data['email']

    try:
        db.session.commit()
        return jsonify({'message': 'Updated!', 'user': user.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ── DELETE ── DELETE /users/<id> ─────────────────────────────
@app.route('/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': f'User ID {user_id} not found!'}), 404
    db.session.delete(user)
    db.session.commit()
    return '', 204  # 204 No Content


if __name__ == '__main__':
    print("P2 CRUD Running → http://localhost:5000/users")
    app.run(debug=True, port=5000)