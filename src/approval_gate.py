HIGH_IMPACT_ACTIONS = {
    "generate_approval_note",
    "execute_code",
    "overwrite_file",
}


def check_action_permission(action_name: str, human_approved: bool) -> dict:
    try:
        clean_action = action_name.strip().lower()

        if not clean_action:
            return {
                "allowed": False,
                "status": "rejected",
                "reason": "Action name cannot be empty",
            }

        # Check karo ki kya yeh action high-impact (consequential) hai
        if clean_action in HIGH_IMPACT_ACTIONS:
            if not human_approved:
                return {
                    "allowed": False,
                    "status": "pending_approval",
                    "reason": f"Human approval required before '{clean_action}'",
                }
            return {
                "allowed": True,
                "status": "approved",
                "reason": f"Human approval granted for '{clean_action}'",
            }

        # Low-impact action ke liye direct allow
        return {
            "allowed": True,
            "status": "approved",
            "reason": f"Low-impact action '{clean_action}' allowed",
        }

    except Exception as exc:
        return {
            "allowed": False,
            "status": "error",
            "reason": f"Unexpected error while checking permission: {exc}",
        }


if __name__ == "__main__":
    print(check_action_permission("generate_approval_note", False))
    print(check_action_permission("generate_approval_note", True))
    print(check_action_permission("read_sop", False))