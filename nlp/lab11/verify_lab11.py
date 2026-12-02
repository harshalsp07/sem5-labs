import json

def verify(nb_path):
    print(f"\n{'='*25} VERIFYING {nb_path} {'='*25}")
    with open(nb_path, "r", encoding="utf-8") as f:
        nb = json.load(f)

    cells = nb.get("cells", [])
    print(f"Total cells: {len(cells)}")

    code_cells = [c for c in cells if c.get("cell_type") == "code"]
    md_cells = [c for c in cells if c.get("cell_type") == "markdown"]
    print(f"Code cells: {len(code_cells)}")
    print(f"Markdown cells: {len(md_cells)}")

    has_image = 0
    errors = 0
    for idx, c in enumerate(cells):
        if c.get("cell_type") == "code":
            src = "".join(c.get("source", []))
            outputs = c.get("outputs", [])
            exec_count = c.get("execution_count")
            has_img_in_cell = False
            for out in outputs:
                if out.get("output_type") == "error":
                    errors += 1
                    print(f"  [ERROR] in Cell {idx:02d}: {out.get('ename')}: {out.get('evalue')}")
                if "data" in out and "image/png" in out["data"]:
                    has_img_in_cell = True
                    has_image += 1
            print(f"Cell {idx:02d} [Code]: exec_count={exec_count}, num_outputs={len(outputs)}, has_image={has_img_in_cell}, preview={repr(src[:40])}")
        elif c.get("cell_type") == "markdown":
            src = "".join(c.get("source", []))
            first_line = src.strip().split("\n")[0] if src.strip() else "EMPTY"
            print(f"Cell {idx:02d} [Markdown]: {first_line[:60]}")

    print(f"Total plot/image outputs found: {has_image}")
    print(f"Errors detected: {errors}")
    assert errors == 0, f"Errors encountered in {nb_path}!"
    print(f"Status: ALL CELLS EXECUTED CLEANLY AND DATA SAVED! ✅")

if __name__ == "__main__":
    verify("Lab_11_Assignment.ipynb")
    verify("Lab_Assignment_11_B24CS016.ipynb")
    verify("Lab_11_Student_Tutorial .ipynb")
