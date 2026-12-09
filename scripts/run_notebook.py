"""Execute all cells with the active project's interpreter, including the backtest."""
import nbformat
from nbclient import NotebookClient
from src.data_loader import ROOT


def main():
    path=ROOT/"notebooks/movie_recommendation.ipynb"
    notebook=nbformat.read(path,as_version=4)
    NotebookClient(notebook,kernel_name="python3",timeout=180,resources={"metadata":{"path":str(ROOT)}}).execute()
    nbformat.write(notebook,path)
    print(f"Executed {sum(c.cell_type=='code' for c in notebook.cells)} code cells.")


if __name__=="__main__":
    main()

