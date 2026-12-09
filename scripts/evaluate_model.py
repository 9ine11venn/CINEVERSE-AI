import json
import argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.data_loader import load_raw, ROOT, OUTPUT, fingerprint
from src.evaluation import evaluate, validate, validation_prefix
from src.fusion import selection


def main(phase="all"):
    OUTPUT.mkdir(exist_ok=True)
    raw = load_raw()
    if phase in ("all", "validation"):
        grid, audit, chosen = validate(validation_prefix(raw))
        grid.to_csv(OUTPUT/"validation.csv", index=False)
        (OUTPUT/"validation.json").write_text(json.dumps(audit, indent=2),encoding="utf-8")
        (OUTPUT/"selection.json").write_text(json.dumps(chosen, indent=2),encoding="utf-8")
        print(grid.to_string(index=False))
        print(chosen)
    if phase == "validation":
        return
    chosen = selection()
    results, audit = evaluate(raw, chosen=chosen)
    results.to_csv(OUTPUT / "evaluation.csv", index=False)
    (OUTPUT / "evaluation.json").write_text(json.dumps(dict(protocol=audit, selection=chosen, data_sha256=fingerprint(),
                                                 results=results.to_dict("records")), indent=2), encoding="utf-8")
    figures = ROOT / "documentation/figures"
    figures.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 3, figsize=(10, 6.5), layout="constrained")
    for ax, col, label in zip(axes.flat, results.columns[3:], ["Precision@10","Recall@10","Hit rate@10","NDCG@10","Coverage","Inference (ms)"]):
        ax.bar(["Pop","Text","CF","Old","W","RRF","Ada"], results[col],
               color=["#636b82","#996022","#6551a0","#8c7b80","#ad2937","#397b80","#48658f"])
        ax.tick_params(axis="x", labelsize=8)
        ax.set_title(label)
        ax.spines[["top","right"]].set_visible(False)
    fig.savefig(figures / "evaluation.png", dpi=180)
    plt.close(fig)
    print(audit)
    print(results.to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase",choices=["all","validation","test"],default="all",
                        help="Validation freezes the configuration; test reads the saved selection.")
    main(parser.parse_args().phase)

