def get_class_list():
    """Returns the full list of 21 classes for the institution."""
    classes = []
    grades = [
        ("الأولى إعدادي", 7),
        ("الثانية إعدادي", 7),
        ("الثالثة إعدادي", 7)
    ]
    
    for label, count in grades:
        for i in range(1, count + 1):
            classes.append(f"{label} {i}")
            
    return classes
