"""Execute portfolio notebook cells in-process when kernel sockets are unavailable."""

import ast
import base64
import contextlib
import io
from pathlib import Path
import nbformat
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]


def execute():
    for path in sorted((ROOT / "notebooks").glob("*.ipynb")):
        notebook = nbformat.read(path, as_version=4)
        namespace = {"__name__": "__main__"}
        count = 0
        for cell in notebook.cells:
            if cell.cell_type != "code":
                continue
            count += 1
            cell.execution_count = count
            cell.outputs = []
            syntax = ast.parse(cell.source)
            last = None
            if syntax.body and isinstance(syntax.body[-1], ast.Expr):
                last = syntax.body.pop()
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                exec(compile(syntax, str(path), "exec"), namespace)
                result = (
                    eval(
                        compile(ast.Expression(last.value), str(path), "eval"),
                        namespace,
                    )
                    if last
                    else None
                )
            if stream.getvalue():
                cell.outputs.append(
                    nbformat.v4.new_output(
                        "stream", name="stdout", text=stream.getvalue()
                    )
                )
            if result is not None:
                data = {"text/plain": repr(result)}
                if hasattr(result, "_repr_html_"):
                    data["text/html"] = result._repr_html_()
                cell.outputs.append(
                    nbformat.v4.new_output(
                        "execute_result", execution_count=count, data=data
                    )
                )
            for number in plt.get_fignums():
                image = io.BytesIO()
                plt.figure(number).savefig(image, format="png", bbox_inches="tight")
                cell.outputs.append(
                    nbformat.v4.new_output(
                        "display_data",
                        data={"image/png": base64.b64encode(image.getvalue()).decode()},
                    )
                )
            plt.close("all")
        notebook.metadata["execution_note"] = (
            "All Python cells executed in-process; kernel TCP sockets unavailable in validation environment."
        )
        nbformat.write(notebook, path)
        print(path.name, "executed")


if __name__ == "__main__":
    execute()
