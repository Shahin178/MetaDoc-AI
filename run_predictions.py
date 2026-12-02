import argparse
from src.pipeline import predict_csv
p = argparse.ArgumentParser()
p.add_argument("--csv", default="data/test.csv")
p.add_argument("--docs", default="data/test")
p.add_argument("--output", default="data/predictions.csv")
p.add_argument("--model", default="qwen2.5:3b")
a = p.parse_args()
predict_csv(a.csv, a.docs, a.output, a.model)
