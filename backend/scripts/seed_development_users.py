"""Create local-only development users and demo case CASE-0042 after `alembic upgrade head`."""
import os

from sqlalchemy import select

from app.core.database import get_database_manager
from app.models.auth import Role, RoleName, User
from app.models.case import Case, CaseMember, CaseMemberRole, CasePriority, CaseStatus
from app.services.passwords import hash_password


def main() -> None:
    password = os.getenv("DEVELOPMENT_SEED_PASSWORD")
    if not password:
        raise SystemExit("Set DEVELOPMENT_SEED_PASSWORD before seeding development users.")
    manager = get_database_manager()
    with next(manager.session()) as session:
        for role_name in RoleName:
            if session.scalar(select(Role).where(Role.name == role_name.value)) is None:
                session.add(Role(name=role_name.value))
        session.commit()

        users_by_role: dict[str, User] = {}
        for role_name in RoleName:
            email = f"{role_name.value.lower()}@example.local"
            user = session.scalar(select(User).where(User.email == email))
            if user is None:
                role = session.scalar(select(Role).where(Role.name == role_name.value))
                user = User(
                    username=role_name.value.lower(),
                    email=email,
                    password_hash=hash_password(password),
                    roles=[role],
                )
                session.add(user)
                session.flush()
            users_by_role[role_name.value] = user
        session.commit()

        # Seed demo case CASE-0042 Operation ShadowLink
        demo_case_id = "CASE-0042"
        existing_case = session.scalar(select(Case).where(Case.case_id == demo_case_id))
        if existing_case is None:
            analyst_user = users_by_role.get(RoleName.ANALYST.value)
            if analyst_user:
                demo_case = Case(
                    case_id=demo_case_id,
                    name="Operation ShadowLink",
                    description="Investigation into structured financial transfers and cross-border digital entity linkages.",
                    investigation_type="FINANCIAL_CRIME",
                    priority=CasePriority.HIGH.value,
                    status=CaseStatus.ACTIVE.value,
                    created_by_id=analyst_user.id,
                )
                session.add(demo_case)
                session.flush()
                session.add(
                    CaseMember(
                        case_id=demo_case.id,
                        user_id=analyst_user.id,
                        role=CaseMemberRole.LEAD.value,
                    )
                )
                session.commit()
                print(f"Seeded demo case {demo_case_id} (Operation ShadowLink).")

    print("Seeded development users and demo case. Do not use these accounts outside local development.")


if __name__ == "__main__":
    main()
