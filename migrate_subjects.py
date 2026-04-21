"""Migration script to create the subjects table and seed default subjects."""
from app import app, db
from models import Subject

DEFAULT_SUBJECTS = {
    'الأولى إعدادي': [
        ('اللغة العربية', 5, None),
        ('اللغة الفرنسية', 5, None),
        ('الرياضيات', 5, None),
        ('الاجتماعيات', 3, None),
        ('علوم الحياة والأرض', 2, None),
        ('الفيزياء والكيمياء', 2, None),
        ('التربية الإسلامية', 2, None),
        ('اللغة الإنجليزية', 2, None),
        ('التربية البدنية', 1, None),
        ('التربية التشكيلية', 1, None),
        ('الإعلاميات', 1, None),
    ],
    'الثانية إعدادي': [
        ('اللغة العربية', 5, None),
        ('اللغة الفرنسية', 5, None),
        ('الرياضيات', 5, None),
        ('الاجتماعيات', 3, None),
        ('علوم الحياة والأرض', 2, None),
        ('الفيزياء والكيمياء', 2, None),
        ('التربية الإسلامية', 2, None),
        ('اللغة الإنجليزية', 2, None),
        ('التربية البدنية', 1, None),
        ('التربية الفنية', 1, None),
        ('الإعلاميات', 1, None),
    ],
    'الثالثة إعدادي': [
        ('اللغة العربية', 5, 3),
        ('اللغة الفرنسية', 5, 3),
        ('الرياضيات', 5, 3),
        ('الاجتماعيات', 3, 1),
        ('علوم الحياة والأرض', 2, 1),
        ('الفيزياء والكيمياء', 2, 1),
        ('التربية الإسلامية', 2, 1),
        ('اللغة الإنجليزية', 2, None),
        ('التربية البدنية', 1, None),
    ],
}

with app.app_context():
    db.create_all()
    
    # Only seed if table is empty
    if Subject.query.count() == 0:
        for level, subjects in DEFAULT_SUBJECTS.items():
            for name, coeff, regional_coeff in subjects:
                sub = Subject(
                    name=name,
                    level=level,
                    coefficient=coeff,
                    regional_coefficient=regional_coeff
                )
                db.session.add(sub)
        db.session.commit()
        print(f"Seeded {Subject.query.count()} subjects successfully!")
    else:
        print(f"Subjects table already has {Subject.query.count()} records. Skipping seed.")
    
    print("Migration complete.")
