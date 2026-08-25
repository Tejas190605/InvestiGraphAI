import argparse
import sys

from app.core.database import get_database_manager
from app.services.demo_data import DemoDataService


def main() -> None:
    parser = argparse.ArgumentParser(description="InvestiGraph AI Synthetic Demo Data Generator")
    parser.add_argument("--reset", action="store_true", help="Reset and remove synthetic demo case data")
    args = parser.parse_args()

    manager = get_database_manager()
    session_gen = manager.session()
    db = next(session_gen)

    try:
        if args.reset:
            removed = DemoDataService.reset_demo_data(db)
            if removed:
                print("Synthetic demo case (CASE-DEMO-001) successfully reset and removed.")
            else:
                print("No active synthetic demo case found to reset.")
        else:
            case, count = DemoDataService.create_demo_case(db)
            print(f"Synthetic demo case created successfully!")
            print(f"  Case ID: {case.case_id}")
            print(f"  Name: {case.name}")
            print(f"  Generated Findings: {count}")
            print("\nDemonstration ready.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
