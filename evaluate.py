import argparse
from src.evaluate import evaluate
p = argparse.ArgumentParser()
p.add_argument("--gold", default="data/train.csv")
p.add_argument("--pred", default="data/train_predictions.csv")
p.add_argument("--output", default="data/metrics.json")
a = p.parse_args()
evaluate(a.gold, a.pred, a.output)
