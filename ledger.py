from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns


def save_fee_distribution(frame, output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(8, 4.5))
    sns.histplot(data=frame, x="processing_fee", hue="gateway", bins=35, kde=True)
    plt.title("Simulated processing fee distribution")
    plt.tight_layout()
    plt.savefig(output_dir / "processing_fees.png", dpi=150)
    plt.close()
