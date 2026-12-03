import argparse
from src.payment_fraud.distributed import run_spark_aggregation

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Optional PySpark payment aggregation")
    parser.add_argument("--input", required=True, help="Input payments Parquet directory")
    parser.add_argument("--output", default="spark_output")
    args = parser.parse_args()
    count = run_spark_aggregation(args.input, args.output)
    print(f"Spark aggregation completed: {count} grouped rows written to {args.output}")
