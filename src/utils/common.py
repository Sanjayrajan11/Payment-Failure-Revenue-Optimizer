"""Configuration, logging and exact money utilities."""

import logging
import os
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
import yaml

ROOT = Path(__file__).resolve().parents[2]
DISCLAIMER = "This project uses synthetic/simulated payment transaction data for educational and portfolio purposes. Gateway, bank and payment performance metrics do not represent actual company performance."


def config() -> dict:
    with (ROOT / "config/config.yaml").open() as f:
        c = yaml.safe_load(f)
    c["dataset_size"] = int(os.getenv("DATASET_SIZE", c["dataset_size"]))
    if c["dataset_size"] < 100:
        raise ValueError("DATASET_SIZE must be at least 100")
    return c


def setup_logging() -> None:
    (ROOT / "logs").mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.FileHandler(ROOT / "logs/application.log"),
            logging.StreamHandler(),
        ],
        force=True,
    )


def paise(value) -> int:
    return int(
        (Decimal(str(value)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    )


def multiply(p: int, factor) -> int:
    return int(
        (Decimal(int(p)) * Decimal(str(factor))).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )


def inr(value, compact: bool = True) -> str:
    x = Decimal(str(value))
    if compact and abs(x) >= 10000000:
        return f"₹{x / 10000000:,.2f} Crore"
    if compact and abs(x) >= 100000:
        return f"₹{x / 100000:,.2f} Lakh"
    sign = "-" if x < 0 else ""
    whole, frac = f"{abs(x):.2f}".split(".")
    tail, head = whole[-3:], whole[:-3]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return "₹" + sign + ",".join(groups + [tail]) + "." + frac
