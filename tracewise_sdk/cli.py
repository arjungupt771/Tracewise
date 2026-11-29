import sys
import argparse
import json
from tracewise_sdk.client import TracewiseClient

def main():
    parser = argparse.ArgumentParser(description="Tracewise CLI & CI/CD Quality Gate")
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Command: run
    run_parser = subparsers.add_parser("run", help="Trigger evaluation run")
    run_parser.add_argument("--url", default="http://localhost:8000", help="Tracewise API URL")
    run_parser.add_argument("--project-id", required=True, help="Project UUID")
    run_parser.add_argument("--agent-version-id", required=True, help="Agent Version UUID")
    run_parser.add_argument("--dataset-id", required=True, help="Dataset UUID")
    run_parser.add_argument("--name", default="CLI Run", help="Evaluation name")
    run_parser.add_argument("--concurrency", type=int, default=5, help="Concurrency limit")
    run_parser.add_argument("--wait", action="store_true", help="Wait for evaluation completion")

    # Command: compare (CI Quality Gate)
    compare_parser = subparsers.add_parser("compare", help="Compare baseline vs candidate runs")
    compare_parser.add_argument("--url", default="http://localhost:8000", help="Tracewise API URL")
    compare_parser.add_argument("--baseline", required=True, help="Baseline Run ID")
    compare_parser.add_argument("--candidate", required=True, help="Candidate Run ID")
    compare_parser.add_argument("--max-drop", type=float, default=0.0, help="Max allowed success rate drop (e.g. 0.0)")
    compare_parser.add_argument("--fail-on-regression", action="store_true", help="Exit with non-zero code on regression")

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    client = TracewiseClient(base_url=args.url)

    if args.command == "run":
        res = client.trigger_evaluation(
            project_id=args.project_id,
            agent_version_id=args.agent_version_id,
            dataset_id=args.dataset_id,
            name=args.name,
            concurrency=args.concurrency,
            wait_for_completion=args.wait
        )
        print(json.dumps(res, indent=2))
        sys.exit(0)

    elif args.command == "compare":
        report = client.compare_regression(
            baseline_run_id=args.baseline,
            candidate_run_id=args.candidate,
            max_success_rate_drop=args.max_drop
        )
        print(f"\n================ REGRESSION QUALITY GATE REPORT ================")
        print(f"Baseline Run:  {report['baseline_run_id']}")
        print(f"Candidate Run: {report['candidate_run_id']}")
        print(f"Verdict:       {report['verdict']}")
        print(f"Quality Gate:  {'PASSED' if report['quality_gate_passed'] else 'FAILED'}")
        print("\nReasons:")
        for r in report.get("reasons", []):
            print(f" - {r}")
        print(f"Newly Failed Cases: {report.get('newly_failed_cases', [])}")
        print(f"===============================================================\n")

        if args.fail_on_regression and not report["quality_gate_passed"]:
            print("ERROR: Quality gate rejected due to regression!")
            sys.exit(1)
        sys.exit(0)

if __name__ == "__main__":
    main()
