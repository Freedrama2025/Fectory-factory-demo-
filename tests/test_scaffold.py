from pathlib import Path

def test_project_structure_exists():
    assert (Path("src") / "main.py").exists()
    assert (Path("tests") / "test_main.py").exists()
    assert (Path("requirements.txt")).exists()
