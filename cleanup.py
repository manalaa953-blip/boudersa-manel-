import os

files_to_delete = [
    r"c:\Users\micro\Desktop\mon app\my_project\templates\dashboard.html",
    r"c:\Users\micro\Desktop\mon app\my_project\templates\dashboard_modern.html",
    r"c:\Users\micro\Desktop\mon app\my_project\your_app\migrations\0006_alter_doctor_options_alter_measurement_options_and_more.py",
    r"c:\Users\micro\Desktop\mon app\my_project\your_app\migrations\0007_alter_doctor_options_alter_measurement_options_and_more.py",
]

for file_path in files_to_delete:
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            print(f"Deleted: {file_path}")
        else:
            print(f"Not found: {file_path}")
    except Exception as e:
        print(f"Error deleting {file_path}: {e}")
