"""Rebuild everything from the raw export: clean data, SQLite model, SQL results, figures, checks."""
import runpy, pathlib
ROOT = pathlib.Path(__file__).resolve().parent
for step in ["src/clean.py", "src/run_queries.py", "src/figures.py", "tests/test_pipeline.py"]:
    print(f"\n### {step}")
    runpy.run_path(str(ROOT / step), run_name="__main__")
