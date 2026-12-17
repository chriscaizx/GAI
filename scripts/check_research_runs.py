"""Submit two illustrative investor profiles to the local research service."""
import argparse
import json
from time import monotonic, sleep
from urllib.request import Request, urlopen


def fetch(port, path, body=None):
    request = Request(f"http://127.0.0.1:{port}/api/{path}",
                      data=None if body is None else json.dumps(body).encode(),
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=15) as response:
        return json.load(response)


def sample(port, mode, country, run_id=None):
    profile = dict(country=country, capital=100000, target=.04, horizon=5,
                   estimator="shrink", method="strategic", risk="Conservative",
                   classes=["Equity", "Government", "Gold", "Commodities", "Cash"],
                   exclude=[], mode=mode, ai=False)
    if run_id:
        path = f"research/runs/{run_id}"
        run = fetch(port, path)
        if run["profile"]["country"] != country or run["profile"]["mode"] != mode:
            raise ValueError("Existing run does not match the selected country and mode")
    else:
        run = fetch(port, "research/runs", profile)
        path = f"research/runs/{run['id']}"
    deadline = monotonic() + 360
    while run["status"] == "RUNNING" and monotonic() < deadline:
        sleep(2)
        run = fetch(port, path)
    result = run.get("result", {})
    views = result.get("ratings", []) + result.get("sleeveRatings", [])
    return dict(country=country, mode=mode, status=run["status"], stage=run["stage"],
                error=run.get("error"), calls=run["calls"], tools=run["tools"],
                ratings={view["asset"]: {"basis": view.get("ratingBasis"), "score": view["score"],
                                        "decision": view.get("allocationDecision")} for view in views},
                risk=result.get("risk", {}).get("status"),
                checks=result.get("portfolio", {}).get("checks"),
                tactical=bool(result.get("portfolio", {}).get("tacticalFunding", {}).get("sources")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8812)
    parser.add_argument("--mode", choices=("demo", "market"), default="demo")
    parser.add_argument("--country", choices=("CN", "US"), action="append")
    parser.add_argument("--existing-run")
    args = parser.parse_args()
    if args.existing_run and len(args.country or []) != 1:
        parser.error("--existing-run requires exactly one --country")
    config = fetch(args.port, "config")
    if config["mode"] != args.mode or not config["research"] or (args.mode == "market" and config["savePrivate"]):
        parser.error("Start the local research service in the requested mode with an Ark endpoint and private saving disabled.")
    status = 0
    for country in args.country or ("CN", "US"):
        receipt = sample(args.port, args.mode, country, args.existing_run)
        print(json.dumps(receipt, ensure_ascii=False), flush=True)
        status |= receipt["status"] != "VERIFIED"
    raise SystemExit(status)


if __name__ == "__main__":
    main()
