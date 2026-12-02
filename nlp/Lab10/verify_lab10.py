import json

def verify():
    with open("Lab_Assignment_10.ipynb", "r", encoding="utf-8") as f:
        nb = json.load(f)

    cells = nb.get("cells", [])
    print(f"Total cells: {len(cells)}")

    code_cells = [c for c in cells if c.get("cell_type") == "code"]
    md_cells = [c for c in cells if c.get("cell_type") == "markdown"]
    print(f"Code cells: {len(code_cells)}")
    print(f"Markdown cells: {len(md_cells)}")

    print("\n--- Inspecting Code Cells ---")
    unexecuted_code_cells = []
    has_image = 0
    for idx, c in enumerate(cells):
        if c.get("cell_type") == "code":
            src = "".join(c.get("source", []))
            outputs = c.get("outputs", [])
            exec_count = c.get("execution_count")
            has_img_in_cell = False
            for out in outputs:
                if "data" in out and "image/png" in out["data"]:
                    has_img_in_cell = True
                    has_image += 1
            if not outputs:
                unexecuted_code_cells.append((idx, src[:50]))
            print(f"Cell {idx:02d} [Code]: exec_count={exec_count}, num_outputs={len(outputs)}, has_image={has_img_in_cell}, preview={repr(src[:40])}")
        elif c.get("cell_type") == "markdown":
            src = "".join(c.get("source", []))
            first_line = src.strip().split("\n")[0] if src.strip() else "EMPTY"
            print(f"Cell {idx:02d} [Markdown]: {first_line[:60]}")

    print(f"\nTotal image outputs found: {has_image}")
    print(f"Unexecuted / empty code cells: {len(unexecuted_code_cells)}")
    for u in unexecuted_code_cells:
        print(f"  Cell {u[0]}: {u[1]}")

if __name__ == "__main__":
    verify()
