import os
from app import create_app
from app.database import db
from app.database.seed import seed_database

app = create_app()

with app.app_context():
    db.create_all()
    # Check if seeded
    from app.database.models import User
    if not User.query.filter_by(username='exam.admin').first() and not User.query.filter_by(role='admin').first():
        print("Database not initialized. Running seed...")
        seed_database(app)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"==================================================")
    print(f"AI Powered Automated AnswerSheet Evaluation System Server Starting...")
    print(f"Server URL: http://127.0.0.1:{port}")
    print(f"Portals:")
    print(f"  - Admin Portal:   http://127.0.0.1:{port}/login (exam.admin / bceoffice@2026)")
    print(f"  - Teacher Portal: http://127.0.0.1:{port}/login (prof.savitha / Teacher@123)")
    print(f"  - Student Portal: http://127.0.0.1:{port}/student/lookup")
    print(f"==================================================")
    app.run(host='0.0.0.0', port=port, debug=True)
